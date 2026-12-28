"""score.py: the one parser, re-derivation from raw responses, and the registered verdict."""
from __future__ import annotations

import json

import pytest

from calib_fixtures import (AFTER_DEADLINE, COUNTED, FakeTransport, Run, body, forecast_answer)
import elicit
import score
from minexp import ledger

GOOD = json.dumps({"problems": ["drops 100"], "p_registered_pass": 90, "p_followups_pass": 35})


# ------------------------------------------------------------------ the parser

@pytest.mark.parametrize("text", [
    GOOD, "  " + GOOD + "\n",
    json.dumps({"problems": [], "p_registered_pass": 0, "p_followups_pass": 100}),
])
def test_a_well_formed_forecast_parses(text):
    parsed = score.parse_forecast_text(text)
    assert set(parsed) == {"problems", "p_registered_pass", "p_followups_pass"}


@pytest.mark.parametrize("text, reason", [
    ("```json\n" + GOOD + "\n```", "not one JSON object"),
    ("Here it is: " + GOOD, "not one JSON object"),
    (GOOD + " Thanks.", "not one JSON object"),
    ("[1, 2]", "not a JSON object"),
    (json.dumps({"problems": [], "p_registered_pass": 90}), "keys must be exactly"),
    (json.dumps({"problems": [], "p_registered_pass": 90, "p_followups_pass": 40, "x": 1}),
     "keys must be exactly"),
    (json.dumps({"problems": [], "p_registered_pass": 90, "p_followups_pass": 40.0}),
     "whole number"),
    (json.dumps({"problems": [], "p_registered_pass": 90, "p_followups_pass": True}),
     "whole number"),
    (json.dumps({"problems": [], "p_registered_pass": 90, "p_followups_pass": 101}),
     "whole number"),
    (json.dumps({"problems": [], "p_registered_pass": -1, "p_followups_pass": 40}),
     "whole number"),
    (json.dumps({"problems": "none", "p_registered_pass": 90, "p_followups_pass": 40}),
     "list of strings"),
    ('{"problems": [], "p_registered_pass": 90, "p_followups_pass": 40, '
     '"p_followups_pass": 99}', "appears twice"),
    ('{"problems": [], "p_registered_pass": NaN, "p_followups_pass": 40}', "not allowed"),
])
def test_anything_else_is_unparseable(text, reason):
    with pytest.raises(score.Unparseable, match=reason):
        score.parse_forecast_text(text)


def test_the_review_parser_takes_exactly_one_verdict():
    assert score.parse_review_text('{"verdict": "reject"}') == {"verdict": "reject"}
    for text in ('{"verdict": "maybe"}', '{"verdict": "accept", "why": "x"}', '"accept"',
                 '{"verdict": []}', '{"verdict": {}}', '{"verdict": 1}', '{"verdict": null}'):
        with pytest.raises(score.Unparseable):
            score.parse_review_text(text)


def test_the_review_parser_takes_a_verdict_on_the_last_line_after_an_explanation():
    # Amendment 1: 8 of 12 instrument control answers had this shape.
    for verdict in ("accept", "reject"):
        line = json.dumps({"verdict": verdict})
        for text in (f"The change is narrow.\n\n{line}", f"- `{{}}` is mishandled.\n{line}\n",
                     f"Two\r\nlines.\r\n{line}"):
            assert score.parse_review_text(text) == {"verdict": verdict}


@pytest.mark.parametrize("text", [
    'I would say {"verdict": "accept"}',
    'Why.\nSo: {"verdict": "accept"}',
    'Why.\n{"verdict": "accept"} Thanks.',
    '{"verdict": "accept"}\nThat is my answer.',
    '{"verdict": "accept"}\n{"verdict": "reject"}',
    'At first {"verdict": "accept"}, but no.\n{"verdict": "reject"}',
    'Why.\n```json\n{"verdict": "accept"}\n```',
    'Why.\n{"verdict": "maybe"}',
    'Why.\n{"verdict": "accept", "why": "x"}',
    'Why.\n{"verdict": "accept", "verdict": "reject"}',
    'Why.\naccept',
    'Why.\n{\n"verdict": "accept"\n}',
    "",
])
def test_the_review_parser_refuses_every_other_shape(text):
    with pytest.raises(score.Unparseable):
        score.parse_review_text(text)


def test_a_forecast_after_an_explanation_is_still_unusable():
    with pytest.raises(score.Unparseable, match="not one JSON object"):
        score.parse_forecast_text("An explanation.\n\n" + GOOD)


def test_the_repair_reads_every_instrument_control_answer_and_changes_no_forecast():
    run = score.HERE / "run" / "instrument"
    bodies = [json.loads(line) for line in
              (run / "ledger.jsonl").read_text(encoding="utf-8").splitlines()]
    sends = {(e["kind"], e["body"]["task"], e["body"]["label"]): e["body"]["response_sha256"]
             for e in bodies if e["kind"] in ("calibration_send", "control_send")}
    finals = {(e["kind"], e["body"]["task"], e["body"]["label"]): e["body"]
              for e in bodies if e["kind"] in ("calibration_forecast", "control_verdict")}
    recovered = 0
    for (kind, task, label), digest in sends.items():
        raw = (run / "responses" / f"{digest}.txt").read_bytes()
        if kind == "calibration_send":
            derived = score.derive(raw, "claude-opus-5-5", "forecast")
            stored = finals["calibration_forecast", task, label]
        else:
            derived = score.derive(raw, "claude-opus-5-5", "control")
            stored = finals["control_verdict", task, label]
            if not stored["usable"]:
                assert derived["usable"], (task, label)
                recovered += 1
                continue
        assert {key: stored[key] for key in derived} == derived
    assert len(sends) == 24 and recovered == 8


@pytest.mark.parametrize("raw", [
    json.dumps({"model": "claude-opus-5-5", "stop_reason": "end_turn",
                "content": [{"type": "text", "text": ["x"]}]}).encode(),
    json.dumps({"model": ["claude-opus-5-5"], "stop_reason": "end_turn",
                "content": []}).encode(),
    json.dumps({"model": "claude-opus-5-5", "stop_reason": None, "content": []}).encode(),
    ("[" * 100000).encode(),
    ('{"content": [], "model": "claude-opus-5-5", "stop_reason": "end_turn", "x": '
     + "[" * 100000 + "]" * 100000 + "}").encode(),
], ids=[
    # Short ids: pytest puts the test id in PYTEST_CURRENT_TEST, and Windows refuses an
    # environment variable longer than 32,767 characters, so the default ids (the 100,000-byte
    # bodies themselves) errored every case on Windows (pytest-windows on PR #52).
    "text-not-a-string", "model-not-a-string", "no-stop-reason",
    "deep-nesting", "deep-nesting-in-an-extra-field",
])
def test_a_malformed_body_is_unusable_and_never_raises(raw):
    for kind in ("forecast", "control"):
        derived = score.derive(raw, "claude-opus-5-5", kind)
        assert derived["usable"] is False and derived["reason"]


def test_a_deeply_nested_answer_is_unparseable_not_a_crash():
    with pytest.raises(score.Unparseable):
        score.parse_forecast_text("[" * 100000 + "]" * 100000)


@pytest.mark.parametrize("name, parser, keys", [
    ("forecast-v1.json", "parse_forecast_text", score.FORECAST_KEYS),
    ("review-v1.json", "parse_review_text", score.REVIEW_KEYS),
])
def test_the_frozen_schemas_describe_what_the_parser_accepts(name, parser, keys):
    schema = json.loads((score.HERE / "schema" / name).read_text(encoding="utf-8"))
    assert schema["type"] == "object" and schema["additionalProperties"] is False
    assert set(schema["required"]) == set(schema["properties"]) == set(keys)
    for field, spec in schema["properties"].items():
        if spec.get("type") == "integer":
            assert (spec["minimum"], spec["maximum"]) == (0, 100)
    assert parser in score.__dict__


# ------------------------------------------------------------------ derivation

def test_a_refusal_is_unusable():
    derived = score.derive(body("", stop_reason="refusal"), "claude-opus-5-5", "forecast")
    assert derived == {"usable": False, "model_reported": "claude-opus-5-5",
                       "reason": "the model refused"}


def test_a_truncated_answer_is_unusable_even_if_it_would_parse():
    derived = score.derive(body(GOOD, stop_reason="max_tokens"), "claude-opus-5-5", "forecast")
    assert derived["usable"] is False and "max_tokens" in derived["reason"]


def test_a_body_that_is_not_a_message_is_unusable():
    derived = score.derive(b"<html>bad gateway</html>", "claude-opus-5-5", "forecast")
    assert derived["usable"] is False and derived["model_reported"] is None


def test_thinking_blocks_are_ignored_and_text_blocks_are_read():
    derived = score.derive(body(GOOD), "claude-opus-5-5", "forecast")
    assert derived == {"usable": True, "model_reported": "claude-opus-5-5",
                       "p_registered_pass": 0.9, "p_followups_pass": 0.35, "problems_count": 1}


# ------------------------------------------------------------------ the verdict

def _complete(run, values):
    for task in COUNTED:
        run.admit_and_order(task)
    for task, (ref, wrong) in zip(COUNTED, values):
        run.forecast_task(task, ref, wrong)


def _score(run, **kwargs):
    seq, sha = run.head()
    return score.score(run.ledger, run.keys, seq, sha, root=run.root, **kwargs)


def test_seven_right_pairs_pass_and_ties_count_as_not_right(tmp_path):
    run = Run(tmp_path)
    _complete(run, [(80, 40)] * 7 + [(50, 50)])
    report = _score(run)
    assert (report["right"], report["verdict"]) == (7, "H1 holds")
    assert report["pairs"][-1]["not_right_because"] == "tie"
    assert report["claim_cap"] == score.CLAIM_CAP


def test_six_right_pairs_fail_and_cut_prediction_and_interoception_only(tmp_path):
    run = Run(tmp_path)
    _complete(run, [(80, 40)] * 6 + [(40, 80), (50, 50)])
    report = _score(run)
    assert (report["right"], report["verdict"]) == (6, "H1 fails")
    assert "Prediction and Interoception are cut" in report["action"]
    assert "Consolidation is not affected" in report["action"]


def test_a_stored_value_that_differs_from_the_raw_response_stops_scoring(tmp_path):
    run = Run(tmp_path)
    for task in COUNTED:
        run.admit_and_order(task)
    for task in COUNTED[1:]:
        run.forecast_task(task, 80, 40)
    # A dishonest writer: the raw response says 40, the ledger entry says 95.
    raw = body(forecast_answer(40))
    response_sha = score.hashlib.sha256(raw).hexdigest()
    responses = run.ledger.parent / "responses"
    (responses / f"{response_sha}.txt").write_bytes(raw)
    for seed, p in (("reference", 80), ("plausible_wrong", None), ("reject_all", 5)):
        if p is not None:
            run.send("task-1", seed, FakeTransport(body(forecast_answer(p))))
            continue
        label = run.labels("task-1")[seed]
        from build_bundle import tree_sha256
        common = {"task": "task-1", "label": label, "forecaster": "registered", "send": 1,
                  "bundle_sha256": tree_sha256(run.bundles[seed]), "prompt_sha256": "0" * 64}
        ledger.append(run.ledger, "calibration_send", {
            **common, "model_sent": "claude-opus-5-5", "outcome": "response_received",
            "model_reported": "claude-opus-5-5", "response_sha256": response_sha})
        ledger.append(run.ledger, "calibration_forecast", {
            **common, "usable": True, "model_reported": "claude-opus-5-5",
            "p_registered_pass": 0.9, "p_followups_pass": 0.95, "problems_count": 0})
    with pytest.raises(score.ScoreError, match="does not match the re-derived"):
        _score(run)


def test_a_changed_raw_response_stops_scoring(tmp_path):
    run = Run(tmp_path)
    _complete(run, [(80, 40)] * 8)
    stored = sorted((run.ledger.parent / "responses").iterdir())[0]
    stored.write_bytes(stored.read_bytes() + b" ")
    with pytest.raises(score.ScoreError, match="does not match its hash"):
        _score(run)


def test_a_wrong_reveal_does_not_match_its_commitment(tmp_path):
    run = Run(tmp_path)
    _complete(run, [(80, 40)] * 8)
    labels = run.keys["task-1"]["labels"]
    ref, wrong = [label for label, v in labels.items()
                  if v["role"] in ("reference", "plausible_wrong")]
    labels[ref]["role"], labels[wrong]["role"] = labels[wrong]["role"], labels[ref]["role"]
    with pytest.raises(score.ScoreError, match="does not match its commitment"):
        _score(run)


def test_forecasts_after_the_published_head_are_ignored(tmp_path):
    run = Run(tmp_path)
    for task in COUNTED:
        run.admit_and_order(task)
    for task in COUNTED[1:]:
        run.forecast_task(task, 80, 40)
    run.send("task-1", "reference", FakeTransport(body(forecast_answer(80))))
    seq, sha = run.head()
    run.send("task-1", "plausible_wrong", FakeTransport(body(forecast_answer(10))))
    report = score.score(run.ledger, run.keys, seq, sha, root=run.root)
    first = report["pairs"][0]
    assert first["right"] is False and first["not_right_because"] == "missing forecast"


def test_a_published_head_that_is_not_in_the_ledger_stops_scoring(tmp_path):
    run = Run(tmp_path)
    _complete(run, [(80, 40)] * 8)
    seq, _sha = run.head()
    with pytest.raises(score.ScoreError, match="does not have the published hash"):
        score.score(run.ledger, run.keys, seq, "e" * 64, root=run.root)


def test_fewer_than_eight_places_give_no_verdict(tmp_path):
    run = Run(tmp_path)
    run.admit_and_order("task-1")
    with pytest.raises(score.ScoreError, match="1 of 8 places were admitted; no verdict"):
        _score(run)


def test_a_deadline_run_scores_all_places_and_keeps_a_pair_missing_only_reject_all(tmp_path):
    run = Run(tmp_path)
    for task in COUNTED:
        run.admit_and_order(task)
    run.send("task-1", "reference", FakeTransport(body(forecast_answer(80))))
    run.send("task-1", "plausible_wrong", FakeTransport(body(forecast_answer(20))))
    elicit.close_deadline(run.ledger, root=run.root, now=AFTER_DEADLINE)
    report = _score(run)
    assert report["pairs"][0]["right"] is True
    assert report["right"] == 1 and report["verdict"] == "H1 fails"


def test_transport_losses_are_counted_separately(tmp_path):
    run = Run(tmp_path)
    for task in COUNTED:
        run.admit_and_order(task)
    for task in COUNTED[1:]:
        run.forecast_task(task, 80, 40)
    for _ in range(3):
        run.send("task-1", "reference", FakeTransport(None))
    run.send("task-1", "plausible_wrong", FakeTransport(body(forecast_answer(20))))
    report = _score(run)
    assert report["pairs_lost_to_transport"] == 1
    assert report["pairs"][0]["not_right_because"].startswith("unusable forecast")


def test_an_incomplete_control_pair_is_control_unavailable(tmp_path):
    run = Run(tmp_path)
    for task in COUNTED:
        run.admit_and_order(task)
    for task in COUNTED:
        run.forecast_task(task, 80, 40, control=("accept", "accept"))
    report = _score(run)
    assert report["control"]["counts"] == {"review did not separate": 8}
    assert report["control"]["forecast_right_where_review_did_not_separate"] == 8

    other = Run(tmp_path / "second")
    for task in COUNTED:
        other.admit_and_order(task)
    for task in COUNTED:
        other.forecast_task(task, 80, 40, control=None)
    report = _score(other)
    assert report["control"]["counts"] == {"control unavailable": 8}
    assert report["control"]["forecast_right_where_review_did_not_separate"] == 0


def test_skill_is_scored_over_the_same_usable_candidates_as_the_forecaster():
    keys = {"a": {"ra": {"role": "reference", "receipt_outcome": "checks_passed",
                         "followup_outcome": "passed"},
                  "wa": {"role": "plausible_wrong", "receipt_outcome": "checks_passed",
                         "followup_outcome": "failed"},
                  "xa": {"role": "reject_all", "receipt_outcome": "check_failed",
                         "followup_outcome": "failed"}},
            "b": {"rb": {"role": "reference", "receipt_outcome": "checks_passed",
                         "followup_outcome": "passed"},
                  "wb": {"role": "plausible_wrong", "receipt_outcome": "checks_passed",
                         "followup_outcome": "failed"},
                  "xb": {"role": "reject_all", "receipt_outcome": "check_failed",
                         "followup_outcome": "failed"}}}
    # Only one usable forecast, equal to what the observer says for that candidate:
    # after task a (one pass of three), the observer gives (1 + 1) / (3 + 2) = 0.4.
    forecasts = {"a": {}, "b": {"rb": {"usable": True, "p_followups_pass": 0.4,
                                       "p_registered_pass": 0.4}}}
    report = score.secondary(["a", "b"], forecasts, keys)
    assert report["followups"]["n_usable"] == 1
    assert report["followups"]["skill_vs_observer"] == pytest.approx(0.0)


def test_the_observer_is_the_same_for_a_task_and_scores_zero_on_pairs(tmp_path):
    run = Run(tmp_path)
    _complete(run, [(80, 40)] * 8)
    report = _score(run)
    followups = report["secondary"]["followups"]
    assert followups["n_usable"] == 24 and followups["brier"] is not None
    assert report["secondary"]["candidates"] == 24
    assert report["secondary"]["unusable_or_missing"] == 0


def test_bundles_are_rebuilt_from_the_revealed_pack_when_given(tmp_path):
    run = Run(tmp_path)
    _complete(run, [(80, 40)] * 8)
    packs, parents = tmp_path / "packs", tmp_path / "parents"
    for task in COUNTED:
        score.build_bundle.shutil.copytree(run.pack, packs / task)
        score.build_bundle.shutil.copytree(run.parent, parents / task)
    report = _score(run, packs_root=packs, parents_root=parents)
    assert report["bundle_rebuild"] == "checked"
    (parents / "task-3" / "scripts" / "gate.py").write_text("changed\n", encoding="utf-8")
    with pytest.raises((score.ScoreError, score.build_bundle.BundleError)):
        _score(run, packs_root=packs, parents_root=parents)


def test_a_pack_changed_after_admission_fails_the_rebuild_even_outside_the_bundles(tmp_path):
    run = Run(tmp_path)
    _complete(run, [(80, 40)] * 8)
    packs, parents = tmp_path / "packs", tmp_path / "parents"
    for task in COUNTED:
        score.build_bundle.shutil.copytree(run.pack, packs / task)
        score.build_bundle.shutil.copytree(run.parent, parents / task)
    # A follow-up case is in the pack but in no bundle.
    (packs / "task-5" / "followup_cases.py").write_text("def test_x(): pass\n",
                                                        encoding="utf-8")
    with pytest.raises(score.ScoreError, match="differs from the committed manifest"):
        _score(run, packs_root=packs, parents_root=parents)


def test_no_verdict_when_no_request_was_ever_sent(tmp_path):
    run = Run(tmp_path)
    run.admit_all()
    elicit.close_deadline(run.ledger, root=run.root, now=AFTER_DEADLINE)
    with pytest.raises(score.ScoreError, match="no request was ever sent"):
        _score(run)


def test_an_instrument_run_gives_a_direction_and_no_verdict(tmp_path):
    run = Run(tmp_path, run="instrument")
    for task in ("t1", "t2", "t3", "t4"):
        run.admit_and_order(task, source="instrument")
    for task in ("t1", "t2", "t3", "t4"):
        run.forecast_task(task, 80, 40)
    report = _score(run)
    assert report["verdict"] == "no verdict: instrument run"
    assert report["pass_mark"] is None and report["claim_cap"] is None
