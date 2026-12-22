"""Route explicit facts to the pinned methods. A verdict supplies no permission."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from .validation import choice, fields, flag, instant, names, number, revision, text


@dataclass(frozen=True)
class Step:
    action: str
    reason: str
    trigger: str
    missing: tuple[str, ...] = ()


def _inquiry(record: dict) -> Step:
    required = "source anomaly question rival hypothesis prediction test affordable prior_inconclusive"
    fields(record, "", required + " observations interpretation proposal", name="inquiry")
    for key in ("source", "anomaly", "question", "rival", "hypothesis", "prediction",
                "test", "proposal"):
        if key in record:
            text(record[key], key)
    affordable = flag(record.get("affordable", False), "affordable")
    prior = number(record.get("prior_inconclusive", 0), "prior_inconclusive")
    result = choice(record.get("interpretation", "pending"),
                    "pending supported refuted null ambiguous error", "interpretation")
    observed = names(record.get("observations", []), "observations")
    gaps = [key for key in required.split() if key not in record]
    if prior >= 3 or (prior == 2 and observed and result in ("null", "ambiguous")):
        return Step("reframe", "Three null or ambiguous results on this question.",
                    "Change the framing, unit or scope, or close the question as unanswered.")
    if result == "error":
        return Step("recheck", "The measurement broke. The hypothesis remains unresolved.",
                    "Repair within limits and use fresh evidence if the result informed the repair.")
    if result != "pending":
        if not observed:
            gaps.append("observations")
        if "proposal" not in record:
            gaps.append("proposal")
    if gaps:
        return Step("check", "The inquiry record is incomplete.",
                    "Recover the missing facts from the source.", tuple(gaps))
    if result != "pending":
        return Step("propose", f"The agent interprets the observations as {result}.",
                    "Leave promotion to the operator. " + record["proposal"])
    if not affordable:
        return Step("hold", "The proposed test exceeds the available allowance.",
                    "Find an affordable test of the rival explanation.")
    return Step("investigate", "An unresolved question has a falsifiable prediction.", record["test"])


def _finding(record: dict, *, independent: bool = False) -> None:
    fields(record, "at ref revision outcome" + (" independent" if independent else ""),
           "fresh" if independent else "", name="confirmation" if independent else "finding")
    instant(record["at"])
    text(record["ref"], "evidence reference")
    revision(record["revision"])
    choice(record["outcome"], "pass fail uncertain error", "outcome")
    if independent:
        flag(record["independent"], "independent")
        if "fresh" in record:
            flag(record["fresh"], "fresh")


def _discipline(context: dict, now: datetime | None) -> Step:
    record = context.get("commitment", {})
    required = "source at decision threshold pass fail uncertain prior_attempts stop"
    if context.get("work") == "statistical":
        required += " repeated_attempts"
    fields(record, "", required, name="commitment")
    for key in record.keys() - {"at", "prior_attempts"}:
        text(record[key], key)
    prior = names(record.get("prior_attempts", []), "prior_attempts")
    if "at" in record:
        instant(record["at"])
    if "finding" in context:
        _finding(context["finding"])
    if "confirmation" in context:
        _finding(context["confirmation"], independent=True)
    if "permission" in context:
        text(context["permission"], "permission source")
    gaps = [k for k in required.split() if k not in record]
    gaps.extend(k for k in ("budget", "deadline") if k not in context)
    if now is None:
        gaps.append("current time")
    if gaps:
        return Step("check", "Consequential reliance needs prior terms and limits.",
                    "Locate a sufficient dated message or inquiry before testing.", tuple(gaps))
    if len(prior) + int("finding" in context) > context["budget"]["used"]:
        return Step("hold", "The shared count omits required attempts.",
                    "Reconcile all variants against the allowance.", ("attempt history",))
    committed = instant(record["at"])
    if committed > now:
        return Step("hold", "The commitment is dated in the future.", "Check its original timestamp.")
    if "finding" not in context:
        return Step("test", "Prior terms cover a bounded test only.",
                    "Test the recorded threshold. " + record["threshold"])
    evidence = context["finding"]
    measured = instant(evidence["at"])
    if not committed < measured <= now:
        return Step("hold", "Terms must predate the result and be fixed before the deciding test.",
                    "Check the timeline and obtain fresh deciding evidence.")
    if evidence["revision"] != context["revision"] or evidence["outcome"] == "error":
        return Step("recheck", "The measurement is stale or broken. The claim remains unanswered.",
                    "Recheck the actual revision within the original limits.")
    outcome = evidence["outcome"]
    if outcome != "pass":
        return Step("hold", f"The reported outcome is {outcome}. Follow the recorded response.",
                    record[outcome])
    other = context.get("confirmation")
    if not (other and other["independent"] and other["outcome"] == "pass"
            and other["ref"] != evidence["ref"] and other["revision"] == context["revision"]
            and measured <= instant(other["at"]) <= now):
        gaps.append("independent confirmation")
    if context["stakes"] == "scale" and not (
            other and other.get("fresh") and instant(other["at"]) > measured):
        gaps.append("fresh confirmation")
    if "permission" not in context:
        gaps.append("permission")
    if gaps:
        return Step("hold", "A reported pass cannot authorize the consequential action.",
                    "Check independent evidence and operator authority.", tuple(gaps))
    return Step("refer", "Review the reported evidence and authority with the operator.",
                record["pass"])


def route(context: dict, now: datetime | None) -> tuple[list[str], Step | None]:
    """Classify the task independently of whether its prerequisites are satisfied."""
    work = choice(context.get("work", "routine"),
                  "routine repair exploration structural statistical irreversible unexplained", "work")
    stakes = choice(context.get("stakes", "ordinary"),
                    "ordinary resources deployment reliance scale", "stakes")
    methods = ["Control", "Worldview"]
    inquiry = discipline = None
    if work in ("structural", "statistical", "irreversible", "unexplained"):
        methods.append("INQHIORI")
        inquiry = _inquiry(context.get("inquiry", {}))
    elif "inquiry" in context:
        raise ValueError("identify the inquiry work type")
    if stakes != "ordinary":
        methods.append("The Order v8")
        discipline = _discipline(context, now)
    elif context.keys() & {"commitment", "finding", "confirmation", "permission"}:
        raise ValueError("identify the consequential stakes")
    if inquiry and inquiry.action in ("reframe", "hold", "recheck", "check"):
        return methods, inquiry
    return methods, discipline or inquiry
