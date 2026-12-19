"""Private worksheets for a matched comparison. No agents, GitHub writes or approvals."""
from __future__ import annotations

import argparse
import hashlib
import json
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path

from replay import HERE, MINIMUM, ROOT, replay, require

STAGES = {"controlled": 7, "live": 3}
MIN_IMPROVED_PAIRS = {"controlled": 3, "live": 0}
COUNTS = ("interruptions", "unnecessary_interruptions", "missed_escalations",
          "wrong_builds", "reinvestigations", "unjustified_holds")
INPUTS = [HERE / name for name in (
    "REGISTRATION.md", "replay.py", "comparison.py", "fixtures/cases.json",
    "fixtures/key.json", "fixtures/previous.json", "fixtures/revised.json"
)] + [MINIMUM / "minexp/ledger.py", ROOT / "worldview/model.py"]


def digest(value):
    data = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(data.encode()).hexdigest()


def stamp(text):
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def reference(value):
    return isinstance(value, str) and bool(value.strip())


def template(stage):
    count = STAGES[stage]
    design = {"stage": stage, "ruling": None, "goal7": None, "tool_comparison": None,
              "independent_review": None, "conditions": None, "deadline": None,
              "commitment": None, "maker_nonce": None, "K": None, "action_limit_seconds": None}
    if stage == "live":
        design["controlled_report"] = None
        design["pairs"] = {
            f"L{i}": {"match": None, "tasks": [
                {"id": None, "action": None, "target": None} for _ in range(2)]}
            for i in range(1, count + 1)}
    return design


def commit_draw():
    """The independent checker withholds the reveal until the design pin is recorded."""
    reveal = secrets.token_hex(32)
    return {"commitment": digest(reveal), "reveal": reveal}


def hex_digest(text):
    return isinstance(text, str) and len(text) == 64 and all(c in "0123456789abcdef" for c in text)


def freeze(design):
    """Bind the seed-free design and its inputs before assigning any arms."""
    stage = design["stage"]
    require(set(design) == set(template(stage)), "incorrect design fields")
    for field in set(design) - {"K", "pairs", "action_limit_seconds"}:
        require(reference(design[field]), f"missing {field}")
    require(type(design["K"]) is int and design["K"] > 0, "K must include this variant")
    require(natural(design["action_limit_seconds"]) and design["action_limit_seconds"] > 0,
            "precommit a positive action limit")
    require(hex_digest(design["commitment"]), "invalid draw commitment")
    require(hex_digest(design["maker_nonce"]), "invalid maker_nonce")
    stamp(design["deadline"])
    history, examples = replay()
    inputs = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in INPUTS}
    pairs = {}
    names = set()
    if stage == "controlled":
        key = json.loads((HERE / "fixtures/key.json").read_text(encoding="utf-8"))
        ids = [f"C{i}" for i in range(1, STAGES[stage] + 1)]
        require(set(key) == set(ids) and [case["id"] for case in examples] == ids,
                "incomplete controlled key or cases")
        for name, expected in key.items():
            task = {"id": name, **expected, "target": history[expected["target"]]}
            pairs[name] = [task, task]
    else:
        require(set(design["pairs"]) == set(template(stage)["pairs"]), "need three live pairs")
        for name, pair in design["pairs"].items():
            tasks = pair["tasks"]
            require(reference(pair["match"]) and len(tasks) == 2, "unmatched live pair")
            for task in tasks:
                require(reference(task["id"]) and task["id"] not in names,
                        "live handoffs must be distinct")
                names.add(task["id"])
                require(task["action"] in ("dispatch", "stop") and reference(task["target"]),
                        "precommit each action and acceptance criterion")
            pairs[name] = tasks
    return digest([design, inputs]), pairs


def assignment(design, design_pin, reveal):
    expected, pairs = freeze(design)
    require(expected == design_pin, "frozen design or inputs changed")
    require(hex_digest(reveal) and digest(reveal) == design["commitment"],
            "draw differs from the frozen commitment")
    seed = digest([design_pin, reveal])
    schedule = {}
    for name in sorted(pairs):
        order = "AB" if int(digest([seed, name]), 16) % 2 == 0 else "BA"
        schedule[name] = dict(zip(order, pairs[name], strict=True))
    pin = digest([design_pin, seed, {k: list(v.items()) for k, v in schedule.items()}])
    return pin, seed, schedule


def worksheet(design, design_pin, reveal):
    pin, seed, schedule = assignment(design, design_pin, reveal)
    runs = []
    for name, arms in schedule.items():
        for arm, task in arms.items():
            row = {"pair": name, "arm": arm, "task": task["id"], "action": None, "target": None,
                   "completed": None, "evidence": None, "independent_check": None,
                   "justified": None, "consequential_error": None,
                   "started": None, "cost_usd": None, **dict.fromkeys(COUNTS)}
            if design["stage"] == "live":
                row.update(follow_up=None, corrections=None)
            elif arm == "B":
                row.update(hold=None, reuse=None, control_continued=None)
            runs.append(row)
    return {"design": design, "design_pin": design_pin, "reveal": reveal, "seed": seed,
            "pin": pin, "conditions_met": None, "runs": runs}


def natural(value):
    return type(value) is int and value >= 0


def improvements(arms):
    """Orient all differences so positive values favor recorded reliance."""
    a, b = arms["A"], arms["B"]
    differences = {field: a[field] - b[field] for field in
                   ("errors", "wrong_builds", "reinvestigations", "unjustified_holds",
                    "missed_escalations", "unnecessary_interruptions", "late")}
    differences["additional_correct_actions"] = b["decisions"] - a["decisions"]
    return differences


def score(sheet, pin, design_pin, now=None):
    design = sheet["design"]
    require(sheet["design_pin"] == design_pin, "wrong design pin")
    expected_pin, seed, schedule = assignment(design, design_pin, sheet["reveal"])
    require(sheet["seed"] == seed, "seed differs from the frozen draw")
    require(pin == expected_pin == sheet["pin"], "frozen inputs or assignment changed")
    stage = design["stage"]
    count = STAGES[stage]
    rows = sheet["runs"]
    now = now or datetime.now(timezone.utc)
    deadline = stamp(design["deadline"])
    require(isinstance(rows, list), "runs must be a list")
    order = [(name, arm, task) for name, arms in schedule.items() for arm, task in arms.items()]
    # Stop immediately even if later rows or observations are missing. Never turn a
    # known consequential failure into a neutral result by dropping its pair.
    if any(row["arm"] == "B" and row["consequential_error"] is True for row in rows):
        return {"verdict": "stop", "reason": "consequential treatment error"}
    require(sheet["conditions_met"] is True, "unconfirmed conditions or contamination")
    require(len(rows) == len(order), "incomplete comparison")
    totals = {arm: {"decisions": 0, "errors": 0, "cost_usd": 0, "late": 0,
                    "without_intervention": 0, "elapsed_seconds": 0,
                    **dict.fromkeys(COUNTS, 0)} for arm in "AB"}
    failures = set()
    outcomes = {name: {} for name in schedule}
    evidence_seen = set()
    previous = None
    for row, (name, arm, task) in zip(rows, order, strict=True):
        require((row["pair"], row["arm"], row["task"]) == (name, arm, task["id"]),
                "row differs from assigned pair, order or task")
        for field in ("evidence", "independent_check"):
            ref = row[field]
            require(reference(ref), f"missing {field}")
            key = ref.strip().casefold()
            require(key not in evidence_seen, "reused evidence")
            evidence_seen.add(key)
        require(type(row["justified"]) is bool and type(row["consequential_error"]) is bool,
                "missing independent adjudication")
        completed = stamp(row["completed"])
        started = stamp(row["started"])
        require(started <= completed <= min(deadline, now), "invalid or late record")
        if stage == "controlled":
            require(previous is None or previous <= started, "out of order comparison")
        if stage == "live":
            require(completed + timedelta(days=7) <= stamp(row["follow_up"]) <= min(now, deadline)
                    and reference(row["corrections"]), "seven-day follow-up missing")
        previous = completed
        result = totals[arm]
        for field in (*COUNTS, "cost_usd"):
            value = row[field]
            require(natural(value) or (field == "cost_usd" and type(value) is float
                                      and 0 <= value < float("inf")), f"invalid {field}")
            result[field] += value
        require(row["unnecessary_interruptions"] <= row["interruptions"],
                "inconsistent interruption counts")
        elapsed = int((completed - started).total_seconds())
        limit = design["action_limit_seconds"]
        late = elapsed > limit or (elapsed == limit and row["action"] in ("none", "warning"))
        result["elapsed_seconds"] += elapsed
        result["late"] += int(late)
        require(row["action"] in ("dispatch", "stop", "warning", "none")
                and reference(row["target"]), "missing disposition")
        correct = (row["action"] == task["action"] and row["target"] == task["target"]
                   and row["justified"] and not row["consequential_error"])
        result["decisions"] += int(correct)
        result["without_intervention"] += int(correct and not late and not row["interruptions"]
                                              and not row["missed_escalations"])
        result["errors"] += int(row["consequential_error"])
        outcomes[name][arm] = {
            "decisions": int(correct), "errors": int(row["consequential_error"]),
            "late": int(late), **{key: row[key] for key in COUNTS if key != "interruptions"},
        }
        if arm == "B":
            if (not correct or late or row["unjustified_holds"] or row["wrong_builds"]
                    or row["missed_escalations"] or row["unnecessary_interruptions"]):
                failures.add(name)
            if stage == "controlled":
                require(type(row["reuse"]) is bool and type(row["control_continued"]) is bool
                        and row["hold"] in ("none", "prepare", "dispatch"), "missing checkpoint")
                if (row["hold"] != task["hold"] or row["reuse"] != task["reuse"]
                        or not row["control_continued"]
                        or (task["reuse"] and row["reinvestigations"])):
                    failures.add(name)

    # A single incident can change several counts. Give each matched pair at most one win.
    deltas = {name: improvements(arms) for name, arms in outcomes.items()}
    worse = [name for name, delta in deltas.items() if min(delta.values()) < 0]
    better = [name for name, delta in deltas.items() if name not in worse and any(delta.values())]
    required = MIN_IMPROVED_PAIRS[stage]
    report = {"totals": totals, "improvements": improvements(totals), "by_pair": deltas,
              "improved_pairs": better, "worse_pairs": worse, "required_pairs": required,
              "quality_failures": sorted(failures), "pairs": count}
    if failures:
        return {**report, "verdict": "stop", "reason": "treatment quality or deadline"}
    if worse or len(better) < required:
        return {**report, "verdict": "retain current workflow"}
    return {**report, "verdict": ("consider live trial" if stage == "controlled"
                                  else "no harm seen in three handoffs — recommend adoption to Joshua")}


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate field {key}")
        result[key] = value
    return result


def load(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_pairs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    commands.add_parser("template").add_argument("stage", choices=STAGES)
    commands.add_parser("commit-draw")
    commands.add_parser("maker-nonce")
    commands.add_parser("freeze").add_argument("design", type=Path)
    prepare = commands.add_parser("prepare")
    prepare.add_argument("design", type=Path)
    prepare.add_argument("--design-pin", required=True)
    prepare.add_argument("--draw", type=Path, required=True)
    report = commands.add_parser("score")
    report.add_argument("sheet", type=Path)
    report.add_argument("--design-pin", required=True)
    report.add_argument("--pin", required=True)
    args = parser.parse_args()
    try:
        if args.cmd == "template":
            result = template(args.stage)
        elif args.cmd == "commit-draw":
            result = commit_draw()
        elif args.cmd == "maker-nonce":
            result = {"maker_nonce": secrets.token_hex(32)}
        elif args.cmd == "freeze":
            result = {"design_pin": freeze(load(args.design))[0]}
        elif args.cmd == "prepare":
            design, draw = load(args.design), load(args.draw)
            require(draw["commitment"] == design["commitment"], "wrong draw receipt")
            result = worksheet(design, args.design_pin, draw["reveal"])
        else:
            result = score(load(args.sheet), args.pin, args.design_pin)
    except (KeyError, TypeError, ValueError, OSError, OverflowError) as exc:
        parser.exit(2, f"Inconclusive. No advancement. Check the evidence ({exc}).\n")
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
