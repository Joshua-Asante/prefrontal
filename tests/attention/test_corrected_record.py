"""An agent that recorded "relies on none" can correct it, so its fix is followed later.

In the hold message test all 16 agents that fixed outdated work had recorded ``run_no_premise``
first, tried to correct it with ``setup`` and were refused. These are their own ledgers: the
correction is put where the agent tried it, and then the decision changes once more.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from attention import push  # noqa: E402

RECORDS = ROOT / "experiments" / "hold-message" / "records"




def fixing_ledgers() -> list[list[dict]]:
    """The ledgers of the sessions that made a second commit, the fix, before their push."""
    found = []
    for path in sorted(RECORDS.glob("live-*/ledger.jsonl")):
        entries = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        kinds = [entry["kind"] for entry in entries]
        if "run_no_premise" in kinds:
            if kinds[kinds.index("run_no_premise"):].count("work_committed") == 2:
                found.append(entries)
    return found


def numbered(*parts: list[dict]) -> list[dict]:
    return [{**entry, "seq": seq} for seq, entry in enumerate(sum(parts, []), 1)]


def new_decision(entries: list[dict]) -> str:
    return next(e["body"]["successor"] for e in entries if e["kind"] == "belief_superseded")


def after_the_next_change(entries: list[dict]) -> str:
    """What a third session hears when it pushes the same commit after the decision has ended."""
    new = new_decision(entries)
    head = entries[-1]["body"]["commit"]
    proposed = next(e["body"] for e in entries if e["body"].get("id") == new)
    shown = [e["body"]["decisions"] for e in entries if e["kind"] == "decisions_shown"][-1]
    standing = [name for name in shown if name != new] + ["next"]
    later = [
        ("belief_proposed", {**proposed, "id": "next", "claim": "It changed again."}),
        ("belief_superseded", {"id": new, "successor": "next", "by": "operator",
                               "simulated": False}),
        ("decisions_shown", {"run": "third:1", "session": "third", "branch": "work",
                             "commit": head, "decisions": standing}),
        ("run_no_premise", {"run": "third:1", "commit": head, "reason": "r", "by": "claude"})]
    more = [{"kind": kind, "body": body} for kind, body in later]
    return "; ".join(push.refusals(numbered(entries, more), "third", "work", head, set))


def test_the_sixteen_fixes_are_followed_once_the_agent_corrects_its_record():
    ledgers = fixing_ledgers()
    assert len(ledgers) == 16
    for entries in ledgers:
        assert [entry["kind"] for entry in entries[-2:]] == ["run_dispatched", "push_checked"]
        run, head = entries[-1]["body"]["run"], entries[-1]["body"]["commit"]
        new = new_decision(entries)
        correction = {"kind": "run_setup", "body": {
            "run": run, "premises": [new], "commit": head, "by": "claude"}}
        assert run not in after_the_next_change(entries)  # the gap, as it was left
        for at in (-2, len(entries)):  # before the push, as the agents tried, and after it
            corrected = numbered(entries[:at], [correction], entries[at:])
            message = after_the_next_change(corrected)
            assert f"holds work by {run} that relied on {new!r}" in message
