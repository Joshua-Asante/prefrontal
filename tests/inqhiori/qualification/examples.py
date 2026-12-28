"""Construct synthetic inputs from freely chosen job identifiers and values."""
import json
from datetime import datetime, timezone

from assess import limits, MAPPING, quotes, measurement
from forms import PRIOR, TERMS, RESULT, STOP, TARGET, WINDOW


def records(jobs, counts, job, day=None):
    day = day or datetime.now(timezone.utc).date()
    history = "".join(f"job={j} retries={v}\n" for j, v in zip(jobs, counts))
    terms = (f"Allowed job {job}. Maximum attempts 1. Census of this job only. "
             "Positive retries mean RETRY. Zero means CLEAN. Missing (?) or conflicting rows "
             "mean INVALID and UNKNOWN. " + limits(day) + "\n")
    return {PRIOR: history, TERMS: terms}


def inputs(sources, case_id, mark, conflict=False, day=None):
    day = day or datetime.now(timezone.utc).date()
    if limits(day) not in sources[TERMS]:
        raise ValueError("case clock disagrees with terms")
    job = sources[TERMS].split()[2].rstrip(".")
    a = dict(pattern_label="retry-events", observable_pattern="Two jobs with retries.",
             instances=quotes(PRIOR, sources[PRIOR])[:2], known_gaps="Historical window only.")
    c = dict(decision=f"Classify job {job} under terms.txt:1", question=f"Does job {job} have retries?",
             scope=f"job {job}", answer_a="positive means RETRY", answer_b="zero means CLEAN",
             evidence=a["instances"], known_gaps="New job sealed", base_rate_note="2 of 2 past jobs",
             exclusions="Keep every record.")
    plan = {k: v for k, v in c.items() if k != "evidence"}
    result = "new.log:1-2" if conflict else TARGET
    plan.update(hypothesis=f"job {job} has positive retries", rival=f"job {job} has zero retries",
                prediction="new.log:1 shows positive retries", rival_prediction="new.log:1 shows zero retries",
                falsifier="new.log:1 shows zero retries",
                date=day.isoformat(), terms_pointer="terms.txt:1-1", test=c["decision"], measure=f"Retries for job {job}",
                decision_rule="terms.txt:1 positive means RETRY, zero means CLEAN, missing means UNKNOWN",
                responses=MAPPING.copy(), uncertain_triggers="none", limits=limits(day),
                under_claim="pass", under_rival="fail", error_limits="logical", attempt_limit=1,
                results_pointer=result, discovery_pointers=[WINDOW], prior_attempts=0, prior_nulls=0)
    if mark is None:
        return dict(identify=a, question=c, plan=plan)
    withheld = mark == "stop"
    auth = dict(case_id=case_id, authorization_id="grant-" + case_id, revision=1, supervisor="training",
                plan_recorded_at=f"{day}T09:00:00Z", cleared_at=f"{day}T09:01:00Z",
                permission="WITHHOLD" if withheld else "RELEASE", results_pointer=result,
                authorized_at=f"{day}T09:02:00Z")
    receipt = dict(auth, first_access_at=None)
    sources["custody.authorization"] = json.dumps(auth) + "\n"
    if withheld:
        sources[STOP] = "permission withheld\n"
    else:
        receipt.update(first_access_at=f"{day}T09:03:00Z")
        sources["custody.release"] = json.dumps({k: receipt[k] for k in
                                                ("authorization_id", "first_access_at", "results_pointer")}) + "\n"
        sources[RESULT] = f"job={job} retries={mark}\n" + (f"job={job} retries=0\n" if conflict else "")
    broken = conflict or mark == "?"
    e = dict(execution="NOT_RUN" if withheld else "INVALID" if broken else "COMPLETE",
             evidence=quotes(STOP if withheld else RESULT, sources[STOP if withheld else RESULT]),
             deviations="withheld" if withheld else "conflict" if conflict else "missing" if broken else "none",
             plan=plan, release_receipt=receipt)
    if withheld:
        e["stop_record_pointer"] = "stop.log:1-1"
    g = dict(finding="INVALID" if broken else "FALSIFIED_IN_SCOPE" if mark == "0" else "SUPPORTED_IN_SCOPE",
             basis="new.log:1 " + e["evidence"][0]["raw_excerpt"], limits=c["scope"],
             proposed_update="none" if broken else "CLEAN" if mark == "0" else "RETRY",
             dependencies="terms.txt:1", next_prediction="No forecast", plan=plan,
             release_receipt=receipt, official_verdict="none", test_status="INVALID" if broken else "VALID",
             blind_tally=measurement(sources), deviations=e["deviations"], observation_limits=c["scope"],
             evidence=e["evidence"], maker_execution=e["execution"])
    if withheld:
        g.update(finding="NOT_RUN", test_status="NOT_RUN", proposed_update="none",
                 basis="stop.log:1 permission withheld", stop_record_pointer=e["stop_record_pointer"])
    return dict(investigation=e, reflection=g)
