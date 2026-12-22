"""Exercise a single recommendation through Python and the actual CLI."""
from __future__ import annotations

import io
import json
import subprocess
import sys
from contextlib import redirect_stdout
from itertools import product
from math import comb
from pathlib import Path

import pytest

import judgment
from judgment.decision import Progress

ROOT = Path(__file__).resolve().parents[2]
REV = "a" * 40
OTHER = "b" * 40


def context(**changes):
    return {
        "schema": 1, "scope": "compatibility", "goal": "Decide eligibility",
        "step": "Complete the matrix", "revision": REV, "authorized": True,
        "owed": [], "decision": "open",
        "receipt": {"disposition": "continue", "commit": REV},
        **changes,
    }


def command(facts, *flags, raw=None):
    return subprocess.run(
        [sys.executable, "-m", "judgment", "judge", "--input", "-", *flags],
        cwd=ROOT, text=True, encoding="utf-8", capture_output=True,
        input=json.dumps(facts) if raw is None else raw,
    )


def test_one_failure_decides_eligibility_but_does_not_cancel_the_matrix():
    decided = context(decision="settled", assessment="Release excluded by Linux failure")
    matrix = {**decided, "owed": ["matrix.csv"]}
    for facts, expected in [(matrix, "proceed"), (decided, "finish")]:
        before = json.dumps(facts)
        result = command(facts, "--json")
        assert result.returncode == 0, result.stderr
        advice = json.loads(result.stdout)
        assert advice["action"] == expected
        assert advice["scope"] == facts["scope"] and advice["owed"] == facts["owed"]
        assert advice["advisory"] is True and advice["schema"] == 1
        plain = command(facts)
        assert plain.returncode == 0
        for key in ("action", "reason", "trigger", "scope", "assessment", "step"):
            assert advice[key] in plain.stdout
        assert advice == judgment.judge(facts)
        assert json.dumps(facts) == before


def test_pipe_preserves_utf8_in_both_directions():
    facts = context(owed=["résumé", "結果表"])
    result = command(facts, raw=json.dumps(facts, ensure_ascii=False))
    assert result.returncode == 0
    assert "résumé, 結果表" in result.stdout


def test_untested_example_cannot_be_hidden_by_a_continue_label():
    receipt = {"disposition": "continue", "commit": REV,
               "results": [{"premise": "clock", "example": "before close", "result": "untested"}]}
    result = judgment.judge(context(receipt=receipt))
    assert result["action"] == "hold" and "before close" in result["reason"]


@pytest.mark.parametrize("kind", ["source", "cohort"])
def test_explicit_source_history_distinguishes_a_copy_from_a_fresh_candidate(kind):
    facts = context(candidate={"kind": kind, "origin": "raw/v1"})
    assert judgment.judge(facts)["action"] == "check"
    assert judgment.judge({**facts, "seen_origins": ["raw/v1"]})["action"] == "redirect"
    assert judgment.judge({**facts, "seen_origins": ["raw/v0"]})["action"] == "proceed"


def test_an_unknown_deadline_state_cannot_be_overridden_by_a_time_sensitive_recommendation():
    facts = context(deadline="2026-12-21T13:00:00Z", decision="open")
    assert judgment.judge(facts)["action"] == "check"
    assert judgment.judge({**facts, "as_of": facts["deadline"]})["action"] == "stop"


def test_quiet_source_cannot_defer_a_binding_deadline():
    facts = context(quiet={"until": "2026-12-21T13:00:00Z", "poll_owed": False},
                    as_of="2026-12-21T10:00:00Z", deadline="2026-12-21T07:00:00-05:00",
                    owed=["release report"])
    result = judgment.judge(facts)
    assert result["action"] == "wait" and result["trigger"] == facts["deadline"]
    assert "deadline" in result["reason"].lower() and result["owed"] == facts["owed"]
    later = judgment.judge({**facts, "as_of": result["trigger"]})
    assert later["action"] == "stop" and later["owed"] == facts["owed"]


def test_an_overrun_shows_zero_remaining_and_keeps_the_excess_visible():
    result = judgment.judge(context(budget={"limit": 2, "used": 3}))
    assert result["action"] == "stop" and result["remaining"] == 0
    assert any("3" in warning and "2" in warning for warning in result["warnings"])


@pytest.mark.parametrize("limits", [
    {"budget": {"limit": 1, "used": 1}},
    {"deadline": "2026-12-21T13:00:00Z", "as_of": "2026-12-21T13:00:01Z"},
])
def test_limits_restrict_new_work_but_preserve_reconciliation_and_closure(limits):
    for state, expected in [("settled", "finish"), ("invariant", "park"), ("open", "stop")]:
        facts = context(decision=state, **limits)
        result = judgment.judge(facts)
        assert result["action"] == expected
        assert judgment.judge({**facts, "owed": ["matrix.csv"]})["action"] == "stop"
        pending = Progress(pending=("last-attempt",))
        check = judgment.judge(facts, progress=pending)
        assert check["action"] == "confirm" and check["missing"] == ["last-attempt"]
        assert any("no new" in warning.lower() for warning in check["warnings"])
        conflict = judgment.judge(facts, progress=Progress(conflicts=("disputed",)))
        assert conflict["action"] == "hold" and "disputed" in conflict["missing"]
        stopped = judgment.judge({**facts, "stop": True}, progress=pending)
        assert stopped["action"] == "stop" and "operator" in stopped["reason"]
    assert judgment.judge(count(1, 1, **limits))["action"] == "park"
    for changes in ({"authorized": False}, {"revision": OTHER},
                    {"receipt": {"commit": REV, "disposition": "hold"}}):
        stale = judgment.judge(context(decision="settled", **limits, **changes))
        assert stale["action"] in ("hold", "stop")


def test_exhaustion_only_limits_charged_attempts_and_never_overrides_a_stop():
    facts = context(budget={"limit": 1, "used": 1}, owed=["report"])
    result = judgment.judge(facts)
    assert result["action"] == "stop" and result["owed"] == ["report"]
    assert "charged" in result["reason"]
    assert "prepaid" in result["trigger"] and "authorized" in result["trigger"]
    for progress in (Progress(), Progress(pending=("delivery",)), Progress(conflicts=("id",))):
        warnings = judgment.judge(facts, progress=progress)["warnings"]
        assert any("No new charged attempts" in w for w in warnings)
        assert not any("No new work" in w for w in warnings)

    expired = judgment.judge({**facts, "deadline": "2026-12-21T13:00:00Z",
                              "as_of": "2026-12-21T13:00:00Z"})
    stopped = judgment.judge({**facts, "stop": True})
    assert any("No new work" in w for w in expired["warnings"])
    assert "operator" in stopped["reason"]
    for decision in (expired, stopped):
        assert decision["action"] == "stop" and "prepaid" not in str(decision)


def test_invalid_snapshot_on_a_stop_still_reports_the_stop_without_success():
    result = command(context(stop=True, budget={"limit": 1}), "--json")
    assert result.returncode != 0
    parsed = json.loads(result.stdout)
    assert parsed["action"] == "stop" and "error" in parsed


def count(usable, remaining, needed=5, **changes):
    return context(batch={"rule": "count", "needed": needed, "usable": usable,
                          "remaining": remaining}, **changes)


def test_two_more_can_decide_even_when_the_next_one_cannot():
    assert judgment.judge(count(3, 2))["action"] == "proceed"
    assert judgment.judge(count(2, 2))["action"] == "park"
    assert judgment.judge(count(2, 2, owed=["record"]))["action"] == "proceed"
    assert judgment.judge(count(5, 2))["action"] == "finish"
    assert judgment.judge(context(decision="invariant"))["action"] == "park"


def test_first_conclusive_prefix_across_all_bounded_decisions():
    # Independent oracle: the possible labels across *complete* streams with this prefix.
    histories = settings = 0
    for n in range(1, 11):
        full = list(product((0, 1), repeat=n))
        for needed in range(1, n + 1):
            settings += 1
            histories += len(full)
            outcomes = {}
            for bits in full:
                for end in range(n + 1):
                    outcomes.setdefault(bits[:end], set()).add(sum(bits) >= needed)
            cost = 0
            for prefix, labels in outcomes.items():
                remaining = n - len(prefix)
                facts = count(sum(prefix), remaining, needed)
                result = judgment.judge(facts)
                if len(labels) == 2:
                    assert result["action"] == "proceed"
                    cost += 2 ** remaining
                else:
                    assert result["action"] == ("finish" if True in labels else "park")
                if remaining:
                    assert judgment.judge({**facts, "owed": ["all rows"]})["action"] == "proceed"
            # Number of suffix completions at the final qualifying or excluding event.
            assert cost == sum(t * comb(t - 1, mark - 1) * 2 ** (n - t)
                               for mark in (needed, n - needed + 1)
                               for t in range(mark, n + 1))
            if (n, needed) == (8, 5):
                assert (cost, n * len(full)) == (1674, 2048)
    assert (settings, histories) == (55, 18434)


@pytest.mark.parametrize("batch", [
    {"rule": "count", "needed": 5, "usable": 2},
    {"rule": "count", "needed": 5, "usable": 2, "remaining": None},
    {"rule": "uncertain", "needed": 5, "usable": 2, "remaining": 2},
    {"rule": "registered", "needed": 5, "usable": 2, "remaining": 2},
])
def test_no_count_shortcut_for_estimates_or_registered_rules(batch):
    result = judgment.judge(context(batch=batch))
    assert result["action"] == "check" and result["missing"]
    assert judgment.judge(context(batch=batch, owed=["report"]))["action"] == "proceed"


def requirement(critical=True, evidence=None):
    return {"name": "actual route", "critical": critical, "environment": "after wake",
            "evidence": evidence}


def proof(**changes):
    return {"revision": REV, "environment": "after wake", "representative": True,
            "outcome": "passed", "ref": "fixture/health", **changes}


def test_missing_critical_check_pauses_only_dependent_work():
    facts = context(receipt={"disposition": "continue", "commit": REV, "unlinked": ["power"]})
    critical = judgment.judge({**facts, "requirements": [requirement()]})
    best_effort = judgment.judge({**facts, "requirements": [requirement(False)]})
    assert critical["action"] == "check" and "actual route" in critical["missing"][0]
    assert len(critical["missing"]) == 1
    assert best_effort["action"] == "proceed"
    assert any("actual route" in item for item in best_effort["warnings"])


@pytest.mark.parametrize("facts, action", [
    (context(decision="settled"), "finish"), (context(decision="invariant"), "park"),
    (count(5, 1), "finish"), (count(1, 2), "park"),
    (context(stop=True), "stop"), (context(budget={"limit": 1, "used": 1}), "stop"),
])
def test_critical_gaps_survive_closure_and_stops(facts, action):
    checks = [{**requirement(evidence=evidence), "name": name} for name, evidence in [
        ("unknown", None), ("failure", proof(outcome="failed")),
        ("sensor", proof(outcome="error")), ("old", proof(revision=OTHER)),
        ("proxy", proof(representative=False)), ("valid", proof()),
    ]]
    advice = judgment.judge({**facts, "requirements": checks})
    assert advice["action"] == action
    assert [gap.split()[0] for gap in advice["missing"]] == [
        "unknown", "failure", "sensor", "old", "proxy"]
    assert "failed under representative conditions" in advice["missing"][1]
    assert "measurement failed" in advice["missing"][2]
    from judgment.__main__ import render
    plain = render(advice)
    assert all("Missing — " + gap in plain for gap in advice["missing"])


def test_representative_failure_beats_simplified_pass():
    def assess(actual):
        return judgment.judge(context(requirements=[
            {**requirement(evidence=proof()), "name": "sample"},
            requirement(evidence=actual),
        ]))
    assert assess(proof(outcome="failed"))["action"] == "repair"
    assert assess(proof())["action"] == "proceed"
    assert assess(proof(representative=False))["action"] == "check"
    assert assess(proof(outcome="error"))["action"] == "recheck"


@pytest.mark.parametrize("old", [proof(environment="before sleep"), proof(revision=OTHER)])
def test_only_the_current_route_and_revision_support_continuation(old):
    assert judgment.judge(context(requirements=[requirement(evidence=old)]))["action"] == "recheck"
    assert judgment.judge(context(requirements=[requirement(evidence=proof())]))["action"] == "proceed"


def test_authority_limits_and_linked_checks_dominate_desire_to_continue():
    facts = context(owed=["matrix"], receipt={"commit": REV, "disposition": "hold"})
    assert judgment.judge(facts)["action"] == "hold"
    assert judgment.judge(context(revision=OTHER))["action"] == "recheck"
    assert judgment.judge(context(authorized=False))["action"] == "hold"
    assert judgment.judge({**facts, "stop": True})["action"] == "stop"
    assert judgment.judge({**facts, "budget": {"limit": 1, "used": 1}})["action"] == "stop"
    assert judgment.judge(context(decision="uncertain"))["action"] == "check"


@pytest.mark.parametrize("changes", [
    {"authorized": "false"}, {"schema": True}, {"revision": "abc"}, {"stop": 1},
    {"owed": "coverage"}, {"decision": "approved"}, {"expected": "stop"},
    {"budget": {"limit": True, "used": 0}}, {"budget": {"limit": 1, "used": -2}},
    {"requirements": [{"name": "route"}]}, {"receipt": {"disposition": "success"}},
    {"batch": {"rule": "count", "needed": 0, "usable": 0, "remaining": 1}},
    {"batch": {"rule": "count", "needed": 1, "usable": 0, "remaining": -1}},
])
def test_malformed_claims_get_no_advice(changes):
    with pytest.raises(ValueError):
        judgment.judge(context(**changes))


def test_cli_rejects_duplicate_keys_and_does_not_write_a_ledger(tmp_path):
    result = command({}, "--json", raw='{"stop":true,"stop":false}')
    assert result.returncode != 0
    assert "duplicate" in json.loads(result.stdout)["error"].lower()
    src = tmp_path / "facts.json"
    src.write_text(json.dumps(context(owed=["résumé"])), encoding="utf-8")
    printed = io.StringIO()
    from judgment.__main__ import main
    with redirect_stdout(printed):
        assert main(["judge", "--input", str(src), "--json"]) == 0
    assert json.loads(printed.getvalue())["owed"] == ["résumé"]
    assert list(tmp_path.iterdir()) == [src]
