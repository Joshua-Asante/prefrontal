"""The freeze: a frozen file that changes, or a hash file that drifts from the ledger, fails CI.

Before the freeze there is no ``REGISTRATION.sha256`` and no ledger, and the test checks that
the directory is still plainly a draft. From the freeze on it recomputes every hash and compares
``REGISTRATION.sha256`` with the ledger's latest registration entry. Neither branch is a skip.
"""
from __future__ import annotations

import shutil

import pytest

from calib_fixtures import CALIB, make_root
import score
from minexp import ledger

HASH_FILE = CALIB / "REGISTRATION.sha256"
LEDGER = CALIB / "run" / "ledger.jsonl"


def test_the_calibration_directory_is_either_an_honest_draft_or_intact_frozen():
    if not HASH_FILE.exists():
        assert (CALIB / "REGISTRATION-DRAFT.md").is_file()
        assert not (CALIB / "REGISTRATION.md").exists(), "frozen file without a hash file"
        assert not LEDGER.exists(), "a calibration ledger exists before the freeze"
        return
    hashes = score.read_sha256_file(HASH_FILE)
    assert score.frozen_problems(hashes, CALIB) == []
    assert LEDGER.exists(), "REGISTRATION.sha256 exists but the ledger does not"
    registration = score.latest(ledger.read(LEDGER), "registration")
    assert registration is not None, "the ledger has no registration entry"
    assert registration["hashes"] == hashes, "REGISTRATION.sha256 differs from the ledger"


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


def test_the_draft_tasks_json_is_refused_until_its_placeholders_are_filled():
    with pytest.raises(score.ScoreError, match="placeholders"):
        score.load_tasks(CALIB / "tasks.json")
