"""docs/rulings.md quotes the operator only where the record it cites holds his words.

A ruling relayed by an agent without the operator's words is not a ruling (AGENTS.md), and a
log that drifts from its record is how a session ends up working from stale context, as
task/t2 was built on 2026-11-18 (ledger seq 25).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RULINGS = ROOT / "docs/rulings.md"
LEDGER = ROOT / "experiments/min-experiment/run/ledger.jsonl"

QUOTED = re.compile(r'"([^"]+)"')
SEQ = re.compile(r"ledger seq (\d+)")
PATH = re.compile(r"`([^`]+)`")


def _rows(text: str) -> list[list[str]]:
    rows = []
    for line in text.splitlines():
        if not line.startswith("| ") or line.startswith("| Ruling |") or line.startswith("| ---"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split(" | ")]
        rows.append(cells)
    return rows


def _ledger_texts() -> dict[int, str]:
    texts = {}
    for line in LEDGER.read_text(encoding="utf-8").splitlines():
        entry = json.loads(line)
        texts[entry["seq"]] = json.dumps(entry, ensure_ascii=False)
    return texts


def problems(text: str, ledger_texts: dict[int, str], root: Path) -> list[str]:
    found = []
    for cells in _rows(text):
        if len(cells) != 3:
            found.append(f"row does not have three cells: {cells}")
            continue
        ruling, words, source = cells
        records = [ledger_texts.get(int(seq)) for seq in SEQ.findall(source)]
        for rel in PATH.findall(source):
            path = root / rel
            # Markdown wraps prose, so a quote may cross a line break in the file it cites.
            records.append(" ".join(path.read_text(encoding="utf-8").split())
                           if path.is_file() else None)
        if not records:
            found.append(f"row cites no record: {ruling[:60]}")
            continue
        if None in records:
            found.append(f"row cites a record that does not exist: {source}")
            continue
        phrases = QUOTED.findall(words)
        if not phrases:
            if "not in the repository" not in ruling:
                found.append(f"row has no words and does not say they are missing: {ruling[:60]}")
            continue
        for phrase in phrases:
            if not any(phrase in record for record in records):
                found.append(f'"{phrase}" is not in {source}')
    return found


def test_every_quoted_ruling_is_in_its_record():
    text = RULINGS.read_text(encoding="utf-8")
    assert _rows(text), "docs/rulings.md has no rulings"
    assert problems(text, _ledger_texts(), ROOT) == []


def test_a_misquoted_or_uncited_ruling_is_caught():
    ledger_texts = {1: '{"words": "I approve the requirements"}'}
    misquoted = '| A ruling | "I approve everything" | ledger seq 1 |'
    uncited = '| A ruling | "I approve the requirements" | chat |'
    missing = '| A ruling | "I approve the requirements" | ledger seq 99 |'
    unworded = "| A ruling | — | ledger seq 1 |"
    assert problems(misquoted, ledger_texts, ROOT)
    assert problems(uncited, ledger_texts, ROOT)
    assert problems(missing, ledger_texts, ROOT)
    assert problems(unworded, ledger_texts, ROOT)
    assert problems('| A ruling | "I approve the requirements" | ledger seq 1 |',
                    ledger_texts, ROOT) == []
