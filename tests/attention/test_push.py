"""The push check (plan 11, PR 11E): what is read, what is refused, and what releases it."""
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
from attention import hooks, push, stale  # noqa: E402
from worldview import ledger  # noqa: E402


# Reading the command -----------------------------------------------------------------------

@pytest.mark.parametrize("command", [
    "git status", 'git commit -m "push it"', "git stash push -m x", "git log --grep push",
    'git commit -m "$(cat <<\'EOF\'\nexplain git push\nEOF\n)"', "echo push", "npm run push",
])
def test_not_a_push(command):
    assert push.read(command) is None


@pytest.mark.parametrize("command, remote, source", [
    ("git push", None, None),
    ("git push origin HEAD", "origin", "HEAD"),
    ("git push -u origin feature 2>&1 | tail -3", "origin", "feature"),
    ("git push --force-with-lease=x:abc origin +HEAD:feature", "origin", "HEAD"),
    ("git push && gh pr create --fill", None, None),
    ("git push > out.txt 2>&1", None, None),
    ("git.exe push -q origin HEAD", "origin", "HEAD"),
])
def test_a_plain_push_is_read(command, remote, source):
    for powershell in (False, True):
        found = push.read(command, powershell=powershell)
        assert (found.directory, found.remote, found.source, found.sends) == (
            None, remote, source, True)


@pytest.mark.parametrize("command", [
    "git push --dry-run", "git push -n origin x", "git push origin --delete old",
    "git push origin :old",
])
def test_a_push_that_sends_no_work_is_let_through(command):
    assert push.read(command).sends is False


@pytest.mark.parametrize("command", [
    "git commit -m x && git push", "cd sub && git push", "git add .\ngit push",
    "git -c push.default=matching push", "git --git-dir=x push", "GIT_DIR=x git push",
    "timeout 60 git push", "env A=1 git push", 'bash -c "git push"', "eval 'git push'",
    "git push origin a b", "git push --all", "git push --mirror", "git push --tags",
    "git push --follow-tags", "git push --some-new-flag", "git push origin $BRANCH",
    "git push origin $(git branch --show-current)", "git push origin `x`",
    "git push; git push", 'git push origin "unclosed',
])
def test_a_push_that_cannot_be_read_with_confidence_is_refused(command):
    with pytest.raises(push.Unreadable):
        push.read(command)


@pytest.mark.parametrize("command, places", [
    ("git commit -m x", ["."]), ("git add . && git commit -m x", ["."]), ("git pull", ["."]),
    ("git -c a=b cherry-pick x", ["."]), ("git switch main", []), ("git log", []),
    ("git -C a commit -m x", ["./a"]), ("git -C a -C b -c x=y commit -m x", ["./a/b"]),
    ("cd a && git -C b commit -m x", ["./b", "./a/b"]),
    ("(cd a && git commit -m x); git merge y", [".", "./a"]),
    ("(cd a && pwd); cd b && git commit -m x", [".", "./a", "./b", "./a/b"]),
    ("cd a | cat; cd b; git commit -m x", [".", "./a", "./b", "./a/b"]),
    ("{ cd a; git commit -m x; }", [".", "./a"]),
    ("if cd a; then git commit -m x; fi", [".", "./a"]),
    ("cd gone; cd b; git commit -m x", [".", "./b"]), ("git -C gone commit -m x", ["."]),
    ('bash -c "cd a && git commit -m x"', [".", "./a"]),
    ("git -C a log; cd b", []), ('git commit -m "unclosed', ["."]),
    ('git -C a commit -m "unclosed', ["./a"]),
])
def test_where_a_command_makes_commits(command, places):
    def enter(directory: str, name: str) -> str | None:
        return None if name == "gone" else f"{directory}/{name}"

    assert push.places(command, push.COMMITS, ".", enter) == places


def test_many_directory_changes_do_not_multiply(tmp_path):
    (tmp_path / "a").mkdir()
    command = "cd a; cd ..; " * 40 + "git commit -m x"
    found = push.places(command, push.COMMITS, tmp_path, hooks._enter)
    assert len(found) <= len(tmp_path.parents) + 2  # there, "a", and what `cd ..` may reach


# The rules, on a repository with a remote --------------------------------------------------

def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t",
                           "-c", "user.email=t@example.invalid", "-c", "core.autocrlf=false",
                           *args], capture_output=True, text=True, check=True).stdout.strip()


class Project:
    """A target repository, driven as Claude Code would drive it."""

    def __init__(self, root: Path, capsys):
        self.repo, self.capsys = root / "main", capsys
        self.repo.mkdir()
        git(root, "init", "-q", "--bare", str(root / "remote.git"))
        git(self.repo, "init", "-q", "-b", "main")
        git(self.repo, "remote", "add", "origin", str(root / "remote.git"))
        git(self.repo, "commit", "-q", "--allow-empty", "-m", "start")

    def run(self, *argv: str) -> tuple[int, dict]:
        code = cli.main(["--repo", str(self.repo), *argv])
        return code, json.loads(self.capsys.readouterr().out)

    def ok(self, *argv: str) -> None:
        code, out = self.run(*argv)
        assert code == 0, out

    def decide(self, name: str, old: str | None = None) -> None:
        self.ok("propose", name, "--scope", "s", "--claim", f"claim {name}", "--reopening", "r")
        self.ok(*(("supersede", old, name) if old else ("promote", name)), "--by", "operator")

    def start(self, session: str, source: str = "startup") -> None:
        hooks.session_start({"cwd": str(self.repo), "session_id": session, "source": source})

    def rely(self, run: str, *premises: str) -> None:
        flags = [word for premise in premises for word in ("--premise", premise)]
        self.ok("setup", run, *flags, "--by", "claude")

    def payload(self, session: str, command: str, tool: str = "Bash", cwd=None) -> dict:
        return {"cwd": str(cwd or self.repo), "session_id": session, "tool_name": tool,
                "tool_input": {"command": command}, "duration_ms": 1000}

    def held(self, session: str, command: str = "git push origin HEAD", **more) -> str | None:
        answer = hooks.before_git(self.payload(session, command, **more))
        if answer is None:
            return None
        said = answer["hookSpecificOutput"]
        assert said["permissionDecision"] == "deny"
        return said["permissionDecisionReason"]

    def commit(self, session: str, path: str = "a.txt", text: str | None = None) -> str:
        target = self.repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((text or f"{len(self.entries())}\n").encode())
        git(self.repo, "add", path)
        git(self.repo, "commit", "-q", "-m", "work")
        assert hooks.after_git(self.payload(session, "git commit -m work")) is None
        return git(self.repo, "rev-parse", "HEAD")

    def push(self, session: str, recorded: int = 1) -> None:
        before = len(stale.push_checks(self.entries()))
        assert self.held(session) is None
        git(self.repo, "push", "-q", "origin", "HEAD")
        assert hooks.after_git(self.payload(session, "git push origin HEAD")) is None
        assert len(stale.push_checks(self.entries())) == before + recorded

    def entries(self) -> list[dict]:
        return ledger.read(self.repo / ".prefrontal" / "ledger.jsonl")


@pytest.fixture
def project(tmp_path: Path, capsys) -> Project:
    made = Project(tmp_path, capsys)
    made.decide("d1")
    return made


def test_a_session_that_recorded_nothing_is_held_then_released_by_recording(project):
    assert "not recorded" in project.held("s")
    project.start("s")
    assert "setup s:1" in project.held("s")
    project.rely("s:1", "d1")
    assert project.held("s") is None


def test_two_commits_and_two_pushes_are_one_run(project):
    project.start("s")
    project.rely("s:1", "d1")
    first = project.commit("s")
    project.push("s")
    second = project.commit("s")
    project.push("s")
    [run] = stale.runs(project.entries())
    assert run.dispatches == (first, second)
    assert [check.commit for check in stale.push_checks(project.entries())] == [first, second]


def test_a_push_with_no_premises_is_let_through_and_recorded(project):
    project.start("s")
    project.ok("no-premise", "s:1", "--reason", "docs", "--by", "claude")
    project.commit("s")
    project.push("s")
    assert len(stale.push_checks(project.entries())) == 1


def test_any_change_to_the_standing_decisions_asks_for_a_new_record(project):
    project.start("s")
    project.ok("no-premise", "s:1", "--reason", "docs", "--by", "claude")
    project.decide("d2")
    assert "have changed" in project.held("s")
    project.start("s", "resume")  # being shown is not enough
    assert "s:2 has not recorded" in project.held("s")


def stale_work(project: Project) -> None:
    """Session s builds on d1 on a branch made after it started; d2 then replaces d1."""
    project.start("s")
    project.rely("s:1", "d1")
    git(project.repo, "switch", "-q", "-c", "feature")
    project.commit("s")
    project.decide("d2", old="d1")


@pytest.mark.parametrize("session", ["s", "later"])
def test_recording_again_does_not_release_work_built_on_the_old_decision(project, session):
    # Found by Codex on the plan: a new setup alone released the same commit. A later session,
    # which never saw d1, must not release it either.
    stale_work(project)
    project.ok("show", "--session", session)
    run = "s:2" if session == "s" else "later:1"
    project.rely(run, "d2")
    reason = project.held(session)
    assert "s:1" in reason and "'d1'" in reason and f"reassess {run} --ended d1" in reason
    project.ok("reassess", run, "--ended", "d1", "--reason", "rebuilt on d2", "--by", "claude")
    project.push(session)


def test_a_reassessment_covers_one_commit_until_it_is_pushed(project):
    stale_work(project)
    project.ok("show", "--session", "s")
    project.rely("s:2", "d2")
    project.ok("reassess", "s:2", "--ended", "d1", "--reason", "r", "--by", "claude")
    project.commit("s")
    assert "reassess" in project.held("s")
    project.ok("reassess", "s:2", "--ended", "d1", "--reason", "r", "--by", "claude")
    project.push("s")
    project.commit("s")  # later work builds on a push that was checked
    assert project.held("s") is None


def test_the_first_commit_after_a_checked_push_needs_no_second_check(project):
    # Plan 11: "later commits on that branch need no second check for the same ended decision".
    stale_work(project)
    project.ok("show", "--session", "s")
    project.rely("s:2", "d2")
    project.ok("reassess", "s:2", "--ended", "d1", "--reason", "r", "--by", "claude")
    project.push("s")
    project.commit("s")
    assert project.held("s") is None


def test_uncommitted_work_carried_past_the_change_is_still_held(project):
    project.start("s")
    project.rely("s:1", "d1")
    project.decide("d2", old="d1")
    project.ok("show", "--session", "s")
    project.rely("s:2", "d2")
    project.commit("s")
    assert "reassess" in project.held("s")


def test_work_by_a_run_that_never_said_what_it_relied_on_is_held(project):
    # Seen in the first live session: the agent committed before recording anything, then the
    # decision changed, so there was no recorded reliance to follow.
    project.start("s")
    project.commit("s")
    project.decide("d2", old="d1")
    for session, run in (("s", "s:2"), ("later", "later:1")):
        project.ok("show", "--session", session)
        project.rely(run, "d2")
        assert "s:1" in project.held(session) and "--ended d1" in project.held(session)


def test_work_committed_before_the_run_was_recorded_is_held_too(project):
    project.start("s")
    project.commit("s")
    project.rely("s:1", "d1")
    project.decide("d2", old="d1")
    project.ok("show", "--session", "s")
    project.rely("s:2", "d2")
    assert "--ended d1" in project.held("s")


def test_work_on_another_branch_is_not_held(project):
    stale_work(project)
    git(project.repo, "switch", "-q", "main")
    project.ok("show", "--session", "other")
    project.rely("other:1", "d2")
    project.commit("other", "b.txt")
    assert project.held("other") is None


def test_an_unrelated_decision_ending_holds_nothing_built_on_others(project):
    project.decide("e1")
    project.start("s")
    project.rely("s:1", "d1")
    project.commit("s")
    project.decide("e2", old="e1")
    project.ok("show", "--session", "s")
    project.rely("s:2", "d1")
    assert project.held("s") is None


def test_a_linked_example_must_pass_even_if_the_run_leaves_its_decision_out(project):
    test = "tests/test_value.py"
    project.start("s")
    project.rely("s:1", "d1")
    project.commit("s", "value.py", "VALUE = 1\n")
    project.ok("propose", "d2", "--scope", "s", "--claim", "c", "--reopening", "r")
    (project.repo / "tests").mkdir()
    (project.repo / test).write_text("import pathlib\n\n\ndef test_value():\n"
                                     "    assert pathlib.Path('value.py').read_text() == "
                                     "'VALUE = 2\\n'\n")
    git(project.repo, "add", test)
    git(project.repo, "commit", "-q", "-m", "example")
    project.ok("link", "ex", "--premise", "d2", "--test-id", f"{test}::test_value", "--by", "c")
    project.ok("supersede", "d1", "d2", "--by", "operator")
    project.ok("show", "--session", "s")
    project.ok("no-premise", "s:2", "--reason", "none", "--by", "claude")
    assert "'ex' is untested" in project.held("s")
    code, out = project.run("reassess", "s:2", "--ended", "d1", "--reason", "r", "--by", "c")
    assert code == 1 and "must pass" in out["error"]
    assert project.run("rerun", "ex")[0] == 1
    assert "'ex' is failed" in project.held("s")
    project.commit("s", "value.py", "VALUE = 2\n")
    project.ok("rerun", "ex")
    assert project.held("s") is None


def test_work_can_be_released_when_nothing_replaces_the_decision(project):
    stale_work(project)
    path = project.repo / ".prefrontal" / "ledger.jsonl"
    ledger.append(path, "belief_retired", {"id": "d2", "by": "operator", "simulated": False})
    project.ok("show", "--session", "s")
    project.ok("no-premise", "s:2", "--reason", "nothing stands", "--by", "claude")
    assert "nothing in its place" in project.held("s")
    project.ok("reassess", "s:2", "--ended", "d1", "--reason", "removed it", "--by", "claude")
    assert project.held("s") is None


def test_only_the_checked_out_branch_may_be_sent(project):
    project.start("s")
    project.rely("s:1", "d1")
    git(project.repo, "branch", "other")
    assert "not the checked-out branch" in project.held("s", "git push origin other")
    assert project.held("s", "git push origin main") is None
    git(project.repo, "config", "push.default", "matching")
    assert "configured" in project.held("s", "git push")
    git(project.repo, "switch", "-q", "--detach")
    assert "detached" in project.held("s")


def test_both_shells_and_another_directory_are_checked(project, tmp_path):
    for tool in ("Bash", "PowerShell"):
        assert "not recorded" in project.held("s", tool=tool)
        assert "before or around" in project.held("s", "git add .; git push", tool=tool)
    assert "not recorded" in project.held("s", "git -C main push", cwd=tmp_path)


def test_a_repository_without_a_ledger_is_never_held(tmp_path):
    git(tmp_path, "init", "-q")
    for command in ("git push", "git commit -m x && git push", "git push --all"):
        payload = {"cwd": str(tmp_path), "session_id": "s", "tool_name": "Bash",
                   "tool_input": {"command": command}}
        assert hooks.before_git(payload) is None and hooks.after_git(payload) is None


def test_a_broken_ledger_or_a_linked_worktree_holds_the_push(project, tmp_path):
    git(project.repo, "worktree", "add", "-q", str(tmp_path / "linked"), "-b", "side")
    assert "linked git worktree" in project.held("s", cwd=tmp_path / "linked")
    (project.repo / ".prefrontal" / "ledger.jsonl").unlink()
    assert "does not" in project.held("s")
    said = hooks.after_git(project.payload("s", "git commit -m x"))
    assert "could not record" in said["hookSpecificOutput"]["additionalContext"]


def test_a_push_that_did_not_happen_is_not_recorded(project):
    project.start("s")
    project.rely("s:1", "d1")
    project.commit("s")
    assert project.held("s") is None
    hooks.after_git(project.payload("s", "git push origin HEAD | tail -1"))
    assert stale.push_checks(project.entries()) == []


def test_a_failed_push_is_not_recorded_because_an_earlier_one_went_out(project, monkeypatch):
    # Found by Codex: any remote-tracking ref at HEAD was taken as proof of this push.
    project.start("s")
    project.rely("s:1", "d1")
    project.commit("s")
    with monkeypatch.context() as earlier:
        earlier.setenv("GIT_COMMITTER_DATE", "2026-01-01T00:00:00Z")
        project.push("s", recorded=0)
    git(project.repo, "remote", "add", "backup", str(project.repo / "nowhere"))
    project.start("later")
    project.rely("later:1", "d1")
    for command in ("git push nowhere HEAD", "git push backup HEAD", "git push origin HEAD"):
        assert project.held("later", command) is None
        hooks.after_git({**project.payload("later", command),
                         "hook_event_name": "PostToolUseFailure"})
    assert stale.push_checks(project.entries()) == []
    assert stale.runs(project.entries())[-1].dispatches == ()


def test_a_push_to_another_remote_just_now_does_not_count(project):
    project.start("s")
    project.rely("s:1", "d1")
    project.commit("s")
    git(project.repo, "push", "-q", "origin", "HEAD")
    hooks.after_git(project.payload("s", "git push nowhere HEAD"))
    assert stale.push_checks(project.entries()) == []


def test_a_push_that_went_out_before_a_later_command_failed_is_recorded(project):
    project.start("s")
    project.rely("s:1", "d1")
    project.commit("s")
    git(project.repo, "push", "-q", "origin", "HEAD")
    hooks.after_git({**project.payload("s", "git push && false"),
                     "hook_event_name": "PostToolUseFailure"})
    assert len(stale.push_checks(project.entries())) == 1


@pytest.mark.parametrize("command", ["git -C main commit -m work", "cd main && git commit -m work"])
def test_work_committed_from_another_directory_is_followed(project, tmp_path, command):
    # Found by Codex: only the hook's own directory was looked at, so the commit went unrecorded.
    project.start("s")
    project.rely("s:1", "d1")
    git(project.repo, "commit", "-q", "--allow-empty", "-m", "work")
    assert hooks.after_git(project.payload("s", command, cwd=tmp_path)) is None
    assert len(stale.work(project.entries())) == 1
    project.decide("d2", old="d1")
    project.ok("show", "--session", "s")
    project.rely("s:2", "d2")
    assert "--ended d1" in project.held("s")


def test_a_push_from_another_directory_is_recorded(project, tmp_path):
    project.start("s")
    project.rely("s:1", "d1")
    project.commit("s")
    git(project.repo, "push", "-q", "origin", "HEAD")
    hooks.after_git(project.payload("s", "git -C main push origin HEAD", cwd=tmp_path))
    assert len(stale.push_checks(project.entries())) == 1


@pytest.mark.skipif(sys.platform != "win32", reason="Git Bash paths")
def test_a_git_bash_path_names_the_same_directory(project, tmp_path):
    full = project.repo.resolve().as_posix()
    shell = f"/{full[0].lower()}{full[2:]}"
    assert "not recorded" in project.held("s", f"git -C {shell} push", cwd=tmp_path)


def test_reassessing_a_standing_decision_is_refused(project):
    project.start("s")
    project.rely("s:1", "d1")
    code, out = project.run("reassess", "s:1", "--ended", "d1", "--reason", "r", "--by", "c")
    assert code == 1 and "not an ended decision" in out["error"]


def test_the_settings_cover_both_shells(monkeypatch, tmp_path):
    monkeypatch.setattr(hooks.sessions, "executable", lambda: str(tmp_path / "prefrontal"))
    wired = hooks.settings()["hooks"]
    for event in ("PreToolUse", "PostToolUse", "PostToolUseFailure"):
        assert [(g["matcher"], g["hooks"][0]["if"]) for g in wired[event]] == [
            ("Bash", "Bash(git *)"), ("PowerShell", "PowerShell(git *)")]


@pytest.mark.parametrize("command", [
    "git -C main push --all origin", "git -C main push origin $BRANCH", "cd main && git push",
    "git -C main -c a=b push", 'bash -c "git -C main push"', 'git -C main push origin "unclosed',
    "(cd other && pwd); cd main && git push --all",
])
def test_an_unreadable_push_is_refused_in_the_repository_it_names(project, tmp_path, command):
    # Found by Codex: only the hook's own directory was looked at once the command was unreadable.
    (tmp_path / "other").mkdir()
    assert project.held("s", command, cwd=tmp_path)
    assert project.held("s", command.replace("main", "other"), cwd=tmp_path) is None


def test_work_committed_after_a_subshell_is_followed(project, tmp_path):
    (tmp_path / "other").mkdir()
    project.start("s")
    git(project.repo, "commit", "-q", "--allow-empty", "-m", "work")
    command = "(cd other && pwd); cd main && git commit --allow-empty -m work"
    assert hooks.after_git(project.payload("s", command, cwd=tmp_path)) is None
    assert len(stale.work(project.entries())) == 1


UP_TO_DATE = {"stdout": "Everything up-to-date", "stderr": "", "interrupted": False}


def sent_early(project: Project) -> None:
    """Work on d1 is on the remote already when d2 replaces d1 and the work is reassessed."""
    stale_work(project)
    git(project.repo, "push", "-q", "origin", "HEAD")
    for ref in ("refs/remotes/origin/feature",):  # as if that push were long ago
        git(project.repo, "update-ref", "-d", ref)
    git(project.repo, "fetch", "-q", "origin")
    project.ok("show", "--session", "s")
    project.rely("s:2", "d2")
    project.ok("reassess", "s:2", "--ended", "d1", "--reason", "r", "--by", "claude")
    assert project.held("s") is None


def test_a_checked_push_with_nothing_to_send_releases_later_work(project):
    # Found by Codex: git logs no update, so the check was dropped and the next commit was held.
    sent_early(project)
    hooks.after_git({**project.payload("s", "git push origin HEAD 2>&1 | tail -3"),
                     "tool_response": UP_TO_DATE})
    assert len(stale.push_checks(project.entries())) == 1
    project.commit("s")
    assert project.held("s") is None


@pytest.mark.parametrize("command, more", [
    ("git push origin HEAD", {"error": "Exit code 128\nfatal: unable to access"}),
    ("git push origin HEAD", {"tool_response": {"stdout": "", "stderr": ""}}),
    ("git push backup HEAD", {"tool_response": UP_TO_DATE}),
])
def test_an_unconfirmed_push_is_not_taken_as_up_to_date(project, command, more):
    sent_early(project)
    hooks.after_git({**project.payload("s", command), **more})
    assert stale.push_checks(project.entries()) == []


@pytest.mark.parametrize("key, value, flag", [
    ("push.followTags", "true", "--no-follow-tags"),
    ("push.recurseSubmodules", "on-demand", "--no-recurse-submodules"),
    ("push.recurseSubmodules", "only", "--no-recurse-submodules"),
    ("submodule.recurse", "true", "--no-recurse-submodules"),
])
def test_git_configured_to_send_more_than_head_is_refused(project, key, value, flag):
    # Found by Codex: tags, and commits in submodules, went out with an explicit HEAD.
    project.start("s")
    project.rely("s:1", "d1")
    git(project.repo, "config", key, value)
    for rest in ("", " origin HEAD"):
        assert flag in project.held("s", f"git push{rest}")
        assert project.held("s", f"git push {flag}{rest}") is None
    git(project.repo, "config", key, "false" if "ecurse" not in key else "no")
    assert project.held("s") is None


def test_the_check_does_no_more_replays_or_git_calls_as_history_grows(project, monkeypatch):
    # Found by Codex: every past run was another replay, until the hook ran out of time and the
    # push went through.
    counts = {"replays": 0, "git": 0}
    replay, run = stale.model.replay, subprocess.run

    def counted(name, call):
        def wrapper(*args, **kwargs):
            counts[name] += 1
            return call(*args, **kwargs)
        return wrapper

    project.start("s")
    project.rely("s:1", "d1")
    project.commit("s")
    project.push("s")
    project.decide("d2", old="d1")
    project.ok("show", "--session", "last")
    project.rely("last:1", "d2")
    project.commit("last")
    project.ok("reassess", "last:1", "--ended", "d1", "--reason", "r", "--by", "claude")
    project.push("last")
    seen = []
    for more in (0, 6):
        for number in range(more):
            name = f"m{number}"
            project.ok("show", "--session", name)
            project.rely(f"{name}:1", "d2")
            project.commit(name)
            project.push(name)
        with monkeypatch.context() as watched:
            watched.setattr(stale.model, "replay", counted("replays", replay))
            watched.setattr(subprocess, "run", counted("git", run))
            counts.update(replays=0, git=0)
            assert project.held("last") is None
        seen.append(dict(counts))
    assert seen[0] == seen[1]


def test_a_run_that_said_none_apply_is_followed_once_it_corrects_that(project):
    project.start("s")
    project.ok("no-premise", "s:1", "--reason", "docs", "--by", "claude")
    project.commit("s")
    project.push("s")
    project.rely("s:1", "d1")  # after the push: the correction covers the work already made
    assert project.held("s") is None
    project.decide("d2", old="d1")
    project.start("t")
    project.rely("t:1", "d2")
    assert "holds work by s:1 that relied on 'd1'" in project.held("t")


def test_work_is_followed_for_a_decision_added_after_it(project):
    project.decide("d2")
    project.start("s")
    project.rely("s:1", "d1")
    project.commit("s")
    project.push("s")
    project.rely("s:1", "d2")
    project.decide("d3", old="d2")
    project.start("t")
    project.rely("t:1", "d1")
    assert "holds work by s:1 that relied on 'd2'" in project.held("t")


def test_adding_a_decision_does_not_drop_the_one_that_holds(project):
    project.decide("d2")
    project.start("s")
    project.rely("s:1", "d1")
    project.commit("s")
    project.rely("s:1", "d2")
    project.decide("d3", old="d1")
    project.start("t")
    project.rely("t:1", "d2")
    assert "holds work by s:1 that relied on 'd1'" in project.held("t")
