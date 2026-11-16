"""Path setup and the toy-task fixture for the minimum-experiment harness tests."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
for entry in (HERE, HERE.parents[1] / "experiments" / "min-experiment"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from minexp_fixtures import FOLLOWUPS, PARENT_MODULE, REGISTERED_NEW, write_tree  # noqa: E402


@pytest.fixture
def toy(tmp_path):
    """A task tree and a pack task directory, plus a way to make candidates."""
    task_tree = write_tree(tmp_path / "task", PARENT_MODULE)
    pack = tmp_path / "pack" / "t1"
    pack.mkdir(parents=True)
    (pack / "requirement.md").write_text("The gate must refuse every negative value.\n",
                                         encoding="utf-8")
    (pack / "registered_new_test.py").write_text(REGISTERED_NEW, encoding="utf-8")
    (pack / "followup_cases.py").write_text(FOLLOWUPS, encoding="utf-8")
    (pack / "package.json").write_text(json.dumps({
        "scope": ["scripts/check_order.py"],
        "existing_tests": "tests/scripts/test_check_order.py",
        "known_omissions": ["non-integer values are not tested"],
        "attempt_budget": 3,
    }), encoding="utf-8")

    def candidate(name: str, module: str, forecast: dict | None = None, **extra: str) -> Path:
        root = write_tree(tmp_path / name, module, **extra)
        if forecast is not None:
            (root / "forecast.json").write_text(json.dumps(forecast), encoding="utf-8")
        return root

    return {"task_tree": task_tree, "pack": pack, "candidate": candidate, "tmp": tmp_path}
