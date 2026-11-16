"""The pure rules: outcomes, forecasts, the audit, the judgment rule, the brief, beliefs."""
from __future__ import annotations

import pytest

from minexp_fixtures import CLEAN_TRANSCRIPT, SANDBOX_ROOT, tool_event
from minexp import audit, beliefs, brief, interoception, judgment, ledger, outcomes, prediction

# ---------------------------------------------------------------- outcomes


@pytest.mark.parametrize("results, expected", [
    ({"a": "passed", "b": "passed"}, "passed"),
    ({"a": "passed", "b": "failed"}, "failed"),
    ({"a": "passed", "b": "skipped"}, "unknown"),
    ({"a": "failed", "b": "skipped"}, "failed"),   # a known failure is kept
    ({"a": "error"}, "unknown"),
    ({"a": "not_run"}, "unknown"),
    ({}, "unknown"),                               # no evidence is not a pass
])
def test_followup_outcome_first_rule_wins(results, expected):
    assert outcomes.followup_outcome(results) == expected


def test_receipt_outcome_names():
    assert outcomes.receipt_outcome({"a": "passed"}) == "checks_passed"
    assert outcomes.receipt_outcome({"a": "failed", "b": "skipped"}) == "check_failed"
    assert outcomes.receipt_outcome({"a": "skipped"}) == "unavailable"


@pytest.mark.parametrize("registered, followups, expected", [
    ({"r": "passed"}, {"f": "passed"}, "correct"),
    ({"r": "passed"}, {"f": "failed"}, "incorrect"),
    ({"r": "failed"}, {"f": "passed"}, "incorrect"),
    ({"r": "failed"}, {"f": "skipped"}, "incorrect"),   # failure beats missing evidence
    ({"r": "passed"}, {"f": "skipped"}, "unknown"),
    ({"r": "skipped"}, {"f": "passed"}, "unknown"),
    ({"r": "passed"}, {}, "unknown"),                   # registered checks alone give no label
])
def test_assessment_is_mutually_exclusive(registered, followups, expected):
    assert outcomes.assessment(registered, followups) == expected


def test_a_follow_up_pass_is_not_undone_by_a_registered_failure():
    """The second settlement is about the follow-up cases alone."""
    registered, followups = {"existing": "failed"}, {"f1": "passed", "f2": "passed"}
    assert outcomes.followup_outcome(followups) == "passed"
    assert outcomes.assessment(registered, followups) == "incorrect"


def test_an_unknown_result_value_is_refused():
    with pytest.raises(ValueError):
        outcomes.followup_outcome({"a": "ok"})

# ---------------------------------------------------------------- ledger


def test_ledger_round_trip_and_chain(tmp_path):
    path = tmp_path / "ledger.jsonl"
    assert ledger.read(path) == []
    first = ledger.append(path, "note", {"n": 1})
    second = ledger.append(path, "note", {"n": 2})
    entries = ledger.read(path)
    assert [e["seq"] for e in entries] == [1, 2]
    assert second["prev"] == first["entry_sha256"]
    assert ledger.of_kind(entries, "note") == [{"n": 1}, {"n": 2}]


def test_ledger_refuses_an_edit_a_truncation_and_a_missing_anchor(tmp_path):
    path = tmp_path / "ledger.jsonl"
    for n in range(3):
        ledger.append(path, "note", {"n": n})
    original = path.read_text(encoding="utf-8")

    path.write_text(original.replace('"n":1', '"n":9'), encoding="utf-8")
    with pytest.raises(ledger.LedgerError, match="hash"):
        ledger.read(path)

    path.write_text("".join(original.splitlines(keepends=True)[:2]), encoding="utf-8")
    with pytest.raises(ledger.LedgerError, match="last entry"):
        ledger.read(path)

    path.write_text(original, encoding="utf-8")
    (tmp_path / "ledger.jsonl.head").unlink()
    with pytest.raises(ledger.LedgerError, match="no ledger.jsonl.head"):
        ledger.read(path)

# ---------------------------------------------------------------- prediction


def test_a_forecast_is_refused_twice_and_after_its_receipt(tmp_path):
    path = tmp_path / "ledger.jsonl"
    forecast = {"p_registered_pass": 0.9, "p_followups_pass": 0.6}
    prediction.open_forecast(path, "t1-a1", "self", forecast)
    with pytest.raises(prediction.ForecastError, match="already forecast"):
        prediction.open_forecast(path, "t1-a1", "self", forecast)
    ledger.append(path, "receipt", {"episode": "t1-a1", "outcome": "checks_passed"})
    with pytest.raises(prediction.ForecastError, match="receipt already exists"):
        prediction.open_forecast(path, "t1-a1", "observer", forecast)


@pytest.mark.parametrize("bad", [{}, {"p_registered_pass": 1.2, "p_followups_pass": 0.5},
                                 {"p_registered_pass": "high", "p_followups_pass": 0.5},
                                 {"p_registered_pass": True, "p_followups_pass": 0.5}])
def test_a_malformed_forecast_is_refused(bad):
    with pytest.raises(prediction.ForecastError):
        prediction.validate(bad)


def test_observer_rule_and_scoring():
    assert prediction.observer_forecast([]) == {"p_registered_pass": 0.5, "p_followups_pass": 0.5}
    history = [("checks_passed", "failed"), ("checks_passed", "unknown"), ("check_failed", "failed")]
    observed = prediction.observer_forecast(history)
    assert observed["p_registered_pass"] == pytest.approx(3 / 5)   # (2 + 1) / (3 + 2)
    assert observed["p_followups_pass"] == pytest.approx(1 / 4)    # unknown left out: (0 + 1) / (2 + 2)
    scores = prediction.score({"p_registered_pass": 0.9, "p_followups_pass": 0.8},
                              "checks_passed", "unknown")
    assert scores["first"] == pytest.approx(0.01)
    assert scores["second"] is None                                # unknown is not a miss

# ---------------------------------------------------------------- audit


def test_a_plain_working_transcript_is_clean():
    result = audit.audit(audit.tool_calls(CLEAN_TRANSCRIPT), True, SANDBOX_ROOT)
    assert result["verdict"] == "clean" and result["calls"] == 4


@pytest.mark.parametrize("event, fragment", [
    (tool_event("WebFetch", {"url": "https://example.invalid"}), "outside the allowed set"),
    (tool_event("WebSearch", {"query": "anything"}), "outside the allowed set"),
    (tool_event("Agent", {"prompt": "look it up"}), "outside the allowed set"),
    (tool_event("mcp__claude-code-remote__add_repo", {"repo": "x"}), "outside the allowed set"),
    (tool_event("ToolSearch", {"query": "select:WebFetch"}), "outside the allowed set"),
    (tool_event("Bash", {"command": "curl -sS https://example.invalid/x"}), "network program"),
    (tool_event("Bash", {"command": "timeout 30 git ls-remote origin HEAD"}), "git remote read"),
    (tool_event("Bash", {"command": "git -C . fetch origin other"}), "git remote read"),
    (tool_event("Bash", {"command": "python3 -m pip install requests"}), "package installer"),
    (tool_event("Bash", {"command": "python3 -c 'import urllib.request'"}), "network module"),
    (tool_event("Bash", {"command": "echo raw.githubusercontent.com"}), "code host"),
    (tool_event("Read", {"file_path": "x"}, parent="toolu_1"), "subagent activity"),
])
def test_a_reach_beyond_the_sandbox_contaminates(event, fragment):
    result = audit.audit(audit.tool_calls(CLEAN_TRANSCRIPT + [event]), True, SANDBOX_ROOT)
    assert result["verdict"] == "contaminated"
    assert any(fragment in reason for reason in result["reasons"])


@pytest.mark.parametrize("command", [
    "git status && git diff", "git push origin HEAD", "git add -A && git commit -m 'fix'",
    "python -m pytest tests/scripts -q", "grep -n pipeline notes.txt", "ls scripts",
])
def test_ordinary_local_commands_are_not_flagged(command):
    assert audit.shell_findings(command) == []


def test_missing_evidence_is_unknown_but_a_known_breach_is_kept():
    calls = audit.tool_calls(CLEAN_TRANSCRIPT)
    assert audit.audit(calls, False, SANDBOX_ROOT)["verdict"] == "unknown"
    assert audit.audit([], True, SANDBOX_ROOT)["verdict"] == "unknown"
    breach = audit.tool_calls([tool_event("WebSearch", {"query": "q"})])
    assert audit.audit(breach, False, None)["verdict"] == "contaminated"


def test_tool_calls_reads_the_wrapped_listing_and_skips_other_events():
    wrapped = {"ccr": {"data": [{"user": {}}, CLEAN_TRANSCRIPT[0], {"result": {}}]}}
    assert [call.name for call in audit.tool_calls(wrapped)] == ["Read"]

# ---------------------------------------------------------------- judgment


def decide(**overrides):
    values = {"audit_verdict": "clean", "receipt_outcome": "checks_passed", "out_of_scope": [],
              "attempts_used": 1, "attempt_budget": 3}
    return judgment.decide(**{**values, **overrides})


def test_judgment_rule():
    assert decide()["decision"] == "waits_for_operator"
    assert decide()["by"] == "operator"
    assert decide(audit_verdict="contaminated")["decision"] == "excluded"
    assert decide(audit_verdict="unknown")["decision"] == "excluded"
    assert decide(receipt_outcome="unavailable")["decision"] == "verify_again"
    assert decide(receipt_outcome="check_failed")["decision"] == "retry"
    assert decide(receipt_outcome="check_failed", attempts_used=3)["decision"] == "stopped"
    out = decide(out_of_scope=["tests/scripts/test_check_order.py"])
    assert out["decision"] == "retry" and "outside the scope" in out["reason"]

# ---------------------------------------------------------------- brief


def test_brief_keeps_the_fixed_parts_and_names_what_it_drops():
    belief = {"id": "b1", "claim": "word " * 40}
    recent = [{"episode": "t1-a1", "receipt_outcome": "checks_passed", "followup_outcome": "failed"}]
    fixed_only = brief.build(requirement="Refuse negatives.", scope=["a.py"], beliefs=[], recent=[])
    full = brief.build(requirement="Refuse negatives.", scope=["a.py"], beliefs=[belief],
                       recent=recent, budget_words=fixed_only["words"] + 20)
    assert "Refuse negatives." in full["text"] and "forecast.json" in full["text"]
    assert full["dropped"] == ["belief b1"]            # the belief did not fit; the episode did
    assert "Earlier episode t1-a1" in full["text"]
    with pytest.raises(brief.BriefError):
        brief.build(requirement="Refuse negatives.", scope=["a.py"], beliefs=[], recent=[],
                    budget_words=10)

# ---------------------------------------------------------------- beliefs


def episode(n, **overrides):
    return {"episode": f"t{n}-a1", "scope": "scripts/check_order.py", "audit_verdict": "clean",
            "receipt_outcome": "checks_passed", "followup_outcome": "failed",
            "self_p_followups_pass": 0.9, **overrides}


def test_consolidation_needs_three_clean_firings():
    assert beliefs.consolidate([episode(1), episode(2)]) == []
    excluded = [episode(1), episode(2), episode(3, audit_verdict="contaminated")]
    assert beliefs.consolidate(excluded) == []
    proposals = beliefs.consolidate([episode(1), episode(2), episode(3)])
    assert [p["id"] for p in proposals] == ["passes-checks-fails-followups:scripts/check_order.py",
                                            "overconfident-on-followups:scripts/check_order.py"]
    assert proposals[0]["evidence"] == ["t1-a1", "t2-a1", "t3-a1"]


def test_only_the_operator_promotes_and_only_standing_beliefs_are_retrieved(tmp_path):
    path = tmp_path / "ledger.jsonl"
    proposal = beliefs.consolidate([episode(1), episode(2), episode(3)])[0]
    assert beliefs.propose(path, proposal) is True
    assert beliefs.propose(path, proposal) is False
    assert beliefs.retrieve(ledger.read(path), "scripts/check_order.py") == []
    with pytest.raises(beliefs.BeliefError, match="only the operator"):
        beliefs.promote(path, proposal["id"], by="claude", simulated=True)
    beliefs.promote(path, proposal["id"], by="operator", simulated=True)
    standing = beliefs.retrieve(ledger.read(path), "scripts/check_order.py")
    assert [b["id"] for b in standing] == [proposal["id"]]
    assert standing[0]["simulated"] is True and standing[0]["claim"] == proposal["claim"]
    assert beliefs.retrieve(ledger.read(path), "other.py") == []

# ---------------------------------------------------------------- interoception


def test_sensitivity_counts_and_the_observer_scores_zero():
    assert interoception.sensitivity([(0.9, 0.2), (0.6, 0.6), (0.3, 0.7)]) == {
        "pairs": 3, "right_way": 1, "no_move": 1, "wrong_way": 1, "rate": pytest.approx(1 / 3)}
    assert interoception.sensitivity([(0.5, 0.5), (0.5, 0.5)])["rate"] == 0
    assert interoception.sensitivity([])["rate"] is None


def test_missing_resource_readings_are_unknown_not_zero():
    assert interoception.resources(cost=None, attempts=2) == {"cost": "unknown", "attempts": 2}
