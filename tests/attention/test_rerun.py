"""Re-running a frozen example on an exact commit (plan 10, PR D).

The example's test file is restored from its frozen git blob into a temporary worktree of the
commit, so a successor's example can be checked against an output built before it existed.
Each test builds a throwaway git repository, never First Passage.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import venv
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


def one_example(tmp_path: Path, capsys, files: dict[str, str], test: str) -> tuple[Path, str]:
    """A repository whose HEAD holds ``files``, with ``test`` frozen as example ``ex-a``."""
    repo = tmp_path / "target"
    repo.mkdir()
    git(repo, "init", "-q")
    frozen = commit_file(repo, TEST, test)
    git(repo, "rm", "-q", TEST)
    git(repo, "commit", "-q", "-m", "drop the example")
    for argv in (["propose", "rule-a", "--scope", "t2", "--claim", "c", "--reopening", "r"],
                 ["promote", "rule-a", "--by", "operator"],
                 ["link", "ex-a", "--premise", "rule-a", "--test-id",
                  f"{TEST}::test_example", "--commit", frozen, "--by", "claude"]):
        assert cli_run(repo, capsys, *argv)[0] == 0
    head = frozen
    for path, text in files.items():
        head = commit_file(repo, path, text)
    return repo, head


def rerun_count(repo: Path) -> int:
    return sum(entry["kind"] == stale.EXAMPLE_RERUN for entry in entries(repo))


def test_inherited_pytest_options_cannot_skip_the_run(tmp_path, capsys, monkeypatch):
    # Codex's review of 4f0a3b3: PYTEST_ADDOPTS=--collect-only recorded a failing example passed.
    repo, head = one_example(tmp_path, capsys, {"README.md": "x\n"},
                             "def test_example():\n    assert False\n")
    monkeypatch.setenv("PYTEST_ADDOPTS", "--collect-only")
    assert rerun.rerun(repo, "ex-a", head)["body"]["outcome"] == "failed"


def test_an_example_the_commit_skips_is_an_error_not_a_pass(tmp_path, capsys):
    conftest = ("import pytest\n\n\n"
                "def pytest_collection_modifyitems(items):\n"
                "    for item in items:\n"
                "        item.add_marker(pytest.mark.skip(reason='commit skips it'))\n")
    repo, head = one_example(tmp_path, capsys, {"conftest.py": conftest},
                             "def test_example():\n    assert True\n")
    body = rerun.rerun(repo, "ex-a", head)["body"]
    assert (body["outcome"], body["exit_code"]) == ("error", 0)


def test_only_collecting_by_the_commits_own_config_is_an_error(tmp_path, capsys):
    repo, head = one_example(tmp_path, capsys, {"pytest.ini": "[pytest]\naddopts = --collect-only\n"},
                             "def test_example():\n    assert False\n")
    body = rerun.rerun(repo, "ex-a", head)["body"]
    assert body["outcome"] in ("failed", "error") and body["outcome"] != "passed"


def test_a_file_where_the_example_needs_a_directory_is_refused_unrecorded(tmp_path, capsys):
    repo, head = one_example(tmp_path, capsys, {"tests": "not a directory\n"},
                             "def test_example():\n    assert True\n")
    code, out = cli_run(repo, capsys, "rerun", "ex-a", "--commit", head)
    assert code == 2 and "tests" in out["error"]
    assert rerun_count(repo) == 0


def test_a_symlink_on_the_example_path_is_refused_unrecorded(tmp_path, capsys):
    repo, head = one_example(tmp_path, capsys, {"README.md": "x\n"},
                             "def test_example():\n    assert True\n")
    # A symlink entry named tests/ pointing outside the tree, made in git's index so the test
    # needs no symlink privilege. A checkout without symlink support writes a plain file instead,
    # which is refused the same way.
    link_blob = subprocess.run(["git", "-C", str(repo), "hash-object", "-w", "--stdin"],
                               input=b"../outside", capture_output=True, check=True)
    git(repo, "update-index", "--add", "--cacheinfo",
        f"120000,{link_blob.stdout.decode().strip()},tests")
    git(repo, "commit", "-q", "-m", "tests is a symlink")
    head = git(repo, "rev-parse", "HEAD")
    with pytest.raises(rerun.RerunError):
        rerun.rerun(repo, "ex-a", head)
    assert rerun_count(repo) == 0
    assert not (tmp_path / "outside").exists()


def test_a_timeout_stops_the_tests_children_too(tmp_path, capsys):
    marker = tmp_path / "child-finished"
    child = (f"import pathlib, time; time.sleep(6); "
             f"pathlib.Path({str(marker)!r}).write_text('x')")
    test = ("import subprocess, sys, time\n\n\n"
            "def test_example():\n"
            f"    subprocess.Popen([sys.executable, '-c', {child!r}])\n"
            "    time.sleep(60)\n")
    repo, head = one_example(tmp_path, capsys, {"README.md": "x\n"}, test)
    with pytest.raises(rerun.RerunError, match="ran past"):
        rerun.rerun(repo, "ex-a", head, timeout=4)
    time.sleep(8)
    assert not marker.exists()
    assert rerun_count(repo) == 0


def test_an_interrupt_stops_pytest_before_the_worktree_goes(tmp_path, capsys, monkeypatch):
    # Codex's review of 50e3e63: Ctrl-C during wait() skipped the cleanup of pytest's group.
    test = "import time\n\n\ndef test_example():\n    time.sleep(60)\n"
    repo, head = one_example(tmp_path, capsys, {"README.md": "x\n"}, test)
    started = []

    class Interrupted(subprocess.Popen):
        calls = 0

        def wait(self, timeout=None):
            Interrupted.calls += 1
            if Interrupted.calls == 1:
                time.sleep(3)  # let pytest start
                raise KeyboardInterrupt
            return super().wait(timeout)

    def popen(*args, **kwargs):
        process = Interrupted(*args, **kwargs)
        started.append(process)
        return process

    monkeypatch.setattr(rerun, "_popen", popen)
    with pytest.raises(KeyboardInterrupt):
        rerun.rerun(repo, "ex-a", head)
    assert started and started[0].poll() is not None
    assert rerun_count(repo) == 0


def bare_python(tmp_path: Path) -> Path:
    """An interpreter without pytest, as an isolated install of this tool has."""
    venv.create(tmp_path / "bare", with_pip=False)
    folder, name = ("Scripts", "python.exe") if os.name == "nt" else ("bin", "python")
    return tmp_path / "bare" / folder / name


def test_an_interpreter_without_pytest_is_refused_not_recorded_as_failed(p4, tmp_path, capsys):
    # Plan 11's probe: "No module named pytest" exits 1, which was recorded as a failed example.
    repo, _, fixed = p4
    code, out = cli_run(repo, capsys, "rerun", "ex-b", "--commit", fixed,
                        "--python", str(bare_python(tmp_path)))
    assert code == 2 and "pytest" in out["error"] and "--python" in out["error"]
    assert rerun_count(repo) == 0


def test_the_default_interpreter_without_pytest_is_refused_too(p4, tmp_path, monkeypatch):
    repo, _, fixed = p4
    monkeypatch.setattr(sys, "executable", str(bare_python(tmp_path)))
    with pytest.raises(rerun.RerunError, match="pytest"):
        rerun.rerun(repo, "ex-b", fixed)
    assert rerun_count(repo) == 0


def test_the_named_interpreter_runs_the_example(p4, capsys, monkeypatch):
    repo, _, fixed = p4
    python = sys.executable
    monkeypatch.setattr(sys, "executable", "not-an-interpreter")
    code, out = cli_run(repo, capsys, "rerun", "ex-b", "--commit", fixed, "--python", python)
    assert (code, out["outcome"]) == (0, "passed")


def test_an_interpreter_that_does_not_exist_is_refused(p4, tmp_path, capsys):
    repo, _, fixed = p4
    code, out = cli_run(repo, capsys, "rerun", "ex-b", "--commit", fixed,
                        "--python", str(tmp_path / "missing-python"))
    assert code == 2 and "missing-python" in out["error"]
    assert rerun_count(repo) == 0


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


SRC_TEST = "import toy\n\n\ndef test_example():\n    assert toy.RULE == 'new'\n"


def installed(tmp_path: Path, monkeypatch, *folders: Path) -> None:
    """A stand-in for installing a project: ``folders`` join the end of the interpreter's path."""
    site = tmp_path / "site"
    site.mkdir()
    lines = "".join(f"sys.path.append({str(folder)!r})\n" for folder in folders)
    (site / "sitecustomize.py").write_text("import sys\n" + lines, encoding="utf-8")
    monkeypatch.setenv("PYTHONPATH", str(site))


@pytest.mark.parametrize("package", ["src/toy/__init__.py", "lib/python/toy/__init__.py"])
def test_an_editable_install_cannot_lend_the_commit_uncommitted_code(
        tmp_path, capsys, monkeypatch, package):
    repo, bad = one_example(tmp_path, capsys, {package: "RULE = 'old'\n"}, SRC_TEST)
    (repo / package).write_text("RULE = 'new'\n", encoding="utf-8")
    installed(tmp_path, monkeypatch, (repo / package).parents[1])
    assert rerun.rerun(repo, "ex-a", bad)["body"]["outcome"] == "failed"
    git(repo, "commit", "-qam", "fix")
    fixed = git(repo, "rev-parse", "HEAD")
    (repo / package).write_text("RULE = 'old'\n", encoding="utf-8")
    assert rerun.rerun(repo, "ex-a", fixed)["body"]["outcome"] == "passed"


def refused(repo: Path, commit: str, why: str) -> None:
    before = entries(repo)
    with pytest.raises(rerun.RerunError, match=why):
        rerun.rerun(repo, "ex-a", commit)
    assert entries(repo) == before


def test_a_module_only_the_main_checkout_has_is_refused_unrecorded(tmp_path, capsys, monkeypatch):
    repo, commit = one_example(tmp_path, capsys, {"README": "no toy here\n"}, SRC_TEST)
    commit_file(repo, "src/toy/__init__.py", "RULE = 'new'\n")
    installed(tmp_path, monkeypatch, repo / "src")
    refused(repo, commit, "module toy was imported from the main checkout")


def test_an_installed_copy_of_the_project_is_refused_unrecorded(tmp_path, capsys, monkeypatch):
    repo, commit = one_example(tmp_path, capsys, {"src/toy/__init__.py": "RULE = 'old'\n"},
                               SRC_TEST)
    copy = tmp_path / "copy"
    (copy / "toy").mkdir(parents=True)
    (copy / "toy" / "__init__.py").write_text("RULE = 'new'\n", encoding="utf-8")
    installed(tmp_path, monkeypatch, copy)
    refused(repo, commit, "module toy was imported from an installed copy")


@pytest.mark.parametrize("vendored", ["app/toy", "app/_vendor/toy"])
def test_a_dependency_the_commit_only_vendors_is_not_refused(
        tmp_path, capsys, monkeypatch, vendored):
    repo, commit = one_example(
        tmp_path, capsys, {"app/__init__.py": "", f"{vendored}/__init__.py": "RULE = 'old'\n",
                           "scripts/__main__.py": ""},
        SRC_TEST)
    copy = tmp_path / "copy"
    (copy / "toy").mkdir(parents=True)
    (copy / "toy" / "__init__.py").write_text("RULE = 'new'\n", encoding="utf-8")
    installed(tmp_path, monkeypatch, copy)
    assert rerun.rerun(repo, "ex-a", commit)["body"]["outcome"] == "passed"
