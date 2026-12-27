"""Validate one JSON packet on stdin and record it in a private candidate directory."""

import argparse
import json
import re
import sys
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


def notice(a, b, attempt):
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
    elif attempt == 2 and b["verdict"] == "RETURN_TO_MAKER":
        b["verdict"] = "DISMISS"
        b["disposition_reason"] = "Return already used. " + b["disposition_reason"]
    b["effort_record"] = dict.fromkeys(turns, attempt)


def record(case, phase, raw):
    """One directory per candidate, retained across retries and label changes."""
    case.mkdir(mode=0o700, parents=True, exist_ok=True)
    previous = case / "B1.json"
    closed = case / "closed.txt"
    require(not closed.exists(), "candidate closed")
    attempt = 1
    if previous.exists():
        require(json.loads(previous.read_text(encoding="utf-8"))["verdict"] == "RETURN_TO_MAKER"
                and not (case / "B2.json").exists(), "candidate closed")
        attempt = 2

    submission = case / f"A{attempt}.json"
    if phase == "close":
        require(attempt == 2 and not submission.exists(), "no outstanding Maker return")
        # No second Checker ran. Keep this closure separate from the actual verdict.
        with closed.open("x", encoding="utf-8") as f:
            f.write("DISMISS — No second distinct event supplied on return.\n")
        return

    packet = json.loads(raw, object_pairs_hook=unique_keys)
    if phase == "identify":
        identify(packet)
        target = submission
    else:
        a = json.loads(submission.read_text(encoding="utf-8"))
        notice(a, packet, attempt)
        target = case / f"B{attempt}.json"
    output = json.dumps(packet, indent=2)
    with target.open("x", encoding="utf-8") as f:
        f.write(output + "\n")
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("phase", choices=("identify", "notice", "close"))
    args = parser.parse_args()
    try:
        raw = None if args.phase == "close" else sys.stdin.buffer.read()
        output = record(args.case, args.phase, raw)
        if output is not None:
            print(output)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
