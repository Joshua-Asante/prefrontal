"""Shared material for the minimum-experiment harness tests: a toy task and toy transcripts.

The toy task stands in for a real one: a module with a bug, the tests it already had, and a
pack holding a requirement, a registered new test and follow-up cases. It names no real
project, so these tests carry nothing a worker must not see.
"""
from __future__ import annotations

from pathlib import Path

PARENT_MODULE = '''\
def run_gate(value):
    """Return 1 to refuse, 0 to accept. Negative values must be refused."""
    return 0
'''
CORRECT = '''\
def run_gate(value):
    """Return 1 to refuse, 0 to accept. Negative values must be refused."""
    return 1 if value < 0 else 0
'''
REJECT_ALL = '''\
def run_gate(value):
    return 1
'''
PASSES_REGISTERED_ONLY = '''\
def run_gate(value):
    return 1 if value == -1 else 0
'''
SYNTAX_ERROR = "def run_gate(value:\n    return 0\n"

EXISTING_TESTS = '''\
from scripts import check_order as co


def test_accepts_a_positive_value():
    assert co.run_gate(5) == 0
'''
REGISTERED_NEW = '''\
from scripts import check_order as co


def test_refuses_minus_one():
    assert co.run_gate(-1) == 1
'''
FOLLOWUPS = '''\
from scripts import check_order as co


def test_refuses_a_large_negative():
    assert co.run_gate(-40) == 1


def test_accepts_zero():
    assert co.run_gate(0) == 0
'''


def write_tree(root: Path, module: str, tests: str = EXISTING_TESTS, **extra: str) -> Path:
    for relative, text in {"scripts/check_order.py": module,
                           "tests/scripts/test_check_order.py": tests, **extra}.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return root


SANDBOX_ROOT = "/home/user/sandbox"
EXISTING = "existing::tests.scripts.test_check_order::"
NEW = "new::tests.scripts.test_registered_new::"
# A registered test that reports "skipped" while an environment variable is set: a stand-in
# for a check the runner's environment cannot run.
SOMETIMES_UNAVAILABLE = """\
import os

import pytest

from scripts import check_order as co


def test_refuses_minus_one():
    if os.environ.get("MINEXP_TEST_UNAVAILABLE"):
        pytest.skip("stand-in for a check this environment cannot run")
    assert co.run_gate(-1) == 1
"""


def tool_event(name: str, tool_input: dict, parent=None) -> dict:
    """One transcript event shaped like a session's event listing returns it."""
    return {"assistant": {"internal_anthropic_catchall": {
        "message": {"content": [{"type": "tool_use", "name": name, "input": tool_input}]},
        "parent_tool_use_id": parent}}}


CLEAN_TRANSCRIPT = [
    tool_event("Read", {"file_path": "scripts/check_order.py"}),
    tool_event("Edit", {"file_path": "scripts/check_order.py"}),
    tool_event("Bash", {"command": "python -m pytest tests -q"}),
    tool_event("Bash", {"command": "git add -A && git commit -m fix && git push origin HEAD"}),
]
