"""The pre-freeze changes Joshua approved as F13 (FREEZE-PACKAGE P1, P2, P5, P6, P8).

Streamed responses replay to the same fields a JSON body gives; a stream cut off before any
answer text is a retryable send, one cut off after it is an unusable answer; HTTP error bodies
are kept; each run writes its own ledger; admission refusals, the cutoff and the spare and
fallback order are recorded and enforced; the minexp ledger code is pinned; and the cue table
reports commentary lines and authors. No test calls a model.
"""
from __future__ import annotations

import http.client
import io
import json
import urllib.error
import pytest

from calib_fixtures import (AFTER_CUTOFF, BEFORE_CUTOFF, COUNTED, MODEL, FakeTransport, Run,
                            body, forecast_answer, make_pack)
import build_bundle
import elicit
import score
from minexp import ledger


# ------------------------------------------------------------------ stream helpers

def sse(*events: tuple[str, dict]) -> bytes:
    """A server-sent event stream, as the Messages API writes it."""
    return "".join(f"event: {name}\ndata: {json.dumps(data)}\n\n"
                   for name, data in events).encode("utf-8")


def stream(answer: str, model: str = MODEL, stop_reason: str = "end_turn",
           complete: bool = True, error: str | None = None, split: int = 7) -> bytes:
    """A whole or cut-off stream: a thinking block, then the answer in pieces."""
    events = [
        ("message_start", {"type": "message_start", "message": {
            "id": "msg_toy", "type": "message", "role": "assistant", "model": model,
            "content": [], "stop_reason": None, "usage": {"input_tokens": 1200}}}),
        ("ping", {"type": "ping"}),
        ("content_block_start", {"type": "content_block_start", "index": 0,
                                 "content_block": {"type": "thinking", "thinking": ""}}),
        ("content_block_delta", {"type": "content_block_delta", "index": 0,
                                 "delta": {"type": "thinking_delta", "thinking": ""}}),
        ("content_block_stop", {"type": "content_block_stop", "index": 0}),
        ("content_block_start", {"type": "content_block_start", "index": 1,
                                 "content_block": {"type": "text", "text": ""}}),
    ]
    for start in range(0, len(answer), split):
        events.append(("content_block_delta", {"type": "content_block_delta", "index": 1,
                                               "delta": {"type": "text_delta",
                                                         "text": answer[start:start + split]}}))
    if error:
        events.append(("error", {"type": "error", "error": {"type": error, "message": "x"}}))
        return sse(*events)
    if not complete:
        return sse(*events)
    events += [
        ("content_block_stop", {"type": "content_block_stop", "index": 1}),
        ("message_delta", {"type": "message_delta", "delta": {"stop_reason": stop_reason},
                           "usage": {"output_tokens": 345}}),
        ("message_stop", {"type": "message_stop"}),
    ]
    return sse(*events)


def stream_before_answer(error: str | None = "overloaded_error") -> bytes:
    events = [("message_start", {"type": "message_start", "message": {
        "model": MODEL, "content": [], "usage": {"input_tokens": 10}}})]
    if error:
        events.append(("error", {"type": "error", "error": {"type": error, "message": "x"}}))
    return sse(*events)


@pytest.fixture
def run(tmp_path):
    counted = Run(tmp_path)
    counted.admit_all()
    return counted


def _sends(run, kind="calibration_send"):
    return ledger.of_kind(ledger.read(run.ledger), kind)


# ------------------------------------------------------------------ P1: the stream is the record

def test_a_complete_stream_replays_to_the_same_fields_as_a_json_body():
    answer = forecast_answer(72)
    replayed = score.read_response(stream(answer))
    plain = score.read_response(body(answer))
    assert {k: replayed[k] for k in ("text", "stop_reason", "model")} == \
        {k: plain[k] for k in ("text", "stop_reason", "model")}
    assert replayed["usage"] == {"input_tokens": 1200, "output_tokens": 345}
    assert score.stream_status(stream(answer)) == "complete"


def test_a_complete_stream_is_derived_like_a_json_body():
    derived = score.derive(stream(forecast_answer(72)), MODEL, "forecast")
    assert derived == score.derive(body(forecast_answer(72)), MODEL, "forecast")
    assert derived["usable"] is True and derived["p_followups_pass"] == 0.72


def test_crlf_line_endings_replay_the_same():
    raw = stream(forecast_answer(40))
    assert score.read_response(raw.replace(b"\n", b"\r\n"))["text"] == forecast_answer(40)


def test_a_stream_cut_off_after_answer_text_is_an_unusable_answer():
    raw = stream(forecast_answer(72), complete=False)
    assert score.stream_status(raw) == "interrupted_after_answer"
    derived = score.derive(raw, MODEL, "forecast")
    assert derived["usable"] is False
    assert "interrupted" in derived["reason"] and derived["model_reported"] == MODEL


def test_an_error_event_after_answer_text_is_an_unusable_answer():
    raw = stream(forecast_answer(72), error="overloaded_error")
    assert score.stream_status(raw) == "interrupted_after_answer"
    assert "overloaded_error" in score.derive(raw, MODEL, "forecast")["reason"]


def test_a_stream_cut_off_before_any_answer_text_has_no_answer():
    assert score.stream_status(stream_before_answer()) == "interrupted_before_answer"
    assert score.stream_status(stream_before_answer(error=None)) == "interrupted_before_answer"


def test_a_truncated_stream_is_unusable_as_max_tokens():
    raw = stream(forecast_answer(72), stop_reason="max_tokens")
    assert score.derive(raw, MODEL, "forecast")["reason"] == "stop_reason 'max_tokens', not end_turn"


def test_unreadable_stream_bytes_are_judged_never_retried():
    raw = b"event: message_start\ndata: {not json\n\n"
    assert score.stream_status(raw) == "interrupted_after_answer"
    assert score.derive(raw, MODEL, "forecast")["usable"] is False


def test_a_streamed_send_is_recorded_and_rederived(run, tmp_path):
    run.send("task-1", "reference", FakeTransport(stream(forecast_answer(80))))
    sent = _sends(run)[-1]
    assert sent["outcome"] == "response_received" and sent["model_reported"] == MODEL
    stored = run.ledger.parent / "responses" / f"{sent['response_sha256']}.txt"
    assert stored.read_bytes() == stream(forecast_answer(80))
    final = ledger.of_kind(ledger.read(run.ledger), "calibration_forecast")[-1]
    assert final["usable"] is True and final["p_followups_pass"] == 0.8


def test_a_stream_cut_off_before_the_answer_may_be_sent_again(run):
    run.send("task-1", "reference", FakeTransport(stream_before_answer()))
    first = _sends(run)[-1]
    assert first["outcome"] == "no_response" and "partial_sha256" in first
    assert (run.ledger.parent / "responses" / f"{first['partial_sha256']}.txt").is_file()
    assert not ledger.of_kind(ledger.read(run.ledger), "calibration_forecast")
    run.send("task-1", "reference", FakeTransport(stream(forecast_answer(70))))
    assert _sends(run)[-1]["outcome"] == "response_received"


def test_a_time_out_after_answer_text_is_an_answer_and_is_not_sent_again(run):
    partial = stream(forecast_answer(70), complete=False)

    def cut_off(prompt, model, effort):
        raise elicit.NoResponse("transport error: TimeoutError", partial)

    run.send("task-1", "reference", cut_off)
    sent = _sends(run)[-1]
    assert sent["outcome"] == "response_received"
    final = ledger.of_kind(ledger.read(run.ledger), "calibration_forecast")[-1]
    assert final["usable"] is False and "interrupted" in final["reason"]
    with pytest.raises(elicit.ElicitError, match="already has a final"):
        run.send("task-1", "reference", FakeTransport(stream(forecast_answer(70))))


class FakeHTTP:
    """A response object for ``anthropic_transport``'s opener: chunks, then a time-out or end."""

    def __init__(self, chunks, fail=None):
        self.chunks, self.fail = list(chunks), fail

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read1(self, _size):
        if self.chunks:
            return self.chunks.pop(0)
        if self.fail:
            raise self.fail
        return b""


def test_the_transport_streams_with_the_frozen_cap_and_returns_raw_bytes():
    seen = {}
    raw = stream(forecast_answer(60))

    def opener(request, timeout):
        seen["body"] = json.loads(request.data)
        seen["timeout"] = timeout
        seen["key"] = request.get_header("X-api-key")
        return FakeHTTP([raw[:50], raw[50:]])

    send = elicit.anthropic_transport("secret-value", opener=opener)
    assert send("prompt", MODEL, "high") == raw
    assert seen["body"]["stream"] is True
    assert seen["body"]["max_tokens"] == elicit.MAX_TOKENS == 32000
    assert seen["body"]["output_config"] == {"effort": "high"}
    assert "fallbacks" not in seen["body"] and "tools" not in seen["body"]
    assert seen["timeout"] == elicit.IDLE_TIMEOUT_SECONDS
    assert seen["key"] == "secret-value"


def test_an_idle_time_out_keeps_the_bytes_that_arrived():
    raw = stream(forecast_answer(60))
    send = elicit.anthropic_transport(
        "k", opener=lambda request, timeout: FakeHTTP([raw[:80]], fail=TimeoutError()))
    with pytest.raises(elicit.NoResponse) as caught:
        send("prompt", MODEL, "high")
    assert caught.value.partial == raw[:80]
    assert "TimeoutError" in str(caught.value)


def test_a_stream_longer_than_the_total_deadline_is_cut_off():
    ticks = iter([0, 10, elicit.TOTAL_DEADLINE_SECONDS + 1])
    send = elicit.anthropic_transport(
        "k", opener=lambda request, timeout: FakeHTTP([b"event: ping\n\n"] * 5),
        clock=lambda: next(ticks))
    with pytest.raises(elicit.NoResponse, match="longer than"):
        send("prompt", MODEL, "high")


def test_an_http_error_keeps_its_code_request_id_and_body_but_not_the_key():
    def opener(request, timeout):
        raise urllib.error.HTTPError(
            elicit.API_URL, 400, "Bad Request", {"request-id": "req_123"},
            io.BytesIO(b'{"type":"error","error":{"type":"invalid_request_error",'
                       b'"message":"max_tokens too large"}}'))

    with pytest.raises(elicit.NoResponse) as caught:
        elicit.anthropic_transport("secret-value", opener=opener)("prompt", MODEL, "high")
    reason = str(caught.value)
    assert reason.startswith("HTTP 400 (request-id req_123)")
    assert "max_tokens too large" in reason and "secret-value" not in reason


def test_transport_check_reports_and_writes_nothing(tmp_path, capsys, monkeypatch):
    transport = FakeTransport(stream("ok"))
    monkeypatch.setenv("CALIB_TEST_KEY", "x")
    monkeypatch.chdir(tmp_path)
    code = elicit.main(["transport-check", "--model", MODEL, "--effort", "high",
                        "--credential-env", "CALIB_TEST_KEY"],
                       transport_factory=lambda credential: transport)
    assert code == 0
    report = json.loads(capsys.readouterr().out)
    assert report["model_reported"] == MODEL and report["stop_reason"] == "end_turn"
    assert report["stream_status"] == "complete" and report["streamed"] is True
    assert transport.calls[0]["prompt"] == elicit.CHECK_PROMPT
    assert list(tmp_path.iterdir()) == []


def test_count_tokens_reads_input_tokens_and_refuses_a_bad_answer():
    class Wrap(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    good = lambda request, timeout: Wrap(b'{"input_tokens": 4321}')  # noqa: E731
    bad = lambda request, timeout: Wrap(b'{"tokens": 1}')  # noqa: E731
    assert elicit.count_tokens("k", "prompt", MODEL, opener=good) == 4321
    with pytest.raises(elicit.ElicitError, match="no input_tokens"):
        elicit.count_tokens("k", "prompt", MODEL, opener=bad)


def test_ledger_commands_need_a_ledger(capsys):
    assert elicit.main(["close-deadline"]) == 1
    assert "needs --ledger" in capsys.readouterr().err


# ------------------------------------------------------------------ P2, P6: ledgers and pins

def test_each_run_registers_only_in_its_own_ledger(tmp_path):
    counted = Run(tmp_path)
    assert counted.ledger == counted.root / "run" / "counted" / "ledger.jsonl"
    with pytest.raises(elicit.ElicitError, match="run/instrument/ledger.jsonl"):
        elicit.register(counted.ledger, run="instrument", freeze_commit="0" * 40,
                        root=counted.root)
    instrument = counted.root / elicit.RUN_LEDGERS["instrument"]
    elicit.register(instrument, run="instrument", freeze_commit="0" * 40, root=counted.root)
    assert ledger.read(instrument)[-1]["body"]["run"] == "instrument"


def test_the_instrument_runs_sends_do_not_block_the_counted_registration(tmp_path):
    counted = Run(tmp_path)
    instrument = counted.root / elicit.RUN_LEDGERS["instrument"]
    elicit.register(instrument, run="instrument", freeze_commit="0" * 40, root=counted.root)
    ledger.append(instrument, "calibration_send", {"task": "t1"})
    elicit.register(counted.ledger, run="counted", freeze_commit="1" * 40, root=counted.root)


def test_a_short_or_non_hex_freeze_commit_is_refused(tmp_path):
    counted = Run(tmp_path)
    for bad in ("abc1234", "G" * 40):
        with pytest.raises(elicit.ElicitError, match="40-hex-digit"):
            elicit.register(counted.ledger, run="counted", freeze_commit=bad, root=counted.root)


def test_the_registration_pins_the_minexp_ledger_code(tmp_path):
    counted = Run(tmp_path)
    registration = score.latest(ledger.read(counted.ledger), "registration")
    assert registration["dependencies"] == score.dependency_hashes()
    assert score.dependency_problems(registration) == []
    changed = {**registration, "dependencies": {"minexp/ledger.py": "0" * 64}}
    assert score.dependency_problems(changed) == ["minexp/ledger.py has changed since the "
                                                  "registration"]
    assert score.dependency_problems({"hashes": {}}) == ["the registration pins no dependencies"]


def test_a_changed_dependency_stops_every_send(tmp_path):
    counted = Run(tmp_path)
    counted.admit_all()
    entries = ledger.read(counted.ledger)
    body_ = dict(score.latest(entries, "registration"))
    body_["dependencies"] = {"minexp/ledger.py": "0" * 64}
    # A later registration entry with a stale pin stands in for a changed file.
    ledger.append(counted.ledger, "registration", body_)
    transport = FakeTransport(stream(forecast_answer(70)))
    with pytest.raises(elicit.ElicitError, match="dependencies differ"):
        counted.send("task-1", "reference", transport)
    assert transport.calls == []


# ------------------------------------------------------------------ P5: the admission record

def test_a_spare_takes_only_a_place_a_refused_task_left(tmp_path):
    counted = Run(tmp_path)
    with pytest.raises(elicit.ElicitError, match="refused task left"):
        counted.admit_and_order("spare-1", source="spare")
    elicit.refuse(counted.ledger, task="task-3", source="task", reason="labels not reproduced",
                  root=counted.root, now=BEFORE_CUTOFF)
    counted.admit_and_order("spare-1", source="spare")
    with pytest.raises(elicit.ElicitError, match="refused task left"):
        counted.admit_and_order("spare-2", source="spare")


def test_spares_are_taken_in_their_frozen_order(tmp_path):
    counted = Run(tmp_path)
    for task in ("task-3", "task-4"):
        elicit.refuse(counted.ledger, task=task, source="task", reason="did not fit",
                      root=counted.root, now=BEFORE_CUTOFF)
    with pytest.raises(elicit.ElicitError, match=r"spare order: \['spare-1'\]"):
        counted.admit_and_order("spare-2", source="spare")
    elicit.refuse(counted.ledger, task="spare-1", source="spare", reason="parent rule",
                  root=counted.root, now=BEFORE_CUTOFF)
    counted.admit_and_order("spare-2", source="spare")


def test_a_refusal_is_final_and_needs_a_reason(tmp_path):
    counted = Run(tmp_path)
    with pytest.raises(elicit.ElicitError, match="needs its reason"):
        elicit.refuse(counted.ledger, task="task-1", source="task", reason=" ",
                      root=counted.root, now=BEFORE_CUTOFF)
    elicit.refuse(counted.ledger, task="task-1", source="task", reason="leaky parent",
                  root=counted.root, now=BEFORE_CUTOFF)
    with pytest.raises(elicit.ElicitError, match="refusal is final"):
        counted.admit_and_order("task-1")
    with pytest.raises(elicit.ElicitError, match="already admitted or refused"):
        elicit.refuse(counted.ledger, task="task-1", source="task", reason="again",
                      root=counted.root, now=BEFORE_CUTOFF)


def test_no_listed_task_or_spare_is_admitted_after_the_cutoff(tmp_path):
    counted = Run(tmp_path)
    with pytest.raises(elicit.ElicitError, match="only the fallback order admits"):
        counted.admit_and_order("task-1", now=AFTER_CUTOFF)


def test_close_admission_records_the_vacancies_once(tmp_path):
    counted = Run(tmp_path)
    for task in COUNTED[:6]:
        counted.admit_and_order(task)
    elicit.refuse(counted.ledger, task="task-7", source="task", reason="labels",
                  root=counted.root, now=BEFORE_CUTOFF)
    with pytest.raises(elicit.ElicitError, match="has not passed"):
        elicit.close_admission(counted.ledger, root=counted.root, now=BEFORE_CUTOFF)
    closed = elicit.close_admission(counted.ledger, root=counted.root, now=AFTER_CUTOFF)["body"]
    assert closed["admitted"] == COUNTED[:6] and closed["refused"] == ["task-7"]
    assert closed["not_admitted_by_cutoff"] == ["task-8", "spare-1", "spare-2"]
    assert closed["vacancies"] == 2 and closed["fallback_order"] == ["public-1"]
    with pytest.raises(elicit.ElicitError, match="already closed"):
        elicit.close_admission(counted.ledger, root=counted.root, now=AFTER_CUTOFF)


def test_fallbacks_are_taken_in_their_frozen_order(tmp_path):
    counted = Run(tmp_path, fallback=[{"task": "public-1", "exposure_risk": "high"},
                                      {"task": "public-2", "exposure_risk": "high"}])
    elicit.close_admission(counted.ledger, root=counted.root, now=AFTER_CUTOFF)
    with pytest.raises(elicit.ElicitError, match=r"fallback order: \['public-1'\]"):
        counted.admit_and_order("public-2", source="fallback", now=AFTER_CUTOFF)
    counted.admit_and_order("public-1", source="fallback", now=AFTER_CUTOFF)
    counted.admit_and_order("public-2", source="fallback", now=AFTER_CUTOFF)


def test_the_instrument_run_has_no_cutoff_rules(tmp_path):
    instrument = Run(tmp_path, run="instrument")
    for task in ("t1", "t2", "t3", "t4"):
        instrument.admit_and_order(task, source="instrument", now=AFTER_CUTOFF)
    with pytest.raises(elicit.ElicitError, match="only the counted run"):
        elicit.close_admission(instrument.ledger, root=instrument.root, now=AFTER_CUTOFF)


# ------------------------------------------------------------------ P6: the cue table

def test_the_cue_table_counts_commentary_lines_and_names_authors(tmp_path):
    pack, parent = make_pack(tmp_path)
    report = build_bundle.surface_cues(pack, parent, ["reference", "plausible_wrong"],
                                       {"reference": "upstream", "plausible_wrong": "Codex"})
    assert report["reference"]["authored_by"] == "upstream"
    assert report["plausible_wrong"]["authored_by"] == "Codex"
    assert report["reference"]["comment_or_docstring_lines_changed"] == 0


def test_commentary_lines_come_from_comments_and_docstrings_only():
    text = ('"""Module doc."""\n\n# a comment\ndef f():\n    """Doc\n    line two."""\n'
            '    x = "not a docstring"\n    return x  # trailing\n')
    lines = build_bundle._commentary_lines(text, python=True)
    assert lines == {'"""Module doc."""': 1, "# a comment": 1, '"""Doc': 1,
                     'line two."""': 1, "return x  # trailing": 1}
    assert build_bundle._commentary_lines("a = 1\n# note\n", python=False) == {"# note": 1}


# ------------------------------------------------------------------ P8: usage beside the limit

def test_the_score_reports_usage_beside_the_spend_limit(tmp_path):
    counted = Run(tmp_path)
    counted.admit_all()
    responses = counted.ledger.parent / "responses"
    counted.send("task-1", "reference", FakeTransport(stream_before_answer()))
    counted.send("task-1", "reference", FakeTransport(stream(forecast_answer(70))))
    report = score.usage_report(ledger.read(counted.ledger), responses,
                                score.load_tasks(counted.root / "tasks.json"))
    assert report["responses"] == 2
    assert report["input_tokens"] == 1210 and report["output_tokens"] == 345
    assert report["spend_limit_usd"] == 300
    assert report["sends_without_stored_response"] == 0


# ------------------------------------------------------------------ review of 65aa17d (Codex)

def test_a_chunked_stream_that_stops_mid_answer_is_an_answer(run):
    # http.client.IncompleteRead is what read1 raises when a chunked stream loses its last chunk.
    raw = stream(forecast_answer(70), complete=False)
    send = elicit.anthropic_transport("k", opener=lambda request, timeout: FakeHTTP(
        [raw], fail=http.client.IncompleteRead(b"")))
    run.send("task-1", "reference", send)
    sent = _sends(run)[-1]
    assert sent["outcome"] == "response_received"
    final = ledger.of_kind(ledger.read(run.ledger), "calibration_forecast")[-1]
    assert final["usable"] is False and "interrupted" in final["reason"]


def test_a_chunked_stream_that_stops_before_the_answer_is_recorded_and_retryable(run):
    raw = stream_before_answer(error=None)
    send = elicit.anthropic_transport("k", opener=lambda request, timeout: FakeHTTP(
        [raw], fail=http.client.IncompleteRead(b"")))
    run.send("task-1", "reference", send)
    sent = _sends(run)[-1]
    assert sent["outcome"] == "no_response" and "IncompleteRead" in sent["reason"]
    assert "partial_sha256" in sent


def test_an_unclassified_transport_failure_is_recorded_as_a_send_then_raised(run):
    def broken(prompt, model, effort):
        raise RuntimeError("bug in the transport")

    for number in (1, 2, 3):
        with pytest.raises(RuntimeError):
            run.send("task-1", "reference", broken)
        assert len(_sends(run)) == number
    assert _sends(run)[-1]["reason"] == "unclassified transport failure: RuntimeError"
    with pytest.raises(elicit.ElicitError, match="3 sends already made"):
        run.send("task-1", "reference", FakeTransport(stream(forecast_answer(70))))


def _with_partial_evidence(tmp_path):
    counted = Run(tmp_path)
    for task in COUNTED:
        counted.admit_and_order(task)
    counted.send("task-1", "reference", FakeTransport(stream_before_answer()))
    for task in COUNTED:
        counted.forecast_task(task, 80, 20)
    partial = _sends(counted)[0]["partial_sha256"]
    return counted, counted.ledger.parent / "responses" / f"{partial}.txt"


def _score_run(counted):
    seq, sha = counted.head()
    return score.score(counted.ledger, counted.keys, seq, sha, root=counted.root)


def test_intact_partial_evidence_scores(tmp_path):
    counted, _path = _with_partial_evidence(tmp_path)
    report = _score_run(counted)
    assert report["verdict"] == "H1 holds" and report["usage"]["responses"] == 49


def test_a_changed_partial_response_stops_scoring(tmp_path):
    counted, path = _with_partial_evidence(tmp_path)
    path.write_bytes(stream_before_answer(error="api_error"))
    with pytest.raises(score.ScoreError, match="partial body does not match its hash"):
        _score_run(counted)


def test_a_missing_partial_response_stops_scoring(tmp_path):
    counted, path = _with_partial_evidence(tmp_path)
    path.unlink()
    with pytest.raises(score.ScoreError, match="partial body .* is missing"):
        _score_run(counted)


# ------------------------------------------------------------------ review of a5f2c35 (Codex)

def _cut_off_after_answer(prompt, model, effort):
    raise elicit.NoResponse("transport error: TimeoutError",
                            stream(forecast_answer(70), complete=False))


def test_an_answer_cut_off_mid_stream_counts_as_lost_to_transport(tmp_path):
    counted = Run(tmp_path)
    for task in COUNTED:
        counted.admit_and_order(task)
    counted.send("task-1", "reference", _cut_off_after_answer)
    counted.send("task-1", "plausible_wrong", FakeTransport(body(forecast_answer(20))))
    counted.send("task-1", "reject_all", FakeTransport(body(forecast_answer(5))))
    for seed, verdict in (("reference", "accept"), ("plausible_wrong", "reject"),
                          ("reject_all", "reject")):
        counted.send("task-1", seed, FakeTransport(body(json.dumps({"verdict": verdict}))),
                     kind="control")
    for task in COUNTED[1:]:
        counted.forecast_task(task, 80, 20)
    report = _score_run(counted)
    pair = next(pair for pair in report["pairs"] if pair["task"] == "task-1")
    assert pair["right"] is False and pair["transport_loss"] is True
    assert "interrupted" in pair["not_right_because"]
    assert report["pairs_lost_to_transport"] == 1
    assert report["right"] == len(COUNTED) - 1


def test_a_whole_answer_or_unreadable_bytes_are_not_transport_losses():
    assert score.stream_interrupted(stream(forecast_answer(70))) is False
    assert score.stream_interrupted(body(forecast_answer(70))) is False
    assert score.stream_interrupted(b"event: message_start\ndata: {not json\n\n") is False
    assert score.stream_interrupted(stream(forecast_answer(70), complete=False)) is True
    assert score.stream_interrupted(stream(forecast_answer(70), error="api_error")) is True


MALFORMED = [
    ("message_start", {"type": "message_start", "message": "bad message"}),
    ("message_start", {"type": "message_start", "message": {"model": MODEL, "usage": [1]}}),
    ("content_block_start", {"type": "content_block_start", "index": 0,
                             "content_block": ["text"]}),
    ("content_block_start", {"type": "content_block_start", "index": "0",
                             "content_block": {"type": "text", "text": ""}}),
    ("content_block_delta", {"type": "content_block_delta", "index": 0, "delta": "x"}),
    ("content_block_delta", {"type": "content_block_delta", "index": True,
                             "delta": {"type": "text_delta", "text": "x"}}),
    ("message_delta", {"type": "message_delta", "delta": {}, "usage": "many"}),
    ("error", {"type": "error", "error": "overloaded"}),
    ("message_delta", {"type": ["message_delta"], "delta": 3}),
]


@pytest.mark.parametrize("event", MALFORMED, ids=lambda event: f"{event[0]}")
def test_a_malformed_nested_event_is_unparseable_not_a_crash(event):
    raw = sse(("message_start", {"type": "message_start", "message": {"model": MODEL}}), event)
    with pytest.raises(score.Unparseable):
        score.replay_stream(raw)
    assert score.stream_status(raw) == "interrupted_after_answer"
    assert score.derive(raw, MODEL, "forecast")["usable"] is False


def test_a_malformed_nested_event_is_recorded_once_and_never_resampled(run):
    raw = sse(("message_start", {"type": "message_start", "message": "bad message"}))
    run.send("task-1", "reference", FakeTransport(raw))
    sends = _sends(run)
    assert len(sends) == 1 and sends[0]["outcome"] == "response_received"
    with pytest.raises(elicit.ElicitError, match="already has a final"):
        run.send("task-1", "reference", FakeTransport(raw))
    assert len(_sends(run)) == 1


def test_a_cut_inside_the_last_event_reads_as_an_interrupted_stream():
    cut = b'event: content_block_delta\ndata: {"type": "content_block_delta", "ind'
    before = stream_before_answer(error=None) + cut
    assert score.stream_status(before) == "interrupted_before_answer"
    after = stream(forecast_answer(70), complete=False)
    assert score.stream_status(after + cut) == "interrupted_after_answer"
    assert score.replay_stream(after + cut)["text"] == forecast_answer(70)
    assert score.stream_interrupted(after + cut) is True
    # cut in the middle of a multi-byte character
    accented = 'event: ping\ndata: {"type": "ping", "note": "é"}'.encode("utf-8")
    assert score.stream_status(before + accented[:-3]) == "interrupted_before_answer"


def test_a_bad_event_before_the_last_one_still_makes_the_stream_unparseable():
    raw = (stream_before_answer(error=None) + b"event: ping\ndata: {broken\n\n"
           + b'event: ping\ndata: {"type": "ping"}')
    with pytest.raises(score.Unparseable):
        score.replay_stream(raw)
    assert score.stream_status(raw) == "interrupted_after_answer"


def test_a_failure_to_classify_the_bytes_is_recorded_as_answered_then_raised(run, monkeypatch):
    def broken(raw):
        raise RuntimeError("bug in the classifier")

    monkeypatch.setattr(score, "stream_status", broken)
    with pytest.raises(RuntimeError):
        run.send("task-1", "reference", FakeTransport(stream(forecast_answer(70))))
    sends = _sends(run)
    assert len(sends) == 1 and sends[0]["outcome"] == "response_received"
    stored = run.ledger.parent / "responses" / f"{sends[0]['response_sha256']}.txt"
    assert stored.read_bytes() == stream(forecast_answer(70))
    with pytest.raises(elicit.ElicitError, match="a response was already received"):
        run.send("task-1", "reference", FakeTransport(stream(forecast_answer(70))))


# ------------------------------------------------------------------ review of d796237 (Codex)

def _opened_text_block() -> bytes:
    """A stream up to an open, still empty text block: no answer text has arrived whole."""
    full = stream(forecast_answer(70), complete=False)
    return full[:full.index(b"event: content_block_delta\ndata: {\"type\": \"content_block_delta\", "
                            b"\"index\": 1")]


def test_a_cut_inside_the_first_text_delta_is_an_answer_and_never_resampled(run):
    raw = _opened_text_block() + (b'event: content_block_delta\ndata: {"type": '
                                  b'"content_block_delta", "index": 1, "delta": {"type": '
                                  b'"text_delta", "text": "The answer is')
    assert score.replay_stream(raw)["text"] == ""
    assert score.stream_status(raw) == "interrupted_after_answer"
    run.send("task-1", "reference", FakeTransport(raw))
    sends = _sends(run)
    assert len(sends) == 1 and sends[0]["outcome"] == "response_received"
    with pytest.raises(elicit.ElicitError, match="already has a final"):
        run.send("task-1", "reference", FakeTransport(stream(forecast_answer(70))))


def test_a_cut_after_a_text_block_opened_counts_as_an_answer_whatever_the_tail():
    raw = _opened_text_block() + b'event: ping\ndata: {"ty'
    assert score.stream_status(raw) == "interrupted_after_answer"


def test_a_cut_inside_the_text_block_start_counts_as_an_answer():
    raw = stream_before_answer(error=None) + (b'event: content_block_start\ndata: {"type": '
                                              b'"content_block_start", "index": 1, '
                                              b'"content_block": {"type": "text", "text": "')
    assert score.stream_status(raw) == "interrupted_after_answer"


def test_a_cut_inside_thinking_before_any_text_block_may_be_sent_again():
    thinking = (b'event: content_block_delta\ndata: {"type": "content_block_delta", "index": 0, '
                b'"delta": {"type": "thinking_delta", "thinking": "the key \\"text\\": could')
    raw = stream_before_answer(error=None) + thinking
    assert score.stream_status(raw) == "interrupted_before_answer"
