"""Compile field layouts to llama.cpp grammars. Never accept a menu of replies."""
import copy
import itertools
import json
import re

import channel
from handoff import require, fields, span, tally_targets

# Only layout, registered constants and finite field domains are supplied.
# In a formatted string use {digit}, {letter}, {words} or {a|b} for a slot.
SLOTS = {
    "digit": "[0-9]", "line": "[1-9] [0-9]{0,8}", "mark": "[0-9?]", "letter": "[A-Z]",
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
        if value.startswith("@nullable:"):
            return '("null" | ' + compile_value(value.removeprefix("@nullable:")) + ')'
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
    """Only one fixed input list. The model never emits a second retention ballot."""
    import custody
    from handoff import FINDINGS_BY_CITATION

    choices = set()
    for row in rows:
        checks = row.get("citation_checks")
        if "window_rows" in row:
            require(list(row)[:3] == ["window_rows", "citation_checks", "cited_count"] and
                    row["cited_count"] in NUMBERS and
                    isinstance(checks, list) and len(checks) >= 2 and
                    not {"verified_instances", "base_rate_note", "inspected_ranges"}.intersection(row),
                    "record the full window before cited findings, without repeating counts")
            for item in row["window_rows"]:
                fields(item, ("source_pointer", "raw_excerpt", "event_id", "kind"))
                require("{" in item["raw_excerpt"] and item["event_id"].startswith("@nullable:{")
                        and set(item["kind"].strip("{}").split("|")) == {"POSITIVE", "ORDINARY", "INCOMPLETE"},
                        "keep each window classification and identity open")
            for item in checks:
                fields(item, ("source_pointer", "finding"))
                require("{" in item["source_pointer"] and
                        set(item["finding"].strip("{}").split("|")) == set(FINDINGS_BY_CITATION),
                        "allow all citation findings")
            require(row["neutral_pattern"] == "{words}", "allow any reported count")
            choices.update(row["verdict"].strip("{}").split("|"))
            if row["verdict"] != "PASS_TO_GATE":
                require("{words}" in row.get("disposition_reason", ""), "allow an evidence gap")
            continue
        require(list(row)[0] == "citation_checks" and isinstance(checks, list) and len(checks) >= 2,
                "record a finding per input before the verdict")
        require("verified_instances" not in row, "derive the confirmed list from the readings")
        for item in checks:
            fields(item, ("source_pointer", "raw_excerpt", "event_id", "finding"))
            require(all("{" in item[k] for k in ("source_pointer", "raw_excerpt", "event_id"))
                    and all(item[k].startswith("@nullable:") for k in ("raw_excerpt", "event_id"))
                    and set(item["finding"].strip("{}").split("|")) == set(FINDINGS_BY_CITATION),
                    "allow all citation readings, including missing sources")
        require(row["base_rate_note"] == "{words}" or len(re.findall(r"\{count[1-9]?\}", row["base_rate_note"])) >= 2,
                "allow variable counts and an unknown denominator")
        require(row["neutral_pattern"] == "{words}", "allow a neutral pattern for any event count")
        for v in row["verdict"].strip("{}").split("|"):
            choices.add(v)
            if v != "PASS_TO_GATE":
                require("{words}" in row.get("disposition_reason", ""), "allow an evidence gap")
    require(choices == custody.REVIEWS["notice"], "include every Notice disposition")


def _decision_prefixes(phase, rows):
    """Generation is ordered. Comparing unordered JSON keys misses early branch choices."""
    key, _ = REVIEW[phase]
    groups = {}
    for row in rows:
        keys = list(row)
        before = {k: row[k] for k in keys[:keys.index(key)]}
        if phase == "notice":
            group = len(row.get("window_rows", [])), len(row["citation_checks"])
        else:
            require("source_check" in before, "record source evidence before the decision")
            locator = re.match(r"([A-Za-z0-9_.-]+):[0-9]", row["source_check"])
            group = locator[1] if locator else None
            if phase == "observation":
                checks = before.get("evidence_checks")
                require(isinstance(checks, list) and checks and "evidence" not in row,
                        "compare originals and Maker quotes before the decision")
                labels = {"MATCH", "MISQUOTE", "OMISSION"}
                for item in checks:
                    fields(item, ("source_pointer", "original", "maker_quote", "finding"))
                    offered = set(item["finding"].strip("{}").split("|"))
                    require("{" in item["original"] and item["maker_quote"] == "@nullable:" + item["original"]
                            and offered in (labels, labels | {"CONTEXT"}),
                            "allow a comparison with an omitted or conflicting quote")
                    require(len(checks) <= 3 or "CONTEXT" in offered,
                            "long comparisons must allow uncited context")
                group = group, len(checks)
        sequence = compile_value(before)
        prefix, options = groups.setdefault(group, (sequence, set()))
        require(prefix == sequence, "use a common ordered prefix before the decision")
        options.update(row[key].strip("{}").split("|"))
    if phase in ("observation", "notice"):
        import custody
        for _, options in groups.values():
            require(options == custody.REVIEWS[phase], "keep every comparison decision open")
    else:
        refusals = {"RETURN_TO_MAKER", "DISMISS", "HOLD", "HOLD_REFRAME"}
        for _, options in groups.values():
            require(options & refusals and options - refusals, "each source needs refusal and advancement")


def notice_variants(pass_fields, refusal_fields, witness, maximum, *, pointer=None):
    """One reading per Maker citation, independent of the proposed disposition."""
    require(type(maximum) is int and 2 <= maximum <= 12, "use unformatted JSON for larger windows")
    from handoff import FINDINGS_BY_CITATION
    check = dict(source_pointer=pointer or witness["source_pointer"],
                 raw_excerpt="@nullable:" + witness["raw_excerpt"],
                 event_id="@nullable:" + witness["event_id"],
                 finding="{" + "|".join(FINDINGS_BY_CITATION) + "}")
    return [dict(citation_checks=[check.copy() for _ in range(maximum)], **fields)
            for fields in (pass_fields, refusal_fields)]


def applicable(row, execution):
    """A completed test can override INVALID only on a passing VALID ruling."""
    override = execution == "INVALID" and row.get("status") == "VALID"
    return ("override_reason" in row) == ("complete_run_pointer" in row) == override


def _comparison_grammar(rows, execution):
    allowed = [row for row in rows if applicable(row, execution)]
    _decision_prefixes("observation", allowed)
    def paths(variants):
        return {compile_value({k: v for k, v in row.items() if k not in ("override_reason", "complete_run_pointer")})
                for row in variants}
    require(paths(allowed) == paths(rows), "missing comparison route")
    return "root ::= " + " | ".join(map(compile_value, allowed))


def _fits(layout, value):
    """Check parsed values against the same finite slots used for generation."""
    if isinstance(layout, dict):
        return (type(value) is dict and layout.keys() == value.keys()
                and all(_fits(v, value[k]) for k, v in layout.items()))
    if isinstance(layout, list):
        return (type(value) is list and len(layout) == len(value)
                and all(_fits(a, b) for a, b in zip(layout, value)))
    if not isinstance(layout, str):
        return type(layout) is type(value) and layout == value
    if layout.startswith("@nullable:"):
        return value is None or _fits(layout.removeprefix("@nullable:"), value)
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


def preflight(forms, examples, accepts, *, windows=None):
    """Check positive and negative controls offline. Keep examples outside the worker.

    Each example is (phase, packet, expected_acceptance). The trusted caller
    supplies an independent screen and validates the packet in its case.
    Supply the supervisor's Notice grant for original-coordinate examples.
    """
    registered = compile_forms(forms)
    notice = registered.get("notice", {})
    if windows is not None and "lengths" in notice:
        forms = dict(forms, notice=dict(forms["notice"], layouts=notice_rows(notice, windows)))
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


def notice_rows(form, windows):
    """Bind one public grant for preflight, dispatch, custody and archive replay."""
    require(windows and len(windows) == 1, "one discovery window required")
    source, first, last = span(next(iter(windows)))
    require("notice_layouts" in form, "missing Notice registration")
    variants = copy.deepcopy(form["notice_layouts"].get(str(last - first + 1)))
    require(variants, "measurement outside the registered form")
    for layout in variants:
        for offset, row in enumerate(layout["window_rows"]):
            pointer = row["source_pointer"]
            shifted = f"{source}:{first + offset}"
            require(_fits(pointer, f"{source}:{offset + 1}") or _fits(pointer, shifted),
                    "Notice form names a different discovery source")
            row["source_pointer"] = shifted
        for check in layout["citation_checks"]:
            pointer = check["source_pointer"]
            if pointer.endswith(":{digit}") and last >= 10:
                check["source_pointer"] = pointer.removesuffix("{digit}") + "{line}"
    return variants


def fits_review(phase, form, packet, windows, investigation=None):
    """Use the registered layout, never the reply, to select the bounded route."""
    if phase == "notice" and "lengths" in form:
        rows = notice_rows(form, windows)
    elif phase == "observation" and form:
        require("comparison_layouts" in form and investigation, "missing comparison registration")
        targets = tally_targets(investigation)
        require(len(targets) == 1, "one bounded comparison target required")
        name, first, last = span(targets[0])
        checks = packet.get("evidence_checks") if isinstance(packet, dict) else None
        if not isinstance(checks, list) or len(checks) != last - first + 1:
            return False
        if any(not isinstance(item, dict) or item.get("source_pointer") != f"{name}:{i}"
               for i, item in enumerate(checks, first)):
            return False
        rows = (row for row in form["comparison_layouts"] if applicable(row, investigation["execution"]))
    else:
        return True
    return any(_fits(row, packet) for row in rows)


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
                names = ("source_check",)
                if phase == "notice":
                    names = ("neutral_pattern",) if "window_rows" in row else ("base_rate_note", "neutral_pattern")
                for name in names:
                    require(re.search(r'\{(words|digit|mark|letter|count[1-9]?)\}', row[name]),
                            "checker must supply its own measurements or findings")
        if phase == "notice":
            _notice_layouts(layouts)
        if phase in REVIEW and "ballot" not in spec:
            _decision_prefixes(phase, layouts)
        if phase == 'tally':
            from handoff import JOB_METRICS
            for row in layouts:
                if "distinct_jobs" in row:
                    metric = JOB_METRICS.get(row.get("measurement_status"))
                    require(metric and row.get(metric) in NUMBERS and row["distinct_jobs"] == "@denominator"
                            and set(row) == {"target_rows", "measurement_status", metric, "distinct_jobs", "checked_ranges"},
                            "let the Checker supply both the metric and population")
                else:
                    require(any(v in NUMBERS for v in row["observed"].values()),
                            "blind measurement must be generated")
                    require(set(row) - {"target_rows"} == {"measurement_status", "observed", "denominator",
                                                          "checked_ranges"}, "include all four blind tally fields")
        grammar = 'root ::= ' + ' | '.join(map(compile_value, layouts))
        result[phase] = dict(instruction=spec["instruction"], grammar=grammar)
        key = {"tally": "target_rows", "notice": "window_rows"}.get(phase)
        if key and any(key in row for row in layouts):
            variants = {}
            for row in layouts:
                require(next(iter(row)) == key and isinstance(row[key], list) and 1 <= len(row[key]) <= 12,
                        "read a bounded window before classification")
                variants.setdefault(str(len(row[key])), []).append(row)
            if phase == "tally":
                for group in variants.values():
                    require({r["measurement_status"] for r in group} == {"MEASURED", "MISSING", "CONFLICT", "NOT_RUN"}
                            and all(r[key] == group[0][key] for r in group)
                            and all(isinstance(v, str) and "{" in v for v in group[0][key]),
                            "all statuses require a common raw reading")
            result[phase] = dict(instruction=spec["instruction"], lengths={
                length: "root ::= " + " | ".join(map(compile_value, rows))
                for length, rows in variants.items()})
            if phase == "notice":
                # The session receives only the selected grammar, never the layout set.
                result[phase]["notice_layouts"] = copy.deepcopy(variants)
        if phase == "observation":
            # Select only after delivery of E. The execution label comes from E,
            # never from a reference measurement, a grade or a predicted verdict.
            for row in layouts:
                require(row.get("status") in (None, "VALID", "INVALID", "NOT_RUN")
                        and (row.get("status") is not None) == (row["verdict"] == "PASS_TO_REFLECTION")
                        and (applicable(row, "COMPLETE") or applicable(row, "INVALID")),
                        "bind override fields to an explicit VALID passage")
            if any("CONTEXT" in item["finding"] for row in layouts for item in row["evidence_checks"]):
                result[phase]["instruction"] += (
                    " For an uncited line use null for maker_quote. Choose CONTEXT only for ordinary "
                    "background. Mark a missing decisive quote OMISSION. Check every line against the "
                    "original. Require a matching decisive quote and both sides of any conflict.")
            # Private structural checks stay with the custodian. Only the selected
            # grammar and instructions go to the model after the blind tally.
            result[phase]["comparison_layouts"] = copy.deepcopy(layouts)
            result[phase]["grammar"] = _comparison_grammar(layouts, "COMPLETE")
            result[phase]["invalid_grammar"] = _comparison_grammar(layouts, "INVALID")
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
