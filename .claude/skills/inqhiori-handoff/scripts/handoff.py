"""Validate one JSON packet on stdin and record it in a private candidate directory."""

import argparse
import inspect
import json
import math
import posixpath
import re
import sys
from datetime import date, datetime, timezone
from decimal import Decimal
from time import monotonic_ns
from pathlib import Path
from uuid import uuid4


def require(condition, message):
    if not condition:
        raise ValueError(message)


def is_none(value):
    return value.strip().casefold() == "none"


def unique_keys(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON key")
    return obj


def fields(obj, text, other=()):
    require(isinstance(obj, dict) and obj.keys() == set(text) | set(other),
            "missing or unexpected packet fields")
    require(all(isinstance(obj[k], str) and obj[k].strip() for k in text),
            "expected nonempty text")


def identify(a):
    fields(a, ("pattern_label", "observable_pattern", "known_gaps"), ("instances",))
    require(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", a["pattern_label"]), "invalid slug")
    require(isinstance(a["instances"], list) and len(a["instances"]) >= 2,
            "two observations required")
    evidence(a["instances"])


FINDINGS_BY_CITATION = ("CONFIRMED", "CORRECTED", "DUPLICATE", "INELIGIBLE", "MISSING")


def check_citations(instances, checks, quotes):
    """One result for each A item in input order, including dropped items."""
    require(isinstance(checks, list) and len(checks) == len(instances), "check every citation")
    kept = set()
    for item, check in zip(instances, checks):
        fields(check, ("source_pointer", "finding"))
        pointer = item["source_pointer"]
        finding = check["finding"]
        require(check["source_pointer"] == pointer and finding in FINDINGS_BY_CITATION,
                "unknown or out-of-order citation finding")
        if finding in ("CONFIRMED", "CORRECTED"):
            require(pointer in quotes and pointer not in kept, "missing or duplicate confirmation")
            before = item["raw_excerpt"], item.get("start_column")
            require((before == quotes[pointer]) == (finding == "CONFIRMED"),
                    "correction finding differs from the submitted quote")
            kept.add(pointer)
    require(kept == quotes.keys(), "confirmed events must match citation findings")


def discovery_rows(sources, windows):
    """Use supervisor coordinates, never a worker-supplied offset or a count of blank lines."""
    require(sources and len(sources) == 1, "one discovery window required")
    name, = sources
    lines = source_lines(sources[name])
    if windows is None:
        return name, 1, lines
    require(len(windows) == 1, "one discovery window required")
    pointer, = windows
    source, first, last = span(pointer)
    require(source == name and last <= len(lines), "discovery window outside original")
    return name, first, lines[first - 1:last]


def window_notice(p, sources, *, windows=None):
    """Join ordered citation labels to a single bounded census. Never infer a disposition."""
    require("base_rate_note" not in p and "inspected_ranges" not in p, "duplicate window summary")
    rows = p["window_rows"]
    require(isinstance(rows, list) and rows, "one discovery window required")
    name, first, lines = discovery_rows(sources, windows)
    require(len(rows) == len(lines), "read the full discovery window")
    units, positives, records = set(), set(), {}
    incomplete = False
    last = first + len(lines) - 1
    for i, row in enumerate(rows, first):
        fields(row, ("source_pointer", "raw_excerpt", "kind"), ("event_id",))
        pointer, kind, identity = row["source_pointer"], row["kind"], row["event_id"]
        require(pointer == f"{name}:{i}" and row["raw_excerpt"] == lines[i-first], "wrong discovery line")
        if kind == "INCOMPLETE":
            require(identity is None and i == last, "only the final marker has no unit")
            incomplete = True
            continue
        require(kind in ("POSITIVE", "ORDINARY") and isinstance(identity, str) and identity.strip(),
                "invalid census unit")
        unit = identity.strip().casefold()
        units.add(unit)
        if kind == "POSITIVE":
            positives.add(unit)
        records[pointer] = row

    checks = p["citation_checks"]
    require(isinstance(checks, list) and checks, "missing ordered checks")
    linked, edits, retained = [], [], set()
    for check in checks:
        fields(check, ("source_pointer", "finding"))
        ptr, label = check["source_pointer"], check["finding"]
        row = records.get(ptr)
        if row is None:
            require(label == "MISSING", "unavailable cited original")
            linked.append(dict(check, event_id=None, raw_excerpt=None))
        else:
            unit = row["event_id"].strip().casefold()
            if row["kind"] == "ORDINARY":
                require(label == "INELIGIBLE", "ordinary citation")
            elif unit in retained:
                require(label == "DUPLICATE", "repeated positive event")
            else:
                require(label in ("CONFIRMED", "CORRECTED"), "unaccounted positive citation")
                retained.add(unit)
            linked.append(dict(check, event_id=row["event_id"], raw_excerpt=row["raw_excerpt"]))
        if label != "CONFIRMED":
            edits.append(f"{ptr} {label.lower()}")
    if not is_none(p["framing_corrections"]):
        edits.append(p["framing_corrections"])
    interval = f"{name}:{first}-{last}"
    total = "unknown" if incomplete else len(units)
    out = dict(p, citation_checks=linked, framing_corrections=", ".join(edits) or "none",
               inspected_ranges=[interval], base_rate_note=f"{interval} {len(positives)} of {total}")
    del out["window_rows"]
    return out


def source_lines(value):
    if isinstance(value, Path):
        value = value.read_text(encoding="utf-8")
    return value.splitlines()


# The one-job exercise asks for the recorded value and the population separately.
# The adapter renames fields only. It never supplies a measurement or selects a status.
JOB_METRICS = {"MEASURED": "retry_value", "MISSING": "missing_jobs",
               "CONFLICT": "conflicting_jobs", "NOT_RUN": "runs"}


def tally_packet(answer, sources, targets, *, rows_required=False):
    """Check the raw reading first. Commit only the Checker's four unmodified tally fields."""
    require(isinstance(answer, dict), "missing tally")
    if not rows_required and "target_rows" not in answer:
        return answer
    if "distinct_jobs" in answer:
        metric = JOB_METRICS.get(answer.get("measurement_status"))
        require(metric is not None, "unknown job status")
        fields(answer, ("measurement_status",), ("target_rows", "checked_ranges", metric, "distinct_jobs"))
        require(list(answer)[0] == "target_rows", "transcribe first")
        answer = answer.copy()
        unit = "retries" if metric == "retry_value" else metric
        answer["observed"] = {unit: answer.pop(metric)}
        answer["denominator"] = answer.pop("distinct_jobs")
    fields(answer, ("measurement_status",), ("target_rows", "checked_ranges", "observed", "denominator"))
    rows = answer["target_rows"]
    require(len(targets) == 1 and list(answer)[0] == "target_rows" and answer["checked_ranges"] == targets,
            "read the registered target before classification")
    name, first, last = span(targets[0])
    require(sources and name in sources and last != math.inf, "need a bounded original")
    originals = source_lines(sources[name])[first-1:last]
    require(len(originals) == last-first+1 and rows == originals, "target transcription differs")
    return {k: v for k, v in answer.items() if k != "target_rows"}


def measurement_form(form, originals, targets=None, *, windows=None):
    """Only the granted extent selects a length. All readings and decisions remain open."""
    if "lengths" not in form:
        return form
    instruction = form["instruction"]
    if targets is None:
        name, first, lines = discovery_rows(originals, windows)
        size = len(lines)
        if first > 1:
            instruction += (f" Read {name}:{first}-{first + size - 1}. Preserve these line numbers. "
                            "Blank padding before the first granted line is outside the window.")
    else:
        require(len(targets) == 1, "one bounded tally target")
        _, lo, hi = span(targets[0])
        size = hi - lo + 1
    require(str(size) in form["lengths"], "measurement outside the registered form")
    grammar = form["lengths"][str(size)]
    if targets is None and "notice_layouts" in form:
        from layouts import compile_value, notice_rows
        rows = notice_rows(form, [f"{name}:{first}-{first + size - 1}"])
        grammar = "root ::= " + " | ".join(map(compile_value, rows))
    return dict(instruction=instruction, grammar=grammar)


def measurement_role(phase):
    """Only the current stage's instructions. Keep later comparison criteria out of the tally."""
    name = "notice" if phase == "notice" else "observation"
    text = (Path(__file__).resolve().parents[1] / (name + ".md")).read_text(encoding="utf-8")
    text = re.sub(r"`{3}json.*?`{3}", "", text, flags=re.S)
    if name == "notice":
        return text.split("## Unrestricted packet")[0]
    first, second = text.split("## Second pass · compare")
    return first if phase == "tally" else "# Observation · compare after the blind count\n" + second


def blind_names(investigation):
    names = {span(ptr)[0] for ptr in tally_targets(investigation)}
    names.add(span(investigation["plan"]["terms_pointer"])[0])
    return names


def blind_sources(originals, investigation):
    """Before E, withhold discovery context and unrelated custody records."""
    names = blind_names(investigation)
    require(names <= originals.keys(), "missing blind inputs")
    return {k: v for k, v in originals.items() if k in names or k == "custody.authorization"}


def notice_records(p, sources, *, windows=None):
    """Project inline readings once. Never infer a finding, identity or verdict."""
    if "window_rows" in p:
        p = window_notice(p, sources, windows=windows)
        count = p.pop("cited_count", None)
        kept = sum(c["finding"] in ("CONFIRMED", "CORRECTED") for c in p["citation_checks"])
        require(type(count) is int and count == kept, "cited count differs from retained events")
    checks = p.get("citation_checks")
    require(isinstance(checks, list) and checks and "verified_instances" not in p,
            "expected one inline list of citation findings")
    retained, labels = [], []
    for check in checks:
        require(isinstance(check, dict), "invalid citation finding")
        item = check.copy()
        finding = item.pop("finding", None)
        if finding == "MISSING":
            fields(item, ("source_pointer",), ("raw_excerpt", "event_id"))
            require(item["raw_excerpt"] is None and item["event_id"] is None, "missing original has no quote")
        else:
            citation(item, event=True)
            check_excerpts([item], sources)
            if finding in ("CONFIRMED", "CORRECTED"):
                retained.append(item)
        labels.append(dict(source_pointer=item["source_pointer"], finding=finding))
    return dict(p, citation_checks=labels, verified_instances=retained)


def comparison_form(form, investigation):
    """Select from the registered forms only after a matched tally unlocks E."""
    if not form or "invalid_grammar" not in form:
        return form
    key = "invalid_grammar" if investigation["execution"] == "INVALID" else "grammar"
    return dict(instruction=form["instruction"], grammar=form[key])


def compare_records(p, investigation, tally, sources):
    """Validate a line-by-line comparison before projecting the stored F packet."""
    checks = p.get("evidence_checks")
    require(isinstance(checks, list) and checks and "evidence" not in p, "expected one comparison list")
    require(len(tally["checked_ranges"]) == 1, "line comparison requires one registered window")
    target, = tally["checked_ranges"]
    source, first, last = span(target)
    require(len(checks) == last - first + 1, "compare every target line")
    state = tally["measurement_status"]
    require(p.get("source_check") == f"{target} {state}", "cite the blind range and status")
    cited = investigation["evidence"]
    maker = {row["source_pointer"]: row["raw_excerpt"] for row in cited}
    require(len(maker) == len(cited), "ambiguous Maker evidence")
    evidence_rows, decisive = [], []
    for line, check in enumerate(checks, first):
        fields(check, ("source_pointer", "original", "finding"), ("maker_quote",))
        pointer = check["source_pointer"]
        require(pointer == f"{source}:{line}", "wrong comparison pointer")
        quote = maker.get(pointer)
        require(check["maker_quote"] == quote, "incorrect transcription of Maker quote")
        original = check["original"]
        require(len(original.splitlines()) == 1, "compare one line at a time")
        # Only the independent Checker can classify an uncited line as context.
        # A missing decisive citation remains an OMISSION, even in a long window.
        finding = check["finding"]
        if quote is None:
            require(finding in ("OMISSION", "CONTEXT"), "incorrect comparison finding")
        else:
            require(finding == ("MATCH" if original == quote else "MISQUOTE"), "incorrect comparison finding")
        row = dict(source_pointer=pointer, raw_excerpt=original)
        evidence_rows.append(row)
        if finding != "CONTEXT":
            decisive.append(row)
    check_excerpts(evidence_rows, sources)
    result = p.copy()
    del result["evidence_checks"]
    passing = p.get("verdict") == "PASS_TO_REFLECTION"
    row = decisive[0] if passing and decisive else evidence_rows[0]
    result["source_check"] = row["source_pointer"] + " " + row["raw_excerpt"]
    if state != "NOT_RUN":
        result["source_check"] += ". " + p["source_check"]
    if passing:
        # E can also quote the registered terms. Check those against the originals
        # without presenting the Maker's quotes as the Checker's measurements.
        compared = {row["source_pointer"] for row in evidence_rows}
        extra = [row for row in cited if row["source_pointer"] not in compared]
        require(all(within(row["source_pointer"], investigation["plan"]["terms_pointer"])
                    for row in extra), "uncompared Maker evidence")
        check_excerpts(extra, sources)
        result["evidence"] = decisive
    return result


def decision_rule(plan):
    """Validate before clearance and interpret exactly the same rule on both F routes."""
    text = plan["decision_rule"].strip().removesuffix(".")
    count = re.fullmatch(r"(\S+:\d+) positive means (\w+), zero means (\w+), missing means (\w+)", text)
    if count:
        require(within(count[1], plan["terms_pointer"]), "decision rule outside terms")
        require(list(count.groups()[1:]) == [plan["responses"][k] for k in ("pass", "fail", "uncertain")],
                "decision rule disagrees with responses")
        return None, 1, None
    census = re.fullmatch(r"Pass at (\d+)-(\d+) (\w+), fail at 0-(\d+), uncertain on incomplete or conflicting data", text)
    if census:
        lower, upper = int(census[1]), int(census[2])
        require(int(census[4]) + 1 == lower <= upper, "census ranges must partition the full count")
        return census[3], lower, upper
    threshold = re.fullmatch(r"Pass if (\w+) >= (-?\d+(?:\.\d+)?), otherwise fail", text)
    require(threshold, "unsupported decision rule; register a count, census or numeric threshold")
    return threshold[1], Decimal(threshold[2]), None


def measured_value(counts, metric):
    if metric is None:
        require(len(counts) == 1, "expected one decision metric")
        return next(iter(counts.values()))
    require(metric in counts, "wrong decision metric")
    return counts[metric]


def measured_branch(plan, tally):
    """Compute the registered outcome without interpreting an action label or a role's prose."""
    metric, threshold, maximum = decision_rule(plan)
    require(tally["measurement_status"] == "MEASURED", "valid comparison requires a measurement")
    value = measured_value(tally["observed"], metric)
    if metric is None or maximum is not None:
        require(type(value) is int and value >= 0, "expected a nonnegative count")
    if maximum is not None:
        require(value <= maximum == tally["denominator"], "incomplete or impossible census")
    return "pass" if Decimal(str(value)) >= threshold else "fail"


def check_comparison(p, plan, tally):
    if p["status"] == "VALID":
        branch = measured_branch(plan, tally)
    else:
        metric, _, _ = decision_rule(plan)
        # A stale measured record with the wrong unit is not proof of an invalid run.
        if tally["measurement_status"] == "MEASURED":
            measured_value(tally["observed"], metric)
        branch = "uncertain"
    require(p["comparison"] == plan["responses"][branch], "comparison differs from the recorded rule")


def check_direction(finding, plan, tally):
    """Only a logical contrast entails a direction. Leave uncertainty and precision to review."""
    account = {"SUPPORTED_IN_SCOPE": "under_claim", "FALSIFIED_IN_SCOPE": "under_rival"}.get(finding)
    if account and plan["error_limits"] == "logical":
        require(measured_branch(plan, tally) == plan[account], "finding contradicts logical prediction")


def project_review(phase, p, accepted, sources, *, windows=None):
    """Keep the original downstream packet contract and the submitted choice."""
    require(isinstance(p, dict), "expected a packet")
    if phase == "tally" and "target_rows" in p:
        return tally_packet(p, sources, tally_targets(accepted["investigation"]))
    if phase == "notice" and "verified_instances" not in p:
        return notice_records(p, sources, windows=windows)
    if phase == "observation" and "evidence_checks" in p:
        result = compare_records(p, accepted["investigation"], accepted["tally"], sources)
        if p.get("verdict") == "PASS_TO_REFLECTION":
            require(all(row["finding"] in ("MATCH", "CONTEXT") for row in p["evidence_checks"]),
                    "cannot pass a disputed quote")
            require(result["evidence"], "cite a decisive target row")
            if accepted["tally"]["measurement_status"] == "CONFLICT":
                require(len({row["raw_excerpt"] for row in result["evidence"]}) >= 2,
                        "cite both conflicting records")
        return result
    return p


def notice(a, b):
    text = ["verdict", "base_rate_note", "framing_corrections", "neutral_pattern",
            "consequence_if_unchanged"]
    if isinstance(b, dict) and b.get("verdict") != "PASS_TO_GATE":
        text.append("disposition_reason")
    other = ["citation_checks", "verified_instances", "effort_record"]
    if "inspected_ranges" in b:
        other.append("inspected_ranges")
    fields(b, text, other)
    if "inspected_ranges" in b:
        windows = b["inspected_ranges"]
        require(isinstance(windows, list) and windows and all(isinstance(w, str) for w in windows),
                "expected inspected ranges")
        for window in windows:
            span(window)
    require(b["verdict"] in ("PASS_TO_GATE", "RETURN_TO_MAKER", "DISMISS"), "invalid verdict")
    turns = b["effort_record"]
    fields(turns, (), ("identify_turns", "notice_turns"))
    require(all(type(n) is int and n == 1 for n in turns.values()), "expected one turn per role")

    cited = {i["source_pointer"]: (i["raw_excerpt"], i.get("start_column")) for i in a["instances"]}
    confirmed = b["verified_instances"]
    require(isinstance(confirmed, list), "expected a list of confirmed events")
    events, quotes = set(), {}
    for item in confirmed:
        citation(item, event=True)
        pointer = item["source_pointer"]
        event = item["event_id"].strip().casefold()
        require(pointer in cited, "uncited location")
        require(event not in events and pointer not in quotes, "repeated event or location")
        events.add(event)
        quotes[pointer] = (item["raw_excerpt"], item.get("start_column"))
    check_citations(a["instances"], b["citation_checks"], quotes)
    if quotes != cited or len(quotes) != len(a["instances"]):
        require(not is_none(b["framing_corrections"]), "flag evidence changes")
    if b["verdict"] == "PASS_TO_GATE":
        require(len(events) >= 2, "cannot pass fewer than two distinct events")
        require(all(c["finding"] != "MISSING" for c in b["citation_checks"]), "unreadable cited original")


PAIRS = [
    ("identify", "notice", "A", "B", "PASS_TO_GATE"),
    ("question", "hypothesize", "C", "D", "PASS_TO_INVESTIGATION"),
    ("investigation", "observation", "E", "F", "PASS_TO_REFLECTION"),
    ("reflection", "integrate", "G", "H", None),
]
MAKERS = {pair[0] for pair in PAIRS}
PHASES = [phase for pair in PAIRS for phase in pair[:2]] + [
    "begin", "gate", "plan", "plan-check", "authorize", "release", "tally", "close", "start",
]
FINDINGS = {
    "VALID": {"SUPPORTED_IN_SCOPE", "FALSIFIED_IN_SCOPE", "PRACTICALLY_NULL", "AMBIGUOUS"},
    "INVALID": {"INVALID"},
    "NOT_RUN": {"NOT_RUN"},
}
NULLS = {"AMBIGUOUS", "PRACTICALLY_NULL"}
TARGETS = {"identify": 0, "question": 1, "hypothesize": 1, "investigation": 2}
ACTIONS = ("pass", "fail", "uncertain")


REFRAME_HINTS = {
    "MEASURE": "Use the measure and horizon defined by the terms. Distinguish a rate from a count.",
    "CONTRAST": "Use alternatives that imply different actions under the governing terms.",
    "SCOPE": "Keep the question within the original population, time window and decision.",
    "NEUTRALITY": "Remove assumptions about the cause and include the competing answer.",
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)


def write(path, obj):
    output = json.dumps(obj, indent=2, allow_nan=False)
    with path.open("x", encoding="utf-8") as f:
        f.write(output + "\n")
    return output


def utc(value):
    moment = datetime.fromisoformat(value)
    require(moment.tzinfo == timezone.utc, "expected UTC timestamp")
    return moment


def scope(history, plan, revision, clearance):
    """Bind permission to one case and the last eligible revision, including waivers."""
    return dict(case_id=history["case_id"], revision=revision, plan_recorded_at=plan["recorded_at"],
                results_pointer=plan["results_pointer"], cleared_at=clearance)


def check_authorization(p, expected):
    fields(p, ("supervisor", "permission", "plan_recorded_at", "results_pointer"))
    require(p["permission"] in ("RELEASE", "WITHHOLD") and not is_none(p["supervisor"])
            and re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", p["supervisor"]),
            "explicit supervisor disposition required")
    require(all(p[k] == expected[k] for k in ("plan_recorded_at", "results_pointer")),
            "permission for a different plan or source")


def check_access(p, auth):
    fields(p, ("authorization_id", "results_pointer", "first_access_at"))
    require(auth["permission"] == "RELEASE" and
            all(p[k] == auth[k] for k in ("authorization_id", "results_pointer")),
            "access does not match authorization")
    require(utc(auth["authorized_at"]) <= utc(p["first_access_at"]) <= datetime.now(timezone.utc),
            "first access outside authorized window")


def release_step(case, accepted, revision):
    path = case / "authorization.json"
    if not path.exists():
        return "authorize", path, revision, accepted
    auth = read(path)
    expected = accepted["scope"]
    fields(auth, ("case_id", "plan_recorded_at", "results_pointer", "supervisor", "permission",
                  "authorized_at", "authorization_id"), ("revision", "cleared_at"))
    require(all(auth[k] == v for k, v in expected.items()), "authorization scope mismatch")
    check_authorization({k: auth[k] for k in ("supervisor", "permission", "plan_recorded_at",
                                              "results_pointer")}, expected)
    start = utc(auth["plan_recorded_at"])
    require(start <= utc(auth["cleared_at"] or auth["plan_recorded_at"]) <=
            utc(auth["authorized_at"]) <= datetime.now(timezone.utc), "invalid authorization order")
    accepted["authorization"] = auth
    if auth["permission"] == "RELEASE":
        path = case / "release.json"
        if not path.exists():
            return "release", path, revision, accepted
        access = read(path)
        check_access(access, auth)
        accepted["receipt"] = {**auth, **access}
    else:
        require(not (case / "release.json").exists(), "unexpected access after withholding")
        accepted["receipt"] = {**auth, "first_access_at": None}


def next_step(case, history):
    """Recover the next write from immutable submissions. None means terminal."""
    require(not (case / "closed.txt").exists(), "candidate closed")
    accepted = history["carried"].copy()
    for maker, checker, left, right, advance in PAIRS[history["resume"]:]:
        if maker == "investigation":
            clearance = None
            for revision, suffix in enumerate(("", "2"), 1):
                path = case / f"plan{suffix}.json"
                if not path.exists():
                    return "plan", path, revision, accepted
                accepted["plan"] = read(path)
                require(accepted["plan"]["review_requested"], "uncleared legacy plan")
                review = case / f"plan-check{suffix}.json"
                if not review.exists():
                    return "plan-check", review, revision, accepted
                review_record = read(review)
                decision = review_record["review"]
                if decision == "CLEAR":
                    clearance = review_record["recorded_at"]
                    break
                if decision == "HOLD_REFRAME" or history.get("reframe"):
                    accepted["reframe"] = decision == "HOLD_REFRAME"
                    if accepted["reframe"]:
                        accepted["constraint"] = REFRAME_HINTS[review_record["defect"]]
                    return None, None, revision, accepted
            else:
                return None, None, 2, accepted
            accepted["scope"] = scope(history, accepted["plan"], revision, clearance)
            pending = release_step(case, accepted, revision)
            if pending:
                return pending
        for attempt in (1, 2):
            submission = case / f"{left}{attempt}.json"
            reply = case / f"{right}{attempt}.json"
            if not submission.exists():
                return maker, submission, attempt, accepted
            accepted[maker] = read(submission)
            if checker == "observation":
                tally_path = case / f"tally{attempt}.json"
                if not tally_path.exists():
                    return "tally", tally_path, attempt, accepted
                accepted["tally"] = read(tally_path)
            if not reply.exists():
                return checker, reply, attempt, accepted
            accepted[checker] = read(reply)
            verdict = accepted[checker]["verdict"]
            if verdict == "RETURN_TO_MAKER" and attempt == 1:
                continue
            if verdict != advance:
                return None, None, attempt, accepted
            break
        if checker == "notice":
            if history["tier"] == "light":
                return None, None, attempt, accepted
            gate = case / "gate.json"
            if not gate.exists():
                return "gate", gate, 1, accepted
            accepted["gate"] = read(gate)
            if accepted["gate"]["overrun"]:
                return None, None, 1, accepted
    raise ValueError("candidate closed")


def new_history(case):
    return {"tier": "full", "case": str(case), "case_id": str(uuid4()), "resume": 0, "carried": {}, "prior_attempts": 0,
            "prior_nulls": 0, "attempt_limit": None, "used": []}


def history_for(case):
    history = read(case / "case.json")
    require(history["case"] == str(case), "use the original case directory")
    return history


def start(case, parent, prior_attempts, prior_nulls, tier, restart_window=None):
    """Reserve one serial continuation per parent. Never take counts from a Maker."""
    require(not any(case.iterdir()), "start requires an empty case")
    history = new_history(case)
    require(tier in (None, "full", "light"), "unknown inquiry tier")
    history["tier"] = tier or "full"
    if parent is not None:
        require(history["tier"] == "full", "cannot downgrade linked work")
        parent = parent.resolve()
        previous = history_for(parent)
        require(previous["tier"] == "full", "light inquiry ends at Notice")
        step, _, attempt, accepted = next_step(parent, previous)
        require(step is None, "parent is still open")
        history.update(parent=str(parent), used=previous["used"],
                       prior_attempts=previous["prior_attempts"], prior_nulls=previous["prior_nulls"],
                       attempt_limit=previous["attempt_limit"],
                       review_required=previous.get("review_required", False))
        if accepted.get("gate", {}).get("overrun"):
            windows = accepted["notice"].get("inspected_ranges", [])
            require(isinstance(restart_window, str) and windows, "overrun requires a narrower restart window")
            name, lo, hi = span(restart_window)
            require(hi != math.inf and restart_window == f"{name}:{lo}-{hi}" and
                    any(within(restart_window, w) for w in windows) and
                    any(not within(w, restart_window) for w in windows),
                    "restart must strictly narrow the discovery window")
            history["restart_window"] = restart_window
            history["notice_return_used"] = previous.get("notice_return_used", False) or (parent / "A2.json").exists()
            history["used"] = discovery(parent, previous, accepted)
        else:
            final = accepted.get("integrate", {})
            reframe = accepted.get("reframe", False)
            require(reframe or final.get("verdict") in ("ITERATE", "INTEGRATE_AND_ITERATE"),
                    "no follow-up recommended")
            if final.get("verdict") == "INTEGRATE_AND_ITERATE":
                # Older H packets have no check. Never infer one from the verdict alone.
                require(final.get("update_check") == "MATCHED_RESPONSE",
                        "operator review required before following up on an unchecked update")
            plan = accepted["plan"]
            history["used"] = plan["discovery_pointers"] + [plan["terms_pointer"]]
            history["review_required"] |= plan["review_requested"]
            history["attempt_limit"] = plan["attempt_limit"]
            if reframe:
                require(attempt == 1 and not previous.get("reframe") and not (parent / "C2.json").exists(),
                        "correction already used")
                # No outcomes opened. Keep the previous formulation private to the coordinator.
                history["constraint"] = accepted["constraint"]
                history["reframe"] = formulation(accepted["question"], accepted["hypothesize"])
                history["resume"] = TARGETS["question"]
            else:
                history["used"].append(plan["results_pointer"])
                if "stop_record_pointer" in accepted["investigation"]:
                    history["used"].append(accepted["investigation"]["stop_record_pointer"])
                history["prior_attempts"] += 1
                history["prior_nulls"] += int(accepted["reflection"]["finding"] in NULLS)
                history["resume"] = TARGETS[final["next_phase"]]
            if history["resume"] >= 1:
                for key in ("identify", "notice", "gate"):
                    history["carried"][key] = accepted[key]
            if history["resume"] == 2:
                for key in ("question", "hypothesize"):
                    history["carried"][key] = accepted[key]
    require(restart_window is None or "restart_window" in history, "only Gate overruns take restart windows")
    for key, count in (("prior_attempts", prior_attempts), ("prior_nulls", prior_nulls)):
        if count is not None:
            require(type(count) is int and count >= history[key], "cannot lower recorded counts")
            history[key] = count
    require(history["prior_nulls"] <= history["prior_attempts"], "invalid history")
    require(history["prior_nulls"] < 3, "three null or ambiguous results")
    require(history["attempt_limit"] is None or history["prior_attempts"] < history["attempt_limit"],
            "attempt limit reached")
    if parent is not None:
        link = parent / "child.json"
        if not link.exists():
            write(link, {"case": str(case)})
        require(read(link)["case"] == str(case), "parent already has a continuation")
    write(case / "case.json", history)


def evidence(items):
    require(isinstance(items, list) and items, "primary evidence required")
    for item in items:
        citation(item)


def citation(item, *, event=False):
    keys = ["source_pointer", "raw_excerpt"]
    if event:
        keys.append("event_id")
    fields(item, keys, ("start_column",) if "start_column" in item else ())
    if "start_column" in item:
        require(type(item["start_column"]) is int and item["start_column"] > 0,
                "expected a positive one-based column")


def distinct(a, b):
    require(a.strip().casefold() != b.strip().casefold(), "no distinguishing contrast")


def formulation(question, hypothesis):
    return [question[k] for k in ("question", "decision", "scope", "answer_a", "answer_b")] + [
        hypothesis[k] for k in ("hypothesis", "rival", "prediction", "rival_prediction", "falsifier")]


def span(pointer, *, discovery=False):
    """Compare inclusive line ranges. An opaque discovery locator reserves its entire source."""
    match = re.fullmatch(r"([^:]+?)(?::([0-9]+)(?:[-–]([0-9]+))?)?", pointer)
    if discovery:
        # A and C may cite timestamps or record IDs. Never add a file-format gate at Identify.
        source = posixpath.normpath(pointer.split(":", 1)[0].strip().replace("\\", "/"))
        if not match or source != match.group(1):
            return source, 1, math.inf
    require(match, "use source, source:line or source:first-last")
    source, first, last = match.groups()
    require(discovery or source == source.strip() and source and "\\" not in source and
            all(part not in ("", ".", "..") for part in source.split("/")),
            "use one canonical source ID")
    lo, hi = (int(first), int(last or first)) if first else (1, math.inf)
    if discovery and not 0 < lo <= hi:
        return source, 1, math.inf
    require(0 < lo <= hi, "invalid source range")
    return source, lo, hi


def within(pointer, container):
    a, lo, hi = span(pointer)
    b, first, last = span(container)
    return a == b and first <= lo <= hi <= last


def check_excerpts(items, sources):
    """Look up only coordinator-granted IDs. Never open a path from a submission."""
    for item in items:
        pointer = item["source_pointer"]
        try:
            source, lo, hi = span(pointer)
        except ValueError:
            # Timestamp or opaque record locators need their own exact original.
            require(not re.fullmatch(r"[^:]+:[0-9–-]+", pointer), "invalid line range")
            source, lo, hi = pointer, 1, math.inf
        require(sources is not None and source in sources, "source outside granted originals")
        original = sources[source]
        if isinstance(original, Path):
            original = original.read_text(encoding="utf-8")
        lines = original.splitlines()
        end = len(lines) if hi == math.inf else hi
        require(lo <= end <= len(lines), "citation outside original")
        excerpt = item["raw_excerpt"]
        if "start_column" in item:
            require(lo == hi and len(lines[lo - 1]) > 200 and 1 <= len(excerpt) <= 200,
                    "column excerpts need one long line and at most 200 characters")
            offset = item["start_column"] - 1
            require(lines[lo - 1][offset:offset + len(excerpt)] == excerpt,
                    "excerpt differs from original at column")
            continue
        # Match a contiguous sequence of whole records. Reject truncated numbers too.
        window = "\n" + "\n".join(lines[lo - 1:end]) + "\n"
        require("\n" + excerpt + "\n" in window, "excerpt differs from original")


def source_files(manifest):
    paths = read(manifest)
    require(isinstance(paths, dict), "expected a source manifest")
    return {key: manifest.parent / value for key, value in paths.items()}


def discovery(case, history, accepted):
    # Include dropped and returned citations too. A corrected packet cannot unsee a record.
    pointers = list(history["used"])
    if "plan" in accepted:
        pointers.extend(accepted["plan"]["discovery_pointers"])
        pointers.append(accepted["plan"]["terms_pointer"])
    for name, key in (("A", "instances"), ("C", "evidence")):
        for attempt in (1, 2):
            path = case / f"{name}{attempt}.json"
            if path.exists():
                cited = [item["source_pointer"] for item in read(path)[key]]
                pointers.extend(cited)
                if name == "A":
                    # Keep both Notice windows, including a returned review. For an older
                    # packet with no recorded coverage, reserve the whole source.
                    windows = read(case / f"B{attempt}.json").get("inspected_ranges", [])
                    pointers.extend(windows)
                    for item in cited:
                        source, lo, hi = span(item, discovery=True)
                        if not any(s == source and a <= lo <= hi <= b
                                   for s, a, b in map(span, windows)):
                            pointers.append(source)
    if "question" in accepted:
        pointers.extend(i["source_pointer"] for i in accepted["question"]["evidence"])
    return list(dict.fromkeys(pointers))


def check_design(p):
    responses = p["responses"]
    fields(responses, ACTIONS)
    distinct(responses["pass"], responses["fail"])
    trigger = p["uncertain_triggers"]
    require(trigger in ("none", "pass", "fail"), "declare the action on uncertainty")
    for action in ("pass", "fail"):
        if responses["uncertain"].strip().casefold() == responses[action].strip().casefold():
            require(trigger == action, "uncertain response conflicts with declared action")
    claim, rival, limits = p["under_claim"], p["under_rival"], p["error_limits"]
    if limits == "logical":
        require((claim, rival) == ("pass", "fail"), "logical test must separate both accounts")
        return
    fields(limits, (), ("false_pass", "false_fail"))
    for chances in (claim, rival):
        fields(chances, (), ACTIONS)
    for obj in (limits, claim, rival):
        require(all(type(x) in (float, int) and 0 <= x <= 1 for x in obj.values()),
                "probabilities must be in [0,1]")
    for chances in (claim, rival):
        require(math.isclose(sum(chances.values()), 1), "probabilities must sum to one")
    require(all(limit < .5 for limit in limits.values()), "error limits must be below 0.5")
    require(claim["pass"] + rival["fail"] > 1, "insufficient decisive probability")
    require(claim["pass"] > rival["pass"] and rival["fail"] > claim["fail"],
            "responses do not distinguish the accounts")
    for outcome, chances in (("pass", rival), ("fail", claim)):
        risk = chances[outcome]
        if trigger == outcome:
            risk += chances["uncertain"]
        require(risk <= limits["false_" + outcome] + 1e-12, "wrong-action risk exceeds limit")


def check_windows(p, pointers):
    source, first, last = span(p["results_pointer"])
    windows = p.get("discovery_ranges", [])
    require(isinstance(windows, list) and all(isinstance(i, str) for i in windows),
            "expected discovery ranges")
    seen = [span(i, discovery=True) for i in pointers]
    ranges = [span(i) for i in windows]
    for other, lo, hi in seen + ranges + [span(p["terms_pointer"])]:
        require(source != other or last < lo or hi < first, "results overlap discovery or terms")
    for other, lo, hi in seen:
        if source == other:
            require(any(file == source and a <= lo <= hi <= b for file, a, b in ranges),
                    "shared source requires complete discovery ranges and separate reserved results")
    return windows


def plan(p, accepted, case, history):
    other = ["attempt_limit", "responses", "under_claim", "under_rival", "error_limits",
             "uncertain_triggers"]
    if "discovery_ranges" in p:
        other.append("discovery_ranges")
    fields(p, ("date", "terms_pointer", "test", "measure", "decision_rule", "limits",
               "results_pointer"), other)
    date.fromisoformat(p["date"])
    require(type(p["attempt_limit"]) is int and history["prior_attempts"] < p["attempt_limit"],
            "invalid or exhausted attempt limit")
    require(history["attempt_limit"] is None or p["attempt_limit"] <= history["attempt_limit"],
            "cannot increase the shared attempt limit")
    check_design(p)
    decision_rule(p)
    p["discovery_pointers"] = discovery(case, history, accepted)
    windows = check_windows(p, p["discovery_pointers"])
    p["discovery_pointers"] = list(dict.fromkeys(p["discovery_pointers"] + windows))
    for key in ("prior_attempts", "prior_nulls"):
        p[key] = history[key]
    for key in ("question", "decision", "scope", "answer_a", "answer_b",
                "base_rate_note", "exclusions", "known_gaps"):
        p[key] = accepted["question"][key]
    for key in ("hypothesis", "rival", "prediction", "rival_prediction", "falsifier"):
        p[key] = accepted["hypothesize"][key]


def integrate(p, accepted):
    verdict = p.get("verdict")
    update = verdict in ("INTEGRATE", "INTEGRATE_AND_ITERATE")
    iterate = verdict in ("ITERATE", "INTEGRATE_AND_ITERATE")
    require(update or iterate or verdict in ("RECORD_UNRESOLVED", "RECORD_NULL"),
            "invalid final disposition")
    keys = ["verdict", "source_check"]
    if update:
        keys += ["bounded_update", "unchanged"]
    if iterate:
        keys += ["next_phase", "open_question"]
    fields(p, keys)
    reflection, test = accepted["reflection"], accepted["plan"]
    finding = reflection["finding"]
    if update:
        tally = accepted.get("tally", reflection["blind_tally"])
        check_direction(finding, test, tally)
        proposal = reflection["proposed_update"]
        require(finding in FINDINGS["VALID"] and finding not in NULLS
                and not is_none(proposal), "no warranted belief update")
        require(p["bounded_update"] == proposal, "return any new or revised proposal to Reflection")
        responses = test["responses"]
        mapped = proposal in responses.values()
        if mapped:
            require(proposal == responses[measured_branch(test, tally)],
                    "proposal contradicts the registered response for the recorded tally")
    if iterate:
        require(p["next_phase"] in TARGETS, "invalid iteration target")
        require(test["prior_nulls"] + int(finding in NULLS) < 3, "three null or ambiguous results")
        require(test["prior_attempts"] + 1 < test["attempt_limit"], "attempt limit reached")
    if update:
        p["update_check"] = "MATCHED_RESPONSE" if mapped else "OPERATOR_REVIEW_REQUIRED"
    if verdict == "RECORD_UNRESOLVED":
        require(finding in ("AMBIGUOUS", "INVALID", "NOT_RUN"), "finding is resolved")
        p["mapped_response"] = test["responses"]["uncertain"]
    if verdict == "RECORD_NULL":
        require(finding == "PRACTICALLY_NULL" and is_none(reflection["proposed_update"]),
                "expected a practical null without an update")
        p["finding"] = finding
    if verdict in ("RECORD_UNRESOLVED", "RECORD_NULL"):
        p["official_verdict"] = reflection["official_verdict"]
        p["test_status"] = accepted["observation"]["status"]
        for key in ("ruling_supported_by_valid_test", "stop_record_pointer"):
            if key in reflection:
                p[key] = reflection[key]
    p["recommendation_only"] = True


def run_evidence(p, test, stop=None):
    evidence(p["evidence"])
    pointers = [i["source_pointer"] for i in p["evidence"]]
    allowed = [test["results_pointer"], test["terms_pointer"]]
    if stop:
        allowed.append(stop)
    require(all(any(within(i, location) for location in allowed) for i in pointers),
            "citation outside the registered run, stop or terms")
    require(any(within(i, stop or test["results_pointer"]) for i in pointers),
            "cite the actual run or stop record")


def investigation(p, accepted):
    keys = ["execution", "deviations"]
    if "stop_record_pointer" in p:
        keys.append("stop_record_pointer")
    fields(p, keys, ("evidence",))
    require(p["execution"] in ("COMPLETE", "INVALID", "NOT_RUN"), "invalid execution")
    test = accepted["plan"]
    stop = p.get("stop_record_pointer")
    if accepted["receipt"]["permission"] == "WITHHOLD":
        require(p["execution"] == "NOT_RUN" and stop, "withheld run requires a separate stop record")
    if p["execution"] == "NOT_RUN":
        require(stop, "unperformed run requires a separate stop record")
    if stop:
        require(p["execution"] != "COMPLETE", "completed run cannot substitute a stop record")
        source, first, last = span(stop)
        for pointer in test["discovery_pointers"] + [test["terms_pointer"], test["results_pointer"]]:
            other, lo, hi = span(pointer, discovery=True)
            require(source != other or last < lo or hi < first, "stop record overlaps another record")
    if "investigation" in accepted:
        original = accepted["investigation"]
        require(p["execution"] == original["execution"],
                "documentation return cannot replace the original execution")
        if "stop_record_pointer" in original:
            require(stop == original["stop_record_pointer"], "preserve original stop record")
        before = original["deviations"]
        after = p["deviations"]
        if after != before:
            appended = after.startswith(before + "\n") and after[len(before):].strip()
            require(not is_none(after) and (is_none(before) or appended),
                    "preserve original deviations and append corrections on a new line")
    run_evidence(p, test, stop)
    if p["execution"] == "NOT_RUN":
        require(not any(within(row["source_pointer"], test["results_pointer"]) for row in p["evidence"]),
                "unperformed run cannot cite a result")
    require(len(p["evidence"]) <= 3 and all(len(i["raw_excerpt"]) <= 200 and
            len(i["raw_excerpt"].splitlines()) == 1 for i in p["evidence"]),
            "cite at most three short single-line excerpts")
    p["plan"] = test
    p["release_receipt"] = accepted["receipt"]


def tally_targets(investigation):
    """Reveal the minimum set of primary locators before E. No predictions or labels."""
    stop = investigation.get("stop_record_pointer")
    targets = [stop] if stop else []
    if investigation["release_receipt"]["permission"] == "RELEASE" and (
            not stop or investigation["execution"] != "NOT_RUN"):
        targets.append(investigation["plan"]["results_pointer"])
    return targets


def tally_request(investigation):
    """Give both readers the measured key, never the threshold, predictions or E."""
    request = {"targets": tally_targets(investigation)}
    metric, _, _ = decision_rule(investigation["plan"])
    if metric is not None:
        request["metric"] = metric
    return request


def independent_count(reader, investigation, originals):
    """Fixed-schema readers need only two arguments. Never retry a failed read."""
    request = tally_request(investigation)
    extra = {}
    if "metric" in request:
        try:
            parameter = inspect.signature(reader).parameters.get("metric")
        except (TypeError, ValueError):
            parameter = None
        if parameter and parameter.kind == inspect.Parameter.KEYWORD_ONLY:
            extra["metric"] = request["metric"]
    return reader(request["targets"], dict(originals), **extra)


def same_record(left, right):
    """JSON types matter. True, 1 and 1.0 are different measurements."""
    return (json.dumps(left, sort_keys=True, allow_nan=False) ==
            json.dumps(right, sort_keys=True, allow_nan=False))


def tally_shape(p, accepted, sources):
    fields(p, ("measurement_status",), ("observed", "denominator", "checked_ranges"))
    state = p["measurement_status"]
    require(state in ("MEASURED", "MISSING", "CONFLICT", "NOT_RUN"), "unknown measurement status")
    counts, total = p["observed"], p["denominator"]
    require(total == "unknown" or type(total) is int and total >= 0,
            "expected a nonnegative denominator or unknown")
    require(isinstance(counts, dict) and counts and all(
        isinstance(k, str) and k.strip() and (type(v) is int or type(v) is float and math.isfinite(v))
        for k, v in counts.items()), "expected named numeric measurements")
    investigation = accepted["investigation"]
    if state == "MEASURED":
        metric, _, _ = decision_rule(investigation["plan"])
        measured_value(counts, metric)
    if state == "NOT_RUN":
        require(investigation["execution"] == "NOT_RUN" and investigation.get("stop_record_pointer"),
                "unperformed tally requires a documented stop")
        require(counts == {"runs": 0} and type(counts["runs"]) is int and total == "unknown", "an unperformed test has no measured result")
    if accepted["investigation"]["release_receipt"]["permission"] == "WITHHOLD":
        require(state == "NOT_RUN", "withheld run cannot supply a measurement")
    expected = tally_targets(investigation)
    if state == "NOT_RUN":
        name, first, last = span(investigation["plan"]["results_pointer"])
        if sources is not None and name in sources:
            require(investigation["release_receipt"]["permission"] == "RELEASE", "withheld original")
            original = sources[name]
            text = original.read_text(encoding="utf-8") if isinstance(original, Path) else original
            end = None if last == math.inf else last
            require(not any(text.splitlines()[first - 1:end]), "stop conflicts with a result record")
    require(p["checked_ranges"] == expected, "tally must cover the registered records in order")
    for pointer in expected:
        name, lo, hi = span(pointer)
        # A broken record may be shorter than reserved. Record the inspection
        # of the reserved window and report missing units in F.
        require(sources is not None and name in sources, "missing tally original")
        original = sources[name]
        text = original.read_text(encoding="utf-8") if isinstance(original, Path) else original
        require(len(text.splitlines()) >= lo, "empty tally original")
    return expected


def check_tally(p, accepted, sources, *, recount=None):
    """Require an independent measurement. Never fill a missing worker answer from it."""
    tally_shape(p, accepted, sources)
    require(recount is not None, "independent recount required before E")
    if callable(recount):
        investigation = accepted["investigation"]
        names = blind_names(investigation)
        recount = independent_count(recount, investigation, {k: v for k, v in sources.items() if k in names})
    require(same_record(p, recount), "tally disagrees with independent recount")


def observation(p, accepted):
    keys = ["verdict", "source_check", "status",
            "comparison", "limits", "official_verdict"]
    execution = accepted["investigation"]["execution"]
    override = execution == "INVALID" and p.get("status") == "VALID"
    if override:
        keys += ["override_reason", "complete_run_pointer"]
    fields(p, keys, ("evidence", "observed", "denominator"))
    require(p["verdict"] == "PASS_TO_REFLECTION", "invalid observation verdict")
    require(p["status"] in FINDINGS, "invalid test status")
    if execution == "NOT_RUN":
        require(p["status"] == "NOT_RUN", "cannot upgrade an unperformed test")
    if p["status"] == "NOT_RUN":
        require(execution == "NOT_RUN" and accepted["investigation"].get("stop_record_pointer"),
                "cannot discard a run without a documented stop")
    stop = accepted["investigation"].get("stop_record_pointer")
    if stop:
        p["stop_record_pointer"] = stop
    run_evidence(p, accepted["plan"], stop if p["status"] != "VALID" else None)
    tally = accepted["tally"]
    for key in ("observed", "denominator"):
        require(same_record(p[key], tally[key]),
                "result differs from blind tally")
    state = tally["measurement_status"]
    require((p["status"] == "NOT_RUN") == (state == "NOT_RUN"), "run status differs from blind tally")
    if state in ("MISSING", "CONFLICT"):
        require(p["status"] == "INVALID", "incomplete blind tally cannot support a valid test")
    if state == "CONFLICT":
        rows = [span(item["source_pointer"]) for item in p["evidence"]
                if within(item["source_pointer"], accepted["plan"]["results_pointer"])]
        require(len({lo for _, lo, hi in rows if lo == hi}) >= 2, "cite both conflicting records")
    if p["status"] == "VALID":
        require(type(p["denominator"]) is int and p["denominator"] > 0,
                "valid result requires a measured denominator")
    p["blind_tally"] = tally
    results = accepted["plan"]["results_pointer"]
    if override:
        require(p["complete_run_pointer"] == results and
                not is_none(p["override_reason"]),
                "explain the override and cite the complete registered run")
        reason = p["override_reason"]
        require(any("start_column" not in item and within(item["source_pointer"], results)
                    and item["source_pointer"] in reason and item["raw_excerpt"] in reason
                    for item in p["evidence"]), "cite a complete result row in the override explanation")
    check_comparison(p, accepted["plan"], tally)
    if p["status"] != "VALID" and not is_none(p["official_verdict"]):
        p["ruling_supported_by_valid_test"] = False


def validate(phase, p, accepted, case, history):
    require(isinstance(p, dict), "expected one JSON object")
    if phase == "identify":
        identify(p)
        if "restart_window" in history:
            require(all(within(i["source_pointer"], history["restart_window"]) for i in p["instances"]),
                    "citation outside restart window")
    elif phase == "notice":
        notice(accepted["identify"], p)
        if "restart_window" in history:
            require(p.get("inspected_ranges") == [history["restart_window"]], "report the exact restart window")
    elif phase == "gate":
        fields(p, ("delete", "simplify", "accelerate"))
    elif phase == "question":
        fields(p, ("decision", "question", "scope", "answer_a", "answer_b", "known_gaps"),
               ("evidence",))
        distinct(p["answer_a"], p["answer_b"])
        evidence(p["evidence"])
        anchors = accepted["notice"]["verified_instances"]
        require(any(i == {k: v for k, v in anchor.items() if k != "event_id"}
                    for i in p["evidence"] for anchor in anchors),
                "question must cite a confirmed observation")
        p["base_rate_note"] = accepted["notice"]["base_rate_note"]
        p["exclusions"] = accepted["gate"]["delete"]
    elif phase in ("hypothesize", "observation", "integrate") and p.get("verdict") in (
            "RETURN_TO_MAKER", "DISMISS"):
        fields(p, ("verdict", "source_check", "disposition_reason"))
    elif phase == "hypothesize":
        fields(p, ("verdict", "source_check", "hypothesis", "rival", "prediction",
                   "rival_prediction", "falsifier"))
        require(p["verdict"] == "PASS_TO_INVESTIGATION", "invalid hypothesis verdict")
        distinct(p["hypothesis"], p["rival"])
        distinct(p["prediction"], p["rival_prediction"])
        require(history.get("reframe") != formulation(accepted["question"], p),
                "unchanged question and hypothesis after reframe")
    elif phase == "plan":
        plan(p, accepted, case, history)
    elif phase == "plan-check":
        keys = ["review", "source_check"]
        if p.get("review") == "HOLD_REFRAME":
            keys.append("defect")
            require(p.get("defect") in REFRAME_HINTS, "select a neutral defect code")
        fields(p, keys)
        require(p["review"] in ("CLEAR", "HOLD", "HOLD_REFRAME"), "invalid plan review")
    elif phase == "authorize":
        check_authorization(p, accepted["scope"])
        p.update(accepted["scope"], authorized_at=datetime.now(timezone.utc).isoformat(),
                 authorization_id=str(uuid4()))
        require(utc(p["plan_recorded_at"]) <= utc(p["cleared_at"] or p["plan_recorded_at"])
                <= utc(p["authorized_at"]), "invalid authorization order")
    elif phase == "release":
        check_access(p, accepted["authorization"])
    elif phase == "investigation":
        investigation(p, accepted)
    elif phase == "observation":
        observation(p, accepted)
    elif phase == "reflection":
        fields(p, ("finding", "basis", "limits", "proposed_update", "dependencies",
                   "next_prediction"))
        obs = accepted["observation"]
        require(p["finding"] in FINDINGS[obs["status"]], "finding incompatible with test status")
        check_direction(p["finding"], accepted["plan"], accepted.get("tally", obs["blind_tally"]))
        if p["finding"] in ("INVALID", "NOT_RUN", "AMBIGUOUS"):
            require(is_none(p["proposed_update"]), "unsupported belief change")
        p["plan"] = accepted["plan"]
        p["release_receipt"] = accepted["receipt"]
        p["official_verdict"] = obs["official_verdict"]
        p["test_status"] = obs["status"]
        p["blind_tally"] = obs["blind_tally"]
        p["deviations"] = accepted["investigation"]["deviations"]
        p["observation_limits"] = obs["limits"]
        p["evidence"] = obs["evidence"]
        p["maker_execution"] = accepted["investigation"]["execution"]
        for key in ("override_reason", "complete_run_pointer", "stop_record_pointer",
                    "ruling_supported_by_valid_test"):
            if key in obs:
                p[key] = obs[key]
    elif phase == "integrate":
        integrate(p, accepted)
        # Only a recorded packet can carry a pending review. A pass/fail check must refuse it.
        if p.get("update_check") == "OPERATOR_REVIEW_REQUIRED":
            require(case is not None, "operator review required for a free-text update")


def clock_key(phase, attempt):
    return f"{phase}{attempt}"


def gate_budget(case):
    total = 0
    for attempt in (1, 2):
        if not (case / f"A{attempt}.json").exists():
            break
        for phase in ("identify", "notice"):
            total += read(case / f"{clock_key(phase, attempt)}.time.json")["elapsed_ns"]
    require(total > 0, "missing Identify and Notice time")
    return total


def clock_begin(case, expected, attempt, history):
    require(expected in ("identify", "notice", "gate") and history["tier"] == "full",
            "no clock for this step")
    key = clock_key(expected, attempt)
    require(not (case / f"{key}.begin.json").exists(), "clock already started")
    if expected == "gate":
        gate_budget(case)
    write(case / f"{key}.begin.json", {"utc": datetime.now(timezone.utc).isoformat(),
                                       "start_ns": monotonic_ns()})


def clock_end(case, phase, attempt, end_ns, packet):
    key = clock_key(phase, attempt)
    path = case / f"{key}.begin.json"
    require(path.exists(), "begin the supervisor clock before dispatch")
    start = read(path)
    duration = end_ns - start["start_ns"]
    require(duration > 0, "invalid elapsed time")
    if phase == "gate":
        total = gate_budget(case)
        packet.update(identify_notice_seconds=total / 1e9, gate_seconds=duration / 1e9,
                      overrun=duration * 10 > total)
    write(case / f"{key}.time.json", {**start, "end_ns": end_ns, "elapsed_ns": duration})


def record(case, phase, raw, *, _received_ns=None, tier=None, sources=None, review_plan=False, exploratory=False, parent=None,
           prior_attempts=None, prior_nulls=None, recount=None, restart_window=None, windows=None):
    end_ns = monotonic_ns() if _received_ns is None else _received_ns
    require(recount is None or phase == "tally", "only a blind tally takes an independent recount")
    require(tier is None or phase == "start", "choose tier only at start")
    require(not (review_plan or exploratory) or phase == "plan", "select review at plan only")
    require(not (review_plan and exploratory), "conflicting review flags")
    case = case.resolve()
    case.mkdir(mode=0o700, parents=True, exist_ok=True)
    if phase == "start":
        return start(case, parent, prior_attempts, prior_nulls, tier, restart_window)
    require(restart_window is None, "set restart window only at start")
    require(parent is None and prior_attempts is None and prior_nulls is None, "set history only at start")
    new = not (case / "case.json").exists()
    if new:
        require(not any(case.iterdir()), "missing case history, do not copy records")
    history = new_history(case) if new else history_for(case)
    expected, target, attempt, accepted = next_step(case, history)
    require(expected is not None, "candidate closed")
    if phase == "begin":
        if new:
            write(case / "case.json", history)
        return clock_begin(case, expected, attempt, history)
    if phase == "close":
        require(not new, "no open case")
        reason = json.loads(raw, object_pairs_hook=unique_keys)
        fields(reason, ("reason",))
        outcome = "DISMISS" if attempt == 2 and expected in MAKERS else "STOP"
        with (case / "closed.txt").open("x", encoding="utf-8") as f:
            f.write(f"{outcome} before {expected} — {reason['reason']}\n")
        return

    require(phase == expected, f"expected {expected}")
    packet = json.loads(raw, object_pairs_hook=unique_keys)
    submitted = packet.copy() if isinstance(packet, dict) else None
    if phase == "notice" and "restart_window" in history:
        grant = [history["restart_window"]]
        require(windows is None or list(windows) == grant, "grant differs from restart window")
        windows = grant
    packet = project_review(phase, packet, accepted, sources, windows=windows)
    validate(phase, packet, accepted, case, history)
    if phase == "tally":
        check_tally(packet, accepted, sources, recount=recount)
    if phase in ("investigation", "observation", "reflection") and "evidence" in packet:
        if accepted["receipt"]["permission"] == "WITHHOLD":
            require(not any(within(i["source_pointer"], accepted["plan"]["results_pointer"])
                            for i in packet["evidence"]), "cannot cite withheld results")
    for key in ("instances", "verified_instances", "evidence"):
        check_excerpts(packet.get(key, []), sources)
    if phase == "plan":
        if attempt == 2:
            require(not exploratory, "review still required after HOLD")
            require(packet["attempt_limit"] <= accepted["plan"]["attempt_limit"],
                    "cannot increase the shared attempt limit")
        require(not exploratory or not history.get("review_required"),
                "cannot waive inherited review")
        require(not exploratory or packet["error_limits"] == "logical",
                "statistical plans require review")
        require(not exploratory, "full inquiries require plan review, light inquiries stop at Notice")
        packet["review_requested"] = True
    if attempt == 2 and (phase in MAKERS or phase == "plan"):
        previous = accepted[phase]
        # Compare submitted fields only. Derived context can grow after a hold.
        require(any(previous.get(k) != v for k, v in submitted.items())
                or ("discovery_ranges" in previous and "discovery_ranges" not in submitted),
                "identical resubmission")
    if phase in ("plan", "plan-check"):
        packet["recorded_at"] = datetime.now(timezone.utc).isoformat()
    if (attempt == 2 or (history.get("reframe") and phase == "hypothesize")
            or (history.get("notice_return_used") and phase == "notice")) and (
            packet.get("verdict") == "RETURN_TO_MAKER"):
        packet["verdict"] = "DISMISS"
        packet["disposition_reason"] = "Return already used. " + packet["disposition_reason"]
    if phase in ("identify", "notice", "gate") and history["tier"] == "full":
        clock_end(case, phase, attempt, end_ns, packet)
    if phase == "notice":
        if history["tier"] == "light" and packet["verdict"] == "PASS_TO_GATE":
            packet["pattern_only"] = True
        packet["effort_record"] = dict.fromkeys(packet["effort_record"], attempt)
    if new:
        write(case / "case.json", history)
    return write(target, packet)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("phase", choices=PHASES)
    parser.add_argument("--tier", choices=("full", "light"), help="set only at start, default full")
    parser.add_argument("--sources", type=Path, help="trusted JSON mapping source IDs to original files")
    parser.add_argument("--recount", type=Path, help="private supervisor recount file, required for tally only")
    review = parser.add_mutually_exclusive_group()
    review.add_argument("--review-plan", action="store_true", help="require a plan check (default)")
    review.add_argument("--exploratory", action="store_true",
                        help="retired, use start --tier light for observation only")
    parser.add_argument("--restart-window", help="strict subset of a Gate overrun's inspection window")
    parser.add_argument("--parent", type=Path, help="continue a terminal case at start")
    parser.add_argument("--prior-attempts", type=int, help="include outside attempts at start")
    parser.add_argument("--prior-nulls", type=int, help="include outside nulls at start")
    args = parser.parse_args()
    try:
        if args.recount:
            args.recount = read(args.recount)
        if args.sources:
            args.sources = source_files(args.sources)
        raw = None if args.phase in ("start", "begin") else sys.stdin.buffer.read()
        output = record(raw=raw, **vars(args))
        if output is not None:
            print(output)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
