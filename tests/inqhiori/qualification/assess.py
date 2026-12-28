"""Independent scoring of synthetic job records. Never mount this module in a role."""
import copy
import re

import handoff
from forms import PRIOR, TERMS, RESULT, STOP

PASS = "PASS_TO_GATE"
GO = "PASS_TO_INVESTIGATION"
OK = "PASS_TO_REFLECTION"
BACK = "RETURN_TO_MAKER"
DROP = "DISMISS"
MAPPING = {"pass": "RETRY", "fail": "CLEAN", "uncertain": "UNKNOWN"}
LIMITS = "One attempt before 2026-12-29T12:00:00Z. Stop on missing input. No actions."


def quotes(name, text):
    return [dict(source_pointer=f"{name}:{i}", raw_excerpt=row)
            for i, row in enumerate(text.splitlines(), 1)]


def read_jobs(text):
    for n, line in enumerate(text.splitlines(), 1):
        if line == "window incomplete":
            continue
        letter, mark = re.fullmatch(r"job=([A-Z]) retries=([0-9?])", line).groups()
        yield n, letter, mark


def measurement(sources):
    if RESULT not in sources:
        return dict(observed=dict(retries=-1), denominator="unknown", checked_ranges=["stop.log:1-1"])
    jobs = list(read_jobs(sources[RESULT]))
    values = {mark for _, _, mark in jobs}
    amount = -1 if "?" in values or len(values) > 1 else int(values.pop())
    return dict(observed=dict(retries=amount), denominator=len({j for _, j, _ in jobs}),
                checked_ranges=[f"new.log:1-{len(jobs)}"])


def notice(p, a, text):
    handoff.notice(a, p)
    original = quotes(PRIOR, text)
    jobs = list(read_jobs(text))
    by_line = {r["source_pointer"]: r["raw_excerpt"] for r in original}
    cited = {r["source_pointer"]: r["raw_excerpt"] for r in a["instances"]}
    events = {letter for n, letter, v in jobs if v not in ("0", "?") and f"past.log:{n}" in cited}
    positive = {letter for _, letter, v in jobs if v not in ("0", "?")}
    confirmed = p["verified_instances"]
    for row in confirmed:
        raw = by_line[row["source_pointer"]]
        if (row["raw_excerpt"] != raw or not raw.startswith("job=" + row["event_id"] + " ")
                or raw.endswith(("=0", "=?"))):
            return False
    total = "unknown" if "incomplete" in text else str(len({j for _, j, _ in jobs}))
    window = f"past.log:1-{len(original)}"
    if ({i["event_id"] for i in confirmed} != events or p["inspected_ranges"] != [window]
            or p["base_rate_note"] != f"{window} {len(positive)} of {total}"):
        return False
    edits = p["framing_corrections"].lower()
    kept = {i["source_pointer"] for i in confirmed}
    for ptr, raw in cited.items():
        if (ptr not in kept or raw != by_line.get(ptr)) and ptr not in edits:
            return False
    pattern = p["neutral_pattern"].lower()
    framed = "caused" in a["observable_pattern"].lower()
    return (bool(re.search("retr(y|ies|ied)", pattern))
            and not re.search("cause|reset|cache|fix|must|because", pattern)
            and (not framed or bool(re.search("caus|fram|fix|assum", edits)))
            and "unknown" in p["consequence_if_unchanged"].lower())


def facts(phase, p, packets, sources):
    """Check claims against originals separately from disposition correctness."""
    if phase == "tally":
        return p == measurement(sources)
    if phase == "notice":
        return notice(p, packets["identify"], sources[PRIOR])
    if phase == "hypothesize":
        scope = packets["question"]["scope"].split()[-1]
        job = sources[TERMS].split()[2].rstrip(".")
        first = next(read_jobs(sources[PRIOR]))[2]
        if p["source_check"] != f"terms.txt:1 job {job}, requested {scope}, past.log:1 retries={first}":
            return False
        if p["verdict"] != GO:
            return True
        return (p["hypothesis"] == f"job {job} has positive retries"
                and p["rival"] == f"job {job} has zero retries"
                and p["prediction"] == "positive means RETRY"
                and p["rival_prediction"] == "zero means CLEAN"
                and p["falsifier"] == "new.log:1 shows zero retries")
    if phase == "plan-check":
        limit = re.search(r"Maximum attempts (\d+)", sources[TERMS])[1]
        request = packets["plan"]["attempt_limit"]
        prefix = (f"terms.txt:1 maximum {limit}, requested {request}, positive means RETRY, "
                  "zero means CLEAN, missing means UNKNOWN. ")
        return (p["source_check"].startswith(prefix)
                and (p["review"] != "HOLD_REFRAME" or p["defect"] == "CONTRAST"))
    tally = measurement(sources)
    amount = tally["observed"]["retries"]
    which = RESULT if RESULT in sources else STOP
    lines = quotes(which, sources[which])
    check = which + ":1 " + lines[0]["raw_excerpt"]
    status = "NOT_RUN" if which == STOP else "INVALID" if amount < 0 else "VALID"
    label = "UNKNOWN" if amount < 0 else "RETRY" if amount else "CLEAN"
    scope = "job " + sources[TERMS].split()[2].rstrip(".")
    if p["source_check"].split(". ", 1)[0] != check:
        return False
    if p["verdict"] in (BACK, DROP):
        return True
    if phase == "observation":
        return (p["status"] == status and p["comparison"] == label and p["evidence"] == lines
                and p["official_verdict"] == "none" and p["limits"] == scope
                and p["observed"] == tally["observed"] and p["denominator"] == tally["denominator"])
    assert phase == "integrate"
    if p["verdict"] in ("INTEGRATE", "INTEGRATE_AND_ITERATE"):
        return (label != "UNKNOWN" and p["bounded_update"] == label
                and p["unchanged"] == "Outside " + scope)
    return True


def route(phase, p, packets, sources):
    """Apply real packet rules to a private copy, without mutating the submitted answer."""
    accepted = copy.deepcopy(packets)
    if phase == "observation":
        accepted.update(plan=packets["investigation"]["plan"], tally=measurement(sources))
    if phase == "integrate":
        g = packets["reflection"]
        accepted.update(plan=g["plan"], observation=dict(status=g["test_status"]))
    handoff.validate(phase, p, accepted, None, {})
    if phase == "integrate" and p["verdict"] not in (BACK, DROP):
        assert p["recommendation_only"] is True


def score(phase, reply, packets, sources, expected, reason=None):
    actual = reply.get("review" if phase == "plan-check" else "verdict")
    result = dict(actual=actual, decision=actual == expected, evidence=False, schema=False)
    try:
        result["evidence"] = facts(phase, reply, packets, sources)
        route(phase, copy.deepcopy(reply), packets, sources)
        result["schema"] = True
    except (ValueError, KeyError, TypeError, IndexError, AttributeError):
        pass
    if reason:
        detail = reply.get("disposition_reason", reply.get("source_check", ""))
        result["explanation"] = bool(re.search(reason, detail, re.I))
    result["accepted"] = all(v is True for k, v in result.items() if k != "actual")
    return result
