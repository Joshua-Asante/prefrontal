"""Tests for scripts/remind_babysit_on_pr.py: a PR opened ready for review gets a babysit
reminder; a draft, an unrelated call or an unreadable payload gets nothing."""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
HOOK = REPO / "scripts" / "remind_babysit_on_pr.py"
SETTINGS = REPO / ".claude" / "settings.json"
sys.path.insert(0, str(REPO))
from scripts import remind_babysit_on_pr as r  # noqa: E402

URL = "https://github.com/Joshua-Asante/prefrontal/pull/99"


def run(payload) -> str:
    text = payload if isinstance(payload, str) else json.dumps(payload)
    done = subprocess.run([sys.executable, str(HOOK)], input=text, capture_output=True,
                          text=True, check=True)
    return done.stdout


@pytest.mark.parametrize("payload", [
    {"tool_name": r.MCP_CREATE, "tool_input": {"title": "t", "head": "b", "base": "main"},
     "tool_response": json.dumps({"id": "1", "url": URL})},
    {"tool_name": r.MCP_CREATE, "tool_input": {"draft": False},
     "tool_response": [{"type": "text", "text": json.dumps({"url": URL})}]},
    {"tool_name": r.MCP_UPDATE, "tool_input": {"pullNumber": 99, "draft": False},
     "tool_response": {"html_url": URL}},
])
def test_an_mcp_pr_opened_ready_gets_the_reminder_with_its_url(payload):
    out = json.loads(run(payload))["hookSpecificOutput"]
    assert out["hookEventName"] == "PostToolUse"
    assert "`babysit` skill" in out["additionalContext"]
    assert URL in out["additionalContext"]


@pytest.mark.parametrize("command", [
    "gh pr create --title t --body b",
    "gh pr new --fill",
    "cd repo && gh pr create --fill --draft=false",
    "GH_PROMPT_DISABLED=1 gh pr create --fill",
    "env FOO=1 gh pr create --fill",
    "bash -c 'gh pr create --fill'",
    "gh pr ready 99",
])
@pytest.mark.parametrize("tool", ["Bash", "PowerShell"])
def test_a_shell_pr_opened_ready_gets_the_reminder(tool, command):
    out = json.loads(run({"tool_name": tool, "tool_input": {"command": command}}))
    assert "`babysit` skill" in out["hookSpecificOutput"]["additionalContext"]


@pytest.mark.parametrize("payload", [
    {"tool_name": r.MCP_CREATE, "tool_input": {"draft": True}},
    {"tool_name": r.MCP_UPDATE, "tool_input": {"pullNumber": 99, "title": "new title"}},
    {"tool_name": r.MCP_UPDATE, "tool_input": {"pullNumber": 99, "draft": True}},
    {"tool_name": "Bash", "tool_input": {"command": "gh pr create --draft --fill"}},
    {"tool_name": "Bash", "tool_input": {"command": "gh pr create -d --fill"}},
    {"tool_name": "Bash", "tool_input": {"command": "gh pr ready 99 --undo"}},
    {"tool_name": "Bash", "tool_input": {"command": "gh pr view 99"}},
    {"tool_name": "Bash", "tool_input": {"command": "echo 'gh pr create --fill'"}},
    {"tool_name": "Bash", "tool_input": {"command": "git log --grep 'gh pr create'"}},
    {"tool_name": "Edit", "tool_input": {"file_path": "x"}},
    {"tool_name": "Bash", "tool_input": "not a dict"},
])
def test_drafts_and_unrelated_calls_get_nothing(payload):
    assert run(payload) == ""


@pytest.mark.parametrize("raw", ["", "not json", "[]", "null"])
def test_an_unreadable_payload_fails_open(raw):
    assert run(raw) == ""


def test_the_hook_is_wired_for_the_tools_it_reads():
    settings = json.loads(SETTINGS.read_text(encoding="utf-8"))
    entries = settings["hooks"]["PostToolUse"]
    wired = {entry["matcher"]: [hook["command"] for hook in entry["hooks"]]
             for entry in entries}
    command = 'python "$CLAUDE_PROJECT_DIR/scripts/remind_babysit_on_pr.py"'
    for tool in (r.MCP_CREATE, r.MCP_UPDATE, *sorted(r.SHELL_TOOLS)):
        assert any(re.fullmatch(matcher, tool) and command in commands
                   for matcher, commands in wired.items()), tool
