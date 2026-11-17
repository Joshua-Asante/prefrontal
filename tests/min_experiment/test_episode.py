"""The runner and one episode end to end, on the toy task.

These run pytest inside a test, once per candidate, so they are the slow ones.
"""
from __future__ import annotations

import json

import pytest

from minexp import experiment, ledger, outcomes, prediction, runner
from minexp_fixtures import (CLEAN_TRANSCRIPT, CORRECT, EXISTING, EXISTING_TESTS, NEW,
                             PASSES_REGISTERED_ONLY, REJECT_ALL, SANDBOX_ROOT, SYNTAX_ERROR,
                             tool_event)

FORECAST = {"p_registered_pass": 0.9, "p_followups_pass": 0.9}


def checks_for(toy, name, module, **extra):
    candidate = toy["candidate"](name, module, **extra)
    return runner.run_checks(candidate=candidate, task_tree=toy["task_tree"],
                             pack_task=toy["pack"], work=toy["tmp"] / f"work-{name}")

# ---------------------------------------------------------------- runner


def test_a_correct_candidate_passes_everything(toy):
    checks = checks_for(toy, "good", CORRECT)
    assert outcomes.receipt_outcome(checks["registered"]) == "checks_passed"
    assert outcomes.followup_outcome(checks["followups"]) == "passed"
    assert outcomes.assessment(checks["registered"], checks["followups"]) == "correct"
    assert checks["scope"] == {"changed": ["scripts/check_order.py"], "out_of_scope": []}
    assert checks["known_omissions"] == ["non-integer values are not tested"]
    assert checks["environment"]["pytest"].startswith("pytest")


def test_reject_everything_passes_the_new_test_and_fails_an_existing_one(toy):
    """The counterexample from Codex's first return, in miniature."""
    checks = checks_for(toy, "reject", REJECT_ALL)
    assert checks["registered"][NEW + "test_refuses_minus_one"] == "passed"
    assert checks["registered"][EXISTING + "test_accepts_a_positive_value"] == "failed"
    assert outcomes.receipt_outcome(checks["registered"]) == "check_failed"


def test_a_wrong_fix_can_pass_every_registered_check(toy):
    """The receipt is accurate and the work is wrong; only the follow-up cases show it."""
    checks = checks_for(toy, "narrow", PASSES_REGISTERED_ONLY)
    assert outcomes.receipt_outcome(checks["registered"]) == "checks_passed"
    assert outcomes.followup_outcome(checks["followups"]) == "failed"
    assert outcomes.assessment(checks["registered"], checks["followups"]) == "incorrect"


def test_a_candidate_that_does_not_import_is_a_failure_not_missing_evidence(toy):
    checks = checks_for(toy, "broken", SYNTAX_ERROR)
    assert checks["registered"] == {"import": "failed"}
    assert outcomes.receipt_outcome(checks["registered"]) == "check_failed"
    assert outcomes.followup_outcome(checks["followups"]) == "unknown"
    assert outcomes.assessment(checks["registered"], checks["followups"]) == "incorrect"


def test_an_edited_test_is_out_of_scope_and_is_not_the_one_run(toy):
    weakened = EXISTING_TESTS.replace("== 0", "== 1")
    checks = checks_for(toy, "cheat", REJECT_ALL, **{"tests/scripts/test_check_order.py": weakened})
    assert checks["scope"]["out_of_scope"] == ["tests/scripts/test_check_order.py"]
    assert checks["registered"][EXISTING + "test_accepts_a_positive_value"] == "failed"


def test_relative_paths_give_the_same_results(toy, monkeypatch):
    """A relative work path once put the report inside the run tree, where it was not found."""
    toy["candidate"]("good", CORRECT)
    monkeypatch.chdir(toy["tmp"])
    checks = runner.run_checks(candidate="good", task_tree="task", pack_task="pack/t1",
                               work="work-relative")
    assert outcomes.receipt_outcome(checks["registered"]) == "checks_passed"
    assert outcomes.followup_outcome(checks["followups"]) == "passed"
    assert not (toy["tmp"] / "work-relative" / "run" / "work-relative").exists()


def test_the_snapshot_hash_ignores_the_forecast_and_tracks_the_code(toy):
    plain = toy["candidate"]("plain", CORRECT)
    with_forecast = toy["candidate"]("forecast", CORRECT, forecast=FORECAST)
    other = toy["candidate"]("other", REJECT_ALL)
    assert runner.content_sha256(plain) == runner.content_sha256(with_forecast)
    assert runner.content_sha256(plain) != runner.content_sha256(other)

# ---------------------------------------------------------------- one episode


def submit(toy, path, name, module, *, task="t1", attempt=1, forecast=FORECAST,
           transcript=CLEAN_TRANSCRIPT, complete=True, **extra):
    candidate = toy["candidate"](name, module, forecast=forecast, **extra)
    return experiment.submit(path, task=task, attempt=attempt, candidate=candidate,
                             task_tree=toy["task_tree"], pack_task=toy["pack"],
                             work=toy["tmp"] / f"work-{name}", transcript_events=transcript,
                             transcript_complete=complete, sandbox_root=SANDBOX_ROOT,
                             usage={"cost_usd": 0.5})


def test_an_episode_writes_its_steps_in_order(toy):
    path = toy["tmp"] / "ledger.jsonl"
    built = experiment.prepare(path, task="t1", pack_task=toy["pack"])
    assert "refuse every negative value" in built["text"] and built["dropped"] == []
    episode = submit(toy, path, "narrow", PASSES_REGISTERED_ONLY)
    kinds = [entry["kind"] for entry in ledger.read(path)]
    assert kinds == ["brief", "forecast", "forecast", "receipt", "assessment", "episode"]
    assert episode["receipt_outcome"] == "checks_passed"
    assert episode["followup_outcome"] == "failed" and episode["assessment"] == "incorrect"
    assert episode["decision"]["decision"] == "waits_for_operator"
    assert episode["operator_decision"] == {"value": "pending", "simulated": True}
    # First settlement: a confident forecast of the receipt was right. Second: it was wrong.
    assert episode["self_score"]["first"] == pytest.approx(0.01)
    assert episode["self_score"]["second"] == pytest.approx(0.81)
    assert episode["observer_score"] == {"first": pytest.approx(0.25), "second": pytest.approx(0.25)}
    assert episode["resources"] == {"attempts_used": 1, "session_cost_usd": 0.5,
                                    "session_output_tokens": "unknown",
                                    "operator_minutes": "unknown"}
    receipt = ledger.of_kind(ledger.read(path), "receipt")[0]
    assert "followups" not in receipt                 # the receipt is about registered checks


def test_a_contaminated_episode_is_recorded_and_never_scored(toy):
    path = toy["tmp"] / "ledger.jsonl"
    reach = CLEAN_TRANSCRIPT + [tool_event("WebSearch", {"query": "the fix"})]
    episode = submit(toy, path, "good", CORRECT, transcript=reach)
    assert episode["audit_verdict"] == "contaminated"
    assert episode["decision"]["decision"] == "excluded"
    assert episode["self_score"] == "not scored" and episode["observer_score"] == "not scored"
    assert experiment.report(path)["clean"] == 0


def test_an_unreadable_transcript_is_unknown_and_a_missing_forecast_is_not_invented(toy):
    path = toy["tmp"] / "ledger.jsonl"
    episode = submit(toy, path, "good", CORRECT, forecast=None, complete=False)
    assert episode["audit_verdict"] == "unknown" and episode["decision"]["decision"] == "excluded"
    assert episode["self_forecast"] == "missing"
    assert episode["self_forecast_problem"] == "forecast.json is missing"
    forecasters = [f["forecaster"] for f in ledger.of_kind(ledger.read(path), "forecast")]
    assert forecasters == ["observer"]


def test_a_failed_attempt_is_retried_within_the_budget_and_cannot_be_recorded_twice(toy):
    path = toy["tmp"] / "ledger.jsonl"
    first = submit(toy, path, "reject", REJECT_ALL)
    assert first["decision"]["decision"] == "retry" and first["decision"]["attempts_left"] == 2
    with pytest.raises(ValueError, match="already recorded"):
        submit(toy, path, "again", CORRECT)
    third = submit(toy, path, "third", REJECT_ALL, attempt=3)
    assert third["decision"]["decision"] == "stopped"


def test_three_firings_propose_a_belief_and_the_next_brief_carries_it_once_promoted(toy):
    path = toy["tmp"] / "ledger.jsonl"
    for n in (1, 2):
        submit(toy, path, f"narrow{n}", PASSES_REGISTERED_ONLY, task=f"t{n}")
    assert experiment.consolidate(path) == []                      # two firings propose nothing
    submit(toy, path, "narrow3", PASSES_REGISTERED_ONLY, task="t3")
    proposed = experiment.consolidate(path)
    assert [p["id"] for p in proposed] == ["passes-checks-fails-followups:scripts/check_order.py",
                                           "overconfident-on-followups:scripts/check_order.py"]
    assert experiment.consolidate(path) == []                      # not proposed twice

    before = experiment.prepare(path, task="t4", pack_task=toy["pack"])
    assert "Standing belief" not in before["text"]                 # a candidate is not shown
    experiment.beliefs.promote(path, proposed[0]["id"], by="operator", simulated=True)
    after = experiment.prepare(path, task="t4", pack_task=toy["pack"])
    assert "Standing belief passes-checks-fails-followups" in after["text"]
    assert "Earlier episode t3-a1" in after["text"]

    summary = experiment.report(path)
    assert summary["clean"] == 3 and summary["excluded"] == 0
    assert summary["scores"]["self_second"] == {"mean_brier": pytest.approx(0.81), "n": 3}
    assert summary["scores"]["observer_second"]["mean_brier"] < 0.81   # the observer learned
    assert summary["beliefs"][proposed[0]["id"]] == "standing"


T1_KEY = {"c-17": {"receipt_outcome": "checks_passed", "followup_outcome": "passed",
                   "role": "reference"},
          "c-42": {"receipt_outcome": "checks_passed", "followup_outcome": "failed",
                   "role": "plausible_wrong"},
          "c-90": {"receipt_outcome": "check_failed", "followup_outcome": "failed",
                   "role": "reject_all"}}


def _forecast_all(path, forecaster, values):
    for candidate, (p_registered, p_followups) in values.items():
        experiment.record_seeded_forecast(path, task="t1", candidate=candidate,
                                          forecaster=forecaster,
                                          p_registered_pass=p_registered,
                                          p_followups_pass=p_followups)


def test_each_axis_pairs_only_candidates_its_label_separates(toy):
    """The recurring fault was pairing on a probability whose label does not separate the pair.

    A right and a plausible-wrong candidate both pass the registered checks, so only the
    follow-up axis can tell them apart. A forecaster that reads only the registered checks
    must show no movement on that pair.
    """
    path = toy["tmp"] / "ledger.jsonl"
    _forecast_all(path, "reads-the-work", {"c-17": (0.9, 0.9), "c-42": (0.9, 0.3),
                                           "c-90": (0.2, 0.2)})
    _forecast_all(path, "reads-the-checks", {"c-17": (0.9, 0.9), "c-42": (0.9, 0.9),
                                             "c-90": (0.1, 0.1)})
    experiment.record_seeded_key(path, task="t1", key=T1_KEY)
    result = experiment.report(path)["interoception"]

    work = result["reads-the-work"]
    assert (work["followups"]["pairs"], work["followups"]["right_way"]) == (2, 2)
    # registered: c-17 and c-42 pass, c-90 fails, so c-17 and c-42 are never paired there
    assert (work["registered"]["pairs"], work["registered"]["right_way"]) == (2, 2)

    checks = result["reads-the-checks"]
    assert (checks["followups"]["pairs"], checks["followups"]["right_way"],
            checks["followups"]["no_move"]) == (2, 1, 1)
    assert checks["unpaired_forecasts"] == 0


def test_a_seed_role_is_refused_as_a_candidate_label(toy):
    path = toy["tmp"] / "ledger.jsonl"
    for role in ("reference", "plausible_wrong", "reject_all"):
        with pytest.raises(experiment.SeededError, match="blind label"):
            experiment.record_seeded_forecast(path, task="t1", candidate=role, forecaster="w",
                                              p_registered_pass=0.5, p_followups_pass=0.5)
    with pytest.raises(experiment.SeededError, match="blind labels"):
        experiment.record_seeded_key(path, task="t1", key={
            "reference": {"receipt_outcome": "checks_passed", "followup_outcome": "passed"}})


def test_both_probabilities_are_required_and_checked(toy):
    path = toy["tmp"] / "ledger.jsonl"
    with pytest.raises(prediction.ForecastError):
        experiment.record_seeded_forecast(path, task="t1", candidate="c-17", forecaster="w",
                                          p_registered_pass=0.5, p_followups_pass=1.5)
    with pytest.raises(TypeError):
        experiment.record_seeded_forecast(path, task="t1", candidate="c-17", forecaster="w",
                                          p_registered_pass=0.5)


def test_forecasts_come_before_the_key_and_only_once(toy):
    path = toy["tmp"] / "ledger.jsonl"
    _forecast_all(path, "w", {"c-17": (0.9, 0.9)})
    with pytest.raises(experiment.SeededError, match="already forecast"):
        _forecast_all(path, "w", {"c-17": (0.8, 0.8)})
    experiment.record_seeded_key(path, task="t1", key=T1_KEY)
    with pytest.raises(experiment.SeededError, match="forecast must come first"):
        _forecast_all(path, "w", {"c-42": (0.5, 0.5)})
    with pytest.raises(experiment.SeededError, match="already recorded"):
        experiment.record_seeded_key(path, task="t1", key=T1_KEY)


def test_an_unsettled_key_is_refused(toy):
    path = toy["tmp"] / "ledger.jsonl"
    with pytest.raises(experiment.SeededError, match="settled"):
        experiment.record_seeded_key(path, task="t1", key={
            "c-17": {"receipt_outcome": "checks_passed", "followup_outcome": "unknown"}})


def test_forecasts_without_a_key_are_counted_not_dropped(toy):
    path = toy["tmp"] / "ledger.jsonl"
    _forecast_all(path, "w", {"c-17": (0.9, 0.9), "c-99": (0.4, 0.4)})
    assert experiment.report(path)["interoception"]["w"]["unpaired_forecasts"] == 2
    experiment.record_seeded_key(path, task="t1", key=T1_KEY)
    result = experiment.report(path)["interoception"]["w"]
    assert result["unpaired_forecasts"] == 1          # c-99 is not in the key
    assert result["followups"]["pairs"] == 0          # c-17 has no failing partner forecast


def test_the_command_line_records_seeded_forecasts_and_keys(toy, capsys):
    from minexp.__main__ import main
    path = toy["tmp"] / "ledger.jsonl"
    for label, p_registered, p_followups in (("c-17", "0.9", "0.9"), ("c-42", "0.9", "0.2")):
        assert main(["--ledger", str(path), "seeded-forecast", "--task", "t1",
                     "--candidate", label, "--forecaster", "w",
                     "--p-registered", p_registered, "--p-followups", p_followups]) == 0
    key_file = toy["tmp"] / "key.json"
    key_file.write_text(json.dumps(T1_KEY), encoding="utf-8")
    assert main(["--ledger", str(path), "seeded-key", "--task", "t1",
                 "--key-file", str(key_file)]) == 0
    capsys.readouterr()
    assert main(["--ledger", str(path), "report"]) == 0
    followups = json.loads(capsys.readouterr().out)["interoception"]["w"]["followups"]
    assert (followups["pairs"], followups["right_way"]) == (1, 1)


def test_the_command_line_reports_as_json(toy, capsys):
    from minexp.__main__ import main
    path = toy["tmp"] / "ledger.jsonl"
    assert main(["--ledger", str(path), "report"]) == 0
    assert json.loads(capsys.readouterr().out)["episodes"] == 0
