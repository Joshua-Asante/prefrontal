"""Method routing and advice are observable through the same CLI and Python call."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from judgment import judge

ROOT = Path(__file__).resolve().parents[2]
REV = "c" * 40
WHEN = "2026-12-21T12:00:00Z"
NOW = "2026-12-21T14:00:00Z"


def facts(**updates):
    return {
        "schema": 1, "scope": "checksum", "goal": "Preserve the original rows",
        "step": "Check a local sample", "revision": REV,
        "authorized": True, "owed": [], "decision": "open", "receipt": None,
        **updates,
    }


def inquiry(**updates):
    return {
        "source": "samples/rows.csv", "anomaly": "Two received copies have one source ID",
        "question": "Do retries account for the count?", "rival": "Two independent events",
        "hypothesis": "Retrying a row preserves the original ID.",
        "prediction": "A second delivery has the same ID.",
        "test": "Compare the retry with the original and a fresh event.",
        "affordable": True, "prior_inconclusive": 0, "interpretation": "pending",
        **updates,
    }


def commitment(**updates):
    return {
        "source": "operator/decision-7", "at": "2026-12-20T16:00:00Z",
        "decision": "Consider using the importer", "threshold": "Zero missing rows",
        "pass": "Present the candidate to the operator",
        "fail": "Keep the prior importer", "uncertain": "Keep the trial isolated",
        "prior_attempts": [], "stop": "Stop at the first missing row or the limit",
        **updates,
    }


def consequential(**updates):
    return facts(**{"stakes": "deployment", "as_of": NOW,
                    "deadline": "2026-12-25T00:00:00Z", "budget": {"limit": 2, "used": 1},
                    "commitment": commitment(), **updates})


def finding(**updates):
    return {"ref": "checks/first", "at": WHEN, "revision": REV, "outcome": "pass", **updates}


def confirmation(**updates):
    return {"ref": "independent/comparison", "at": "2026-12-21T13:00:00Z",
            "revision": REV, "independent": True, "outcome": "pass", **updates}


def test_known_repair_needs_no_inquiry_or_additional_contract(tmp_path):
    bug = tmp_path / "row_count.py"
    check = "assert count([1, 1, 2]) == 2"
    bug.write_text("def count(ids): return len(ids)\n" + check, encoding="utf-8")
    broken = subprocess.run([sys.executable, str(bug)], capture_output=True, text=True)
    assert broken.returncode != 0 and "AssertionError" in broken.stderr
    result = judge(facts(work="repair", step="Count distinct IDs"))
    assert result["methods"] == ["Control", "Worldview"]
    assert result["action"] == "proceed" and not result["missing"]
    bug.write_text("def count(ids): return len(set(ids))\n" + check, encoding="utf-8")
    subprocess.run([sys.executable, str(bug)], check=True)


@pytest.mark.parametrize("work", ["structural", "statistical", "irreversible", "unexplained"])
def test_investigate_a_specific_rival_then_propose_a_scoped_change(work):
    missing = judge(facts(work=work))
    assert "INQHIORI" in missing["methods"] and "The Order v8" not in missing["methods"]
    assert missing["action"] == "check"
    assert {"source", "rival", "hypothesis", "test", "prediction"} <= set(missing["missing"])
    question = inquiry()
    first = judge(facts(work=work, inquiry=question))
    assert first["action"] == "investigate" and question["test"] in first["trigger"]
    unknown = judge(facts(work=work, inquiry=inquiry(interpretation="supported")))
    assert {"observations", "proposal"} <= set(unknown["missing"])
    full = inquiry(interpretation="supported", observations=["Same ID after retry"],
                   proposal="Keep one original in this fixture. Reopen if new IDs appear.")
    result = judge(facts(work=work, inquiry=full))
    assert result["action"] == "propose" and full["proposal"] in result["trigger"]
    assert result["advisory"]


def test_same_question_stops_at_three_nulls_but_a_broken_check_is_unresolved():
    def read(**values):
        return judge(facts(work="structural", inquiry=inquiry(**values)))
    assert read(prior_inconclusive=2, interpretation="error")["action"] == "recheck"
    assert read(prior_inconclusive=2, interpretation="null")["action"] == "check"
    assert read(prior_inconclusive=2, interpretation="ambiguous",
                observations=["both explanations fit"])["action"] == "reframe"
    assert read(prior_inconclusive=3)["action"] == "reframe"
    assert read(affordable=False)["action"] == "hold"


def test_discovery_cannot_decide_deployment_without_terms_frozen_before_results():
    missing = judge(facts(stakes="deployment"))
    assert "The Order v8" in missing["methods"] and missing["action"] == "check"
    assert {"decision", "threshold", "pass", "fail", "uncertain", "prior_attempts",
            "budget", "deadline", "stop", "at"} <= set(missing["missing"])
    ready_for_test = judge(consequential())
    assert ready_for_test["action"] == "test"
    assert ready_for_test["commitment_source"] == "operator/decision-7"
    for at in [WHEN, "2026-12-21T12:01:00Z"]:
        late = judge(consequential(commitment=commitment(at=at), finding=finding()))
        assert late["action"] == "hold" and "before" in late["reason"]
    assert judge(consequential(finding=finding(outcome="error")))["action"] == "recheck"


@pytest.mark.parametrize("stakes", ["resources", "deployment", "reliance", "scale"])
def test_consequential_results_need_a_current_independent_check_and_permission(stakes):
    values = consequential(stakes=stakes, finding=finding())
    no_evidence = judge(values)
    assert "The Order v8" in no_evidence["methods"]
    assert no_evidence["action"] == "hold"
    assert {"independent confirmation", "permission"} <= set(no_evidence["missing"])
    for bad in (confirmation(independent=False), confirmation(ref="checks/first"),
                confirmation(revision="b" * 40), confirmation(outcome="fail"),
                confirmation(at="2026-12-19T00:00:00Z")):
        assert judge({**values, "permission": "operator/approval", "confirmation": bad})["action"] == "hold"
    result = judge({**values, "confirmation": confirmation(), "permission": "fixture/ruling"})
    if stakes == "scale":
        assert result["action"] == "hold" and "fresh confirmation" in result["missing"]
    else:
        assert result["action"] == "refer" and result["advisory"]
    ready = judge({**values, "confirmation": confirmation(fresh=True),
                   "permission": "fixture/ruling"})
    assert ready["action"] == "refer" and commitment()["pass"] in ready["trigger"]
    assert judge({**values, "authorized": False})["action"] == "hold"
    assert judge({**values, "stop": True})["action"] == "stop"


def test_failure_uncertainty_and_stale_findings_follow_different_paths():
    for outcome in ("fail", "uncertain"):
        result = judge(consequential(finding=finding(outcome=outcome)))
        assert result["action"] == "hold" and commitment()[outcome] in result["trigger"]
    assert judge(consequential(finding=finding(revision="a" * 40)))["action"] == "recheck"
    assert judge(consequential(deadline=WHEN))["action"] == "stop"
    assert judge(consequential(finding=finding(at="2026-12-22T12:00:00Z")))["action"] == "hold"


def test_one_dated_inquiry_can_be_the_commitment_but_repeated_tests_need_terms():
    data = consequential(work="statistical", stakes="reliance", inquiry=inquiry(),
                         commitment=commitment(source="inquiry/7"))
    missing = judge(data)
    assert {"INQHIORI", "The Order v8"} <= set(missing["methods"])
    assert "repeated_attempts" in missing["missing"]
    data["commitment"]["repeated_attempts"] = "One preregistered test with no optional looks"
    result = judge(data)
    assert result["action"] == "test" and result["commitment_source"] == "inquiry/7"


def test_fresh_confirmation_must_actually_follow_the_result_before_scaling():
    snapshot = consequential(stakes="scale", finding=finding(), permission="fixture/ruling",
                             confirmation=confirmation(at=WHEN, fresh=True))
    assert judge(snapshot)["action"] == "hold"


def test_a_reported_finding_without_a_charged_attempt_is_not_ready_for_reliance():
    snapshot = consequential(finding=finding(), permission="fixture/ruling",
                             confirmation=confirmation(), budget={"limit": 2, "used": 0})
    assert judge(snapshot)["action"] == "hold"


def test_statistical_study_cannot_use_a_plain_count_for_optional_stopping():
    snapshot = facts(work="statistical", inquiry=inquiry(),
                     batch={"rule": "count", "usable": 5, "needed": 5, "remaining": 3})
    assert judge(snapshot)["action"] == "check"
    assert "registered" in judge(snapshot)["reason"].lower()


@pytest.mark.parametrize("data", [
    facts(work="repair"), facts(work="structural", inquiry=inquiry()),
    consequential(finding=finding()),
])
def test_method_and_scope_are_identical_in_the_two_views(data):
    def call(*flags):
        return subprocess.run([sys.executable, "-m", "judgment", "judge", "--input", "-", *flags],
                              text=True, encoding="utf-8", input=json.dumps(data),
                              capture_output=True, check=True, cwd=ROOT).stdout
    plain = call()
    structured = json.loads(call("--json"))
    assert structured == judge(data)
    for key in ("scope", "action", "reason", "trigger"):
        assert structured[key] in plain
    for item in structured["methods"] + structured["missing"]:
        assert item in plain
