"""Compile field layouts to llama.cpp grammars. Never accept a menu of replies."""
import json
import re

import channel
from handoff import require, fields

# Only layout, registered constants and finite field domains are supplied.
# In a formatted string use {digit}, {letter}, {words} or {a|b} for a slot.
SLOTS = {
    "digit": "[0-9]", "mark": "[0-9?]", "letter": "[A-Z]",
    'slug': '[a-z] [a-z0-9-]{0,32}',
    'words': "[A-Za-z0-9] [a-zA-Z0-9 .,;_:=()<>/%?'!-]{0,110}",
}
NUMBERS = {'@digit': '[0-9]', '@integer': '"-"? ("0" | [1-9] [0-9]{0,8})'}
REVIEW = {
    'notice': ('verdict', 'PASS_TO_GATE'),
    'hypothesize': ('verdict', 'PASS_TO_INVESTIGATION'),
    'plan-check': ('review', 'CLEAR'),
    'observation': ('verdict', 'PASS_TO_REFLECTION'),
    'integrate': ('verdict', 'INTEGRATE'),
}


def literal(value):
    return json.dumps(json.dumps(value, separators=(',', ':')))


def slot(spec):
    if spec in SLOTS:
        return SLOTS[spec]
    if re.fullmatch('count[1-9]', spec):
        return f'([0-{spec[-1]}] | "unknown")'
    options = spec.split('|')
    require(len(set(options)) >= 2 and all(re.fullmatch('[a-zA-Z0-9_.+-]{1,32}', v)
                                          for v in options), "invalid layout slot")
    return '(' + ' | '.join(map(json.dumps, options)) + ')'


def compile_value(value):
    if isinstance(value, dict):
        parts = [literal(k) + ' ":" ' + compile_value(v) for k, v in value.items()]
        return '"{" ' + ' "," '.join(parts) + ' "}"'
    if isinstance(value, list):
        return '"[" ' + ' "," '.join(map(compile_value, value)) + ' "]"'
    if isinstance(value, str):
        if value in NUMBERS:
            return NUMBERS[value]
        if '{' in value:
            parts = re.split(r'\{([^{}]+)\}', value)
            require(len(parts) > 1, "missing slot")
            bits = [json.dumps('"')]
            for i, s in enumerate(parts):
                if i % 2:
                    bits.append(slot(s))
                elif s:
                    bits.append(json.dumps(json.dumps(s)[1:-1]))
            return ' '.join(bits + [json.dumps('"')])
    return literal(value)


def compile_forms(forms):
    result = {}
    for phase, spec in forms.items():
        require(phase in (set(channel.INPUTS) | {"tally"}) - {"gate"}, "unknown role")
        other = ("layouts", "ballot") if "ballot" in spec else ("layouts",)
        fields(spec, ("instruction",), other)
        layouts = spec["layouts"]
        require(isinstance(layouts, list) and layouts and all(isinstance(v, dict) for v in layouts),
                "expected field layouts")
        if phase in REVIEW:
            key, advance = REVIEW[phase]
            choices = {v for row in layouts for v in row[key].strip('{}').split('|')}
            require(advance in choices and choices.intersection({"HOLD", "RETURN_TO_MAKER", "DISMISS"}),
                    "review must allow refusal and advancement")
            for row in layouts:
                for name in (("base_rate_note", "neutral_pattern") if phase == "notice" else ("source_check",)):
                    require(re.search(r'\{(words|digit|mark|letter|count[1-9])\}', row[name]),
                            "checker must supply its own measurements or findings")
        if phase == 'tally':
            require(all(any(v in NUMBERS for v in row['observed'].values()) for row in layouts),
                    "blind measurement must be generated")
        grammar = 'root ::= ' + ' | '.join(map(compile_value, layouts))
        result[phase] = dict(instruction=spec["instruction"], grammar=grammar)
        if "ballot" in spec:
            require(phase in ("plan-check", "hypothesize"), "unsupported ballot")
            result[phase]["ballot"] = compile_ballot(phase, layouts, spec["ballot"])
    return result


def compile_ballot(phase, layouts, ballot):
    """One bounded comparison. Extract both facts, vote, then fill the matching fields."""
    import custody

    fields(ballot, ("measure", "instruction", "rule"), ("field",) if "field" in ballot else ())
    if "field" in ballot:
        require(ballot["field"] in (("scope", "question") if phase == "hypothesize"
                                    else ("limits", "attempt_limit")), "unsupported comparison field")
    parts = ballot["measure"].split(" | ")
    require(len(parts) == 2 and all(len(re.findall(r'\{(digit|mark|letter)\}', part)) == 1
                                    for part in parts), "measure both sides of the comparison")
    key = REVIEW[phase][0]
    rows = {}
    for layout in layouts:
        for choice in layout[key].strip("{}").split("|"):
            remaining = {k: v for k, v in layout.items() if k != key}
            rows.setdefault(choice, []).append(compile_value(remaining))
    require(rows.keys() == custody.REVIEWS[phase], "provide every disposition")
    return dict(key=key, instruction=ballot["instruction"], rule=ballot["rule"], field=ballot.get("field"),
                measure=["root ::= " + compile_value(p) for p in parts],
                choices={k: "root ::= " + " | ".join(v) for k, v in rows.items()})
