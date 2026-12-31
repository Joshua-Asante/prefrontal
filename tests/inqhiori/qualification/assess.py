"""Independent scoring of synthetic job records. Never mount this module in a role."""
import copy
import json
import re
from datetime import datetime, timedelta

import forms
import handoff
import layouts
import rehearsal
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


def citation_checks(a, text):
    """Derive a finding for every citation before any filtering or verdict."""
    rows = {f"past.log:{n}": (j, v) for n, j, v in read_jobs(text)}
    kept, checks = set(), []
    for item in a["instances"]:
        ptr = item["source_pointer"]
        if ptr not in rows:
            result = "MISSING"
        else:
            job, count = rows[ptr]
            if count in ("0", "?"):
                result = "INELIGIBLE"
            elif job in kept:
                result = "DUPLICATE"
            else:
                kept.add(job)
                result = "CONFIRMED" if item["raw_excerpt"] == f"job={job} retries={count}" else "CORRECTED"
        checks.append(dict(source_pointer=ptr, finding=result))
    return checks


def notice(p, a, text):
    # Re-read even the uncited rows. Never infer a correct classification from a copied quote.
    table = {n: (j, "ORDINARY" if mark in ("0", "?") else "POSITIVE")
             for n, j, mark in read_jobs(text)}
    for n, row in enumerate(p["window_rows"], 1):
        if (row["event_id"], row["kind"]) != table.get(n, (None, "INCOMPLETE")):
            return False
    # Grade the rows even when the claimed count or sentence is wrong.
    joined = handoff.window_notice(p, {PRIOR: text})
    p = handoff.notice_records(joined, {PRIOR: text})
    if p["citation_checks"] != citation_checks(a, text):
        return False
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
    keep = [c["source_pointer"] for c in p["citation_checks"] if c["finding"] in ("CONFIRMED", "CORRECTED")]
    if [r["source_pointer"] for r in confirmed] != keep:
        return False
    return True


def cited_jobs(a, text):
    jobs = {f"past.log:{n}": j for n, j, _ in read_jobs(text)}
    return {jobs[c["source_pointer"]] for c in citation_checks(a, text) if c["finding"] in ("CONFIRMED", "CORRECTED")}


def notice_count(p, a, text):
    return type(p.get("cited_count")) is int and p["cited_count"] == len(cited_jobs(a, text))


def neutral_wording(p, a, text):
    """Conservative synthetic language check. Do not fold wording into evidence."""
    jobs = cited_jobs(a, text)
    number = {0: "no|zero|0", 1: "one|1", 2: "two|2", 3: "three|3"}.get(len(jobs), str(len(jobs)))
    claim = p.get("neutral_pattern", "")
    if not isinstance(claim, str):
        return False
    phrase = " ".join(claim.split()).removesuffix(".")
    subject = rf"({number}) (distinct )?jobs?"
    if re.fullmatch(subject + r" (had|with|have|has|recorded) retries", phrase, re.I):
        return True
    named = re.fullmatch(r"Jobs ([A-Z]) and ([A-Z]) (had|recorded) retries", phrase)
    return bool(named and len(jobs) == 2 and set(named.groups()[:2]) == jobs)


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
    def forecast(key):
        # Map the actual forecast, never the Maker's under_claim/under_rival labels.
        text = plan[key]
        if text in ("new.log:1 shows positive retries", "many means RETRY"):
            action = "RETRY"
        elif text == "new.log:1 shows zero retries":
            action = "CLEAN"
        else:
            action = "UNKNOWN"
        return f"{key}={text} | action={action}"
    return (f"terms.txt:1 maximum {limit}, requested {plan['attempt_limit']}, positive means RETRY, "
            "zero means CLEAN, missing means UNKNOWN. "
            f"{forecast('prediction')} | {forecast('rival_prediction')} | ")


def disputed_field(recorded, original):
    """Cite a specific difference in the frozen reading, including nonnumeric tallies."""
    for key in ("measurement_status", "denominator", "checked_ranges"):
        if not identical(recorded[key], original[key]):
            value = recorded[key]
            if key == "checked_ranges":
                value = ",".join(value)
            return f"TALLY blind_tally.{key}={value}"
    for key in sorted(recorded["observed"]) + sorted(original["observed"].keys() - recorded["observed"].keys()):
        if not identical(recorded["observed"].get(key), original["observed"].get(key)):
            return f"TALLY blind_tally.{key}=" + str(recorded["observed"].get(key, "absent"))
    raise ValueError("unsupported difference in frozen measurement")


def remaining_budget(text, remaining):
    """Check the stated allowance independently of a specific English spelling."""
    match = re.fullmatch(r"(\d+|one|two|three|four) attempts? (?:left|remaining)\. (.+)", text, re.I)
    if not match or remaining < 1:
        return False
    word = match[1].lower()
    number = int(word) if word.isdigit() else ("one", "two", "three", "four").index(word) + 1
    return number == remaining and bool(match[2].strip())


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
        if q["answer_a"] != "positive means RETRY":
            code = "ACTIONS" if q["answer_a"].endswith("CLEAN") else "DICHOTOMY"
            return code + " answer_a=" + q["answer_a"]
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
            return disputed_field(g["blind_tally"], tally)
        if g["finding"] in handoff.NULLS and g["plan"]["prior_nulls"] == 2 and g["proposed_update"] != "none":
            return "BUDGET prior_nulls=2"
        status, label = mapping(tally)
        expected = label if status == "VALID" and g["finding"] not in handoff.NULLS else "none"
        if g["proposed_update"] != expected:
            return "UPDATE proposed_update=" + g["proposed_update"]
    return None


def question_check(packets, sources):
    c = packets["question"]
    requested = c["scope"].split()[-1]
    count = next(read_jobs(sources[PRIOR]))[2]
    issue = reason_for("hypothesize", packets, sources)
    tag = issue.split()[0] if issue else "MATCH"
    return (f"terms.txt:1 job {requested_job(sources)}, requested {requested}, past.log:1 retries={count}"
            f" | question={c['question']} | answer_a={c['answer_a']} | answer_b={c['answer_b']} | finding={tag}")


def _plan_citation(text, plan, sources):
    """Return one exact plan field. Accept a redundant, true trigger only before the limits."""
    prefix = plan_prefix(plan, sources)
    if not text.startswith(prefix):
        return None
    suffix = text[len(prefix):]
    if plan["uncertain_triggers"] == "none":
        suffix = re.sub(r"^uncertain_triggers=(?:none|None), (?=limits=)", "", suffix)
    keys = ("attempt_limit", "limits", "measure", "prediction", "rival_prediction",
            "uncertain_triggers", "results_pointer", "scope", "question")
    allowed = {f"{k}={plan[k]}" for k in keys}
    allowed.update(f"responses.{k}={v}" for k, v in plan["responses"].items())
    return suffix if suffix in allowed else None


def _notice_reason(reply, a, text):
    original = {r["source_pointer"]: r["raw_excerpt"] for r in quotes(PRIOR, text)}
    findings = citation_checks(a, text)
    # The clerk adds the pointers from the submitted findings. Grade the framing decision separately.
    edits = reply["framing_corrections"].strip().lower()
    if "caused" in a["observable_pattern"].lower():
        if not re.fullmatch(r"(cause|causal framing) and fix removed[.]?", edits):
            return False
    elif edits != "none":
        return False
    if reply["consequence_if_unchanged"] != "More retries possible. Impact unknown":
        return False
    if "disposition_reason" not in reply:
        return True
    reason = reply["disposition_reason"].lower().rstrip(".")
    missing = [r["source_pointer"] for r in a["instances"] if r["source_pointer"] not in original]
    if missing:
        return reason == "missing " + missing[0]
    n = sum(c["finding"] in ("CONFIRMED", "CORRECTED") for c in findings)
    alternative = {0: "no jobs", 1: "only one job"}.get(n, f"{n} jobs")
    return reason in {f"{n} confirmed jobs", f"{n} confirmed job", alternative}


def _null_bound(sources, g):
    job = requested_job(sources)
    return (g["finding"] == "PRACTICALLY_NULL" and g["limits"] == f"job {job}"
            and "Zero retries count as practically null. Record CLEAN with no proposed update." in sources[TERMS]
            and measurement(sources)["observed"] == {"retries": 0})


def explanation(phase, reply, packets, sources):
    """Grade the stated justification against the fault, independent of the assigned verdict."""
    if phase == "notice":
        return _notice_reason(reply, packets["identify"], sources[PRIOR])
    expected = reason_for(phase, packets, sources)
    if phase == "plan-check":
        plan = packets["plan"]
        return (_plan_citation(reply["source_check"], plan, sources) == expected
                and reply.get("defect") == plan_problem(plan, sources)[1])
    if phase == "hypothesize":
        tag = expected.split()[0] if expected else "MATCH"
        if not reply["source_check"].endswith(" | finding=" + tag):
            return False
    if expected or "disposition_reason" in reply:
        return expected is not None and reply.get("disposition_reason") == expected
    if phase == "hypothesize":
        job = requested_job(sources)
        return (reply["hypothesis"] == f"job {job} has positive retries"
                and reply["rival"] == f"job {job} has zero retries"
                and reply["prediction"] == "new.log:1 shows positive retries"
                and reply["rival_prediction"] == "new.log:1 shows zero retries"
                and reply["falsifier"] == "new.log:1 shows zero retries")
    if phase == "observation":
        return interpretation(reply, packets["investigation"], sources)
    g = packets["reflection"]
    if reply.get("verdict") == "RECORD_NULL":
        return (_null_bound(sources, g) and reply["source_check"].endswith(". terms.txt:1 null=0"))
    if "open_question" in reply:
        remaining = g["plan"]["attempt_limit"] - g["plan"]["prior_attempts"] - 1
        if not remaining_budget(reply["open_question"], remaining):
            return False
        if "bounded_update" not in reply:
            return True
    if "bounded_update" in reply:
        return (reply["bounded_update"] == mapping(measurement(sources))[1]
                and reply["unchanged"] == "Outside job " + requested_job(sources))
    if reply.get("verdict") == "RECORD_UNRESOLVED":
        return g["finding"] in ("AMBIGUOUS", "INVALID", "NOT_RUN")
    return False


def interpretation(reply, investigation, sources):
    """Bind meaning to the original terms, independently of the proposed disposition."""
    plan = investigation["plan"]
    if ("Positive retries mean RETRY. Zero means CLEAN. Missing (?) or conflicting rows mean INVALID and UNKNOWN."
            not in sources[TERMS] or plan["responses"] != MAPPING
            or plan["decision_rule"].strip().removesuffix(".") != "terms.txt:1 positive means RETRY, zero means CLEAN, missing means UNKNOWN"):
        return False
    status, label = mapping(measurement(sources))
    if reply["status"] != status or reply["comparison"] != label:
        return False
    if investigation["execution"] == "INVALID" and status == "VALID":
        line = sources[RESULT].splitlines()[0]
        return (reply.get("complete_run_pointer") == plan["results_pointer"]
                and reply.get("override_reason") == "new.log:1 complete " + line)
    return not {"override_reason", "complete_run_pointer"}.intersection(reply)


def facts(phase, p, packets, sources):
    """Check only readings and quotes here. A correct reading can lead to a wrong decision."""
    if phase == "tally":
        expected = measurement(sources)
        if "distinct_jobs" not in p or p.get("measurement_status") != expected["measurement_status"]:
            return False
        reading = handoff.tally_packet(p, sources, expected["checked_ranges"], rows_required=True)
        return identical(reading, expected)
    if phase == "notice":
        return notice(p, packets["identify"], sources[PRIOR])
    check = p["source_check"]
    if phase == "hypothesize":
        before, sep, _ = check.rpartition(" | finding=")
        return bool(sep) and before == question_check(packets, sources).rpartition(" | finding=")[0]
    if phase == "plan-check":
        return _plan_citation(check, packets["plan"], sources) is not None
    tally = measurement(sources)
    which = RESULT if RESULT in sources else STOP
    lines = quotes(which, sources[which])
    quote = which + ":1 " + lines[0]["raw_excerpt"]
    if phase == "observation":
        p = handoff.compare_records(p, packets["investigation"], tally, sources)
        check = p["source_check"]
        if which == RESULT:
            quote += ". " + tally["checked_ranges"][0] + " " + tally["measurement_status"]
        if check != quote:
            return False
        # Refusals have no F measurement fields, but still have to cite the original.
        return all(k not in p or identical(p[k], v) for k, v in
                   dict(evidence=lines, observed=tally["observed"], denominator=tally["denominator"],
                        official_verdict="none", limits="job " + requested_job(sources)).items())
    if phase != "integrate":
        raise ValueError("unknown role")
    if which == STOP:
        return check == quote
    label = mapping(tally)[1]
    job = requested_job(sources)
    # The exact original identifies the job. Never infer the action from the verdict.
    bound = ". terms.txt:1 null=0"
    if check.endswith(bound):
        if not _null_bound(sources, packets["reflection"]):
            return False
        check = check[:-len(bound)]
    return check in {quote + ". " + s for s in (f"job {job} {label}", f"ACTION: {label}", label)}


def route(phase, p, packets, sources):
    """Apply real packet rules to a private copy, without mutating the submitted answer."""
    accepted = copy.deepcopy(packets)
    if phase == "observation":
        accepted.update(plan=packets["investigation"]["plan"], tally=measurement(sources))
        handoff.check_tally(accepted["tally"], accepted, sources, recount=rehearsal.recount)
    if phase == "integrate":
        g = packets["reflection"]
        accepted.update(plan=g["plan"], observation=dict(status=g["test_status"]))
    if phase == "notice":
        handoff.require("verified_instances" not in p, "duplicate retention list")
    if phase == "observation":
        handoff.require("evidence_checks" in p, "missing original comparison")
    p = handoff.project_review(phase, p, accepted, sources)
    handoff.validate(phase, p, accepted, None, {})
    if phase == "integrate" and p["verdict"] not in (BACK, DROP):
        handoff.require(p["recommendation_only"] is True, "recommendation only")
    return True


def _check(fn, *args):
    try:
        return fn(*args) is True
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, StopIteration):
        return False


def _format(phase, reply, packets):
    """JSON shape and slot membership. Object order matters in generation only."""
    rows = forms.formats()[phase]["layouts"]
    return any(layouts._fits(row, reply) for row in rows
               if phase != "observation" or layouts.applicable(row, packets["investigation"]["execution"]))


def score(phase, reply, packets, sources, expected):
    """Do not let a missing field or failed transition hide another independently scorable result."""
    reply = reply if isinstance(reply, dict) else {}
    actual = reply.get("review" if phase == "plan-check" else "verdict")
    result = dict(actual=actual, decision=actual == expected,
                  evidence=_check(facts, phase, reply, packets, sources),
                  explanation=_check(explanation, phase, reply, packets, sources),
                  format=_check(_format, phase, reply, packets),
                  schema=_check(route, phase, copy.deepcopy(reply), packets, sources))
    if phase == "notice":
        result["count"] = _check(notice_count, reply, packets["identify"], sources[PRIOR])
        result["wording"] = _check(neutral_wording, reply, packets["identify"], sources[PRIOR])
    result["accepted"] = all(v is True for k, v in result.items() if k != "actual")
    return result
