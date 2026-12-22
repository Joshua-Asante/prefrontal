"""Read only the existing 40 public histories. Compare display changes across two checkouts."""
import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

ARCHIVE = "e16a70219f6730c7243c938ab51facda655bbd4770a49059f34d589ff4528a46"
ROOT = Path(__file__).resolve().parents[2]
REPLAY = """
import json, sys
from datetime import datetime
from judgment import history
from judgment.__main__ import render
for case in json.load(sys.stdin):
    p = case["public"]
    rows = [dict(seq=i+1, body=e, kind=history.KIND) for i, e in enumerate(p["events"])]
    tasks, _ = history.replay(rows)
    view = history.view(tasks["desk"], rows, p["head"], datetime.fromisoformat(p["clock"]), p["latest"])
    print(json.dumps([p["name"], view, render(view)]))
"""


def replay(folder, raw):
    lines = subprocess.check_output([sys.executable, "-B", "-E", "-s", "-S", "-X", "utf8",
                                     "-c", REPLAY], cwd=folder, input=raw).splitlines()
    return [json.loads(line) for line in lines]


def check():
    raw = (ROOT.parent / "judgment-continuity-evidence/cases.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != ARCHIVE:
        raise ValueError("Different archive")
    old = ROOT.parent / "judgment-continuity"
    if subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=old).strip() != (
            b"524c7ed7d4aeef65d7c576b2743b3aa53e6dc50f"):
        raise ValueError("Different historical checkout")
    subprocess.run(["git", "diff", "--exit-code", "5750167", "--", "judgment"], cwd=old, check=True)
    counts, actions = Counter(), Counter()
    for before, after, case in zip(replay(old, raw), replay(ROOT, raw), json.loads(raw), strict=True):
        name, prior, plain = before
        current, display = after[1:]
        exhausted = prior["remaining"] == 0
        warned = "No new work may start." in plain
        if warned and not exhausted:
            raise ValueError(name)
        changed = {k for k in prior.keys() | current.keys()
                   if k not in prior or k not in current or prior[k] != current[k]}
        allowed = {"warnings", "reason", "trigger"} if warned and prior["action"] == "stop" else (
            {"warnings"} if warned else set())
        if name != after[0] or changed != allowed:
            raise ValueError((name, changed))
        if plain.replace("Last attempt opened —", "Last new attempt ID recorded —") != display and not warned:
            raise ValueError(name)
        item = current["attempts"][-1]
        if ("Last new attempt ID recorded — " + item["id"] + " · ") not in display or (
                "No new work may start" in display or warned != ("No new charged attempts" in display)):
            raise ValueError(name)
        counts["openings"] += 1
        counts["no_start"] += not any(e["type"] == "attempt" and e["id"] == item["id"]
                                       and e["scope"] == item["scope"] and e["outcome"] == "started"
                                       for e in case["public"]["events"])
        counts["exhausted"] += exhausted
        counts["reworded_warning"] += warned
        counts["prepaid_in_trigger"] += "prepaid" in current["trigger"]
        actions[prior["action"]] += 1
    if counts["openings"] != 40:
        raise ValueError(counts)
    print(dict(counts), dict(actions))


if __name__ == "__main__":
    check()
