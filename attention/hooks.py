"""Claude Code hooks for the stale-context slice (plan 11, stage 1).

Each reads the hook's JSON on stdin and prints its answer. In a repository with neither a ledger
nor its anchor they do nothing. They are accident guards: the agent runs as the same user, and
Claude Code goes on when a hook is missing, crashes or times out.

* ``session-start`` (``SessionStart``): records what the session is shown and shows it.
* ``before-git`` (``PreToolUse``): refuses a push that ``attention.push`` has a reason against,
  and says how to go on. It writes nothing.
* ``after-git`` (``PostToolUse`` and ``PostToolUseFailure``): records commits the session made
  and, once a remote-tracking ref shows HEAD was sent, that the push was checked. It runs after a
  failure too, since ``git commit && tests`` can commit and then fail.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from attention import place, push, sessions, stale
from worldview import ledger, model

SESSION_START = "session-start"
BEFORE_GIT = "before-git"
AFTER_GIT = "after-git"
EVENTS = (SESSION_START, BEFORE_GIT, AFTER_GIT)
_REFUSALS = (place.PlaceError, stale.StaleContextError, model.WorldviewError, ledger.LedgerError,
             OSError, ValueError)


class NotInstalled(RuntimeError):
    """The settings would name a command that is not there."""


def _context(event: str, text: str) -> dict:
    return {"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}}


def session_start(payload: dict) -> dict | None:
    directory = Path(payload["cwd"])
    if not place.participates(directory):
        return None
    try:
        repo = place.repository(directory)
        shown = sessions.show(repo, payload["session_id"], fresh=payload.get("source") == "clear")
        text = sessions.briefing(repo, shown)
    except _REFUSALS as exc:
        text = (f"Prefrontal: this repository records its decisions, but they cannot be shown "
                f"here: {exc}. Tell the operator; do not assume older notes are current.")
    return _context("SessionStart", text)


def _deny(reason: str) -> dict:
    return {"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny",
        "permissionDecisionReason": f"Prefrontal held this push: {reason}"}}


def _command(payload: dict) -> tuple[str, bool]:
    return payload["tool_input"]["command"], payload.get("tool_name") == "PowerShell"


def _contains(repo: Path, head: str):
    def contains(commit: str) -> bool:
        return subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", commit,
                               head], capture_output=True).returncode == 0
    return contains


def _check(repo: Path, session: str) -> tuple[str, str, list[str]]:
    """The branch, HEAD and why it may not be pushed."""
    branch = place.branch(repo)
    if branch is None:
        raise push.Unreadable("HEAD is detached, so this work cannot be followed; check out a "
                              "branch first")
    head = place.git(repo, "rev-parse", "--verify", "HEAD^{commit}")
    entries = ledger.read(repo / place.LEDGER)
    return branch, head, push.refusals(entries, session, branch, head, _contains(repo, head))


def _configured(repo: Path, pattern: str) -> str:
    done = subprocess.run(["git", "-C", str(repo), "config", "--get-regexp", pattern],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    return done.stdout.strip()


def _sends_head(repo: Path, wanted: push.Push) -> None:
    branch = place.branch(repo)
    if wanted.source is None:
        odd = _configured(repo, r"^(remote\..*\.(push|mirror)|push\.default)$")
        if any(not line.lower().startswith("push.default ")
               or line.split()[-1].lower() not in ("simple", "current", "upstream", "nothing")
               for line in odd.splitlines()):
            raise push.Unreadable(f"git is configured to push more than HEAD by default; "
                                  f"{push.ALONE}")
    elif wanted.source not in ("HEAD", "@", branch, f"refs/heads/{branch}"):
        raise push.Unreadable(f"`{wanted.source}` is not the checked-out branch, so its commit "
                              f"was not checked; check it out, or {push.ALONE}")


def before_git(payload: dict) -> dict | None:
    command, powershell = _command(payload)
    if "push" not in command:
        return None
    directory = Path(payload["cwd"])
    try:
        wanted = push.read(command, powershell=powershell)
        if wanted is None or not wanted.sends:
            return None
        if wanted.directory is not None:
            directory = directory / wanted.directory
            if not directory.is_dir():
                directory = Path(payload["cwd"])
                raise push.Unreadable(f"`-C {wanted.directory}` names no directory; {push.ALONE}")
        if not place.participates(directory):
            return None
        repo = place.repository(directory)
        _sends_head(repo, wanted)
        _, _, reasons = _check(repo, payload["session_id"])
    except (push.Unreadable, *_REFUSALS) as exc:
        return _deny(str(exc)) if place.participates(directory) else None
    return _deny("; ".join(reasons)) if reasons else None


def after_git(payload: dict) -> dict | None:
    command, powershell = _command(payload)
    if "push" not in command and not push.makes_commits(command, powershell=powershell):
        return None
    directory = Path(payload["cwd"])
    if not place.participates(directory):
        return None
    try:
        _record(place.repository(directory), payload["session_id"], command, powershell)
    except (push.Unreadable, *_REFUSALS) as exc:
        return _context(payload.get("hook_event_name", "PostToolUse"),
                        f"Prefrontal could not record this git command: {exc}")
    return None


def _record(repo: Path, session: str, command: str, powershell: bool) -> None:
    path = repo / place.LEDGER
    branch = place.branch(repo)
    if branch is None:
        return
    head = place.git(repo, "rev-parse", "--verify", "HEAD^{commit}")

    def record(kind: str, body: dict) -> None:
        stale.check_next(ledger.read(path), kind, body)
        ledger.append(path, kind, body)

    if push.makes_commits(command, powershell=powershell):
        known = [work.commit for work in stale.work(ledger.read(path))
                 if (work.session, work.branch) == (session, branch)]
        shown = sessions.latest(ledger.read(path), session)
        if head not in known and (shown is None or head != shown.commit):
            record(stale.WORK_COMMITTED, {"session": session, "branch": branch, "commit": head})
    try:
        wanted = push.read(command, powershell=powershell)
    except push.Unreadable:
        return
    if wanted is None or not wanted.sends or wanted.directory is not None:
        return
    if not place.git(repo, "for-each-ref", f"--points-at={head}", "refs/remotes"):
        return  # not sent, or sent to a bare address, which leaves nothing to see
    _, _, reasons = _check(repo, session)
    if reasons:
        return
    run = sessions.latest(ledger.read(path), session).run
    if any((check.run, check.branch, check.commit) == (run, branch, head)
           for check in stale.push_checks(ledger.read(path))):
        return
    record(stale.RUN_DISPATCHED, {"run": run, "commit": head, "by": "prefrontal"})
    record(stale.PUSH_CHECKED, {"run": run, "branch": branch, "commit": head})


_HANDLERS = {SESSION_START: session_start, BEFORE_GIT: before_git, AFTER_GIT: after_git}


def main(event: str) -> int:
    answer = _HANDLERS[event](json.loads(sys.stdin.buffer.read().decode("utf-8")))
    if answer is not None:
        sys.stdout.write(json.dumps(answer) + "\n")
    return 0


def _executable() -> str:
    """This command's own absolute path: hooks run it without a shell, wherever PATH points."""
    for name in (sys.argv[0], "prefrontal"):
        found = shutil.which(name)
        if found and Path(found).stem.lower() == "prefrontal":
            return os.path.abspath(found)
    raise NotInstalled("prefrontal is not installed as a command; install the package first")


def settings() -> dict:
    """The block to merge into the user settings, ``~/.claude/settings.json``."""
    def call(event: str) -> dict:
        return {"type": "command", "command": _executable(), "args": ["hook", event],
                "timeout": 60}

    def on_git(event: str) -> list[dict]:
        return [{"matcher": tool, "hooks": [{**call(event), "if": f"{tool}(git *)"}]}
                for tool in ("Bash", "PowerShell")]

    return {"hooks": {"SessionStart": [{"hooks": [call(SESSION_START)]}],
                      "PreToolUse": on_git(BEFORE_GIT), "PostToolUse": on_git(AFTER_GIT),
                      "PostToolUseFailure": on_git(AFTER_GIT)}}
