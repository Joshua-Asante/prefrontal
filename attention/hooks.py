"""Claude Code hooks for the stale-context slice (plan 11, stage 1).

Each reads the hook's JSON on stdin and prints its answer. In a repository with neither a ledger
nor its anchor they do nothing. They are accident guards: the agent runs as the same user, and
Claude Code goes on when a hook is missing, crashes or times out.

* ``session-start`` (``SessionStart``): records what the session is shown and shows it.
* ``before-git`` (``PreToolUse``): refuses a push that ``attention.push`` has a reason against,
  and says how to go on. It writes nothing.
* ``after-git`` (``PostToolUse`` and ``PostToolUseFailure``): records commits the session made
  and, when git's own log shows this command sent HEAD, that the push was checked. It runs after
  a failure too, since ``git commit && tests`` can commit and then fail.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

from attention import place, push, sessions, stale
from worldview import ledger, model

SESSION_START = "session-start"
BEFORE_GIT = "before-git"
AFTER_GIT = "after-git"
EVENTS = (SESSION_START, BEFORE_GIT, AFTER_GIT)
_REFUSALS = (place.PlaceError, stale.StaleContextError, model.WorldviewError, ledger.LedgerError,
             OSError, ValueError)
_LATENESS = 5  # seconds the hook may take to start; git logs a push to the second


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


def _enter(directory: Path, name: str) -> Path | None:
    """``name`` as a shell in ``directory`` reads it; ``None`` when it is no directory."""
    if os.name == "nt":
        name = re.sub(r"^/([A-Za-z])(?=/|$)", r"\1:/", name)  # Git Bash's /c/Users
    try:
        found = Path(os.path.normpath(directory / Path(name).expanduser()))
        return found if found.is_dir() else None
    except (OSError, RuntimeError, ValueError):
        return None


def _contained(repo: Path, head: str):
    """Asks git once about any number of commits, since a branch gathers checks as it lives."""
    def ask(commits: set[str], *args: str) -> list[str]:
        asked = "".join(f"{commit}\n" for commit in commits).encode()  # bytes: git wants no \\r
        done = subprocess.run(["git", "-C", str(repo), *args], input=asked, capture_output=True)
        if done.returncode != 0:
            raise place.PlaceError(f"git {args[0]}: {done.stderr.decode(errors='replace').strip()}")
        return done.stdout.decode().splitlines()

    def contained(commits: set[str]) -> set[str]:
        # git may have dropped a commit that no branch holds any more.
        here = {line.split()[0] for line in ask(commits, "cat-file", "--batch-check")
                if line.split()[1] == "commit"}
        return here - set(ask(here | {f"^{head}"}, "rev-list", "--stdin"))
    return contained


def _check(repo: Path, session: str) -> tuple[str, str, list[str]]:
    """The branch, HEAD and why it may not be pushed."""
    branch = place.branch(repo)
    if branch is None:
        raise push.Unreadable("HEAD is detached, so this work cannot be followed; check out a "
                              "branch first")
    head = place.git(repo, "rev-parse", "--verify", "HEAD^{commit}")
    entries = ledger.read(repo / place.LEDGER)
    return branch, head, push.refusals(entries, session, branch, head, _contained(repo, head))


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
    elif wanted.source not in ("HEAD", "@", f"refs/heads/{branch}"):
        matches = wanted.source == branch
        if matches and wanted.source.startswith(("refs/", "heads/")):
            # A literal branch name may double as a spelling of another ref.
            resolved = place.git(repo, "rev-parse", "--symbolic-full-name", "--verify",
                                 wanted.source)
            matches = resolved == f"refs/heads/{branch}"
        if not matches:
            raise push.Unreadable(f"`{wanted.source}` is not the checked-out branch or is "
                                  f"ambiguous, so its commit was not checked; check it out, "
                                  f"or {push.ALONE}")
    # These add to what is sent even when the command names HEAD. The last line is what counts.
    for pattern, flag, more in (
            (r"^push\.followtags$", "--no-follow-tags", "tags"),
            (r"^(push\.recursesubmodules|submodule\.recurse)$", "--no-recurse-submodules",
             "commits in submodules")):
        value = _configured(repo, pattern).lower().rpartition("\n")[2].partition(" ")[2]
        if (flag not in wanted.flags and _configured(repo, pattern)
                and value not in ("no", "off", "false", "0", "check")):
            raise push.Unreadable(f"git is configured to send {more} too, which are not checked; "
                                  f"add `{flag}` to the push")


def before_git(payload: dict) -> dict | None:
    command, powershell = _command(payload)
    if "push" not in command:
        return None
    directory = Path(payload["cwd"])
    try:
        wanted = push.read(command, powershell=powershell)
    except push.Unreadable as exc:
        named = push.places(command, {"push"}, directory, _enter, powershell=powershell)
        return _deny(str(exc)) if any(map(place.participates, [directory, *named])) else None
    if wanted is None or not wanted.sends:
        return None
    try:
        if wanted.directory is not None:
            named = _enter(directory, wanted.directory)
            if named is None:
                raise push.Unreadable(f"`-C {wanted.directory}` names no directory; {push.ALONE}")
            directory = named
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
    start = Path(payload["cwd"])
    failures = []

    def attempt(directory: Path, record, *args) -> None:
        if not place.participates(directory):
            return
        try:
            record(place.repository(directory), payload["session_id"], *args)
        except (push.Unreadable, *_REFUSALS) as exc:
            if str(exc) not in failures:
                failures.append(str(exc))

    for directory in push.places(command, push.COMMITS, start, _enter, powershell=powershell):
        attempt(directory, _record_commit)
    try:
        wanted = push.read(command, powershell=powershell)
    except push.Unreadable:
        wanted = None
    if wanted is not None and wanted.sends:
        directory = start if wanted.directory is None else _enter(start, wanted.directory)
        # The hook starts after the command ends, so its start is known only roughly.
        since = time.time() - payload.get("duration_ms", 0) / 1000 - _LATENESS
        if directory is not None:
            attempt(directory, _record_push, wanted.remote, since, _said_up_to_date(payload))
    if failures:
        return _context(payload.get("hook_event_name", "PostToolUse"),
                        f"Prefrontal could not record this git command: {'; '.join(failures)}")
    return None


def _record(repo: Path, kind: str, body: dict) -> None:
    path = repo / place.LEDGER
    stale.check_next(ledger.read(path), kind, body)
    ledger.append(path, kind, body)


def _record_commit(repo: Path, session: str) -> None:
    branch = place.branch(repo)
    if branch is None:
        return
    head = place.git(repo, "rev-parse", "--verify", "HEAD^{commit}")
    entries = ledger.read(repo / place.LEDGER)
    known = [work.commit for work in stale.work(entries)
             if work.other_branch is None and (work.session, work.branch) == (session, branch)]
    shown = sessions.latest(entries, session)
    if head not in known and (shown is None or head != shown.commit):
        _record(repo, stale.WORK_COMMITTED,
                {"session": session, **stale.branch_fields(branch), "commit": head})


def _default_remote(repo: Path, branch: str) -> str:
    """Where ``git push`` goes when it names no remote."""
    for key in (f"branch.{branch}.pushRemote", "remote.pushDefault", f"branch.{branch}.remote"):
        done = subprocess.run(["git", "-C", str(repo), "config", "--get", key],
                              capture_output=True, text=True, encoding="utf-8", errors="replace")
        if done.returncode == 0:
            return done.stdout.strip()
    return "origin"


def _said_up_to_date(payload: dict) -> bool:
    """Whether git said the remote already had it all, which it says only when that is so."""
    answer = payload.get("tool_response")
    texts = [*(answer.values() if isinstance(answer, dict) else [answer]), payload.get("error")]
    return any(re.search(r"^Everything up-to-date\s*$", text, re.M)
               for text in texts if isinstance(text, str))


def _was_sent(repo: Path, remote: str, head: str, since: float, up_to_date: bool) -> bool:
    """Whether ``remote`` took ``head`` since then, or git said it had it already.

    git logs a push only when the remote took something new. One that failed adds no entry, and
    neither does one to a bare address.
    """
    refs = place.git(repo, "for-each-ref", "--format=%(refname)", f"--points-at={head}",
                     f"refs/remotes/{remote}/").splitlines()
    if refs and up_to_date:
        return True
    for ref in refs:
        for line in place.git(repo, "reflog", "show", "--date=unix", "--format=%H %gd %gs",
                              ref, "--").splitlines():
            logged = re.fullmatch(r"(\w+) .*@\{(\d+)\} update by push", line)
            if logged and logged[1] == head and int(logged[2]) >= since:
                return True
    return False


def _record_push(repo: Path, session: str, remote: str | None, since: float,
                 up_to_date: bool) -> None:
    branch, head, reasons = _check(repo, session)
    if reasons or not _was_sent(repo, remote or _default_remote(repo, branch), head, since,
                                up_to_date):
        return
    entries = ledger.read(repo / place.LEDGER)
    run = sessions.latest(entries, session).run
    # A former check on 'work' would not have looked for work labelled 'heads/work'.
    # Record when this check covers both, even if the commit itself has not changed.
    ambiguous = any(work.other_branch == branch for work in stale.work(entries))
    if any((check.run, check.commit) == (run, head)
           and check.covers(branch, ambiguous_work=ambiguous)
           for check in stale.push_checks(entries)):
        return
    _record(repo, stale.RUN_DISPATCHED, {"run": run, "commit": head, "by": "prefrontal"})
    fields = stale.branch_fields(branch, ambiguous_work=ambiguous)
    _record(repo, stale.PUSH_CHECKED, {"run": run, **fields, "commit": head})


_HANDLERS = {SESSION_START: session_start, BEFORE_GIT: before_git, AFTER_GIT: after_git}


def main(event: str) -> int:
    answer = _HANDLERS[event](json.loads(sys.stdin.buffer.read().decode("utf-8")))
    if answer is not None:
        sys.stdout.write(json.dumps(answer) + "\n")
    return 0


def _executable() -> str:
    """This command's own absolute path: hooks run it without a shell, wherever PATH points."""
    found = sessions.executable()
    if found is None:
        raise NotInstalled("prefrontal is not installed, or was not started as a command; "
                           "install the package, then run `prefrontal init`")
    return found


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
