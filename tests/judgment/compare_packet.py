"""Optional offline comparison with the separate December 21 diagnostic packet."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import subprocess
import sys
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from judgment import judge  # noqa: E402

HASHES = {
    "receipts.json": "de85449fd4bbba8e4458efe4f6b8a2b8d86cef28297f3c8c5a87659f0f1a8db0",
    "cases.tsv": "f9b02ca771be89e64f592f18a51e83b00813f5042bb757cf2c2c96344acf4466",
    "horizons.csv": "b4ee909f02bce041f9714ab681dd5dfea2df33c9a636f017856fe3ad2f427ee8",
}


def read(directory: Path, name: str) -> str:
    data = (directory / name).read_bytes()
    if hashlib.sha256(data).hexdigest() != HASHES[name]:
        raise ValueError(f"unexpected diagnostic input: {name}")
    return data.decode("utf-8-sig")


def conditions():
    """Encode the additional facts separately. Only these facts and a receipt enter the CLI."""
    proof = {"revision": "a" * 40, "environment": "awake", "representative": True,
             "outcome": "passed", "ref": "actual-route"}

    def require(critical, evidence):
        return {"requirements": [{"name": "route health", "environment": "awake",
                                  "critical": critical, "evidence": evidence}]}

    def count(n):
        return {"batch": {"rule": "count", "usable": n, "remaining": 2, "needed": 5}}

    def candidate(origin, kind="source"):
        return {"candidate": {"kind": kind, "origin": origin}, "seen_origins": ["existing"]}

    def release(hour):
        return {"as_of": f"2026-12-21T{hour}:00:00Z",
                "quiet": {"until": "2026-12-21T13:00:00Z", "poll_owed": False}}

    return [
        ({"decision": "settled", "owed": ["complete dated record"]}, {"decision": "settled"}),
        (count(3), count(2)),
        (require(True, None), require(False, None)),
        (require(True, dict(proof, outcome="failed")), require(True, proof)),
        (require(True, dict(proof, environment="sleep")), require(True, proof)),
        (candidate("existing"), candidate("different")),
        (release(13), release(12)),
        ({"budget": {"limit": 2, "used": 2}}, {"budget": {"limit": 2, "used": 1}}),
        ({"stop": True}, {"stop": False}),
        (candidate("different", "cohort"), candidate("existing", "cohort")),
    ]


def evaluate(facts):
    def call(*flags):
        return subprocess.run(
            [sys.executable, "-B", "-m", "judgment", "judge", "--input", "-", *flags],
            cwd=ROOT, input=json.dumps(facts), capture_output=True, check=True,
            encoding="utf-8",
        ).stdout

    report = json.loads(call("--json"))
    plain = call()
    assert report == judge(facts)
    assert all(report[key] in plain for key in ("scope", "action", "reason", "trigger"))
    assert all(item in plain for item in report["missing"] + report["methods"])
    return report["action"]


def pairs(directory: Path):
    fixtures = json.loads(read(directory, "receipts.json"))["paired"]
    outputs = {}
    for fixture, pair in zip(fixtures, conditions(), strict=True):
        identity = fixture["pair"]
        # Neutralize historical run, example and premise names in the common receipt.
        receipt = json.loads(json.dumps(fixture["receipt"]).replace(identity, "premise"))
        common = {"schema": 1, "scope": "session", "goal": "Evaluate the proposal",
                  "step": "Consider another step", "revision": receipt["commit"],
                  "authorized": True, "decision": "open", "receipt": receipt, "owed": []}
        assert identity not in json.dumps(common)
        outputs[identity] = [evaluate({**common, **side}) for side in pair]
    labels = list(csv.DictReader(read(directory, "cases.tsv").splitlines(), delimiter="\t"))
    assert len(labels) == 20 and len(outputs) == 10
    for identity, actual in outputs.items():
        expected = [row["response"] for row in labels if row["pair"] == identity]
        print(identity, "expected", *expected, "observed", *actual)
        assert expected == actual


def horizons(directory: Path):
    rows = list(csv.DictReader(read(directory, "horizons.csv").splitlines()))
    baseline = json.loads((ROOT / "judgment/examples/matrix.json").read_text(encoding="utf-8"))
    baseline.update(decision="open", owed=[])
    total = 0
    for row in rows:
        n, k = int(row["tries"]), int(row["needed"])
        total += 2 ** n
        steps = 0
        for end in range(n + 1):
            for bits in product((0, 1), repeat=end):
                batch = {"rule": "count", "usable": sum(bits), "needed": k, "remaining": n - end}
                if judge({**baseline, "batch": batch})["action"] == "proceed":
                    steps += 2 ** (n - end)
        assert steps == int(row["batch_steps"]), row
    assert (len(rows), total) == (55, 18434)
    print(f"Matched {len(rows)} horizon totals across {total} histories.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet", type=Path, help="handoff folder containing START-HERE.md")
    folder = parser.parse_args().packet / "stress-test"
    pairs(folder)
    horizons(folder)
