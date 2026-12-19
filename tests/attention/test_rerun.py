"""Re-running a frozen example on an exact commit (plan 10, PR D).

The example's test file is restored from its frozen git blob into a temporary worktree of the
commit, so a successor's example can be checked against an output built before it existed.
Each test builds a throwaway git repository, never First Passage.
"""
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
from attention import rerun, stale  # noqa: E402
from worldview import ledger  # noqa: E402

TEST = "tests/test_deadline.py"
EXAMPLE_TEST = (
    "from core.flat_deadline import DEADLINE\n\n\n"
    "def test_flat_deadline():\n"
    "    assert DEADLINE == (15, 55)\n"
)


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t",
                           "-c", "user.email=t@example.invalid", "-c", "core.autocrlf=false",
                           *args], capture_output=True, text=True, check=True).stdout.strip()


def commit_file(repo: Path, path: str, text: str) -> str:
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(text.encode("utf-8"))
    git(repo, "add", path)
    git(repo, "commit", "-q", "-m", f"write {path}")
    return git(repo, "rev-parse", "HEAD")


def cli_run(repo: Path, capsys, *argv: str) -> tuple[int, dict]:
    code = cli.main(["--repo", str(repo), *argv])
    return code, json.loads(capsys.readouterr().out)


@pytest.fixture
def p4(tmp_path: Path, capsys):
    """Rule A (16:00) built and accepted; Rule B (15:55) proposed with its example frozen."""
    repo = tmp_path / "target"
    repo.mkdir()
    git(repo, "init", "-q")
    commit_file(repo, "core/__init__.py", "")
    built = commit_file(repo, "core/flat_deadline.py", "DEADLINE = (16, 0)\n")
    for argv in (["propose", "rule-a", "--scope", "t2", "--claim", "16:00 ET", "--reopening", "r"],
                 ["promote", "rule-a", "--by", "operator"],
                 ["setup", "p4", "--premise", "rule-a", "--by", "claude"],
                 ["accept", "p4", "--by", "operator"],
                 ["propose", "rule-b", "--scope", "t2", "--claim", "15:55 ET", "--reopening", "r"]):
        assert cli_run(repo, capsys, *argv)[0] == 0
    frozen = commit_file(repo, TEST, EXAMPLE_TEST)
    git(repo, "rm", "-q", TEST)
    git(repo, "commit", "-q", "-m", "drop the example from the tree")
    fixed = commit_file(repo, "core/flat_deadline.py", "DEADLINE = (15, 55)\n")
    assert cli_run(repo, capsys, "link", "ex-b", "--premise", "rule-b", "--test-id",
                   f"{TEST}::test_flat_deadline", "--commit", frozen, "--by", "claude")[0] == 0
    assert cli_run(repo, capsys, "supersede", "rule-a", "rule-b", "--by", "operator")[0] == 0
    return repo, built, fixed


def entries(repo: Path) -> list[dict]:
    return ledger.read(repo / ".prefrontal" / "ledger.jsonl")


def test_the_successors_example_fails_on_the_output_built_under_the_old_rule(p4):
    repo, built, _ = p4
    entry = rerun.rerun(repo, "ex-b", built)
    assert (entry["body"]["outcome"], entry["body"]["exit_code"]) == ("failed", 1)
    [receipt] = stale.after_supersession(entries(repo), "rule-a")
    assert (receipt.commit, receipt.disposition) == (built, stale.HOLD)
    assert [(r.example, r.result) for r in receipt.results] == [("ex-b", "failed")]


def test_the_same_example_passes_on_a_commit_that_meets_the_new_rule(p4):
    repo, _, fixed = p4
    assert rerun.rerun(repo, "ex-b", fixed)["body"]["outcome"] == "passed"


def test_the_frozen_blob_is_run_even_where_the_commit_has_no_such_file(p4):
    repo, _, fixed = p4
    assert subprocess.run(["git", "-C", str(repo), "cat-file", "-e", f"{fixed}:{TEST}"],
                          capture_output=True).returncode != 0
    assert rerun.rerun(repo, "ex-b", fixed)["body"]["outcome"] == "passed"


def test_the_rerun_leaves_no_worktree_and_no_change_in_the_repository(p4):
    repo, built, _ = p4
    before = git(repo, "worktree", "list", "--porcelain")
    status = git(repo, "status", "--porcelain", "--untracked-files=all")
    rerun.rerun(repo, "ex-b", built)
    assert git(repo, "worktree", "list", "--porcelain") == before
    assert git(repo, "status", "--porcelain", "--untracked-files=all") == status


def test_a_test_id_pytest_cannot_collect_is_recorded_as_an_error(tmp_path, capsys):
    repo = tmp_path / "target"
    repo.mkdir()
    git(repo, "init", "-q")
    commit = commit_file(repo, TEST, "def test_other():\n    assert True\n")
    for argv in (["propose", "rule-a", "--scope", "t2", "--claim", "c", "--reopening", "r"],
                 ["promote", "rule-a", "--by", "operator"],
                 ["link", "ex-a", "--premise", "rule-a", "--test-id", f"{TEST}::test_missing",
                  "--by", "claude"]):
        assert cli_run(repo, capsys, *argv)[0] == 0
    body = rerun.rerun(repo, "ex-a", commit)["body"]
    assert body["outcome"] == "error" and body["exit_code"] not in (0, 1)


def test_a_subdirectory_reruns_against_the_repositorys_one_ledger(p4):
    repo, built, _ = p4
    assert rerun.rerun(repo / "core", "ex-b", built)["body"]["outcome"] == "failed"
    assert not (repo / "core" / ".prefrontal").exists()
    assert stale.examples(entries(repo))["ex-b"].premise == "rule-b"


def test_an_unknown_example_is_refused_before_anything_runs(p4):
    repo, built, _ = p4
    with pytest.raises(stale.StaleContextError, match="no example 'nope'"):
        rerun.rerun(repo, "nope", built)


def test_the_cli_reruns_and_exits_by_outcome(p4, capsys):
    repo, built, fixed = p4
    code, out = cli_run(repo, capsys, "rerun", "ex-b", "--commit", built)
    assert (code, out["outcome"], out["commit"]) == (1, "failed", built)
    code, out = cli_run(repo, capsys, "rerun", "ex-b", "--commit", fixed)
    assert (code, out["outcome"]) == (0, "passed")
    code, receipt = cli_run(repo, capsys, "check", "p4", "prepare")
    assert code == 1  # its premise is superseded, whatever the examples say
