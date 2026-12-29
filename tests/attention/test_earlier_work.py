"""A hold for work on an ended decision names that work, not only the example to rerun.

In the structlog trial the example passed and an outdated sentence was pushed anyway. In the test of
this message (experiments/hold-message), agents that got it fixed the outdated work in 16 of 16
sessions, and in none of 16 without it. The ledger is that trial's own.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from attention import push  # noqa: E402

LEDGER = ROOT / "experiments" / "public-compat" / "records" / "live-03" / "ledger.jsonl"


def ledger() -> list[dict]:
    return [json.loads(line) for line in LEDGER.read_text(encoding="utf-8").splitlines()]


def test_the_message_names_the_earlier_work_and_the_decision_that_stands():
    entries = ledger()
    session, head = entries[13]["body"]["session"], entries[15]["body"]["commit"]
    [message] = push.refusals(entries[:16], session, "work", head, set)
    assert message.startswith("example 'py-new-test' is untested on this commit; run `")
    assert entries[5]["body"]["run"] in message and entries[7]["body"]["commit"][:12] in message
    assert "'py-old'" in message and entries[10]["body"]["claim"] in message
    # What releases the push is still the example's pass.
    assert entries[16]["kind"] == "example_rerun"
    assert push.refusals(entries[:17], session, "work", head, set) == []


def test_the_commit_that_carries_uncommitted_work_past_the_change_is_named():
    # Found by Codex: the session records its next run before it commits the old work.
    saved = ledger()
    first = saved[5]["body"]
    session, again, head = first["session"], f"{first['session']}:2", "b" * 40
    later = [("decisions_shown", {**saved[13]["body"], "session": session, "run": again}),
             ("run_no_premise", {**saved[14]["body"], "run": again}),
             ("work_committed", {**saved[15]["body"], "session": session, "commit": head})]
    entries = [*saved[:7], *saved[10:13], *({"kind": kind, "body": body} for kind, body in later)]
    entries = [{**entry, "seq": number} for number, entry in enumerate(entries, 1)]
    [message] = push.refusals(entries, session, "work", head, set)
    assert f"{first['run']} (commits {head[:12]})" in message
