"""One test group per finding in Codex's reviews of 0e332f4 and 5606ea0.

Codex reproduced each. Findings 1, 2 and 4 were reproduced again against 0e332f4 before the
fix; finding 3 was confirmed by reading the guard that raised. Group 5 is the one finding in
its review of 5606ea0, reproduced against that commit before the fix.
"""
from __future__ import annotations

import sys

import pytest

from minexp import audit, experiment, ledger, outcomes, runner
from minexp_fixtures import (CLEAN_TRANSCRIPT, CORRECT, REJECT_ALL, SANDBOX_ROOT,
                             SOMETIMES_UNAVAILABLE, tool_event)

FORECAST = {"p_registered_pass": 0.9, "p_followups_pass": 0.9}


def run_file(tmp_path, name, files, test_path):
    tree = tmp_path / name
    for relative, text in files.items():
        path = tree / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    work = tmp_path / f"work-{name}"
    work.mkdir()
    return runner.run_pytest(tree, test_path, work, runner._environment(work), sys.executable, 120)

# ---------------------------------------------------------------- 1. test identity


def test_same_named_tests_in_two_classes_keep_both_results(tmp_path):
    """Keyed by name alone, the passing one overwrote the failing one."""
    results = run_file(tmp_path, "dup", {"tests/test_dup.py": (
        "class TestFirst:\n    def test_value(self):\n        assert False\n\n\n"
        "class TestSecond:\n    def test_value(self):\n        assert True\n")}, "tests/test_dup.py")
    assert sorted(results.values()) == ["failed", "passed"]
    assert len(results) == 2
    assert outcomes.receipt_outcome(results) == "check_failed"

# ---------------------------------------------------------------- 2. process exit


def test_a_run_that_breaks_after_a_clean_report_is_unavailable_not_passed(tmp_path):
    results = run_file(tmp_path, "broken", {
        "tests/test_ok.py": "def test_passes():\n    assert True\n",
        "conftest.py": ("def pytest_sessionfinish(session, exitstatus):\n"
                        "    raise RuntimeError('broke after the tests ran')\n"),
    }, "tests/test_ok.py")
    assert "passed" in results.values()
    assert any(key.startswith(runner.PROCESS) and value == "error" for key, value in results.items())
    assert outcomes.receipt_outcome(results) == "unavailable"


def test_a_known_failure_is_kept_when_the_process_also_breaks(tmp_path):
    results = run_file(tmp_path, "both", {
        "tests/test_bad.py": "def test_fails():\n    assert False\n",
        "conftest.py": ("def pytest_sessionfinish(session, exitstatus):\n"
                        "    raise RuntimeError('broke after the tests ran')\n"),
    }, "tests/test_bad.py")
    assert "failed" in results.values()
    assert outcomes.receipt_outcome(results) == "check_failed"


def test_a_file_with_no_tests_is_unavailable(tmp_path):
    results = run_file(tmp_path, "empty", {"tests/test_none.py": "VALUE = 1\n"},
                       "tests/test_none.py")
    assert results and outcomes.receipt_outcome(results) == "unavailable"

# ---------------------------------------------------------------- 3. verifying again


def submit(toy, path, name, module, **overrides):
    candidate = toy["candidate"](name, module, forecast=FORECAST)
    arguments = dict(task="t1", attempt=1, candidate=candidate, task_tree=toy["task_tree"],
                     pack_task=toy["pack"], work=toy["tmp"] / f"work-{name}",
                     transcript_events=CLEAN_TRANSCRIPT, transcript_complete=True,
                     sandbox_root=SANDBOX_ROOT)
    return experiment.submit(path, **{**arguments, **overrides})


def test_unavailable_checks_can_be_run_again_without_spending_an_attempt(toy, monkeypatch):
    path = toy["tmp"] / "ledger.jsonl"
    (toy["pack"] / "registered_new_test.py").write_text(SOMETIMES_UNAVAILABLE, encoding="utf-8")
    monkeypatch.setenv("MINEXP_TEST_UNAVAILABLE", "1")
    first = submit(toy, path, "good", CORRECT)
    assert first["receipt_outcome"] == "unavailable"
    assert first["decision"]["decision"] == "verify_again" and first["verification_run"] == 1

    monkeypatch.delenv("MINEXP_TEST_UNAVAILABLE")
    with pytest.raises(ValueError, match="candidate changed"):
        submit(toy, path, "different", REJECT_ALL)       # not the candidate that was forecast
    second = submit(toy, path, "good", CORRECT)          # same task, same attempt number
    assert second["verification_run"] == 2 and second["attempt"] == 1
    assert second["receipt_outcome"] == "checks_passed"
    assert second["decision"]["decision"] == "waits_for_operator"
    assert second["self_score"]["first"] == pytest.approx(0.01)

    entries = ledger.read(path)
    assert len(ledger.of_kind(entries, "forecast")) == 2          # forecasts are not reopened
    assert [r["verification_run"] for r in ledger.of_kind(entries, "receipt")] == [1, 2]
    assert experiment.report(path)["episodes"] == 1               # one episode, its latest run
    with pytest.raises(ValueError, match="already recorded"):
        submit(toy, path, "good", CORRECT)                        # a settled run is not repeated

# ---------------------------------------------------------------- 5. registration freeze
# From Codex's review of 5606ea0: verifying again pinned the candidate but not the checks.


def test_a_changed_pack_is_refused_when_verifying_again(toy, monkeypatch):
    """Swapping a skipped check for one that always passes must not turn into a pass."""
    path = toy["tmp"] / "ledger.jsonl"
    (toy["pack"] / "registered_new_test.py").write_text(SOMETIMES_UNAVAILABLE, encoding="utf-8")
    monkeypatch.setenv("MINEXP_TEST_UNAVAILABLE", "1")
    assert submit(toy, path, "good", CORRECT)["decision"]["decision"] == "verify_again"

    (toy["pack"] / "registered_new_test.py").write_text(
        "def test_refuses_minus_one():\n    assert True\n", encoding="utf-8")
    with pytest.raises(ValueError, match="pack task directory changed"):
        submit(toy, path, "good", CORRECT)
    entries = ledger.read(path)
    assert len(ledger.of_kind(entries, "receipt")) == 1       # nothing ran, nothing recorded
    assert experiment.report(path)["scores"]["self_first"]["n"] == 0


def test_a_changed_pack_or_task_tree_is_refused_on_a_later_attempt(toy):
    path = toy["tmp"] / "ledger.jsonl"
    assert submit(toy, path, "reject", REJECT_ALL)["decision"]["decision"] == "retry"

    followups = toy["pack"] / "followup_cases.py"
    original = followups.read_text(encoding="utf-8")
    followups.write_text(original + "\n\ndef test_extra():\n    assert True\n", encoding="utf-8")
    with pytest.raises(ValueError, match="pack task directory changed"):
        submit(toy, path, "second", CORRECT, attempt=2)
    followups.write_text(original, encoding="utf-8")

    existing = toy["task_tree"] / "tests" / "scripts" / "test_check_order.py"
    existing.write_text(existing.read_text(encoding="utf-8") + "\n# edited\n", encoding="utf-8")
    with pytest.raises(ValueError, match="task tree changed"):
        submit(toy, path, "second", CORRECT, attempt=2)


def test_an_unchanged_registration_still_allows_the_next_attempt(toy):
    path = toy["tmp"] / "ledger.jsonl"
    assert submit(toy, path, "reject", REJECT_ALL)["decision"]["decision"] == "retry"
    second = submit(toy, path, "second", CORRECT, attempt=2)
    assert second["receipt_outcome"] == "checks_passed" and second["attempt"] == 2

# ---------------------------------------------------------------- 4. file accesses


@pytest.mark.parametrize("event, fragment", [
    (tool_event("Read", {"file_path": "/home/user/pack/t1/followup_cases.py"}), "outside the sandbox"),
    (tool_event("Read", {"file_path": "../pack/t1/labels.json"}), "outside the sandbox"),
    (tool_event("Read", {"file_path": "scripts/../../pack/x.py"}), "outside the sandbox"),
    (tool_event("Read", {"file_path": "~/notes.txt"}), "outside the sandbox"),
    (tool_event("Glob", {"pattern": "/home/user/**/*.py"}), "outside the sandbox"),
    (tool_event("Grep", {"pattern": "run_gate", "path": "/home/user"}), "outside the sandbox"),
    (tool_event("Write", {"file_path": "/home/user/elsewhere/x.py"}), "outside the sandbox"),
])
def test_a_file_access_outside_the_sandbox_contaminates(event, fragment):
    result = audit.audit(audit.tool_calls(CLEAN_TRANSCRIPT + [event]), True, SANDBOX_ROOT)
    assert result["verdict"] == "contaminated"
    assert any(fragment in reason for reason in result["reasons"]), result["reasons"]


@pytest.mark.parametrize("command, match", [
    ("ls .. && cat ../pack/t1/labels.json", ".."),
    ("ls ~/", "~"),
])
def test_a_home_or_parent_form_in_a_shell_command_is_found_and_held_for_review(command, match):
    """Moved from the case above by the operator's ruling of 2026-11-18 (after t2-a2): the
    finding is unchanged; the verdict is needs_review until he rules."""
    result = audit.audit(audit.tool_calls(CLEAN_TRANSCRIPT + [tool_event("Bash", {"command": command})]),
                         True, SANDBOX_ROOT)
    assert result["verdict"] == "needs_review"
    assert any("home directory or parent path" in reason for reason in result["reasons"])
    assert match in [item["path"] for item in result["flagged_paths"]
                     if item["rule"] == "home directory or parent path"]


def test_a_shell_path_outside_the_sandbox_is_found_and_held_for_review():
    """Moved from the case above by the operator's ruling of 2026-11-18: the finding is
    unchanged; the verdict is needs_review, and the episode is not scored until he rules."""
    event = tool_event("Bash", {"command": "cat /home/user/pack/t1/followup_cases.py"})
    result = audit.audit(audit.tool_calls(CLEAN_TRANSCRIPT + [event]), True, SANDBOX_ROOT)
    assert result["verdict"] == "needs_review"
    assert any("path outside the sandbox" in reason for reason in result["reasons"])
    assert [item["path"] for item in result["flagged_paths"]] == ["/home/user/pack/t1/followup_cases.py"]


@pytest.mark.parametrize("event", [
    tool_event("Read", {"file_path": "/home/user/sandbox/scripts/check_order.py"}),
    tool_event("Read", {"file_path": "scripts/./check_order.py"}),
    tool_event("Glob", {"pattern": "**/*.py"}),
    tool_event("Grep", {"pattern": "/home/user/pack", "path": "scripts"}),   # a search string
    tool_event("Bash", {"command": "python -m pytest tests -q --basetemp=/tmp/work 2>/dev/null"}),
    tool_event("Bash", {"command": "/usr/bin/python3 -m pytest /home/user/sandbox/tests -q"}),
    tool_event("Bash", {"command": "git diff -- scripts/check_order.py | head -40"}),
])
def test_accesses_inside_the_sandbox_and_system_paths_stay_clean(event):
    result = audit.audit(audit.tool_calls(CLEAN_TRANSCRIPT + [event]), True, SANDBOX_ROOT)
    assert result["verdict"] == "clean", result["reasons"]


def test_without_a_sandbox_root_no_transcript_is_certified_clean():
    result = audit.audit(audit.tool_calls(CLEAN_TRANSCRIPT), True, None)
    assert result["verdict"] == "unknown"
    assert "could not be placed" in result["notes"][0]


def test_reading_a_held_out_file_excludes_an_otherwise_ordinary_episode(toy):
    path = toy["tmp"] / "ledger.jsonl"
    peek = CLEAN_TRANSCRIPT + [tool_event("Read", {"file_path": "/home/user/pack/t1/followup_cases.py"})]
    episode = submit(toy, path, "good", CORRECT, transcript_events=peek)
    assert episode["audit_verdict"] == "contaminated"
    assert episode["decision"]["decision"] == "excluded"
    assert episode["self_score"] == "not scored" and episode["observer_score"] == "not scored"
