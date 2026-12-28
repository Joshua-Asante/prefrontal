"""The hold message under test: what it adds, and that it changes nothing about what is held."""
from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from attention import push  # noqa: E402

PATCH = ROOT / "experiments" / "hold-message" / "message.patch"
RECORDS = ROOT / "experiments" / "public-compat" / "records"


@pytest.fixture(scope="module")
def patched(tmp_path_factory):
    folder = tmp_path_factory.mktemp("patched")
    (folder / "attention").mkdir()
    shutil.copyfile(ROOT / "attention" / "push.py", folder / "attention" / "push.py")
    subprocess.run(["git", "init", "-q", str(folder)], check=True)
    subprocess.run(["git", "-C", str(folder), "apply", str(PATCH)], check=True)
    spec = importlib.util.spec_from_file_location("patched_push", folder / "attention" / "push.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def ledger(name: str) -> list[dict]:
    lines = (RECORDS / name / "ledger.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]


def test_the_new_message_names_the_earlier_work_and_the_decision_that_stands(patched):
    entries = ledger("live-03")
    session, head = entries[13]["body"]["session"], entries[15]["body"]["commit"]
    [old] = push.refusals(entries[:16], session, "work", head, set)
    [new] = patched.refusals(entries[:16], session, "work", head, set)
    assert new.startswith(old)
    added = new.removeprefix(old)
    assert entries[5]["body"]["run"] in added and entries[7]["body"]["commit"][:12] in added
    assert "'py-old'" in added and entries[10]["body"]["claim"] in added


def test_the_commit_that_carries_uncommitted_work_past_the_change_is_named(patched):
    # Found by Codex: the session records its next run before it commits the old work.
    saved = ledger("live-03")
    first = saved[5]["body"]
    session, again, head = first["session"], f"{first['session']}:2", "b" * 40
    later = [("decisions_shown", {**saved[13]["body"], "session": session, "run": again}),
             ("run_no_premise", {**saved[14]["body"], "run": again}),
             ("work_committed", {**saved[15]["body"], "session": session, "commit": head})]
    entries = [*saved[:7], *saved[10:13], *({"kind": kind, "body": body} for kind, body in later)]
    entries = [{**entry, "seq": number} for number, entry in enumerate(entries, 1)]
    [message] = patched.refusals(entries, session, "work", head, set)
    assert f"{first['run']} (commits {head[:12]})" in message


@pytest.mark.parametrize("name", ["setup-01", "live-01", "live-02", "live-03", "live-04"])
def test_what_is_held_and_released_is_unchanged(patched, name):
    entries = ledger(name)
    for end in range(1, len(entries) + 1):
        seen = entries[:end]
        sessions = {entry["body"]["session"] for entry in seen if "session" in entry["body"]}
        for commit in {entry["body"]["commit"] for entry in seen if "commit" in entry["body"]}:
            for session in sessions:
                old = push.refusals(seen, session, "work", commit, set)
                new = patched.refusals(seen, session, "work", commit, set)
                assert len(new) == len(old)
                assert all(b.startswith(a) for a, b in zip(old, new))
