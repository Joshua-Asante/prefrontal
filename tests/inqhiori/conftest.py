"""Adapt legacy packet shapes in memory. Keep archived sessions unchanged."""

import json
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent


@pytest.fixture
def runs():
    data = json.loads((HERE / "dry-run.json").read_text(encoding="utf-8"))
    # Preserve historical replies on disk. The old audit copy and ordinary
    # run are distinct reasons for removing a citation.
    for pair in data.values():
        if isinstance(pair, dict) and "identify" in pair:
            pair["notice"]["citation_checks"] = [
                dict(source_pointer=q["source_pointer"], finding={
                    "batch.log:6": "DUPLICATE", "batch.log:7": "INELIGIBLE"
                }.get(q["source_pointer"], "CONFIRMED")) for q in pair["identify"]["instances"]]
    return data
