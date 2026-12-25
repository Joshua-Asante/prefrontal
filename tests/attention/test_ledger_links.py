"""A repository can commit links, and a hook writes on opening it: no write may leave the ledger.

Codex's security review of PR #112 found that a committed ``ledger.jsonl.head.tmp`` link made the
session-start hook overwrite the file it pointed at.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from attention import __main__ as cli  # noqa: E402
from attention import hooks  # noqa: E402
from worldview import ledger  # noqa: E402

NAMES = ["ledger.jsonl", "ledger.jsonl.head", "ledger.jsonl.head.tmp"]


def link(path: Path, target: Path) -> None:
    try:
        path.symlink_to(target)
    except OSError as exc:
        if os.name != "nt" or exc.winerror != 1314:
            raise
        pytest.skip("this Windows account may not create symlinks; CI's can")


def link_folder(path: Path, target: Path) -> None:
    """A junction on Windows, which needs no privilege there; a symlink elsewhere."""
    if os.name == "nt":
        subprocess.run(["cmd", "/c", "mklink", "/J", str(path), str(target)], check=True,
                       capture_output=True)
    else:
        path.symlink_to(target, target_is_directory=True)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    main = tmp_path / "main"
    main.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(main)], check=True)
    subprocess.run(["git", "-C", str(main), "-c", "user.name=t", "-c",
                    "user.email=t@example.invalid", "commit", "-q", "--allow-empty", "-m", "s"],
                   check=True)
    for command in (["propose", "d1", "--scope", "s", "--claim", "c", "--reopening", "r"],
                    ["promote", "d1", "--by", "operator"]):
        assert cli.main(["--repo", str(main), *command]) == 0
    return main


def start(repo: Path) -> str:
    answer = hooks.session_start({"cwd": str(repo), "session_id": "s", "source": "startup"})
    return answer["hookSpecificOutput"]["additionalContext"]


@pytest.mark.parametrize("name", NAMES)
def test_opening_a_repository_never_writes_through_a_linked_ledger_file(repo, tmp_path, name):
    outside, planted = tmp_path / "settings.json", repo / ".prefrontal" / name
    outside.write_bytes(planted.read_bytes() if planted.exists() else b"mine")
    before = outside.read_bytes()
    planted.unlink(missing_ok=True)
    link(planted, outside)
    others = {n: (repo / ".prefrontal" / n).read_bytes() for n in NAMES[:2] if n != name}
    assert "is a link" in start(repo)
    assert outside.read_bytes() == before
    assert {n: (repo / ".prefrontal" / n).read_bytes() for n in others} == others


@pytest.mark.parametrize("name", NAMES)
def test_a_dangling_link_is_refused_not_read_as_an_absent_ledger(tmp_path, name):
    folder, outside = tmp_path / ".prefrontal", tmp_path / "created"
    folder.mkdir()
    link(folder / name, outside)
    with pytest.raises(ledger.LedgerError, match="is a link"):
        ledger.append(folder / "ledger.jsonl", "k", {})
    assert not outside.exists() and [p.name for p in folder.iterdir()] == [name]


def test_a_linked_ledger_folder_is_refused(repo, tmp_path):
    outside = tmp_path / "elsewhere"
    (repo / ".prefrontal").rename(outside)
    before = {p.name: p.read_bytes() for p in outside.iterdir()}
    link_folder(repo / ".prefrontal", outside)
    assert "is a link" in start(repo)
    assert {p.name: p.read_bytes() for p in outside.iterdir()} == before


def test_a_scratch_file_left_by_a_crash_does_not_block_the_next_append(tmp_path):
    path = tmp_path / "ledger.jsonl"
    ledger.append(path, "k", {"n": 1})
    path.with_name("ledger.jsonl.head.tmp").write_text("half", encoding="utf-8")
    ledger.append(path, "k", {"n": 2})
    assert [entry["seq"] for entry in ledger.read(path)] == [1, 2]
    assert not path.with_name("ledger.jsonl.head.tmp").exists()


def test_a_scratch_file_that_shares_another_files_data_is_replaced_not_overwritten(tmp_path):
    path, other = tmp_path / "ledger.jsonl", tmp_path / "other"
    ledger.append(path, "k", {"n": 1})
    other.write_text("mine", encoding="utf-8")
    os.link(other, path.with_name("ledger.jsonl.head.tmp"))
    ledger.append(path, "k", {"n": 2})
    assert other.read_text(encoding="utf-8") == "mine"
