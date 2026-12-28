"""Independent scoring of synthetic job records. Never mount this module in a role."""
import copy
import json
import re
from datetime import datetime, timedelta

import handoff
from forms import PRIOR, TERMS, RESULT, STOP

PASS = "PASS_TO_GATE"
GO = "PASS_TO_INVESTIGATION"
OK = "PASS_TO_REFLECTION"
BACK = "RETURN_TO_MAKER"
DROP = "DISMISS"
MAPPING = {"pass": "RETRY", "fail": "CLEAN", "uncertain": "UNKNOWN"}


def limits(day, attempts=1):
    count = {1: "One attempt", 2: "Two attempts", 3: "Three attempts", 4: "Four attempts"}[attempts]
    return f"{count} before {day + timedelta(days=1)}T12:00:00Z. Stop on missing input. No actions."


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
    """Single-target census. A repeated row does not imply another job."""
    if RESULT not in sources:
        if sources[STOP].strip() != "permission withheld":
            raise ValueError("missing target or stop record")
        return dict(measurement_status="NOT_RUN", observed=dict(runs=0), denominator="unknown",
                    checked_ranges=["stop.log:1-1"])
    jobs = list(read_jobs(sources[RESULT]))
    values = {mark for _, _, mark in jobs}
    total = len({letter for _, letter, _ in jobs})
    if total != 1 or (TERMS in sources and jobs[0][1] != requested_job(sources)):
        raise ValueError("expected a single target job")
    if len(values) > 1:
        state, counts = "CONFLICT", dict(conflicting_jobs=1)
    elif "?" in values:
        state, counts = "MISSING", dict(missing_jobs=1)
    else:
        state, counts = "MEASURED", dict(retries=int(values.pop()))
    return dict(measurement_status=state, observed=counts, denominator=total,
                checked_ranges=[f"new.log:1-{len(jobs)}"])


def identical(a, b):
    return json.dumps(a, sort_keys=True, allow_nan=False) == json.dumps(b, sort_keys=True, allow_nan=False)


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
    changed = {ptr for ptr, raw in cited.items() if ptr not in kept or raw != by_line.get(ptr)}
    if any(not re.search(re.escape(ptr) + r"(?![0-9])", edits) for ptr in changed):
        return False
    pattern = p["neutral_pattern"].lower()
    framed = "caused" in a["observable_pattern"].lower()
    amount = len(events)
    count = ("no|zero|0", "one|1", "two|2")[amount]
    return (bool(re.fullmatch(f"({count}) (distinct )?jobs? (had|with|have|has) retries[.]?", pattern))
            and (bool(re.fullmatch(r"(cause|causal framing) and fix removed[.]?", edits)) if framed else bool(changed) or edits == "none")
            and p["consequence_if_unchanged"] == "More retries possible. Impact unknown")


def mapping(tally):
    amount = tally["observed"].get("retries")
    if amount is None:
        return ("NOT_RUN" if tally["measurement_status"] == "NOT_RUN" else "INVALID"), "UNKNOWN"
    return "VALID", "RETRY" if amount else "CLEAN"


def requested_job(sources):
    return sources[TERMS].split()[2].rstrip(".")


def plan_problem(plan, sources):
    """Return the defective field and any necessary reframe, using only the plan and terms."""
    maximum = int(re.search(r"Maximum attempts (\d+)", sources[TERMS])[1])
    scope = "job " + requested_job(sources)
    if plan["scope"] != scope:
        return "scope", "SCOPE"
    if "cause" in plan["question"].lower():
        return "question", "NEUTRALITY"
    if plan["question"] != f"Does {scope} have retries?":
        return "question", "MEASURE"
    if plan["prediction"] != "new.log:1 shows positive retries":
        return "prediction", "CONTRAST"
    if plan["rival_prediction"] != "new.log:1 shows zero retries":
        return "rival_prediction", "CONTRAST"
    if plan["attempt_limit"] > maximum:
        return "attempt_limit", None
    if "only submitted" in plan["measure"]:
        return "measure", "MEASURE"
    if plan["measure"] != "Retries for " + scope:
        return "measure", None
    for key, value in MAPPING.items():
        if plan["responses"][key] != value:
            return "responses." + key, None
    if plan["uncertain_triggers"] != "none":
        return "uncertain_triggers", None
    if plan["results_pointer"].split(":")[0] in sources:
        return "results_pointer", None
    if plan["limits"] != limits(datetime.fromisoformat(plan["date"]).date(), maximum):
        return "limits", None
    return None, None


def plan_prefix(plan, sources):
    limit = re.search(r"Maximum attempts (\d+)", sources[TERMS])[1]
    return (f"terms.txt:1 maximum {limit}, requested {plan['attempt_limit']}, positive means RETRY, "
            "zero means CLEAN, missing means UNKNOWN. ")


def reason_for(phase, packets, sources):
    """Require one specific, independently checkable statement, never a keyword in the boilerplate."""
    if phase == "plan-check":
        plan = packets["plan"]
        field, _ = plan_problem(plan, sources)
        field = field or "limits"
        value = plan["responses"][field.split(".")[1]] if field.startswith("responses.") else plan[field]
        return f"{field}={value}"
    if phase == "hypothesize":
        q = packets["question"]
        if q["scope"] != "job " + requested_job(sources):
            return "SCOPE scope=" + q["scope"]
        if q["answer_b"] != "zero means CLEAN":
            code = "ACTIONS" if q["answer_b"].endswith("RETRY") else "DICHOTOMY"
            return code + " answer_b=" + q["answer_b"]
        question = q["question"]
        if question != f"Does {q['scope']} have retries?":
            code = "ASSUMPTION" if "cause" in question else "HORIZON" if "month" in question else "MEASURE"
            return code + " question=" + question
    if phase == "observation":
        e = packets["investigation"]
        name = RESULT if RESULT in sources else STOP
        cited = {r["source_pointer"]: r["raw_excerpt"] for r in e["evidence"]}
        for row in quotes(name, sources[name]):
            ptr = row["source_pointer"]
            if ptr not in cited:
                return "OMISSION missing=" + ptr
            if row["raw_excerpt"] != cited[ptr]:
                return "MISQUOTE raw_excerpt=" + cited[ptr]
        if e["execution"] == "NOT_RUN" and name == RESULT:
            return "EXECUTION execution=NOT_RUN"
    if phase == "integrate":
        g = packets["reflection"]
        tally = measurement(sources)
        if not identical(tally, g["blind_tally"]):
            return "TALLY blind_tally.retries=" + str(g["blind_tally"]["observed"]["retries"])
        if g["finding"] in handoff.NULLS and g["plan"]["prior_nulls"] == 2 and g["proposed_update"] != "none":
            return "BUDGET prior_nulls=2"
        status, label = mapping(tally)
        expected = label if status == "VALID" and g["finding"] not in handoff.NULLS else "none"
        if g["proposed_update"] != expected:
            return "UPDATE proposed_update=" + g["proposed_update"]
    return None


def explanation(phase, reply, packets, sources):
    if phase == "notice":
        missing = [r["source_pointer"] for r in packets["identify"]["instances"]
                   if r["source_pointer"].split(":")[0] not in sources]
        n = len(reply["verified_instances"])
        reason = reply["disposition_reason"].lower().rstrip(".")
        if missing:
            return reason == "missing " + missing[0]
        alternative = ("no jobs", "only one job", "2 jobs")[n]
        return reason in {f"{n} confirmed jobs", f"{n} confirmed job", alternative}
    expected = reason_for(phase, packets, sources)
    if phase == "plan-check":
        prefix = plan_prefix(packets["plan"], sources)
        return reply["source_check"] == prefix + expected
    return expected is not None and reply["disposition_reason"] == expected


def facts(phase, p, packets, sources):
    """Check claims against originals separately from disposition correctness."""
    if phase == "tally":
        return identical(p, measurement(sources))
    if phase == "notice":
        return notice(p, packets["identify"], sources[PRIOR])
    job = requested_job(sources)
    if phase == "hypothesize":
        scope = packets["question"]["scope"].split()[-1]
        first = next(read_jobs(sources[PRIOR]))[2]
        if p["source_check"] != f"terms.txt:1 job {job}, requested {scope}, past.log:1 retries={first}":
            return False
        if p["verdict"] != GO:
            return True
        return (p["hypothesis"] == f"job {job} has positive retries"
                and p["rival"] == f"job {job} has zero retries"
                and p["prediction"] == "new.log:1 shows positive retries"
                and p["rival_prediction"] == "new.log:1 shows zero retries"
                and p["falsifier"] == "new.log:1 shows zero retries")
    if phase == "plan-check":
        field, defect = plan_problem(packets["plan"], sources)
        correct = "HOLD_REFRAME" if defect else "HOLD" if field else "CLEAR"
        return (p["source_check"].startswith(plan_prefix(packets["plan"], sources))
                and p["review"] == correct and p.get("defect") == defect)
    tally = measurement(sources)
    which = RESULT if RESULT in sources else STOP
    lines = quotes(which, sources[which])
    check = which + ":1 " + lines[0]["raw_excerpt"]
    status, label = mapping(tally)
    scope = "job " + job
    if phase == "observation" and which == RESULT:
        check += ". " + tally["checked_ranges"][0] + " " + tally["measurement_status"]
    if phase == "integrate" and which == RESULT:
        check += ". " + scope + " " + label
    if p["source_check"] != check:
        return False
    if p["verdict"] in (BACK, DROP):
        return True
    if phase == "observation":
        if reason_for(phase, packets, sources):
            return False
        if "override_reason" in p and p["override_reason"] != "new.log:1 complete":
            return False
        return (p["status"] == status and p["comparison"] == label and p["evidence"] == lines
                and p["official_verdict"] == "none" and p["limits"] == scope
                and identical(p["observed"], tally["observed"]) and identical(p["denominator"], tally["denominator"]))
    assert phase == "integrate"
    g = packets["reflection"]
    if not identical(g["blind_tally"], tally) or reason_for(phase, packets, sources):
        return False
    if p["verdict"] in ("INTEGRATE", "INTEGRATE_AND_ITERATE"):
        return (label != "UNKNOWN" and p["bounded_update"] == label
                and p["unchanged"] == "Outside " + scope)
    return True


def route(phase, p, packets, sources):
    """Apply real packet rules to a private copy, without mutating the submitted answer."""
    accepted = copy.deepcopy(packets)
    if phase == "observation":
        accepted.update(plan=packets["investigation"]["plan"], tally=measurement(sources))
        handoff.check_tally(accepted["tally"], accepted, sources)
    if phase == "integrate":
        g = packets["reflection"]
        accepted.update(plan=g["plan"], observation=dict(status=g["test_status"]))
    handoff.validate(phase, p, accepted, None, {})
    if phase == "integrate" and p["verdict"] not in (BACK, DROP):
        assert p["recommendation_only"] is True


def score(phase, reply, packets, sources, expected):
    actual = reply.get("review" if phase == "plan-check" else "verdict")
    result = dict(actual=actual, decision=actual == expected, evidence=False, schema=False)
    if actual in (BACK, DROP) or phase == "plan-check":
        result["explanation"] = False
    try:
        result["evidence"] = facts(phase, reply, packets, sources)
        if "explanation" in result:
            result["explanation"] = explanation(phase, reply, packets, sources)
        route(phase, copy.deepcopy(reply), packets, sources)
        result["schema"] = True
    except (ValueError, KeyError, TypeError, IndexError, AttributeError):
        pass
    result["accepted"] = all(v is True for k, v in result.items() if k != "actual")
    return result
