"""The freeze: a frozen file that changes, or a hash file that drifts from the ledger, fails CI.

Before the freeze there is no ``REGISTRATION.sha256`` and no ledger, and the test checks that
the directory is still plainly a draft. From the freeze on it recomputes every hash and compares
``REGISTRATION.sha256`` with the latest registration entry of the newest run's ledger: the
counted run's once it exists, else the instrument run's (``elicit.RUN_LEDGERS``). Neither
branch is a skip.
"""
from __future__ import annotations

import json
import re
import shutil

import pytest

from calib_fixtures import CALIB, make_root
import elicit
import score
from minexp import ledger

HASH_FILE = CALIB / "REGISTRATION.sha256"
LEDGERS = {run: CALIB / path for run, path in elicit.RUN_LEDGERS.items()}
OLD_SINGLE_LEDGER = CALIB / "run" / "ledger.jsonl"


def test_the_calibration_directory_is_either_an_honest_draft_or_intact_frozen():
    assert not OLD_SINGLE_LEDGER.exists(), "the one-ledger layout was replaced by RUN_LEDGERS"
    if not HASH_FILE.exists():
        assert (CALIB / "REGISTRATION-DRAFT.md").is_file()
        assert not (CALIB / "REGISTRATION.md").exists(), "frozen file without a hash file"
        for path in LEDGERS.values():
            assert not path.exists(), f"a calibration ledger exists before the freeze: {path}"
        return
    hashes = score.read_sha256_file(HASH_FILE)
    assert score.frozen_problems(hashes, CALIB) == []
    newest = LEDGERS["counted"] if LEDGERS["counted"].exists() else LEDGERS["instrument"]
    assert newest.exists(), "REGISTRATION.sha256 exists but no run's ledger does"
    registration = score.latest(ledger.read(newest), "registration")
    assert registration is not None, f"{newest} has no registration entry"
    assert registration["hashes"] == hashes, "REGISTRATION.sha256 differs from the ledger"
    assert re.fullmatch(r"[0-9a-f]{40}", registration["freeze_commit"])
    assert score.dependency_problems(registration) == []
    tasks = score.load_tasks(CALIB / "tasks.json")
    assert not tasks["status"].startswith("Structure only"), "tasks.json status still says draft"


@pytest.fixture
def root(tmp_path):
    return make_root(tmp_path)


def test_an_intact_root_has_no_problems(root):
    hashes = score.read_sha256_file(root / "REGISTRATION.sha256")
    assert score.frozen_problems(hashes, root) == []


def test_a_changed_frozen_file_is_named(root):
    hashes = score.read_sha256_file(root / "REGISTRATION.sha256")
    with (root / "score.py").open("a", encoding="utf-8") as handle:
        handle.write("\nPASS_MARK = 6\n")
    assert score.frozen_problems(hashes, root) == ["score.py has changed since the freeze"]


def test_a_missing_frozen_file_is_named(root):
    hashes = score.read_sha256_file(root / "REGISTRATION.sha256")
    shutil.rmtree(root / "prompts")
    assert score.frozen_problems(hashes, root) == ["prompts/forecast-v1.md is missing",
                                                   "prompts/review-v1.md is missing"]


def test_a_registration_that_leaves_out_a_required_file_is_named(root):
    hashes = score.read_sha256_file(root / "REGISTRATION.sha256")
    del hashes["elicit.py"]
    assert score.frozen_problems(hashes, root) == ["elicit.py is not in the registration"]


def test_a_malformed_hash_file_is_refused(root):
    (root / "REGISTRATION.sha256").write_text("not a hash line\n", encoding="utf-8")
    with pytest.raises(score.ScoreError, match="line 1"):
        score.read_sha256_file(root / "REGISTRATION.sha256")


def test_a_tasks_json_with_a_placeholder_is_refused(tmp_path):
    path = tmp_path / "tasks.json"
    path.write_text(json.dumps({"tasks": ["<TASK-1>"], "run_deadline": "2030-01-01T00:00:00Z"}),
                    encoding="utf-8")
    with pytest.raises(score.ScoreError, match="placeholders"):
        score.load_tasks(path)


def test_the_real_tasks_json_loads_only_once_frozen():
    # Before the freeze the real manifest still holds placeholders and must be refused; once
    # REGISTRATION.sha256 exists it must load (FREEZE-PACKAGE P4).
    if HASH_FILE.exists():
        score.load_tasks(CALIB / "tasks.json")
    else:
        with pytest.raises(score.ScoreError, match="placeholders"):
            score.load_tasks(CALIB / "tasks.json")
