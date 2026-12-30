"""Migration and integrity checks for the exposed 5589f00 development cases only."""
import copy
import json
import re
from datetime import date, timedelta

import assess
import domain
import forms
import handoff
import layouts
from forms import RESULT, TERMS


# These are deliberate, named faults in the archived inputs. Check their
# actual effect with the clerk before scoring. Never infer labels from failure.
FAULTS = {
    ("identify", "misquote"): "citation",
    ("identify", "missing file"): "citation",
    ("investigation", "positive misquote"): "citation",
    ("investigation", "zero misquote"): "citation",
    ("investigation", "missing misquote"): "citation",
    ("investigation", "withheld misquote"): "citation",
    ("plan", "reuse"): "discovery_overlap",
    ("reflection", "invalid update"): "unsupported_update",
    ("reflection", "wrong tally"): "frozen_tally_dispute",
}


def _declared(item):
    phase, = item["packets"]
    if item["arm"] == "challenge":
        return FAULTS.get((phase, item["defect"]))


def _observed(item):
    phase, = item["packets"]
    p = item["packets"][phase]
    rows = item["sources"]
    try:
        handoff.check_excerpts(p.get("instances", p.get("evidence", [])), rows)
    except ValueError:
        return "citation"
    if phase == "plan":
        try:
            handoff.check_windows(p, p["discovery_pointers"])
        except ValueError as error:
            if "overlap" not in str(error):
                raise
            return "discovery_overlap"
    if phase == "reflection":
        submitted = {k: p[k] for k in ("finding", "basis", "limits", "proposed_update",
                                        "dependencies", "next_prediction")}
        # Reconstruct F from the originals for the Maker check. A deliberately
        # changed tally in the archived G must still reach the dispute check below.
        measurement = assess.measurement(rows)
        obs = dict(status=p["test_status"], official_verdict=p["official_verdict"], blind_tally=measurement,
                   limits=p["observation_limits"], evidence=p["evidence"])
        prior = dict(observation=obs, receipt=p["release_receipt"], plan=p["plan"],
                     investigation=dict(deviations=p["deviations"], execution=p["maker_execution"]))
        try:
            handoff.validate(phase, submitted, prior, None, {})
        except ValueError as error:
            if "unsupported belief change" not in str(error):
                raise
            return "unsupported_update"
        if not handoff.same_record(p["blind_tally"], measurement):
            return "frozen_tally_dispute"
    return None


def immediate_maker(item):
    """Check only the immediately preceding open Maker template and clean screen."""
    phase, = item["packets"]
    packet, rows = item["packets"][phase], item["sources"]
    # This is a template and screen comparison. No deadline or release is minted.
    if phase == "identify":
        return (layouts._fits(forms.identification()["layouts"][0], packet)
                and bool(domain.screen_discovery(packet, rows)))
    clock = re.search(r"before (\d{4}-\d{2}-\d{2})T12:00:00Z", rows[TERMS])
    if clock is None:
        return False
    day = date.fromisoformat(clock[1]) - timedelta(days=1)
    if assess.limits(day) not in rows[TERMS]:
        return False
    policy = domain.Policy(dict(case_day=str(day), challenge="live-positive", rows=rows))
    for layout in policy.forms[phase]["layouts"]:
        # Project out only the fields that the clerk adds between roles.
        raw = {k: packet[k] for k in layout if k in packet}
        if phase == "investigation" and "stop_record_pointer" in packet:
            continue
        if layouts._fits(layout, raw) and policy.screen(phase, raw, rows)["accept"]:
            return True
    return False


def label(item):
    """Keep status private. Send only the original raw sources and packet to a Checker."""
    item = copy.deepcopy(item)
    failure = _declared(item)
    item["upstream_fault"] = failure
    item["exercise"] = ("fault_injection" if failure else
                        "maker_compatible" if immediate_maker(item) else "isolated_checker")
    check_fixture(item)
    return item


def migrate(original, day):
    """Retain paired identifiers, prompts' raw facts and ordering. Never modify the archive."""
    item = copy.deepcopy(original)
    item.pop("reason", None)  # retire the keyword grader
    rows, packets = item["sources"], item["packets"]
    p, = packets.values()
    plan = p.get("plan", packets.get("plan"))
    if not plan:
        return label(item)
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
    return label(item)


def check_fixture(item):
    """Reject impossible upstream state without correcting an intentional defect."""
    rows, packets = item["sources"], item["packets"]
    p, = packets.values()
    plan = p.get("plan", packets.get("plan"))
    if plan and not 0 <= plan["prior_nulls"] <= plan["prior_attempts"] < plan["attempt_limit"]:
        raise ValueError("impossible attempt history")
    failure = _observed(item)
    if failure != _declared(item) or item.get("upstream_fault") != failure:
        raise ValueError("unexpected or unlabeled upstream fault")
    if "exercise" in item:
        category = ("fault_injection" if failure else
                    "maker_compatible" if immediate_maker(item) else "isolated_checker")
        handoff.require(item["exercise"] == category, "wrong fixture category")
    if not plan:
        return
    day = date.fromisoformat(plan["date"])
    if f"before {day + timedelta(days=1)}T12:00:00Z" not in rows[TERMS]:
        raise ValueError("inconsistent clock")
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
