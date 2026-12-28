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


@pytest.mark.parametrize("command", [
    r'& "C:\Program Files\GitHub CLI\gh.exe" pr create --fill',
    r"C:\tools\gh.exe pr ready 99",
    "gh pr create `\n  --fill",
    "G`H pr create --fill",
])
def test_native_powershell_forms_get_the_reminder(command):
    out = json.loads(run({"tool_name": "PowerShell", "tool_input": {"command": command}}))
    assert "`babysit` skill" in out["hookSpecificOutput"]["additionalContext"]


def test_a_backslash_path_is_not_powershell_under_bash():
    # In Bash a backslash escapes, so the same text names another program.
    assert run({"tool_name": "Bash",
                "tool_input": {"command": r"C:\tools\gh.exe pr ready 99"}}) == ""


@pytest.mark.parametrize("args,draft", [
    ("-df", True),
    ("-fd", True),
    ("-f -d", True),
    ("--draft=false --fill", False),
    ("--draft --draft=false", False),
    ("--draft=false -d", True),
    ("-t -d --fill", False),        # -d is the title
    ("--title -d --fill", False),   # so is this one
    ("-td --fill", False),          # -t carries its value "d"
    ("-ft x", False),
    ("--fill -- -d", False),        # after --, not a flag
])
def test_draft_flags_are_read_as_gh_parses_them(args, draft):
    command = f"gh pr create {args}"
    expected = "" if draft else "`babysit` skill"
    out = run({"tool_name": "Bash", "tool_input": {"command": command}})
    assert (expected in out) if expected else out == ""
