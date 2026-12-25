"""Skills that build git commands from handoff text quote that text as data.

Codex's security review of PR #62 at 79586f7 found `handoff-verify` putting a handoff's
"distinctive name" inside double quotes, where `$(...)` and backticks run before `git grep`
does. These tests fail if a command template in these skills, in this repository or in the
process kit, leaves a placeholder outside single quotes, or if a hostile value quoted by the
skills' own rule stops parsing as one argument.

The parse uses `shlex` in POSIX mode, which splits as a POSIX shell does but runs nothing. It
does not cover PowerShell, whose quoting rules differ.
"""
from __future__ import annotations

import re
import shlex
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
SKILLS = [REPO / ".claude/skills/handoff-verify/SKILL.md",
          REPO / ".claude/skills/verify-source/SKILL.md",
          REPO / "kit/skills/handoff-verify/SKILL.md",
          REPO / "kit/skills/verify-source/SKILL.md"]

PLACEHOLDER = re.compile(r"<[a-z][^<>]*>")
COMMAND = re.compile(r"\b(?:git|test) .*")
HOSTILE = "x'$(touch pwned)`id`\"; -rf\\"


def _commands(path: Path) -> list[str]:
    """Each shell command in a fenced block or an inline code span that holds a placeholder."""
    text = path.read_text(encoding="utf-8")
    pieces = re.findall(r"```bash\n(.*?)```", text, flags=re.S)
    lines = [line for piece in pieces for line in piece.splitlines()]
    lines += re.findall(r"`([^`\n]+)`", re.sub(r"```.*?```", "", text, flags=re.S))
    found = []
    for line in lines:
        match = COMMAND.search(line)
        if match and PLACEHOLDER.search(match.group()):
            found.append(match.group())
    return found


def _quote_state_at_placeholders(command: str) -> list[str]:
    """The quoting each placeholder starts in: 'single', 'double' or 'bare'."""
    states, state, i = [], "bare", 0
    while i < len(command):
        char = command[i]
        if state == "single":
            if char == "'":
                state = "bare"
        elif char == "\\":
            i += 1
        elif state == "double" and char == '"':
            state = "bare"
        elif state == "bare" and char in "'\"":
            state = "single" if char == "'" else "double"
        if char == "<" and PLACEHOLDER.match(command, i):
            states.append(state)
        i += 1
    return states


CASES = [(path, command) for path in SKILLS for command in _commands(path)]


def test_the_skills_hold_commands_with_placeholders():
    # Fails if the extraction finds nothing, which would let the checks below pass empty.
    for path in SKILLS:
        assert _commands(path), path


@pytest.mark.parametrize(("path", "command"), CASES,
                         ids=[f"{p.parent.name}:{c}" for p, c in CASES])
def test_every_placeholder_is_single_quoted(path, command):
    assert set(_quote_state_at_placeholders(command)) == {"single"}, (path, command)


@pytest.mark.parametrize(("path", "command"), CASES,
                         ids=[f"{p.parent.name}:{c}" for p, c in CASES])
def test_a_hostile_value_quoted_by_the_rule_stays_one_argument(path, command):
    # The rule: single quotes, with each `'` inside written as `'\''`.
    filled = PLACEHOLDER.sub(lambda _: HOSTILE.replace("'", "'\\''"), command)
    words = shlex.split(filled.split("|")[0], posix=True)
    assert any(HOSTILE in word for word in words), (filled, words)
    assert not any(word.startswith("$(") or word.startswith("`") for word in words)


def test_the_rule_is_stated_where_the_commands_are():
    for path in SKILLS:
        text = path.read_text(encoding="utf-8")
        assert "untrusted.** Names, paths and revisions" in text, path
        assert "`'\\''`" in text, path
