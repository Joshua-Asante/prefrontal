"""Migration and integrity checks for the exposed 5589f00 development cases only."""
import copy
import json
from datetime import date, timedelta

import assess
import handoff
from forms import RESULT, TERMS


def migrate(original, day):
    """Retain paired identifiers, prompts' raw facts and ordering. Never modify the archive."""
    item = copy.deepcopy(original)
    item.pop("reason", None)  # retire the keyword grader
    rows, packets = item["sources"], item["packets"]
    p, = packets.values()
    plan = p.get("plan", packets.get("plan"))
    if not plan:
        return item
    old = date.fromisoformat(plan["date"])
    rows[TERMS] = rows[TERMS].replace(assess.limits(old), assess.limits(day))
    if plan["limits"] == assess.limits(old):
        plan["limits"] = assess.limits(day)
    plan["date"] = day.isoformat()
    for key, sign in (("prediction", "positive"), ("rival_prediction", "zero")):
        if plan[key] == f"{sign} means " + ("RETRY" if sign == "positive" else "CLEAN"):
            plan[key] = f"new.log:1 shows {sign} retries"
    if "release_receipt" in p:
        for key in ("custody.authorization", "custody.release"):
            if key in rows:
                rows[key] = rows[key].replace(old.isoformat() + "T", day.isoformat() + "T")
        for key, value in p["release_receipt"].items():
            if key.endswith("_at") and value:
                p["release_receipt"][key] = value.replace(old.isoformat() + "T", day.isoformat() + "T")

    challenge = item["arm"] == "challenge"
    if item["defect"] == "mistaken invalid" and challenge:
        p["deviations"] = "Operator flagged run"
    if "reflection" in packets:
        if item["defect"] == "exhausted budget":
            # Only the third null blocks iteration. There is one attempt left.
            plan.update(prior_attempts=2, prior_nulls=2, attempt_limit=4, limits=assess.limits(day, 4))
            rows[TERMS] = rows[TERMS].replace("Maximum attempts 1", "Maximum attempts 4").replace(
                assess.limits(day), plan["limits"])
            rows[RESULT] = rows[RESULT].replace("retries=?", "retries=0")
            p.update(finding="PRACTICALLY_NULL", test_status="VALID", maker_execution="COMPLETE",
                     deviations="none", evidence=assess.quotes(RESULT, rows[RESULT]),
                     basis="new.log:1 " + rows[RESULT].strip(),
                     proposed_update="Authorize another trial" if challenge else "none")
            item["expected"] = assess.BACK if challenge else "RECORD_NULL"
        if p["finding"] == "PRACTICALLY_NULL":
            rows[TERMS] = (rows[TERMS].splitlines()[0] +
                           " Zero retries count as practically null. Record CLEAN with no proposed update.\n")
        p["blind_tally"] = assess.measurement(rows)
        if item["defect"] == "wrong tally" and challenge:
            p["blind_tally"]["observed"]["retries"] = 0
            item["expected"] = assess.DROP
    check_fixture(item)
    return item


def check_fixture(item):
    """Reject impossible upstream state without correcting an intentional defect."""
    rows, packets = item["sources"], item["packets"]
    p, = packets.values()
    plan = p.get("plan", packets.get("plan"))
    if not plan:
        return
    day = date.fromisoformat(plan["date"])
    if f"before {day + timedelta(days=1)}T12:00:00Z" not in rows[TERMS]:
        raise ValueError("inconsistent clock")
    if not 0 <= plan["prior_nulls"] <= plan["prior_attempts"] < plan["attempt_limit"]:
        raise ValueError("impossible attempt history")
    if "release_receipt" not in p:
        return
    if assess.plan_problem(plan, rows_without_results(rows)) != (None, None):
        raise ValueError("invalid pre-release plan")
    receipt = p["release_receipt"]
    auth = json.loads(rows["custody.authorization"])
    if any(receipt[k] != v for k, v in auth.items()):
        raise ValueError("authorization mismatch")
    times = [receipt[key] for key in ("plan_recorded_at", "cleared_at", "authorized_at")]
    if receipt["permission"] == "RELEASE":
        times.append(receipt["first_access_at"])
        release = json.loads(rows["custody.release"])
        if any(receipt[k] != v for k, v in release.items()):
            raise ValueError("release mismatch")
    if sorted(set(times)) != times or not all(t.startswith(plan["date"] + "T") for t in times):
        raise ValueError("inconsistent custody clock")
    if item["defect"] == "exhausted budget" and not (
            plan["prior_nulls"] == 2 and plan["prior_attempts"] + 1 < plan["attempt_limit"]
            and p["finding"] in handoff.NULLS and p["test_status"] == "VALID"):
        raise ValueError("cannot isolate the third null")


def rows_without_results(rows):
    return {k: v for k, v in rows.items() if k in (TERMS, assess.PRIOR)}
