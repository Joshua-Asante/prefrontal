"""Compile field layouts to llama.cpp grammars. Never accept a menu of replies."""
import copy
import itertools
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
    if spec == "count":
        return '("0" | [1-9] [0-9]{0,8} | "unknown")'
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
        if value == "@denominator":
            return '("0" | [1-9] [0-9]{0,8} | ' + literal("unknown") + ')'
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


def _notice_layouts(rows):
    # A return may retain any subset, including none. Do not force a
    # particular witness, a fixed denominator or a two-event pattern.
    import custody

    from handoff import FINDINGS_BY_CITATION
    sizes = {v: set() for v in custody.REVIEWS["notice"]}
    prefix = None
    for row in rows:
        checks = row.get("citation_checks")
        require(list(row)[0] == "citation_checks" and isinstance(checks, list) and len(checks) >= 2,
                "record a finding per input before selecting the list length")
        for item in checks:
            fields(item, ("source_pointer", "finding"))
            require("{" in item["source_pointer"] and set(item["finding"].strip("{}").split("|"))
                    == set(FINDINGS_BY_CITATION), "allow all citation findings")
        current = compile_value(checks)
        require(prefix is None or current == prefix, "use the same findings before every Notice branch")
        prefix = current
        require("verified_instances" in row and list(row).index("verified_instances") < list(row).index("verdict"),
                "record Notice evidence before the verdict")
        confirmed = row.get("verified_instances")
        require(isinstance(confirmed, list), "provide Notice evidence layouts")
        require(all(isinstance(x, dict) and all("{" in x.get(k, "") for k in
                    ("event_id", "source_pointer", "raw_excerpt")) for x in confirmed),
                "allow independent witnesses, locations and quotes")
        require(row["base_rate_note"] == "{words}" or len(re.findall(r"\{count[1-9]?\}", row["base_rate_note"])) >= 2,
                "allow variable counts and an unknown denominator")
        require(row["neutral_pattern"] == "{words}", "allow a neutral pattern for any event count")
        for v in row["verdict"].strip("{}").split("|"):
            require(v in sizes, "unknown Notice disposition")
            if v == "PASS_TO_GATE":
                require(len(confirmed) >= 2, "passing layout needs two events")
            else:
                require("{words}" in row.get("disposition_reason", ""), "allow an evidence gap")
            sizes[v].add(len(confirmed))
    require(sizes["PASS_TO_GATE"], "no passing evidence layout")
    require(max(sizes["PASS_TO_GATE"]) == len(rows[0]["citation_checks"]),
            "cover every cited input in the longest confirmation list")
    for v in ("RETURN_TO_MAKER", "DISMISS"):
        require({0, 1} <= sizes[v], "support zero and one confirmed event on refusal")
        require(sizes[v] == set(range(max(sizes["PASS_TO_GATE"]) + 1)),
                "support refusal at every evidence length")
    require(sizes["PASS_TO_GATE"] == set(range(2, max(sizes["PASS_TO_GATE"]) + 1)),
            "support passage at every eligible evidence length")


def _decision_prefixes(phase, rows):
    """Generation is ordered. Comparing unordered JSON keys misses early branch choices."""
    key, _ = REVIEW[phase]
    groups = {}
    for row in rows:
        keys = list(row)
        before = {k: row[k] for k in keys[:keys.index(key)]}
        # A witnessed count below two necessarily excludes passage. A stop file
        # and a results file can also have different applicable dispositions.
        if phase == "notice":
            group = len(row["verified_instances"])
        else:
            require("source_check" in before, "record source evidence before the decision")
            locator = re.match(r"([A-Za-z0-9_.-]+):[0-9]", row["source_check"])
            group = locator[1] if locator else None
        sequence = compile_value(before)
        prefix, options = groups.setdefault(group, (sequence, set()))
        require(prefix == sequence, "use a common ordered prefix before the decision")
        options.update(row[key].strip("{}").split("|"))
    if phase != "notice":
        refusals = {"RETURN_TO_MAKER", "DISMISS", "HOLD", "HOLD_REFRAME"}
        for _, options in groups.values():
            require(options & refusals and options - refusals, "each source needs refusal and advancement")


def notice_variants(pass_fields, refusal_fields, witness, maximum, *, pointer=None):
    """For small windows, enumerate *lengths* only. Never enumerate reply content."""
    require(type(maximum) is int and 2 <= maximum <= 12, "use unformatted JSON for larger windows")
    from handoff import FINDINGS_BY_CITATION
    check = dict(source_pointer=pointer or witness["source_pointer"],
                 finding="{" + "|".join(FINDINGS_BY_CITATION) + "}")
    return [dict(citation_checks=[check.copy() for _ in range(maximum)],
                 verified_instances=[copy.deepcopy(witness) for _ in range(size)], **fields)
            for fields, minimum in ((pass_fields, 2), (refusal_fields, 0))
            for size in range(minimum, maximum + 1)]


def _fits(layout, value):
    """Mirror the finite slots used in the grammar for open example checks."""
    if isinstance(layout, dict):
        return (type(value) is dict and layout.keys() == value.keys()
                and all(_fits(v, value[k]) for k, v in layout.items()))
    if isinstance(layout, list):
        return (type(value) is list and len(layout) == len(value)
                and all(_fits(a, b) for a, b in zip(layout, value)))
    if not isinstance(layout, str):
        return type(layout) is type(value) and layout == value
    if layout in NUMBERS or layout == "@denominator":
        if layout == "@denominator" and value == "unknown":
            return True
        lower = -999999999 if layout == "@integer" else 0
        return type(value) is int and lower <= value <= (9 if layout == "@digit" else 999999999)
    if not isinstance(value, str):
        return False
    def fragment(s):
        if s in SLOTS:
            return SLOTS[s].replace("] [", "][")
        if s == "count":
            return "(?:0|[1-9][0-9]{0,8}|unknown)"
        if re.fullmatch("count[1-9]", s):
            return "(?:[0-" + s[-1] + "]|unknown)"
        return "(?:" + "|".join(map(re.escape, s.split("|"))) + ")"
    parts = re.split(r'\{([^{}]+)\}', layout)
    return bool(re.fullmatch("".join(fragment(v) if i % 2 else re.escape(v)
                                     for i, v in enumerate(parts)), value))


def preflight(forms, examples, accepts):
    """Check positive and negative controls offline. Keep examples outside the worker.

    Each example is (phase, packet, expected_acceptance). The trusted caller
    supplies an independent screen and validates the packet in its case.
    """
    compile_forms(forms)
    covered = set()
    routes = set()
    required = {(phase, choice) for phase, form in forms.items() if phase in REVIEW
                for row in form["layouts"] for choice in row[REVIEW[phase][0]].strip("{}").split("|")}
    for phase, packet, expected in examples:
        require(type(expected) is bool, "expected a boolean control result")
        form = forms[phase]
        require("ballot" not in form, "preflight ballots using the separate two-reading protocol")
        require(any(_fits(row, packet) for row in form["layouts"]),
                f"{phase} example outside the output format")
        require(accepts(phase, copy.deepcopy(packet)) is expected, f"{phase} screen disagrees")
        covered.add((phase, expected))
        if expected and phase in REVIEW:
            routes.add((phase, packet[REVIEW[phase][0]]))
    require(required == routes, "missing accepted example for a disposition")
    require(covered == set(itertools.product(forms, (True, False))),
            "include accepted and rejected controls for each form")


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
                    require(re.search(r'\{(words|digit|mark|letter|count[1-9]?)\}', row[name]),
                            "checker must supply its own measurements or findings")
        if phase == "notice":
            _notice_layouts(layouts)
        if phase in REVIEW and "ballot" not in spec:
            _decision_prefixes(phase, layouts)
        if phase == 'tally':
            require(all(any(v in NUMBERS for v in row['observed'].values()) for row in layouts),
                    "blind measurement must be generated")
            require(all(set(row) == {"measurement_status", "observed", "denominator", "checked_ranges"}
                        for row in layouts), "include all four blind tally fields")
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
