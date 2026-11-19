"""The committed run ledger still verifies: every hash, the chain, and the head anchor."""
from __future__ import annotations

from pathlib import Path

from minexp import ledger

RUN_LEDGER = Path(__file__).resolve().parents[2] / "experiments/min-experiment/run/ledger.jsonl"


def test_committed_run_ledger_verifies():
    entries = ledger.read(RUN_LEDGER)   # raises LedgerError on any broken hash, link or anchor
    assert entries, "the committed ledger is empty or missing"
    assert [entry["seq"] for entry in entries] == list(range(1, len(entries) + 1))


def test_operator_entries_carry_the_operators_words():
    """An approval or decision without the operator's own words is not one (AGENTS.md)."""
    for entry in ledger.read(RUN_LEDGER):
        if entry["kind"] not in ("operator_approval", "operator_decision"):
            continue
        body = entry["body"]
        worded = body.get("words") or body.get("operator_words") \
            or all(ruling.get("words") for ruling in body.get("rulings", [{}]))
        assert worded, f"entry {entry['seq']} ({entry['kind']}) has no operator words"
