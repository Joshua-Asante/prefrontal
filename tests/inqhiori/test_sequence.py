"""Replay the recorded handoffs and challenge the transitions between pairs."""

import json
import runpy
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parents[1] / ".claude/skills/inqhiori-handoff/scripts/handoff.py"
record = runpy.run_path(str(SCRIPT))["record"]
STEPS = ("identify", "notice", "gate", "question", "hypothesize", "plan", "plan-check",
         "investigation", "observation", "reflection", "integrate")
RETURN = {"verdict": "RETURN_TO_MAKER", "source_check": "batch.log:3",
          "disposition_reason": "Check a missing citation."}


@pytest.fixture
def inputs():
    first = json.loads((HERE / "dry-run.json").read_text(encoding="utf-8"))["clean"]
    return first | json.loads((HERE / "sequence.json").read_text(encoding="utf-8"))


def send(case, phase, packet, review=False):
    return json.loads(record(case, phase, json.dumps(packet), review_plan=review))


def until(case, data, step):
    for name in STEPS[:STEPS.index(step)]:
        send(case, name, data[name], review=name == "plan")


def test_primary_sources_and_recorded_sequence(tmp_path, inputs):
    sent = {p: send(tmp_path, p, inputs[p], review=p == "plan") for p in STEPS}
    for phase in ("question", "investigation", "observation", "reflection"):
        for item in sent[phase]["evidence"]:
            path, line = item["source_pointer"].split(":")
            rows = (HERE / path).read_text(encoding="utf-8").splitlines()
            assert rows[int(line) - 1] == item["raw_excerpt"]
    for name, expected in [("batch.log", 2), ("batch18.log", 1)]:
        statuses = dict(line.split()[:2] for line in (HERE / name).read_text().splitlines()
                        if "status=" in line)
        assert len(statuses) == 8 and list(statuses.values()).count("status=timeout") == expected
    assert sent["hypothesize"]["verdict"] == "PASS_TO_INVESTIGATION"
    assert sent["plan"]["prediction"] == sent["hypothesize"]["prediction"]
    assert "batch.log:3" in sent["plan"]["discovery_pointers"]
    assert sent["investigation"]["plan"] == sent["reflection"]["plan"] == sent["plan"]
    assert "source_check" not in sent["plan"]
    assert "comparison" not in sent["reflection"]
    assert sent["observation"]["verdict"] == "PASS_TO_REFLECTION"
    assert "1 of 8" in sent["observation"]["observed"]
    assert sent["reflection"]["finding"] == "FALSIFIED_IN_SCOPE"
    assert sent["integrate"]["verdict"] == "INTEGRATE"
    with pytest.raises(ValueError, match="closed"):
        send(tmp_path, "question", inputs["question"])


@pytest.mark.parametrize("maker,checker", [
    ("question", "hypothesize"), ("investigation", "observation"), ("reflection", "integrate")
])
def test_context_and_retry_boundary(tmp_path, inputs, maker, checker):
    until(tmp_path, inputs, maker)
    original = inputs[maker]
    for invalid in [dict(original, history="PRIVATE"), dict(original, verdict="INTEGRATE")]:
        with pytest.raises(ValueError, match="unexpected"):
            send(tmp_path, maker, invalid)
    with pytest.raises(ValueError, match=f"expected {maker}"):
        send(tmp_path, checker, inputs[checker])
    a = send(tmp_path, maker, original)
    assert send(tmp_path, checker, RETURN) == RETURN
    assert send(tmp_path, maker, original) == a
    assert send(tmp_path, checker, RETURN)["verdict"] == "DISMISS"
    with pytest.raises(ValueError, match="closed"):
        send(tmp_path, maker, original)


def test_gate_and_rival_cannot_be_skipped(tmp_path, inputs):
    until(tmp_path, inputs, "gate")
    with pytest.raises(ValueError, match="expected gate"):
        send(tmp_path, "question", inputs["question"])
    send(tmp_path, "gate", inputs["gate"])
    q = inputs["question"]
    with pytest.raises(ValueError, match="contrast"):
        send(tmp_path, "question", dict(q, answer_b=q["answer_a"]))
    with pytest.raises(ValueError, match="confirmed observation"):
        send(tmp_path, "question", dict(q, evidence=q["evidence"][:1]))
    send(tmp_path, "question", q)
    d = inputs["hypothesize"]
    with pytest.raises(ValueError, match="contrast"):
        send(tmp_path, "hypothesize", dict(d, rival_prediction=d["prediction"]))


def test_selected_review_waits_across_restarts_and_hold_blocks_execution(tmp_path, inputs):
    until(tmp_path, inputs, "plan")
    with pytest.raises(ValueError, match="expected plan"):
        send(tmp_path, "investigation", inputs["investigation"])
    send(tmp_path, "plan", inputs["plan"], review=True)
    with pytest.raises(ValueError, match="expected plan-check"):
        send(tmp_path, "investigation", inputs["investigation"])
    send(tmp_path, "plan-check", dict(inputs["plan-check"], review="HOLD"))
    with pytest.raises(ValueError, match="on hold"):
        send(tmp_path, "investigation", inputs["investigation"])


@pytest.mark.parametrize("status", ["NOT_RUN", "INVALID"])
def test_correction_cannot_upgrade_a_missing_or_broken_test(tmp_path, inputs, status):
    until(tmp_path, inputs, "plan")
    plan = send(tmp_path, "plan", inputs["plan"])
    e = inputs["investigation"]
    with pytest.raises(ValueError, match="unexpected"):
        send(tmp_path, "investigation", dict(e, plan=dict(plan, decision_rule="new")))
    send(tmp_path, "investigation", dict(e, execution=status))
    send(tmp_path, "observation", RETURN)
    with pytest.raises(ValueError, match="expected investigation"):
        send(tmp_path, "plan", inputs["plan"])
    with pytest.raises(ValueError, match="original execution"):
        send(tmp_path, "investigation", e)
    send(tmp_path, "investigation", dict(e, execution=status))
    with pytest.raises(ValueError, match="cannot upgrade"):
        send(tmp_path, "observation", inputs["observation"])
    send(tmp_path, "observation", dict(inputs["observation"], status=status))
    with pytest.raises(ValueError, match="incompatible"):
        send(tmp_path, "reflection", inputs["reflection"])
    send(tmp_path, "reflection", dict(inputs["reflection"], finding=status, proposed_update="none"))
    with pytest.raises(ValueError, match="no warranted"):
        send(tmp_path, "integrate", inputs["integrate"])


def test_return_overstatement_and_preserve_official_record(tmp_path, inputs):
    inputs["observation"]["official_verdict"] = "Original ruling."
    until(tmp_path, inputs, "reflection")
    bad = inputs["overstatement"]
    g = send(tmp_path, "reflection", bad["reflection"])
    assert g["official_verdict"] == "Original ruling."
    assert send(tmp_path, "integrate", bad["integrate"])["verdict"] == "RETURN_TO_MAKER"
    g = send(tmp_path, "reflection", inputs["reflection"])
    assert g["official_verdict"] == "Original ruling."
    with pytest.raises(ValueError, match="unexpected"):
        send(tmp_path, "integrate", dict(inputs["integrate"], promoted=True))
    assert send(tmp_path, "integrate", inputs["integrate"])["verdict"] == "INTEGRATE"


@pytest.mark.parametrize("finding", ["AMBIGUOUS", "PRACTICALLY_NULL"])
def test_third_null_or_ambiguous_finding_stops_iteration(tmp_path, inputs, finding):
    inputs["plan"].update(prior_attempts=2, prior_nulls=2)
    inputs["reflection"].update(finding=finding, proposed_update="none")
    until(tmp_path, inputs, "integrate")
    with pytest.raises(ValueError, match="three null"):
        send(tmp_path, "integrate", {"verdict": "ITERATE", "source_check": "batch18.log:3",
                                    "next_phase": "question", "open_question": "Different window?"})
    send(tmp_path, "integrate", dict(RETURN, verdict="DISMISS", disposition_reason="Limit met."))


@pytest.mark.parametrize("decision", ["ITERATE", "INTEGRATE_AND_ITERATE"])
def test_iteration_only_recommends_a_target(tmp_path, inputs, decision):
    until(tmp_path, inputs, "integrate")
    packet = inputs["integrate"] if decision == "INTEGRATE_AND_ITERATE" else {}
    packet.update(verdict=decision, source_check="batch18.log:3", next_phase="question",
                  open_question="What would distinguish the rival if a follow-up is authorized?")
    assert send(tmp_path, "integrate", packet) == packet
    with pytest.raises(ValueError, match="closed"):
        send(tmp_path, "plan", inputs["plan"])
