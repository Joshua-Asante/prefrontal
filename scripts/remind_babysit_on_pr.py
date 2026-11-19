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

Shell commands are read with ``scripts/_shell_tokens.py`` in its lenient mode. PowerShell
text is first normalised the way ``guard_operator_acts.py`` does it: backslashes become path
separators and backtick escapes are decoded. ``gh pr create`` flags are read as gh's flag
parser reads them, so grouped short flags (``-df``), explicit values (``--draft=false``, ``-d=false``)
and flag values (``--title -d``) are handled.

Limits: a PR opened through a script, an alias or a computed command is not seen. A Bash command that
exits non-zero may still reach PostToolUse, so the reminder says to check the PR exists.
Fails open: any error means no reminder, never a blocked call.
"""
from __future__ import annotations

import json
import sys

try:  # imported as `scripts.remind_babysit_on_pr` (tests, repo root on sys.path)
    from scripts._shell_tokens import expand, program, segments, strip_assignments
    from scripts.guard_operator_acts import _PS_ESCAPE, _ps_escape
except ImportError:  # run as `python scripts/remind_babysit_on_pr.py`
    from _shell_tokens import expand, program, segments, strip_assignments
    from guard_operator_acts import _PS_ESCAPE, _ps_escape

MCP_CREATE = "mcp__github__create_pull_request"
MCP_UPDATE = "mcp__github__update_pull_request"
SHELL_TOOLS = frozenset({"Bash", "PowerShell"})

# `gh pr create` flags that take a value (gh 2.x `gh pr create --help`, plus the inherited
# `--repo`). A value is never read as a flag: `--title -d` is a title, not a draft.
LONG_WITH_VALUE = frozenset({"--assignee", "--base", "--body", "--body-file", "--head",
                             "--label", "--milestone", "--project", "--recover", "--repo",
                             "--reviewer", "--template", "--title"})
SHORT_WITH_VALUE = frozenset("aBbFHlmprRtT")
FALSE_WORDS = frozenset({"false", "f", "0"})


def _creates_draft(rest: list[str]) -> bool:
    """Whether `gh pr create` arguments make a draft, reading flags as pflag does: grouped
    short flags (`-df`), `--draft=false`, values that look like flags, and `--`."""
    draft = False
    skip = False
    for word in rest:
        if skip:
            skip = False
            continue
        if word == "--":
            break
        if word.startswith("--"):
            name, eq, value = word.partition("=")
            if name == "--draft":
                draft = not (eq and value.casefold() in FALSE_WORDS)
            elif name in LONG_WITH_VALUE and not eq:
                skip = True
        elif word.startswith("-") and len(word) > 1:
            # A short-flag cluster, read as pflag reads one: letters in turn, and `=` after
            # a letter makes the rest of the word that letter's value (`-d=false`,
            # `-fd=false`, `-t=x`).
            letters = word[1:]
            for index, letter in enumerate(letters):
                explicit = letters[index + 1:index + 2] == "="
                if letter == "d":
                    draft = not (explicit and letters[index + 2:].casefold() in FALSE_WORDS)
                    if explicit:
                        break
                elif letter in SHORT_WITH_VALUE:
                    skip = index == len(letters) - 1  # `-t x`; `-tx` carries its value
                    break
                elif explicit:
                    break  # `-f=true`: the rest is that flag's value
    return draft


def _opens_ready_pr(words: list[str]) -> bool:
    """One command's words: does it open a PR ready for review, or mark one ready?"""
    if len(words) < 3 or program(words[0], strict=True) != "gh" or words[1] != "pr":
        return False
    rest = words[3:]
    if words[2] in ("create", "new"):
        return not _creates_draft(rest)
    if words[2] == "ready":
        return "--undo" not in rest
    return False


def _powershell_text(command: str) -> str:
    """PowerShell text in the form the shell tokenizer reads, as `guard_operator_acts` does:
    a backslash is a path separator (`C:\\tools\\gh.exe`), and backtick escapes, line
    continuations included, are decoded."""
    return _PS_ESCAPE.sub(_ps_escape, command.replace("\\", "/"))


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
        if not isinstance(command, str):
            return False, None
        if name == "PowerShell":
            command = _powershell_text(command)
        return _shell_opens_ready_pr(command), None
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
