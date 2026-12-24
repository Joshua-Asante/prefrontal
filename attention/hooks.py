"""Claude Code hooks for the stale-context slice (plan 11, stage 1).

Each reads the hook's JSON on stdin and prints its answer. In a repository with neither a ledger
nor its anchor they do nothing. They are accident guards: the agent runs as the same user, and
Claude Code goes on when a hook is missing, crashes or times out.

* ``session-start`` (``SessionStart``): records what the session is shown and shows it.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

from attention import place, sessions, stale
from worldview import ledger, model

SESSION_START = "session-start"
EVENTS = (SESSION_START,)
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


_HANDLERS = {SESSION_START: session_start}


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
    return {"hooks": {"SessionStart": [{"hooks": [call(SESSION_START)]}]}}
