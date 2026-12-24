"""docs/rulings.md quotes the operator only where the record it cites holds his words.

A ruling relayed by an agent without the operator's words is not a ruling (AGENTS.md), and a
log that drifts from its record is how a session ends up working from stale context, as
task/t2 was built on 2026-11-18 (ledger seq 25).

A superseded row names its successor in the "Superseded by" column, as the successor's
"Recorded in" cell, and the successor must be one newer row in the log. Before that column the
marking was free text in the ruling, which nothing checked (Joshua, 2026-11-19, Worldview
question 5).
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


NOT_SUPERSEDED = "—"


def _supersession_problems(rows: list[list[str]]) -> list[str]:
    """Each successor exists, is one row and is newer; nothing marks it in free text."""
    found = []
    for index, (ruling, _words, _source, successor) in enumerate(rows):
        if "superseded by" in ruling.lower():
            found.append(f"supersession marked in the ruling text, not its column: {ruling[:60]}")
        if successor == NOT_SUPERSEDED:
            continue
        matches = [other for other, cells in enumerate(rows)
                   if other != index and cells[2] == successor]
        if len(matches) != 1:
            found.append(f"superseded by {successor!r}, which names {len(matches)} other rows, "
                         f"not one: {ruling[:60]}")
        elif matches[0] > index:
            # The log is newest first, so a successor sits above the row it replaces.
            found.append(f"superseded by an older row {successor!r}: {ruling[:60]}")
    return found


def problems(text: str, ledger_texts: dict[int, str], root: Path) -> list[str]:
    found = []
    complete = []
    for cells in _rows(text):
        if len(cells) != 4:
            found.append(f"row does not have four cells: {cells}")
            continue
        complete.append(cells)
        ruling, words, source, _successor = cells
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
    return found + _supersession_problems(complete)


def test_every_quoted_ruling_is_in_its_record():
    text = RULINGS.read_text(encoding="utf-8")
    assert _rows(text), "docs/rulings.md has no rulings"
    assert problems(text, _ledger_texts(), ROOT) == []


def test_a_misquoted_or_uncited_ruling_is_caught():
    ledger_texts = {1: '{"words": "I approve the requirements"}'}
    misquoted = '| A ruling | "I approve everything" | ledger seq 1 | — |'
    uncited = '| A ruling | "I approve the requirements" | chat | — |'
    missing = '| A ruling | "I approve the requirements" | ledger seq 99 | — |'
    unworded = "| A ruling | — | ledger seq 1 | — |"
    three_cells = '| A ruling | "I approve the requirements" | ledger seq 1 |'
    assert problems(misquoted, ledger_texts, ROOT)
    assert problems(uncited, ledger_texts, ROOT)
    assert problems(missing, ledger_texts, ROOT)
    assert problems(unworded, ledger_texts, ROOT)
    assert problems(three_cells, ledger_texts, ROOT)
    assert problems('| A ruling | "I approve the requirements" | ledger seq 1 | — |',
                    ledger_texts, ROOT) == []


def test_a_superseded_row_must_name_one_newer_successor():
    ledger_texts = {1: '{"words": "yes"}', 2: '{"words": "no"}', 3: '{"words": "maybe"}'}
    newer = '| B | "no" | ledger seq 2 | — |'
    older = '| A | "yes" | ledger seq 1 | ledger seq 2 |'
    assert problems(f"{newer}\n{older}", ledger_texts, ROOT) == []

    assert problems(f"{older}\n{newer}", ledger_texts, ROOT)  # successor is older
    assert problems(older, ledger_texts, ROOT)  # successor does not exist
    assert problems('| A | "yes" | ledger seq 1 | ledger seq 1 |', ledger_texts, ROOT)  # itself
    twice = '| C | "maybe" | ledger seq 2 | — |'
    assert problems(f"{newer}\n{twice}\n{older}", {**ledger_texts, 2: '{"w": "no maybe"}'},
                    ROOT)  # names two rows
    free_text = '| A, **Superseded by seq 2** | "yes" | ledger seq 1 | — |'
    assert problems(f"{newer}\n{free_text}", ledger_texts, ROOT)


def test_december_17_replaces_only_the_mission_sentence_and_supervision_measures():
    rows = _rows(RULINGS.read_text(encoding="utf-8"))
    successor = "`docs/goals.md` (mission and priorities, 2026-12-17)"
    retired = [words for _, words, _, target in rows if target == successor]
    assert len(retired) == 2
    assert any("while reducing the human attention" in words for words in retired)
    assert any("per operator hour" in words and "operator minutes" in words for words in retired)
    for phrase in ("umbrella for this unified system", "Worldview is merging with Prefrontal",
                   "Avoid composite scores", "Register concrete thresholds",
                   "No additional implementation, spending or experiment starts"):
        assert all(phrase not in words for words in retired)
        assert any(phrase in words and target == NOT_SUPERSEDED
                   for _, words, _, target in rows)
