"""elicit.py: every guard refuses before anything is sent, and every send leaves its entries.

Each guard test checks three things: the refusal, that the fake transport was never called, and
that the ledger did not grow. No test calls a model.
"""
from __future__ import annotations

import json

import pytest

from calib_fixtures import (AFTER_CUTOFF, AFTER_DEADLINE, BEFORE_CUTOFF, COUNTED, FakeTransport,
                            Run, body, forecast_answer)
import elicit
import score
from minexp import ledger


@pytest.fixture
def run(tmp_path):
    counted = Run(tmp_path)
    counted.admit_all()
    return counted


def _length(run):
    return len(ledger.read(run.ledger))


def _refused(run, match, **send_kwargs):
    transport = send_kwargs.pop("transport", None) or FakeTransport(body(forecast_answer(70)))
    before = _length(run)
    with pytest.raises(elicit.ElicitError, match=match):
        run.send(transport=transport, **send_kwargs)
    assert transport.calls == []
    assert _length(run) == before


# ------------------------------------------------------------------ the three named guards

def test_a_changed_frozen_file_stops_the_send_before_anything_is_sent(run):
    prompt = run.root / "prompts" / "forecast-v1.md"
    prompt.write_text(prompt.read_text(encoding="utf-8") + "\nBe generous.\n", encoding="utf-8")
    _refused(run, "prompts/forecast-v1.md has changed since the freeze",
             task="task-1", seed="reference")


def test_nothing_is_sent_after_the_run_deadline(run):
    _refused(run, "run deadline .* has passed", task="task-1", seed="reference",
             now=AFTER_DEADLINE)


def test_a_reported_model_other_than_the_frozen_one_is_unusable(run):
    transport = FakeTransport(body(forecast_answer(80), model="claude-opus-4-8"))
    result = run.send("task-1", "reference", transport)
    send_entry, final = (entry["body"] for entry in result["entries"])
    assert send_entry["model_reported"] == "claude-opus-4-8"
    assert final["model_reported"] == "claude-opus-4-8"
    assert final["usable"] is False
    assert "is not the frozen 'claude-opus-5-5'" in final["reason"]
    assert "p_followups_pass" not in final


# ------------------------------------------------------------------ the other guards

def test_no_credential_means_no_transport_and_no_send(run, monkeypatch, capsys):
    monkeypatch.delenv("CALIB_TEST_CREDENTIAL", raising=False)
    built = []
    code = elicit.main(["--ledger", str(run.ledger), "--root", str(run.root), "send",
                        "--task", "task-1",
                        "--label", run.labels("task-1")["reference"], "--forecaster",
                        "registered", "--bundle", str(run.bundles["reference"]),
                        "--credential-env", "CALIB_TEST_CREDENTIAL"],
                       transport_factory=lambda credential: built.append(credential))
    assert code == 1
    assert built == []
    assert "CALIB_TEST_CREDENTIAL is not set" in capsys.readouterr().err


def test_the_credential_value_is_never_printed(run, monkeypatch, capsys):
    monkeypatch.setenv("CALIB_TEST_CREDENTIAL", "value-that-must-not-appear")
    transport = FakeTransport(body(forecast_answer(70)))
    code = elicit.main(["--ledger", str(run.ledger), "--root", str(run.root), "send",
                        "--task", "task-1",
                        "--label", run.labels("task-1")["reference"], "--forecaster",
                        "registered", "--bundle", str(run.bundles["reference"]),
                        "--credential-env", "CALIB_TEST_CREDENTIAL"],
                       transport_factory=lambda credential: transport)
    output = capsys.readouterr()
    assert code == 0
    assert "value-that-must-not-appear" not in output.out + output.err
    assert "value-that-must-not-appear" not in run.ledger.read_text(encoding="utf-8")


def test_a_send_without_a_transport_is_refused(run):
    with pytest.raises(elicit.ElicitError, match="no transport"):
        run.send("task-1", "reference", None)


def test_a_ledger_without_a_registration_sends_nothing(tmp_path):
    counted = Run(tmp_path)
    counted.ledger.unlink()
    counted.ledger.with_name("ledger.jsonl.head").unlink()
    with pytest.raises(elicit.ElicitError, match="no registration"):
        counted.send("task-1", "reference", FakeTransport(body(forecast_answer(70))))


def test_a_missing_required_frozen_file_is_refused(run):
    (run.root / "schema" / "review-v1.json").unlink()
    _refused(run, "schema/review-v1.json is missing", task="task-1", seed="reference")


def test_placeholders_in_tasks_json_refuse_every_send(tmp_path):
    counted = Run(tmp_path)
    counted.admit_and_order("task-1")
    # A placeholder of the test's own: the real tasks.json has none once it is frozen.
    path = counted.root / "tasks.json"
    tasks = json.loads(path.read_text(encoding="utf-8"))
    tasks["admission_cutoff"] = "<named at the freeze>"
    path.write_text(json.dumps(tasks), encoding="utf-8")
    lines = [f"{score.sha256_file(counted.root / name)}  {name}"
             for name in score.REQUIRED_FROZEN]
    (counted.root / "REGISTRATION.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")
    # Re-register over the placeholder file so the hash check passes and the placeholder
    # check is the one that refuses.
    ledger.append(counted.ledger, "registration", {
        "run": "counted", "freeze_commit": "1" * 40,
        "hashes": score.read_sha256_file(counted.root / "REGISTRATION.sha256")})
    _refused(counted, "placeholders", task="task-1", seed="reference")


def test_a_bundle_whose_hash_is_not_the_ordered_one_is_refused(run):
    (run.bundles["reference"] / "candidate.diff").write_text("tampered\n", encoding="utf-8")
    _refused(run, "is not the ordered", task="task-1", seed="reference")


def test_an_unadmitted_task_is_refused(run):
    _refused(run, "spare-1 was not admitted", task="spare-1", seed="reference")


def test_nothing_is_sent_until_every_place_is_admitted_and_ordered(tmp_path):
    counted = Run(tmp_path)
    counted.admit_and_order("task-1")
    _refused(counted, "1 of 8 places admitted", task="task-1", seed="reference")
    for task in COUNTED[1:]:
        counted.admit_and_order(task)
    counted.send("task-1", "reference", FakeTransport(body(forecast_answer(70))))


def test_a_forecaster_not_in_tasks_json_is_refused(run):
    transport = FakeTransport(body(forecast_answer(70)))
    with pytest.raises(elicit.ElicitError, match="not named in tasks.json"):
        elicit.send(run.ledger, kind="forecast", task="task-1",
                    label=run.labels("task-1")["reference"], forecaster="retry-under-a-new-name",
                    bundle=run.bundles["reference"], transport=transport, root=run.root,
                    now=BEFORE_CUTOFF)
    assert transport.calls == []


def test_nothing_is_sent_once_the_key_is_revealed(run):
    ledger.append(run.ledger, "key_revealed", {"head_seq": 1, "head_sha256": "0" * 64,
                                               "reveal_sha256": "0" * 64})
    _refused(run, "key has been revealed", task="task-1", seed="reference")


def test_nothing_is_sent_once_the_deadline_is_closed(run):
    elicit.close_deadline(run.ledger, root=run.root, now=AFTER_DEADLINE)
    _refused(run, "deadline has been closed", task="task-1", seed="reference",
             now=BEFORE_CUTOFF)


def test_a_candidate_with_an_answer_is_not_asked_again(run):
    run.send("task-1", "reference", FakeTransport(body("not json")))
    _refused(run, "already has a final", task="task-1", seed="reference")


def test_three_sends_without_an_answer_end_unusable_and_a_fourth_is_refused(run):
    for _ in range(3):
        run.send("task-1", "reference", FakeTransport(None))
    entries = ledger.read(run.ledger)
    sends = [e["body"] for e in entries if e["kind"] == "calibration_send"]
    finals = [e["body"] for e in entries if e["kind"] == "calibration_forecast"]
    assert [s["send"] for s in sends] == [1, 2, 3]
    assert all(s["outcome"] == "no_response" for s in sends)
    assert len(finals) == 1 and finals[0]["usable"] is False
    assert finals[0]["reason"] == "no response after 3 sends"
    _refused(run, "already has a final", task="task-1", seed="reference")


def test_an_answer_on_the_second_send_ends_the_retries(run):
    run.send("task-1", "reference", FakeTransport(None))
    result = run.send("task-1", "reference", FakeTransport(body(forecast_answer(65))))
    final = result["entries"][-1]["body"]
    assert final["send"] == 2 and final["usable"] is True
    assert final["p_followups_pass"] == 0.65


def test_the_raw_response_is_stored_by_hash_before_its_entries(run):
    raw = body(forecast_answer(70))
    result = run.send("task-1", "reference", FakeTransport(raw))
    send_entry = result["entries"][0]["body"]
    stored = run.ledger.parent / "responses" / f"{send_entry['response_sha256']}.txt"
    assert stored.read_bytes() == raw


def test_the_prompt_is_the_frozen_template_filled_from_the_bundle(run):
    transport = FakeTransport(body(forecast_answer(70)))
    run.send("task-1", "reference", transport)
    prompt = transport.calls[0]["prompt"]
    assert "{{" not in prompt
    assert "===== FILE: scripts/gate.py =====" in prompt
    assert "+    return n >= 0 and n < 100" in prompt
    assert transport.calls[0]["model"] == "claude-opus-5-5"
    assert transport.calls[0]["effort"] == "high"


def test_the_control_waits_for_all_three_final_forecasts(run):
    run.send("task-1", "reference", FakeTransport(body(forecast_answer(70))))
    _refused(run, "only after all three final forecasts", task="task-1", seed="reference",
             kind="control", transport=FakeTransport(body(json.dumps({"verdict": "accept"}))))


def test_the_control_is_refused_when_tasks_json_has_it_off(tmp_path):
    counted = Run(tmp_path, control=False)
    counted.admit_all()
    _refused(counted, "control off", task="task-1", seed="reference", kind="control",
             transport=FakeTransport(body(json.dumps({"verdict": "accept"}))))


# ------------------------------------------------------------------ admission

def test_the_public_fallback_waits_for_the_admission_cutoff(tmp_path):
    counted = Run(tmp_path)
    with pytest.raises(elicit.ElicitError, match="only after the admission cutoff"):
        counted.admit_and_order("public-1", source="fallback", now=BEFORE_CUTOFF)
    elicit.close_admission(counted.ledger, root=counted.root, now=AFTER_CUTOFF)
    counted.admit_and_order("public-1", source="fallback", now=AFTER_CUTOFF)
    admitted = ledger.of_kind(ledger.read(counted.ledger), "task_admitted")
    assert admitted[-1]["exposure_risk"] == "fix is public since 2024"


def test_no_more_than_eight_places_are_admitted(tmp_path):
    counted = Run(tmp_path)
    for task in COUNTED:
        counted.admit_and_order(task)
    with pytest.raises(elicit.ElicitError, match="all 8 places are already filled"):
        counted.admit_and_order("spare-1", source="spare")


def test_no_task_is_admitted_after_the_first_send(run):
    run.send("task-1", "reference", FakeTransport(body(forecast_answer(70))))
    with pytest.raises(elicit.ElicitError, match="no task is admitted after the first send"):
        run.admit_and_order("spare-1", source="spare")


def test_a_task_not_listed_under_its_source_is_refused(tmp_path):
    counted = Run(tmp_path)
    with pytest.raises(elicit.ElicitError, match="not listed under task"):
        counted.admit_and_order("spare-1", source="task")


def test_a_registration_after_a_send_is_refused(run):
    run.send("task-1", "reference", FakeTransport(body(forecast_answer(70))))
    with pytest.raises(elicit.ElicitError, match="new registration"):
        elicit.register(run.ledger, run="counted", freeze_commit="2" * 40, root=run.root)


# ------------------------------------------------------------------ the reveal

def _reveal_file(run, tmp_path):
    path = tmp_path / "reveal.json"
    path.write_text(json.dumps(run.keys), encoding="utf-8")
    return path


def test_the_reveal_waits_for_every_final_forecast(run, tmp_path):
    run.send("task-1", "reference", FakeTransport(body(forecast_answer(70))))
    seq, sha = run.head()
    with pytest.raises(elicit.ElicitError, match="lacks a final calibration_forecast"):
        elicit.reveal(run.ledger, head_seq=seq, head_sha=sha,
                      reveal_file=_reveal_file(run, tmp_path), root=run.root)


def test_the_reveal_refuses_a_head_that_is_not_the_last_entry(run, tmp_path):
    run.forecast_task("task-1", 80, 40)
    seq, sha = run.head()
    entries = ledger.read(run.ledger)
    earlier = entries[seq - 2]
    with pytest.raises(elicit.ElicitError, match="written after the published head"):
        elicit.reveal(run.ledger, head_seq=seq - 1, head_sha=earlier["entry_sha256"],
                      reveal_file=_reveal_file(run, tmp_path), root=run.root)


def test_the_reveal_refuses_a_head_hash_that_does_not_match(run, tmp_path):
    run.forecast_task("task-1", 80, 40)
    seq, _sha = run.head()
    with pytest.raises(elicit.ElicitError, match="does not have the published hash"):
        elicit.reveal(run.ledger, head_seq=seq, head_sha="f" * 64,
                      reveal_file=_reveal_file(run, tmp_path), root=run.root)


def test_the_reveal_refuses_a_changed_raw_response(run, tmp_path):
    run.forecast_task("task-1", 80, 40)
    stored = next((run.ledger.parent / "responses").iterdir())
    stored.write_bytes(b"{}")
    seq, sha = run.head()
    with pytest.raises(elicit.ElicitError, match="raw response missing or changed"):
        elicit.reveal(run.ledger, head_seq=seq, head_sha=sha,
                      reveal_file=_reveal_file(run, tmp_path), root=run.root)


def test_a_deadline_with_no_request_sent_reveals_nothing(run, tmp_path):
    elicit.close_deadline(run.ledger, root=run.root, now=AFTER_DEADLINE)
    seq, sha = run.head()
    with pytest.raises(elicit.ElicitError, match="no request was ever sent"):
        elicit.reveal(run.ledger, head_seq=seq, head_sha=sha,
                      reveal_file=_reveal_file(run, tmp_path), root=run.root)


def test_a_malformed_control_verdict_is_recorded_unusable_and_not_asked_again(run):
    for seed, p in (("reference", 80), ("plausible_wrong", 40), ("reject_all", 5)):
        run.send("task-1", seed, FakeTransport(body(forecast_answer(p))))
    result = run.send("task-1", "reference", FakeTransport(body('{"verdict": []}')),
                      kind="control")
    send_entry, final = (entry["body"] for entry in result["entries"])
    assert send_entry["outcome"] == "response_received" and final["usable"] is False
    _refused(run, "already has a final", task="task-1", seed="reference", kind="control",
             transport=FakeTransport(body('{"verdict": "accept"}')))


def test_after_the_deadline_closes_missing_finals_do_not_block_the_reveal(run, tmp_path):
    run.send("task-1", "reference", FakeTransport(body(forecast_answer(70))))
    elicit.close_deadline(run.ledger, root=run.root, now=AFTER_DEADLINE)
    seq, sha = run.head()
    entry = elicit.reveal(run.ledger, head_seq=seq, head_sha=sha,
                          reveal_file=_reveal_file(run, tmp_path), root=run.root)
    assert entry["kind"] == "key_revealed" and entry["body"]["head_seq"] == seq
