"""A linked git worktree is refused, not read (plan 11, PR 11C)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from attention import __main__ as cli  # noqa: E402
from attention import place, rerun  # noqa: E402


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t",
                           "-c", "user.email=t@example.invalid", *args],
                          capture_output=True, text=True, check=True).stdout.strip()


@pytest.fixture
def checkouts(tmp_path: Path) -> tuple[Path, Path]:
    main, linked = tmp_path / "main", tmp_path / "linked"
    main.mkdir()
    git(main, "init", "-q")
    git(main, "commit", "-q", "--allow-empty", "-m", "start")
    git(main, "worktree", "add", "-q", str(linked), "-b", "side")
    return main, linked


def test_every_command_refuses_a_linked_worktree(checkouts, capsys):
    # Plan 11's probe: a run on a decision superseded in the main checkout was accepted here.
    _, linked = checkouts
    for argv in (["runs"], ["setup", "r", "--premise", "d", "--by", "claude"],
                 ["propose", "d", "--scope", "s", "--claim", "c", "--reopening", "r"],
                 ["rerun", "ex"]):
        assert cli.main(["--repo", str(linked), *argv]) == 2
        assert "linked git worktree" in json.loads(capsys.readouterr().out)["error"]
    with pytest.raises(place.PlaceError):
        rerun.rerun(linked, "ex", "HEAD")
    assert not (linked / ".prefrontal").exists()


def test_the_main_checkout_and_its_subdirectories_are_one_place(checkouts):
    main, _ = checkouts
    (main / "sub").mkdir()
    assert place.repository(main / "sub").samefile(main)


def test_a_directory_outside_git_is_a_usage_error(tmp_path, capsys):
    assert cli.main(["--repo", str(tmp_path), "runs"]) == 2
    assert "git" in json.loads(capsys.readouterr().out)["error"]
