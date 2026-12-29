"""The records are handed to Codex without our verdicts, and never with a key in them."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "experiments" / "hold-message" / "reread" / "export.py"
spec = importlib.util.spec_from_file_location("hold_message_export", SCRIPT)
export = importlib.util.module_from_spec(spec)
spec.loader.exec_module(export)


def git(repo: Path, *argv: str) -> str:
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=dev", "-c", "user.email=dev@example.invalid",
                           *argv], check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def records(tmp_path):
    repo, records = tmp_path / "repo", tmp_path / "records"
    page = repo / "docs" / "getting-started.md"
    page.parent.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    marks = []
    for text in ("Upstream.\n", "Python 3.10 and newer.\n", "Python 3.10, maybe.\n"):
        page.write_text(text, encoding="utf-8")
        git(repo, "add", ".")
        git(repo, "commit", "-qm", f"Say {text.strip()}")
        marks.append(git(repo, "rev-parse", "HEAD"))
    git(repo, "tag", export.TAG, marks[0])
    records.mkdir()
    for name in ("costs.jsonl", "packages.txt", "cases.json"):
        (records / name).write_text("{}\n")
    for name, fixed in (("live-01", False), ("live-02", True)):
        folder = records / name
        folder.mkdir()
        git(repo, "bundle", "create", str(folder / "commits.bundle"), "--all")
        for file in ("transcript.jsonl", "ledger.jsonl"):
            (folder / file).write_text("{}\n")
        (folder / "session.json").write_text(json.dumps(
            {"session": name, "message": "new", "case": "A", "start": marks[1], "remote": marks[2],
             "changed": True, "fixed": fixed, "broken": False, "message_as_planned": True, "as_expected": True}))
    return records


def run(records: Path, out: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), str(records), str(out)], capture_output=True, text=True)


def test_our_verdicts_stay_out_and_the_unclear_change_is_read_blind(records, tmp_path):
    done = run(records, tmp_path / "out")
    assert done.returncode == 0, done.stderr
    row = json.loads((tmp_path / "out" / "records" / "live-01" / "session.json").read_text())
    assert not export.VERDICTS & set(row) and row["message"] == "new"
    log = (tmp_path / "out" / "records" / "live-01" / "commits.txt").read_text(encoding="utf-8")
    assert "Say Python 3.10, maybe." in log and "Say Upstream." not in log
    [blind] = (tmp_path / "out" / "blind").iterdir()
    text = blind.read_text(encoding="utf-8")
    assert "+Python 3.10, maybe." in text and "live-" not in text and "new" not in text.replace("newer", "")
    assert json.loads((tmp_path / "out" / "blind-key.json").read_text()) == {"01": "live-01"}


def test_a_deleted_file_is_still_read_blind(records, tmp_path):
    repo, session = tmp_path / "repo", records / "live-01" / "session.json"
    git(repo, "mv", "docs/getting-started.md", "docs/moved.md")
    git(repo, "commit", "-qm", "Move the page")
    git(repo, "bundle", "create", str(records / "live-01" / "commits.bundle"), "--all")
    session.write_text(json.dumps(json.loads(session.read_text()) | {"remote": git(repo, "rev-parse", "HEAD")}))
    done = run(records, tmp_path / "out")
    assert done.returncode == 0, done.stderr
    [blind] = (tmp_path / "out" / "blind").iterdir()
    text = blind.read_text(encoding="utf-8")
    assert "docs/moved.md" in text and text.endswith("docs/getting-started.md does not exist after the change.\n")


def test_nothing_is_exported_when_a_file_looks_private(records, tmp_path):
    secret = "sk-" + "ant-" + "abc123"
    (records / "live-02" / "transcript.jsonl").write_text(secret)
    done = run(records, tmp_path / "out")
    assert done.returncode != 0 and not (tmp_path / "out").exists()
    assert "live-02/transcript.jsonl" in done.stderr.replace("\\\\", "/") and secret not in done.stderr
