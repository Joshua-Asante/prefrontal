"""Validate one JSON packet on stdin and record it in a private candidate directory."""

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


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
    for item in a["instances"]:
        fields(item, ("source_pointer", "raw_excerpt"))


def notice(a, b):
    text = ["verdict", "base_rate_note", "framing_corrections", "neutral_pattern",
            "consequence_if_unchanged"]
    if isinstance(b, dict) and b.get("verdict") != "PASS_TO_GATE":
        text.append("disposition_reason")
    fields(b, text, ("verified_instances", "effort_record"))
    require(b["verdict"] in ("PASS_TO_GATE", "RETURN_TO_MAKER", "DISMISS"), "invalid verdict")
    turns = b["effort_record"]
    fields(turns, (), ("identify_turns", "notice_turns"))
    require(all(type(n) is int and n == 1 for n in turns.values()), "expected one turn per role")

    cited = {i["source_pointer"]: i["raw_excerpt"] for i in a["instances"]}
    confirmed = b["verified_instances"]
    require(isinstance(confirmed, list), "expected a list of confirmed events")
    events, quotes = set(), {}
    for item in confirmed:
        fields(item, ("event_id", "source_pointer", "raw_excerpt"))
        pointer = item["source_pointer"]
        event = item["event_id"].strip()
        require(pointer in cited, "uncited location")
        require(event not in events and pointer not in quotes, "repeated event or location")
        events.add(event)
        quotes[pointer] = item["raw_excerpt"]
    if quotes != cited or len(quotes) != len(a["instances"]):
        require(b["framing_corrections"].strip().lower() != "none", "flag evidence changes")
    if b["verdict"] == "PASS_TO_GATE":
        require(len(events) >= 2, "cannot pass fewer than two distinct events")


# The coordinator owns the directory. Each step has one write, except for a
# single correction of each pair. Gate and the plan are separate, fixed records.
PAIRS = [
    ("identify", "notice", "A", "B", "PASS_TO_GATE"),
    ("question", "hypothesize", "C", "D", "PASS_TO_INVESTIGATION"),
    ("investigation", "observation", "E", "F", "PASS_TO_REFLECTION"),
    ("reflection", "integrate", "G", "H", None),
]
PHASES = [phase for pair in PAIRS for phase in pair[:2]] + ["gate", "plan", "plan-check", "close"]


def read(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)


def next_step(case):
    """Recover the next legal transition, including after a coordinator restart."""
    require(not (case / "closed.txt").exists(), "candidate closed")
    accepted = {}
    for maker, checker, left, right, advance in PAIRS:
        for attempt in (1, 2):
            submission = case / f"{left}{attempt}.json"
            reply = case / f"{right}{attempt}.json"
            if not submission.exists():
                return maker, submission, attempt, accepted
            accepted[maker] = read(submission)
            if not reply.exists():
                return checker, reply, attempt, accepted
            accepted[checker] = read(reply)
            verdict = accepted[checker]["verdict"]
            if verdict == "RETURN_TO_MAKER" and attempt == 1:
                continue
            require(advance is not None and verdict == advance, "candidate closed")
            break
        # Neither passing Notice nor proposing a hypothesis completes the next step.
        if checker in ("notice", "hypothesize"):
            step = "gate" if checker == "notice" else "plan"
            path = case / f"{step}.json"
            if not path.exists():
                return step, path, 1, accepted
            accepted[step] = read(path)
            if step == "plan" and accepted[step]["review_requested"]:
                review = case / "plan-check.json"
                if not review.exists():
                    return "plan-check", review, 1, accepted
                require(read(review)["review"] == "CLEAR", "plan on hold")
    raise ValueError("candidate closed")


def evidence(items):
    require(isinstance(items, list) and items, "primary evidence required")
    for item in items:
        fields(item, ("source_pointer", "raw_excerpt"))


def distinct(a, b):
    require(a.strip().casefold() != b.strip().casefold(), "no distinguishing contrast")


def plan(p, accepted):
    fields(p, ("date", "terms_pointer", "test", "measure", "decision_rule", "responses",
               "limits", "results_pointer"), ("prior_attempts", "prior_nulls"))
    date.fromisoformat(p["date"])
    require(type(p["prior_attempts"]) is int and type(p["prior_nulls"]) is int
            and 0 <= p["prior_nulls"] <= p["prior_attempts"] and p["prior_nulls"] < 3,
            "invalid history or stopped framing")
    # Bind the exact decision and rival predictions. The Maker cannot restate them.
    for key in ("question", "decision", "scope"):
        p[key] = accepted["question"][key]
    p["discovery_pointers"] = [i["source_pointer"] for i in accepted["question"]["evidence"]]
    for key in ("hypothesis", "rival", "prediction", "rival_prediction", "falsifier"):
        p[key] = accepted["hypothesize"][key]


FINDINGS = {
    "VALID": {"SUPPORTED_IN_SCOPE", "FALSIFIED_IN_SCOPE", "PRACTICALLY_NULL", "AMBIGUOUS"},
    "INVALID": {"INVALID"},
    "NOT_RUN": {"NOT_RUN"},
}


def integrate(p, accepted):
    verdict = p.get("verdict")
    update = verdict in ("INTEGRATE", "INTEGRATE_AND_ITERATE")
    iterate = verdict in ("ITERATE", "INTEGRATE_AND_ITERATE")
    require(update or iterate, "invalid final disposition")
    keys = ["verdict", "source_check"]
    if update:
        keys += ["bounded_update", "unchanged"]
    if iterate:
        keys += ["next_phase", "open_question"]
    fields(p, keys)
    finding = accepted["reflection"]["finding"]
    if update:
        require(finding in FINDINGS["VALID"] and finding != "AMBIGUOUS",
                "no warranted belief update")
    if iterate:
        require(p["next_phase"] in ("identify", "question", "hypothesize", "investigation"),
                "invalid iteration target")
        require(finding not in ("AMBIGUOUS", "PRACTICALLY_NULL")
                or accepted["plan"]["prior_nulls"] < 2, "three null or ambiguous results")


def validate(phase, p, accepted):
    require(isinstance(p, dict), "expected one JSON object")
    if phase == "identify":
        identify(p)
    elif phase == "notice":
        notice(accepted["identify"], p)
    elif phase == "gate":
        fields(p, ("delete", "simplify", "accelerate"))
    elif phase == "question":
        fields(p, ("decision", "question", "scope", "answer_a", "answer_b", "known_gaps"),
               ("evidence",))
        distinct(p["answer_a"], p["answer_b"])
        evidence(p["evidence"])
        anchors = accepted["notice"]["verified_instances"]
        require(any(all(i[k] == anchor[k] for k in i) for i in p["evidence"] for anchor in anchors),
                "question must cite a confirmed observation")
    elif phase in ("hypothesize", "observation", "integrate") and p.get("verdict") in (
            "RETURN_TO_MAKER", "DISMISS"):
        fields(p, ("verdict", "source_check", "disposition_reason"))
    elif phase == "hypothesize":
        fields(p, ("verdict", "source_check", "hypothesis", "rival", "prediction",
                   "rival_prediction", "falsifier"))
        require(p["verdict"] == "PASS_TO_INVESTIGATION", "invalid hypothesis verdict")
        distinct(p["hypothesis"], p["rival"])
        distinct(p["prediction"], p["rival_prediction"])
    elif phase == "plan":
        plan(p, accepted)
    elif phase == "plan-check":
        fields(p, ("review", "source_check"))
        require(p["review"] in ("CLEAR", "HOLD"), "invalid plan review")
    elif phase == "investigation":
        fields(p, ("execution", "deviations"), ("evidence",))
        require(p["execution"] in ("COMPLETE", "INVALID", "NOT_RUN"), "invalid execution")
        if "investigation" in accepted:
            require(p["execution"] == accepted["investigation"]["execution"],
                    "documentation return cannot replace the original execution")
        evidence(p["evidence"])
        p["plan"] = accepted["plan"]
    elif phase == "observation":
        fields(p, ("verdict", "source_check", "status", "observed", "denominator",
                   "comparison", "limits", "official_verdict"), ("evidence",))
        require(p["verdict"] == "PASS_TO_REFLECTION", "invalid observation verdict")
        evidence(p["evidence"])
        require(p["status"] in FINDINGS, "invalid test status")
        execution = accepted["investigation"]["execution"]
        require(execution == "COMPLETE" or p["status"] == execution,
                "cannot upgrade an invalid or missing test")
        if p["status"] != "VALID":
            require(p["official_verdict"] == "none", "broken or missing test supplies no verdict")
    elif phase == "reflection":
        fields(p, ("finding", "basis", "limits", "proposed_update", "dependencies",
                   "next_prediction"))
        obs = accepted["observation"]
        require(p["finding"] in FINDINGS[obs["status"]], "finding incompatible with test status")
        if p["finding"] in ("INVALID", "NOT_RUN", "AMBIGUOUS"):
            require(p["proposed_update"] == "none", "unsupported belief change")
        p["plan"] = accepted["plan"]
        p["official_verdict"] = obs["official_verdict"]
        p["evidence"] = obs["evidence"]
    elif phase == "integrate":
        integrate(p, accepted)


def record(case, phase, raw, *, review_plan=False):
    require(not review_plan or phase == "plan", "select plan review when recording the plan")
    case.mkdir(mode=0o700, parents=True, exist_ok=True)
    expected, target, attempt, accepted = next_step(case)
    if phase == "close":
        require(attempt == 2 and expected in {pair[0] for pair in PAIRS},
                "no outstanding Maker return")
        with (case / "closed.txt").open("x", encoding="utf-8") as f:
            f.write(f"DISMISS — No correction supplied on return to {expected}.\n")
        return

    require(phase == expected, f"expected {expected}")
    packet = json.loads(raw, object_pairs_hook=unique_keys)
    validate(phase, packet, accepted)
    if phase == "plan":
        packet["review_requested"] = review_plan
    if attempt == 2 and packet.get("verdict") == "RETURN_TO_MAKER":
        packet["verdict"] = "DISMISS"
        packet["disposition_reason"] = "Return already used. " + packet["disposition_reason"]
    if phase == "notice":
        packet["effort_record"] = dict.fromkeys(packet["effort_record"], attempt)
    output = json.dumps(packet, indent=2)
    with target.open("x", encoding="utf-8") as f:
        f.write(output + "\n")
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("phase", choices=PHASES)
    parser.add_argument("--review-plan", action="store_true",
                        help="require an independent plan check before accepting execution")
    args = parser.parse_args()
    try:
        raw = None if args.phase == "close" else sys.stdin.buffer.read()
        output = record(args.case, args.phase, raw, review_plan=args.review_plan)
        if output is not None:
            print(output)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
