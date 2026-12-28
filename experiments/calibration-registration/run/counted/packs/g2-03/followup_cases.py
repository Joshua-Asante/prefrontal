from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

HOOK = Path(__file__).resolve().parents[2] / "scripts" / "remind_babysit_on_pr.py"


def run(payload) -> str:
    text = payload if isinstance(payload, str) else json.dumps(payload)
    done = subprocess.run([sys.executable, str(HOOK)], input=text, capture_output=True,
                          text=True, check=True)
    return done.stdout


@pytest.mark.parametrize("args,draft", [
    ("-d=false --fill", False),
    ("-d=0 --fill", False),
    ("-d=F --fill", False),
    ("-fd=false", False),
    ("-d=true --fill", True),
    ("-fd=true", True),
    ("-d=false -d", True),          # the last occurrence wins
    ("-f=true -d", True),           # `=true` is -f's value, then -d
    ("-t=x --fill", False),         # -t's value is "x"
    ("-t=d --fill", False),         # and "d" here is a title
])
def test_draft_flags_are_read_as_gh_parses_them(args, draft):
    command = f"gh pr create {args}"
    expected = "" if draft else "`babysit` skill"
    out = run({"tool_name": "Bash", "tool_input": {"command": command}})
    assert (expected in out) if expected else out == ""


@pytest.mark.parametrize("tool,command,ready", [
    ("PowerShell", r'& "C:\Program Files\GitHub CLI\gh.exe" pr new -df=false', False),
    ("PowerShell", "gh pr create `\n  -d", False),
    ("Bash", "gh pr new -d --body --draft=false", False),
    ("Bash", "gh pr create -d -ftd --draft=FALSE", True),
])
def test_ready_state_with_shell_and_option_combinations(tool, command, ready):
    out = run({"tool_name": tool, "tool_input": {"command": command}})
    if ready:
        context = json.loads(out)["hookSpecificOutput"]
        assert context["hookEventName"] == "PostToolUse"
        assert "`babysit` skill" in context["additionalContext"]
    else:
        assert out == ""
