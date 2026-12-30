"""An agent session's runs: what it was shown, and what it says it relied on (plan 11, 11D).

A run is ``<session>:<number>``. A session gets a new one when the standing decisions have changed
since its last, or when its context was cleared; otherwise it keeps the one it has. The newest is
the one that counts.
"""
from __future__ import annotations

import os
import shlex
import shutil
import sys
from pathlib import Path

from attention import place, stale
from worldview import ledger, model


def executable() -> str | None:
    """The installed ``prefrontal`` that is running, by its full path; ``None`` if none is.

    Never looked up by name: the current folder is the repository's, and on Windows it is
    searched first.
    """
    found = shutil.which(os.path.abspath(sys.argv[0]))
    return found if found and Path(found).stem.lower() == "prefrontal" else None


def command() -> str:
    """What the agent types to run this tool from the repository, without running its files.

    ``-P`` keeps Python from importing an ``attention`` package out of the current folder.
    """
    found = executable()
    if found:
        return shlex.quote(Path(found).as_posix())
    return f"{shlex.quote(Path(sys.executable).as_posix())} -P -m attention"


def latest(entries: list[dict], session: str) -> stale.Shown | None:
    found = [item for item in stale.shown(entries) if item.session == session]
    return found[-1] if found else None


def declared(entries: list[dict], run: str) -> stale.Reliance | None:
    return next((item for item in stale.runs(entries) if item.run == run), None)


def show(repo: Path, session: str, *, fresh: bool = False) -> stale.Shown:
    """The session's current run, recorded now if it needs a new one.

    ``fresh`` asks for a new run once the current one is set up: after a cleared context the agent
    no longer knows what it recorded.
    """
    path = repo / place.LEDGER
    entries = ledger.read(path)
    last = latest(entries, session)
    if last is not None and last.decisions == stale.standing_ids(entries):
        if not (fresh and declared(entries, last.run)):
            return last
    number = sum(item.session == session for item in stale.shown(entries)) + 1
    body = {"run": f"{session}:{number}", "session": session,
            **stale.branch_fields(place.branch(repo) or "(detached)"),
            "commit": place.git(repo, "rev-parse", "--verify", "HEAD^{commit}"),
            "decisions": list(stale.standing_ids(entries))}
    stale.check_next(entries, stale.DECISIONS_SHOWN, body)
    ledger.append(path, stale.DECISIONS_SHOWN, body)
    return latest(ledger.read(path), session)


def _one_line(text: str) -> str:
    return " ".join(text.split())


def briefing(repo: Path, shown: stale.Shown) -> str:
    """What the agent is told: the decisions, and how to record which ones it relies on."""
    entries = ledger.read(repo / place.LEDGER)
    beliefs = model.replay(entries)
    linked = {example.premise for example in stale.examples(entries).values()}
    lines = [f"Prefrontal: {len(shown.decisions)} decision(s) stand in this repository. They are "
             f"the operator's current rulings; older ones in files or notes may be superseded."]
    for number in shown.decisions:
        belief = beliefs[number]
        tested = "" if number in linked else " [untested: no example is linked]"
        lines.append(f"- {number} ({_one_line(belief.scope)}): {_one_line(belief.claim)}{tested}")
    run = declared(entries, shown.run)
    if run is None:
        lines += [f"This session's run is {shown.run}. Before you push, record which of these your "
                  f"work relies on, once you know; running setup again adds to the record:",
                  f"  {command()} setup {shown.run} --premise ID [--premise ID ...] --by claude",
                  "or, if none apply:",
                  f"  {command()} no-premise {shown.run} --reason \"WHY\" --by claude"]
    elif run.premises:
        lines.append(f"This session's run {run.run} is recorded as relying on "
                     f"{', '.join(run.premises)}.")
    else:
        lines.append(f"This session's run {run.run} is recorded as relying on none: "
                     f"{_one_line(run.reason)}")
    return "\n".join(lines)
