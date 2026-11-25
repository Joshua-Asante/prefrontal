"""The process kit (goal 5, ruling of 2026-11-24) ships what its README says it ships.

The kit's hooks and skills are copies of this repository's reviewed files, made by
`kit/build_kit.py`. These tests fail if a copy drifts from its source, if Prefrontal-only
names or rules leak into what a stranger installs, if the hooks stop working outside this
repository, or if the kit's hooks behave differently from Prefrontal's anywhere but two
changes: a pinned merge asks instead of passing, as ruled (`experiments/user-search/PLAN.md`,
section 2), and a push with no named branch asks, after Codex's security review.

Command words are built by concatenation so no test source line is itself a command a shell
guard would stop on.
"""
from __future__ import annotations

import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
KIT = REPO / "kit"
SRC_HOOKS = REPO / "scripts"
KIT_HOOKS = KIT / "hooks"

SHA = "0123456789abcdef0123456789abcdef01234567"
MERGE = "gh pr " + "merge"
PUSH = "git " + "push"
COMMIT = "git " + "commit"


def _build_module():
    spec = importlib.util.spec_from_file_location("build_kit", KIT / "build_kit.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _run(guard: Path, payload: dict) -> dict | None:
    out = subprocess.run([sys.executable, str(guard)], input=json.dumps(payload),
                         capture_output=True, text=True, check=True, cwd=guard.parent).stdout
    return json.loads(out)["hookSpecificOutput"] if out else None


def _bash(command: str) -> dict:
    return {"tool_name": "Bash", "tool_input": {"command": command}}


def test_every_copy_matches_a_fresh_build():
    # Fails if a kit file was edited by hand, or its source changed without a rebuild.
    assert _build_module().stale() == []


def test_build_refuses_a_replacement_that_no_longer_matches(monkeypatch):
    # Fails if a source edit under a replacement would pass silently and ship
    # Prefrontal-only text.
    build = _build_module()
    source, replacements = build.COPIES["hooks/guard_operator_acts.py"]
    broken = [("text that is not in the source", "x", 1), *replacements]
    monkeypatch.setitem(build.COPIES, "hooks/guard_operator_acts.py", (source, broken))
    with pytest.raises(build.BuildError):
        build.build_one("hooks/guard_operator_acts.py")


SPECIFIC = re.compile(r"Joshua|Codex|docs/security-review|Claude session|\bseq \d|2026-1\d")


def test_installed_files_name_no_prefrontal_specifics():
    # Fails if the operator's name, the other agent, this repository's rules or dated
    # rulings reach the files a user installs.
    shipped = [*KIT_HOOKS.glob("*.py"), *(KIT / "skills").rglob("*.*"),
               KIT / "settings.example.json", KIT / "PRACTICE.md",
               *(KIT / "templates").glob("*.md"), KIT / "REPORT.md"]
    found = [f"{path.relative_to(KIT)}:{m.group()}" for path in shipped
             for m in SPECIFIC.finditer(path.read_text(encoding="utf-8"))]
    assert found == []


def test_shipped_skills_name_only_skills_the_kit_ships():
    # Fails if a shipped skill sends the agent to a skill the user was never given
    # (Codex's review of PR #62 at fdc7650 found four).
    shipped = {path.name for path in (KIT / "skills").iterdir()}
    others = {path.name for path in (REPO / ".claude/skills").iterdir()} - shipped
    pattern = re.compile(r"superpowers:|\b(?:" + "|".join(map(re.escape, sorted(others))) + r")\b")
    found = [f"{path.relative_to(KIT)}:{m.group()}" for path in (KIT / "skills").rglob("*.*")
             for m in pattern.finditer(path.read_text(encoding="utf-8"))]
    assert found == []


def test_settings_example_wires_only_kit_hooks_and_keeps_the_deny_list():
    # Fails if the example points at a hook the kit does not ship, or drops a credential
    # path this repository denies.
    example = json.loads((KIT / "settings.example.json").read_text(encoding="utf-8"))
    repo = json.loads((REPO / ".claude/settings.json").read_text(encoding="utf-8"))
    deny = example["permissions"]["deny"]
    assert deny[:len(repo["permissions"]["deny"])] == repo["permissions"]["deny"]
    commands = [hook["command"] for entry in example["hooks"]["PreToolUse"]
                for hook in entry["hooks"]]
    assert commands
    for command in commands:
        name = re.search(r"prefrontal-kit/([\w.]+\.py)", command).group(1)
        assert (KIT_HOOKS / name).is_file(), command


def test_hooks_are_wired_outside_the_project_and_denied_to_edit_tools():
    # Fails if the example runs a hook from inside the project, where the agent can rewrite
    # it before Claude Code runs it (Codex's security review of PR #62 at 4ffe715), or if
    # the agent's edit tools may change the hooks or the user settings that wire them.
    example = json.loads((KIT / "settings.example.json").read_text(encoding="utf-8"))
    commands = [hook["command"] for entry in example["hooks"]["PreToolUse"]
                for hook in entry["hooks"]]
    for command in commands:
        assert "CLAUDE_PROJECT_DIR" not in command, command
        assert '"$HOME/.claude/hooks/prefrontal-kit/' in command, command
    deny = example["permissions"]["deny"]
    assert "Edit(~/.claude/hooks/prefrontal-kit/**)" in deny
    assert "Edit(~/.claude/settings.json)" in deny
    readme = (KIT / "README.md").read_text(encoding="utf-8")
    assert "`~/.claude/hooks/prefrontal-kit/`" in readme
    assert "`.claude/hooks/prefrontal-kit/`" not in readme.replace("`~/.claude", "")


def test_hooks_run_from_a_folder_outside_this_repository(tmp_path):
    # Fails if a kit hook still needs this repository's `scripts` package to import.
    target = tmp_path / ".claude" / "hooks" / "prefrontal-kit"
    shutil.copytree(KIT_HOOKS, target, ignore=shutil.ignore_patterns("__pycache__"))
    ask = _run(target / "guard_shell_command.py", _bash(f"{COMMIT} --no-verify -m x"))
    assert ask["permissionDecision"] == "ask"
    deny = _run(target / "guard_operator_acts.py", _bash(f"{MERGE} 7"))
    assert deny["permissionDecision"] == "deny"


def test_pinned_merge_asks_in_the_kit_and_passes_in_prefrontal():
    # Fails if the one ruled behaviour change is lost: a stranger's agent would merge
    # with no prompt. Also pins that Prefrontal's own guard is unchanged.
    for payload in (_bash(f"{MERGE} 7 --match-head-commit {SHA}"),
                    {"tool_name": "mcp__github__merge_pull_request",
                     "tool_input": {"expectedHeadSha": SHA}}):
        kit = _run(KIT_HOOKS / "guard_operator_acts.py", payload)
        assert kit["permissionDecision"] == "ask"
        assert SHA in kit["permissionDecisionReason"]
        assert "reviewer other than the author" in kit["additionalContext"]
        source = _run(SRC_HOOKS / "guard_operator_acts.py", payload)
        assert "permissionDecision" not in source


@pytest.mark.parametrize("command", [
    PUSH,                                       # no refspec: git pushes by push.default
    f"{PUSH} origin",
    f"{PUSH} -u origin HEAD",                   # HEAD is main when main is checked out
    f"{PUSH} origin +@",
    "git -C . " + "push",
])
def test_push_with_no_named_branch_asks_in_the_kit_and_passes_in_prefrontal(command):
    # Fails if a push that can update main from a checked-out main goes unasked in the kit
    # (Codex's security review of PR #62 at cefe9bd). Prefrontal's own guard leaves it to
    # its `main` ruleset, and this pins that it is unchanged.
    for tool in ("Bash", "PowerShell"):
        payload = {"tool_name": tool, "tool_input": {"command": command}}
        kit = _run(KIT_HOOKS / "guard_operator_acts.py", payload)
        assert kit["permissionDecision"] == "ask", (tool, command)
        assert "main.implicit_push" in kit["permissionDecisionReason"]
        assert (_run(SRC_HOOKS / "guard_operator_acts.py", payload) or {}).get(
            "permissionDecision") is None


@pytest.mark.parametrize(("command", "decision"), [
    (f"{PUSH} -n", None),                       # a dry run updates nothing
    (f"{PUSH} origin feature", None),           # a named branch is judged by name
    (f"{PUSH} origin HEAD:feature", None),
    (f"{PUSH} origin main", "deny"),            # a push to main is still refused
    (f"{PUSH} --all", "deny"),
])
def test_named_pushes_are_judged_by_name_in_the_kit(command, decision):
    kit = _run(KIT_HOOKS / "guard_operator_acts.py", _bash(command))
    assert (kit or {}).get("permissionDecision") == decision, command


@pytest.mark.parametrize("payload", [
    _bash(f"{MERGE} 7"),                                      # unpinned merge
    _bash(f"{MERGE} 7 --auto --match-head-commit {SHA}"),     # auto-merge
    _bash(f"{PUSH} origin main"),                             # push to main
    _bash(f"{PUSH} origin HEAD:refs/heads/main"),
    _bash(f"{MERGE} 7 --admin --match-head-commit {SHA}"),    # admin merge asks
    {"tool_name": "mcp__github__enable_pr_auto_merge", "tool_input": {}},
    {"tool_name": "PowerShell", "tool_input": {"command": f"{MERGE} 7"}},
    _bash(f"{PUSH} origin feature"),                          # silent in both
    _bash(f"{COMMIT} -m 'mentions {MERGE} 7'"),               # data, silent in both
    _bash("ls"),
])
def test_operator_guard_decides_as_prefrontal_does_elsewhere(payload):
    # Fails if the kit's copy decides differently from the reviewed source on anything
    # but a pinned merge or a push with no named branch.
    kit = _run(KIT_HOOKS / "guard_operator_acts.py", payload)
    source = _run(SRC_HOOKS / "guard_operator_acts.py", payload)
    assert (kit or {}).get("permissionDecision") == (source or {}).get("permissionDecision")


@pytest.mark.parametrize("command", [
    f"{COMMIT} --no-verify -m x",
    "git reset " + "--hard HEAD~1",
    f"{PUSH} --force origin feature",
    "rm " + "-rf build",
    "git status",
    "echo 'git reset " + "--hard'",
])
def test_shell_guard_decides_as_prefrontal_does(command):
    # Fails if the kit's shell guard decides differently from the reviewed source.
    kit = _run(KIT_HOOKS / "guard_shell_command.py", _bash(command))
    source = _run(SRC_HOOKS / "guard_shell_command.py", _bash(command))
    assert (kit or {}).get("permissionDecision") == (source or {}).get("permissionDecision")
