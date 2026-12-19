"""The slice's command line and its ledger on disk (plan 10, PR C).

Each test builds a throwaway git repository, never First Passage. The ledger is
``<repo>/.prefrontal/ledger.jsonl`` with its ``.head`` anchor (Joshua, 2026-12-18), written by
``worldview.ledger``, which must stay byte-compatible with the minimum experiment's ledger.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "experiments" / "min-experiment"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from minexp import ledger as minexp_ledger  # noqa: E402

from attention import __main__ as cli  # noqa: E402
from attention import stale  # noqa: E402
from worldview import ledger  # noqa: E402

TEST = "tests/test_deadline.py"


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


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    git(tmp_path, "init", "-q")
    commit_file(tmp_path, "README.md", "scratch\n")
    return tmp_path


def run(repo: Path, capsys, *argv: str) -> tuple[int, object]:
    code = cli.main(["--repo", str(repo), *argv])
    out = capsys.readouterr().out
    return code, json.loads(out) if out.strip() else None


def ledger_entries(repo: Path) -> list[dict]:
    return ledger.read(repo / ".prefrontal" / "ledger.jsonl")


def standing_premise(repo: Path, capsys, belief: str, claim: str, scope: str = "t2") -> None:
    assert run(repo, capsys, "propose", belief, "--scope", scope, "--claim", claim,
               "--reopening", "a later ruling", "--by", "operator")[0] == 0
    assert run(repo, capsys, "promote", belief, "--by", "operator")[0] == 0


# The ledger --------------------------------------------------------------------------------

def test_the_worldview_ledger_reads_the_committed_run_ledger_as_the_experiment_does():
    path = ROOT / "experiments" / "min-experiment" / "run" / "ledger.jsonl"
    assert ledger.read(path) == minexp_ledger.read(path)


def test_each_ledger_reads_what_the_other_wrote(tmp_path: Path):
    path = tmp_path / "ledger.jsonl"
    ledger.append(path, "note", {"text": "one"})
    minexp_ledger.append(path, "note", {"text": "two"})
    ledger.append(path, "note", {"text": "three"})
    assert minexp_ledger.read(path) == ledger.read(path)
    assert [e["body"]["text"] for e in ledger.read(path)] == ["one", "two", "three"]


def test_an_edited_entry_breaks_the_ledger(tmp_path: Path):
    path = tmp_path / "ledger.jsonl"
    ledger.append(path, "note", {"text": "one"})
    path.write_text(path.read_text(encoding="utf-8").replace("one", "eno"), encoding="utf-8")
    with pytest.raises(ledger.LedgerError):
        ledger.read(path)


# The slice, end to end ---------------------------------------------------------------------

def test_p4_end_to_end_a_superseded_premise_holds_dispatch_and_lists_the_run(repo, capsys):
    standing_premise(repo, capsys, "rule-a", "flat deadline 16:00 ET")
    base = git(repo, "rev-parse", "HEAD")
    code, setup = run(repo, capsys, "setup", "p4", "--premise", "rule-a", "--by", "claude")
    assert code == 0 and setup["recorded"] and setup["commit"] == base
    built = commit_file(repo, "core/flat_deadline.py", "DEADLINE = (16, 0)\n")
    assert run(repo, capsys, "propose", "rule-b", "--scope", "t2", "--claim",
               "flat deadline 15:55 ET", "--reopening", "a later ruling")[0] == 0
    assert run(repo, capsys, "supersede", "rule-a", "rule-b", "--by", "operator")[0] == 0
    code, receipt = run(repo, capsys, "check", "p4", "dispatch", "--commit", built)
    assert code == 1 and receipt["disposition"] == "hold"
    assert receipt["flags"] == [{"premise": "rule-a", "status": "superseded",
                                 "successor": "rule-b"}]
    code, refused = run(repo, capsys, "dispatch", "p4", "--commit", built, "--by", "claude")
    assert code == 1 and not refused["recorded"] and "rule-b" in refused["error"]
    code, affected = run(repo, capsys, "affected", "rule-a")
    assert code == 1 and [(r["run"], r["commit"], r["disposition"]) for r in affected] == [
        ("p4", base, "hold")]
    assert [entry["kind"] for entry in ledger_entries(repo)][-1] == "belief_superseded"


def test_t2_a_setup_on_a_superseded_premise_is_refused_and_not_written(repo, capsys):
    standing_premise(repo, capsys, "draft", "parent tree 5a3432b")
    run(repo, capsys, "propose", "ruled", "--scope", "t2", "--claim", "the t1-a2 candidate",
        "--reopening", "a later ruling")
    run(repo, capsys, "supersede", "draft", "ruled", "--by", "operator")
    before = len(ledger_entries(repo))
    code, out = run(repo, capsys, "setup", "t2", "--premise", "draft", "--by", "claude")
    assert code == 1 and not out["recorded"]
    assert out["flags"] == [{"premise": "draft", "status": "superseded", "successor": "ruled"}]
    assert len(ledger_entries(repo)) == before


def test_a_linked_example_is_frozen_by_its_blob_and_holds_dispatch_until_rerun(repo, capsys):
    standing_premise(repo, capsys, "rule-a", "16:00 ET")
    frozen = commit_file(repo, TEST, "def test_flat_deadline():\n    assert True\n")
    code, linked = run(repo, capsys, "link", "ex-a", "--premise", "rule-a",
                       "--test-id", f"{TEST}::test_flat_deadline", "--by", "claude")
    assert code == 0 and linked["blob"] == git(repo, "rev-parse", f"{frozen}:{TEST}")
    run(repo, capsys, "setup", "p4", "--premise", "rule-a", "--by", "claude")
    code, receipt = run(repo, capsys, "check", "p4", "prepare")
    assert code == 1 and receipt["results"] == [
        {"example": "ex-a", "premise": "rule-a", "result": "untested"}]


def test_accept_records_an_output_and_affected_lists_it(repo, capsys):
    standing_premise(repo, capsys, "rule-a", "16:00 ET")
    run(repo, capsys, "setup", "run-1", "--premise", "rule-a", "--by", "claude")
    built = commit_file(repo, "core/x.py", "X = 1\n")
    code, out = run(repo, capsys, "accept", "run-1", "--by", "operator")
    assert code == 0 and out["commit"] == built
    assert stale.runs(ledger_entries(repo))[0].outputs[0].commit == built


@pytest.mark.parametrize("argv", [
    ["promote", "x", "--by", "claude"],
    ["supersede", "x", "y", "--by", "claude"],
])
def test_operator_acts_name_the_operator(repo, capsys, argv):
    # ``by == "operator"`` is Worldview's accident guard, not authentication.
    standing_premise(repo, capsys, "x", "claim")
    run(repo, capsys, "propose", "y", "--scope", "t2", "--claim", "c", "--reopening", "r")
    code, out = run(repo, capsys, *argv)
    assert code == 1 and "operator" in out["error"]


def test_a_commit_that_git_cannot_resolve_is_a_usage_error(repo, capsys):
    standing_premise(repo, capsys, "rule-a", "16:00 ET")
    code, out = run(repo, capsys, "setup", "p4", "--premise", "rule-a", "--commit",
                    "no-such-ref", "--by", "claude")
    assert code == 2 and "no-such-ref" in out["error"]


def test_link_refuses_a_path_that_is_not_a_file_at_the_commit(repo, capsys):
    standing_premise(repo, capsys, "rule-a", "16:00 ET")
    code, out = run(repo, capsys, "link", "ex-a", "--premise", "rule-a",
                    "--test-id", "tests/missing.py::test_x", "--by", "claude")
    assert code == 2 and "tests/missing.py" in out["error"]


def test_a_subdirectory_uses_the_repositorys_one_ledger(repo, capsys):
    # Codex's review of 778e1bf: from a subdirectory the CLI read a second, empty ledger.
    standing_premise(repo, capsys, "rule-a", "16:00 ET")
    commit_file(repo, "core/x.py", "X = 1\n")
    code, out = run(repo / "core", capsys, "setup", "p4", "--premise", "rule-a", "--by", "c")
    assert code == 0 and out["recorded"]
    assert not (repo / "core" / ".prefrontal").exists()
    assert [r.run for r in stale.runs(ledger_entries(repo))] == ["p4"]


def test_a_directory_outside_any_repository_is_a_usage_error(tmp_path, capsys):
    outside = tmp_path / "plain"
    outside.mkdir()
    code, out = run(outside, capsys, "runs")
    assert code == 2 and not (outside / ".prefrontal").exists()


def test_runs_lists_what_was_recorded(repo, capsys):
    standing_premise(repo, capsys, "rule-a", "16:00 ET")
    run(repo, capsys, "setup", "p4", "--premise", "rule-a", "--by", "claude")
    code, listed = run(repo, capsys, "runs")
    assert code == 0 and [r["run"] for r in listed] == ["p4"]
