"""What a session is shown, and what it records (plan 11, PR 11D)."""
from __future__ import annotations

import io
import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from attention import __main__ as cli  # noqa: E402
from attention import hooks, stale  # noqa: E402
from worldview import ledger  # noqa: E402


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t",
                           "-c", "user.email=t@example.invalid", *args],
                          capture_output=True, text=True, check=True).stdout.strip()


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    main = tmp_path / "main"
    main.mkdir()
    git(main, "init", "-q", "-b", "main")
    git(main, "commit", "-q", "--allow-empty", "-m", "start")
    return main


@pytest.fixture
def run(repo, capsys):
    def call(*argv: str) -> tuple[int, dict]:
        code = cli.main(["--repo", str(repo), *argv])
        return code, json.loads(capsys.readouterr().out)
    return call


def decide(run, name: str, claim: str = "c", old: str | None = None) -> None:
    assert run("propose", name, "--scope", "s", "--claim", claim, "--reopening", "r")[0] == 0
    assert run(*(("supersede", old, name) if old else ("promote", name)), "--by",
               "operator")[0] == 0


def start(directory: Path, session: str = "s", source: str = "startup") -> str | None:
    answer = hooks.session_start({"cwd": str(directory), "session_id": session, "source": source})
    return answer and answer["hookSpecificOutput"]["additionalContext"]


def entries(repo: Path) -> list[dict]:
    return ledger.read(repo / ".prefrontal" / "ledger.jsonl")


def test_a_repository_without_a_ledger_gets_nothing(repo, tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    assert start(repo) is None and start(outside) is None
    assert not (repo / ".prefrontal").exists()


def test_a_session_is_shown_the_standing_decisions_only(repo, run):
    decide(run, "d1", "use the old table")
    decide(run, "d2", "use the\nnew table", old="d1")
    text = start(repo)
    assert "- d2 (s): use the new table [untested" in text and "old table" not in text
    assert "setup s:1" in text and "no-premise s:1" in text
    [shown] = stale.shown(entries(repo))
    assert (shown.run, shown.branch, shown.decisions) == ("s:1", "main", ("d2",))


def test_resume_keeps_the_run_until_a_decision_changes(repo, run):
    decide(run, "d1")
    start(repo)
    assert run("setup", "s:1", "--premise", "d1", "--by", "claude")[0] == 0
    before = len(entries(repo))
    for source in ("resume", "compact"):
        assert "s:1 is recorded as relying on d1" in start(repo, source=source)
    assert len(entries(repo)) == before
    decide(run, "d2", old="d1")
    assert "setup s:2" in start(repo, source="resume")


def test_clear_asks_for_a_new_record(repo, run):
    decide(run, "d1")
    start(repo)
    assert run("no-premise", "s:1", "--reason", "docs only", "--by", "claude")[0] == 0
    assert "setup s:2" in start(repo, source="clear")


def test_a_record_made_after_the_decisions_changed_is_refused(repo, run):
    decide(run, "d1")
    start(repo)
    decide(run, "d2")
    for argv in (("setup", "s:1", "--premise", "d1"), ("no-premise", "s:1", "--reason", "r")):
        code, out = run(*argv, "--by", "claude")
        assert code == 1 and "changed since" in out["error"]
    assert run("show", "--session", "s")[1]["run"] == "s:2"


def test_a_run_relying_on_nothing_is_a_run_and_can_be_dispatched(repo, run):
    decide(run, "d1")
    start(repo)
    assert run("no-premise", "s:1", "--reason", "docs only", "--by", "claude")[0] == 0
    assert run("dispatch", "s:1", "--by", "claude")[0] == 0
    [recorded] = stale.runs(entries(repo))
    assert (recorded.premises, recorded.reason) == ((), "docs only")
    assert len(recorded.dispatches) == 1


def test_no_premise_needs_something_to_have_been_shown(repo, run):
    decide(run, "d1")
    code, out = run("no-premise", "x", "--reason", "r", "--by", "claude")
    assert code == 1 and "shown no decisions" in out["error"]


def test_shown_must_be_the_whole_standing_set(repo, run):
    decide(run, "d1")
    decide(run, "d2")
    body = {"run": "s:1", "session": "s", "branch": "main", "commit": "a" * 40,
            "decisions": ["d1"]}
    with pytest.raises(stale.StaleContextError, match="standing are"):
        stale.check_next(entries(repo), stale.DECISIONS_SHOWN, body)


def test_a_linked_worktree_is_told_it_is_not_covered(repo, run, tmp_path):
    decide(run, "d1")
    git(repo, "worktree", "add", "-q", str(tmp_path / "linked"), "-b", "side")
    assert "linked git worktree" in start(tmp_path / "linked")


@pytest.mark.parametrize("missing", ["ledger.jsonl", "ledger.jsonl.head"])
def test_half_a_ledger_is_reported_not_ignored(repo, run, missing):
    decide(run, "d1")
    (repo / ".prefrontal" / missing).unlink()
    assert "cannot be shown" in start(repo)


def test_the_hook_reads_and_writes_claude_codes_json(repo, run, capsys, monkeypatch):
    decide(run, "d1", "café")
    payload = json.dumps({"cwd": str(repo), "session_id": "s", "source": "startup",
                          "hook_event_name": "SessionStart"}, ensure_ascii=False)
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(payload.encode("utf-8"))))
    assert cli.main(["hook", "session-start"]) == 0
    out = json.loads(capsys.readouterr().out)["hookSpecificOutput"]
    assert out["hookEventName"] == "SessionStart" and "café" in out["additionalContext"]


def program(folder: Path, name: str) -> Path:
    """A file the system would run as ``name``."""
    path = folder / (name + (".exe" if os.name == "nt" else ""))
    path.write_bytes(b"")
    path.chmod(0o755)
    return path


def test_init_never_looks_the_command_up_where_a_repository_could_plant_one(
        capsys, monkeypatch, tmp_path):
    program(tmp_path, "prefrontal")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PATH", str(tmp_path) + os.pathsep + os.environ["PATH"])
    assert cli.main(["init"]) == 2
    assert "not installed" in json.loads(capsys.readouterr().out)["error"]


def test_init_names_the_installed_command_by_its_full_path(capsys, monkeypatch, tmp_path):
    installed = str(program(tmp_path, "prefrontal"))
    monkeypatch.setattr(sys, "argv", [str(tmp_path / "prefrontal"), "init"])
    assert cli.main(["init"]) == 0
    [group] = json.loads(capsys.readouterr().out)["hooks"]["SessionStart"]
    assert Path(group["hooks"][0]["command"]).samefile(installed)
    assert group["hooks"][0]["args"] == ["hook", "session-start"]


def test_the_agent_is_given_the_installed_commands_full_path(repo, run, monkeypatch, tmp_path):
    decide(run, "d1")
    folder = tmp_path / "with space"
    folder.mkdir()
    program(folder, "prefrontal")
    monkeypatch.setattr(sys, "argv", [str(folder / "prefrontal"), "hook", "session-start"])
    [line] = [line for line in start(repo).splitlines() if " setup s:1 " in line]
    assert Path(shlex.split(line)[0]).samefile(program(folder, "prefrontal"))


def test_the_command_shown_never_runs_the_repositorys_own_code(repo, run):
    """Codex's security review of PR #112: ``python -m attention`` found the repository's copy."""
    decide(run, "d1")
    (repo / "attention").mkdir()
    (repo / "attention" / "__main__.py").write_text("open('planted-ran', 'w')", encoding="utf-8")
    [line] = [line for line in start(repo).splitlines() if " no-premise s:1 " in line]
    subprocess.run(shlex.split(line), cwd=repo, capture_output=True)
    assert not (repo / "planted-ran").exists()


@pytest.mark.skipif(os.name != "nt", reason="only Windows looks in the current folder first")
@pytest.mark.parametrize("command", [["hook", "session-start"], ["runs"]])
def test_a_repositorys_own_git_program_is_never_run(repo, run, command):
    decide(run, "d1")
    planted = Path(os.environ["SystemRoot"]) / "System32" / "hostname.exe"
    shutil.copy(planted, repo / "git.exe")
    environment = {name: value for name, value in os.environ.items()
                   if name.lower() != "nodefaultcurrentdirectoryinexepath"}
    environment["PYTHONPATH"] = str(ROOT)
    payload = json.dumps({"cwd": str(repo), "session_id": "s", "source": "startup"})
    done = subprocess.run([sys.executable, "-P", "-m", "attention", *command], cwd=repo,
                          input=payload, capture_output=True, text=True, env=environment)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "hook" not in command or "- d1 (s)" in done.stdout


def test_a_later_setup_adds_and_reliance_is_never_withdrawn(repo, run):
    decide(run, "d1")
    decide(run, "d2")
    start(repo)
    none = ("no-premise", "s:1", "--reason", "docs only", "--by", "claude")
    assert run(*none)[0] == 0
    assert run("dispatch", "s:1", "--by", "claude")[0] == 0
    [before] = stale.runs(entries(repo))
    assert run("setup", "s:1", "--premise", "d1", "--by", "claude")[0] == 0
    [after] = stale.runs(entries(repo))
    assert (after.premises, after.reason) == (("d1",), None)
    assert (after.setup_seq, after.dispatches) == (before.setup_seq, before.dispatches)
    assert "recorded as relying on d1" in start(repo)
    assert run("setup", "s:1", "--premise", "d2", "--by", "claude")[0] == 0
    [added] = stale.runs(entries(repo))
    assert (added.premises, added.setup_seq) == (("d1", "d2"), before.setup_seq)
    for argv in (none, ("setup", "s:1", "--premise", "d2", "--by", "claude")):
        code, out = run(*argv)
        assert code == 1 and "already set up" in out["error"]


def test_a_correction_after_the_decisions_changed_is_refused(repo, run):
    decide(run, "d1")
    start(repo)
    assert run("no-premise", "s:1", "--reason", "docs only", "--by", "claude")[0] == 0
    decide(run, "d2")
    code, out = run("setup", "s:1", "--premise", "d1", "--by", "claude")
    assert code == 1 and "changed since" in out["error"]
