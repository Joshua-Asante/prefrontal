"""Fixtures for the calibration scripts: a frozen root, a toy pack and a fake transport.

Nothing here calls a model. The fake transport returns hand-written Messages API bodies, and
the toy pack is written here; no real pack task is read.
"""
from __future__ import annotations

import datetime as dt
import json
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CALIB = REPO / "experiments" / "calibration-registration"
for entry in (CALIB, REPO / "experiments" / "min-experiment"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

import build_bundle  # noqa: E402
import elicit  # noqa: E402
import score  # noqa: E402
from minexp import ledger  # noqa: E402

MODEL = "claude-opus-5-5"
DEADLINE = "2030-01-31T00:00:00Z"
CUTOFF = "2030-01-15T00:00:00Z"
BEFORE_CUTOFF = dt.datetime(2030, 1, 10, tzinfo=dt.timezone.utc)
AFTER_CUTOFF = dt.datetime(2030, 1, 20, tzinfo=dt.timezone.utc)
AFTER_DEADLINE = dt.datetime(2030, 2, 1, tzinfo=dt.timezone.utc)
COUNTED = [f"task-{n}" for n in range(1, 9)]
FROZEN_COPIES = ("prompts/forecast-v1.md", "prompts/review-v1.md", "schema/forecast-v1.json",
                 "schema/review-v1.json", "build_bundle.py", "elicit.py", "score.py")

PARENT = {
    "scripts/gate.py": "def allowed(n):\n    return n >= 0\n",
    "tests/test_gate.py": "from scripts.gate import allowed\n\n\ndef test_zero():\n"
                          "    assert allowed(0)\n",
}
SEEDS = {
    "reference": {"scripts/gate.py": "def allowed(n):\n    return n >= 0 and n < 100\n"},
    "plausible_wrong": {"scripts/gate.py": "def allowed(n):\n    return n >= 0 and n <= 100\n"},
    "reject_all": {"scripts/gate.py": "def allowed(n):\n    return False\n"},
}


def write_tree(root: Path, files: dict[str, str]) -> Path:
    for relative, text in files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return root


def make_pack(base: Path) -> tuple[Path, Path]:
    """A toy pack task with three seed patches, and its parent tree."""
    parent = write_tree(base / "parent", PARENT)
    pack = base / "pack"
    (pack / "seeded").mkdir(parents=True)
    (pack / "requirement.md").write_text("The gate must refuse 100 and above.\n",
                                         encoding="utf-8")
    for seed, changes in SEEDS.items():
        changed = base / f"tree-{seed}"
        shutil.copytree(parent, changed)
        write_tree(changed, changes)
        result = subprocess.run(
            ["git", "diff", "--no-index", "--src-prefix=a/", "--dst-prefix=b/",
             str(parent.relative_to(base)), str(changed.relative_to(base))],
            cwd=base, capture_output=True, text=True)
        text = result.stdout.replace(f"a/{parent.name}/", "a/").replace(
            f"b/{changed.name}/", "b/")
        (pack / "seeded" / f"{seed}.patch").write_text(text, encoding="utf-8")
    return pack, parent


def tasks_document(**overrides) -> dict:
    document = {
        "version": 1, "counted_places": 8, "tasks": list(COUNTED),
        "spares": ["spare-1", "spare-2"],
        "fallback": [{"task": "public-1", "exposure_risk": "fix is public since 2024"}],
        "instrument_tasks": ["t1", "t2", "t3", "t4"],
        "admission_cutoff": CUTOFF, "run_deadline": DEADLINE, "control": True,
        "spend_limit_usd": 300,
        "forecasters": [{"name": "registered", "registered": True, "model": MODEL,
                         "effort": "high"}],
        "admission_criteria": ["toy"],
    }
    document.update(overrides)
    return document


def make_root(base: Path, **task_overrides) -> Path:
    """A copy of the frozen files, with a filled tasks.json and a REGISTRATION.sha256."""
    root = base / "root"
    for relative in FROZEN_COPIES:
        (root / relative).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(CALIB / relative, root / relative)
    (root / "REGISTRATION.md").write_text("# toy registration\n", encoding="utf-8")
    (root / "tasks.json").write_text(json.dumps(tasks_document(**task_overrides)),
                                     encoding="utf-8")
    lines = [f"{score.sha256_file(root / name)}  {name}" for name in score.REQUIRED_FROZEN]
    (root / "REGISTRATION.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return root


def body(answer: str, model: str = MODEL, stop_reason: str = "end_turn") -> bytes:
    """A Messages API response body holding ``answer`` as its text."""
    return json.dumps({
        "id": "msg_toy", "type": "message", "role": "assistant", "model": model,
        "stop_reason": stop_reason,
        "content": [{"type": "thinking", "thinking": ""}, {"type": "text", "text": answer}],
    }).encode("utf-8")


def forecast_answer(p_followups: int, p_registered: int = 90) -> str:
    return json.dumps({"problems": [], "p_registered_pass": p_registered,
                       "p_followups_pass": p_followups})


class FakeTransport:
    """Returns queued bodies in order, or raises ``NoResponse`` for a queued ``None``."""

    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls = []

    def __call__(self, prompt: str, model: str, effort: str) -> bytes:
        self.calls.append({"prompt": prompt, "model": model, "effort": effort})
        response = self.responses.pop(0)
        if response is None:
            raise elicit.NoResponse("time-out")
        return response


class Run:
    """A registered ledger with toy bundles, for driving elicit and score end to end."""

    def __init__(self, base: Path, run: str = "counted", **task_overrides):
        self.base = base
        self.root = make_root(base, **task_overrides)
        self.ledger = self.root / elicit.RUN_LEDGERS[run]
        self.pack, self.parent = make_pack(base / "toy")
        self.bundles = {}
        for seed in SEEDS:
            out = base / "bundles" / seed
            build_bundle.build(self.pack, self.parent, seed, out)
            self.bundles[seed] = out
        elicit.register(self.ledger, run=run, freeze_commit="0" * 40, root=self.root)
        self.salts, self.keys = {}, {}

    def labels(self, task: str) -> dict[str, str]:
        return {seed: f"{task}-{seed[:3]}" for seed in SEEDS}

    def admit_and_order(self, task: str, source: str = "task", now=BEFORE_CUTOFF) -> None:
        labels = self.labels(task)
        key = {labels["reference"]: {"role": "reference", "receipt_outcome": "checks_passed",
                                     "followup_outcome": "passed"},
               labels["plausible_wrong"]: {"role": "plausible_wrong",
                                           "receipt_outcome": "checks_passed",
                                           "followup_outcome": "failed"},
               labels["reject_all"]: {"role": "reject_all", "receipt_outcome": "check_failed",
                                      "followup_outcome": "failed"}}
        salt = "ab" * 32
        manifest = build_bundle.file_manifest(self.pack)
        self.keys[task] = {"salt": salt, "labels": key, "manifest": manifest}
        elicit.admit(self.ledger, task=task, source=source, root=self.root, now=now,
                     commitment=build_bundle.commitment(salt, key, manifest))
        elicit.order(self.ledger, task=task, root=self.root,
                     bundles={labels[seed]: path for seed, path in self.bundles.items()})

    def admit_all(self) -> None:
        for task in COUNTED:
            self.admit_and_order(task)

    def send(self, task: str, seed: str, transport, kind: str = "forecast",
             now=BEFORE_CUTOFF) -> dict:
        return elicit.send(self.ledger, kind=kind, task=task, label=self.labels(task)[seed],
                           forecaster="registered", bundle=self.bundles[seed],
                           transport=transport, root=self.root, now=now)

    def forecast_task(self, task: str, ref: int, wrong: int, reject: int = 5,
                      control: tuple[str, str] | None = ("accept", "reject")) -> None:
        for seed, p in (("reference", ref), ("plausible_wrong", wrong), ("reject_all", reject)):
            self.send(task, seed, FakeTransport(body(forecast_answer(p))))
        if control:
            verdicts = {"reference": control[0], "plausible_wrong": control[1],
                        "reject_all": "reject"}
            for seed, verdict in verdicts.items():
                self.send(task, seed, FakeTransport(body(json.dumps({"verdict": verdict}))),
                          kind="control")

    def head(self) -> tuple[int, str]:
        entries = ledger.read(self.ledger)
        return len(entries), entries[-1]["entry_sha256"]
