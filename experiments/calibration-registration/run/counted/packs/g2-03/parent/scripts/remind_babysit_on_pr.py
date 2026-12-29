#!/usr/bin/env python3
"""remind_babysit_on_pr.py — after a PR is opened ready for review, tell Claude to babysit it.

Joshua asked for this on 2026-11-19: "i want the babysit skill triggered automatically when
we open prs that are ready for review". The `babysit` skill's own description already says
to use it whenever the agent creates a PR, but that relies on the model noticing. This
PostToolUse hook makes the reminder deterministic.

It fires after a successful tool call that opens a PR ready for review, or marks a draft
ready:

  * ``mcp__github__create_pull_request`` without ``draft: true``;
  * ``mcp__github__update_pull_request`` with ``draft: false``;
  * a Bash or PowerShell command that runs ``gh pr create`` (or its alias ``gh pr new``)
    without ``--draft``/``-d``, or ``gh pr ready`` without ``--undo``.

On a match it adds context telling Claude to invoke the ``babysit`` skill. It decides
nothing and blocks nothing: the skill and AGENTS.md still govern what babysitting may do,
and merging stays Joshua's.

Limits: shell commands are read with ``scripts/_shell_tokens.py`` in its lenient mode, so a
PR opened through a script, an alias or a computed command is not seen. A Bash command that
exits non-zero may still reach PostToolUse, so the reminder says to check the PR exists.
Fails open: any error means no reminder, never a blocked call.
"""
from __future__ import annotations

import json
import sys

try:  # imported as `scripts.remind_babysit_on_pr` (tests, repo root on sys.path)
    from scripts._shell_tokens import expand, program, segments, strip_assignments
except ImportError:  # run as `python scripts/remind_babysit_on_pr.py`
    from _shell_tokens import expand, program, segments, strip_assignments

MCP_CREATE = "mcp__github__create_pull_request"
MCP_UPDATE = "mcp__github__update_pull_request"
SHELL_TOOLS = frozenset({"Bash", "PowerShell"})

DRAFT_FLAGS = frozenset({"--draft", "-d", "--draft=true"})


def _opens_ready_pr(words: list[str]) -> bool:
    """One command's words: does it open a PR ready for review, or mark one ready?"""
    if len(words) < 3 or program(words[0], strict=True) != "gh" or words[1] != "pr":
        return False
    rest = words[3:]
    if words[2] in ("create", "new"):
        return not any(word in DRAFT_FLAGS for word in rest)
    if words[2] == "ready":
        return "--undo" not in rest
    return False


def _shell_opens_ready_pr(command: str) -> bool:
    for tokens in segments(command):
        if tokens:
            for words in expand(strip_assignments([str(token) for token in tokens])):
                if _opens_ready_pr(strip_assignments([str(word) for word in words])):
                    return True
    return False


def _pr_url(response: object) -> str | None:
    """The PR's URL from the GitHub MCP tool's response, if it carries one."""
    if isinstance(response, str):
        try:
            response = json.loads(response)
        except ValueError:
            return None
    if isinstance(response, list):  # MCP content blocks: [{"type": "text", "text": "…"}]
        for block in response:
            if isinstance(block, dict) and isinstance(block.get("text"), str):
                url = _pr_url(block["text"])
                if url:
                    return url
        return None
    if isinstance(response, dict):
        url = response.get("url") or response.get("html_url")
        return url if isinstance(url, str) else None
    return None


def matches(payload: dict) -> tuple[bool, str | None]:
    """Whether this tool call opened a PR ready for review, and its URL if known."""
    name = payload.get("tool_name") or ""
    tool_input = payload.get("tool_input") or {}
    if not isinstance(tool_input, dict):
        return False, None
    if name == MCP_CREATE:
        if tool_input.get("draft") is True:
            return False, None
        return True, _pr_url(payload.get("tool_response"))
    if name == MCP_UPDATE:
        if tool_input.get("draft") is False:
            return True, _pr_url(payload.get("tool_response"))
        return False, None
    if name in SHELL_TOOLS:
        command = tool_input.get("command")
        return (isinstance(command, str) and _shell_opens_ready_pr(command)), None
    return False, None


def reminder(url: str | None) -> str:
    which = f" ({url})" if url else ""
    return (f"A pull request was just opened or marked ready for review{which}. "
            "Invoke the `babysit` skill on it now, unless this session is already "
            "babysitting it; if the tool call failed and no PR exists, ignore this. "
            "Babysitting never merges: merging stays the operator's (AGENTS.md). "
            "(Reminder from scripts/remind_babysit_on_pr.py, a PostToolUse hook.)")


def main() -> int:
    try:
        payload = json.load(sys.stdin)
        hit, url = matches(payload) if isinstance(payload, dict) else (False, None)
    except Exception:  # fail-open: a broken reminder must not disturb unrelated work
        return 0
    if hit:
        sys.stdout.write(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PostToolUse", "additionalContext": reminder(url)}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
