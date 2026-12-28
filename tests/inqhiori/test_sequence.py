"""Exercise the revised workflow and retain the historical comparison as a counterexample."""

import json
import math
import runpy
import shutil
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
    return first | json.loads((HERE / "census.json").read_text(encoding="utf-8"))


def send(case, phase, packet, review=False):
    return json.loads(record(case, phase, json.dumps(packet), review_plan=review))


def until(case, data, step):
    for name in STEPS[:STEPS.index(step)]:
        send(case, name, data[name], review=name == "plan")


def check_quotes(packets):
    for phase in ("question", "investigation", "observation", "reflection"):
        for item in packets[phase].get("evidence", []):
            path, line = item["source_pointer"].split(":")
            rows = (HERE / path).read_text(encoding="utf-8").splitlines()
            assert rows[int(line) - 1] == item["raw_excerpt"]


def test_historical_clear_was_unsound(tmp_path, inputs):
    saved = json.loads((HERE / "sequence.json").read_text(encoding="utf-8"))
    check_quotes(saved)
    assert saved["plan-check"]["review"] == "CLEAR"
    assert "compatible with both" in saved["plan-check"]["source_check"]
    assert saved["reflection"]["finding"] == "FALSIFIED_IN_SCOPE"
    assert saved["integrate"]["verdict"] == "INTEGRATE"
    assert math.isclose(1 - math.comb(8, 2) * .25**2 * .75**6, .68853759765625)
    inputs.update(question=saved["question"], hypothesize=saved["hypothesize"])
    until(tmp_path, inputs, "plan")
    with pytest.raises(ValueError, match="unexpected"):
        send(tmp_path, "plan", saved["plan"])


def test_primary_sources_and_revised_sequence(tmp_path, inputs):
    sent = {p: send(tmp_path, p, inputs[p], review=p == "plan") for p in STEPS}
    check_quotes(sent)
    for name, expected in [("batch.log", 2), ("batch18.log", 1)]:
        statuses = dict(line.split()[:2] for line in (HERE / name).read_text().splitlines()
                        if "status=" in line)
        assert len(statuses) == 8 and list(statuses.values()).count("status=timeout") == expected
    assert sent["hypothesize"]["verdict"] == "PASS_TO_INVESTIGATION"
    for key in ("question", "decision", "scope"):
        assert sent["plan"][key] == sent["question"][key]
    for key in ("hypothesis", "rival", "prediction", "rival_prediction", "falsifier"):
        assert sent["plan"][key] == sent["hypothesize"][key]
    assert sent["plan"]["recorded_at"].endswith("+00:00")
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
    send(tmp_path, maker, original)
    assert send(tmp_path, checker, RETURN) == RETURN
    with pytest.raises(ValueError, match="identical"):
        send(tmp_path, maker, original)
    if maker == "investigation":
        correction = dict(original, evidence=original["evidence"] + [
            {"source_pointer": "batch18.log:6", "raw_excerpt": "run=05 status=ok rows=12"}])
    else:
        field = "known_gaps" if maker == "question" else "basis"
        correction = dict(original, **{field: original[field] + " See batch.log:1-11."})
    send(tmp_path, maker, correction)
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
    with pytest.raises(ValueError, match="expected plan"):
        send(tmp_path, "investigation", inputs["investigation"])


@pytest.mark.parametrize("status", ["NOT_RUN", "INVALID"])
def test_documentation_cannot_replace_run_or_upgrade_without_proof(tmp_path, inputs, status):
    until(tmp_path, inputs, "plan")
    plan = send(tmp_path, "plan", inputs["plan"])
    send(tmp_path, "plan-check", inputs["plan-check"])
    e = inputs["investigation"]
    with pytest.raises(ValueError, match="unexpected"):
        send(tmp_path, "investigation", dict(e, plan=dict(plan, decision_rule="new")))
    send(tmp_path, "investigation", dict(e, execution=status))
    send(tmp_path, "observation", RETURN)
    with pytest.raises(ValueError, match="expected investigation"):
        send(tmp_path, "plan", inputs["plan"])
    with pytest.raises(ValueError, match="original execution"):
        send(tmp_path, "investigation", e)
    send(tmp_path, "investigation", dict(e, execution=status, evidence=e["evidence"][:2]))
    with pytest.raises(ValueError, match="cannot upgrade|unexpected"):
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
    bad = json.loads((HERE / "sequence.json").read_text(encoding="utf-8"))["overstatement"]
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
    record(tmp_path, "start", None, prior_attempts=2, prior_nulls=2)
    inputs["plan"]["attempt_limit"] = 5
    inputs["reflection"].update(finding=finding, proposed_update="none")
    until(tmp_path, inputs, "integrate")
    with pytest.raises(ValueError, match="three null"):
        send(tmp_path, "integrate", {"verdict": "ITERATE", "source_check": "batch18.log:3",
                                    "next_phase": "question", "open_question": "Different window?"})
    send(tmp_path, "integrate", dict(RETURN, verdict="DISMISS", disposition_reason="Limit met."))


@pytest.mark.parametrize("decision", ["ITERATE", "INTEGRATE_AND_ITERATE"])
def test_iteration_only_recommends_a_target(tmp_path, inputs, decision):
    inputs["plan"]["attempt_limit"] = 2
    until(tmp_path, inputs, "integrate")
    packet = inputs["integrate"] if decision == "INTEGRATE_AND_ITERATE" else {}
    packet.update(verdict=decision, source_check="batch18.log:3", next_phase="question",
                  open_question="What would distinguish the rival if a follow-up is authorized?")
    assert send(tmp_path, "integrate", packet) == dict(packet, recommendation_only=True)
    with pytest.raises(ValueError, match="closed"):
        send(tmp_path, "plan", inputs["plan"])


@pytest.mark.parametrize("reply", ["observation_d", "observation_repeat"])
def test_fresh_checker_replies_and_invalid_override(tmp_path, inputs, reply):
    checks = json.loads((HERE / "rechecks.json").read_text(encoding="utf-8"))
    assert checks["plan_review_a"]["review"] == checks["plan_review_c"]["review"] == "HOLD"
    assert "68.85%" in checks["plan_review_a"]["source_check"]
    assert "batch.log:1–11" in checks["plan_review_c"]["source_check"]
    inputs["plan-check"] = checks["plan_review_b"]
    inputs["investigation"].update(execution="INVALID", deviations="Run 05 appears on lines 6 and 7.")
    inputs["observation"] = checks[reply]
    check_quotes(inputs)
    until(tmp_path, inputs, "observation")
    f = inputs["observation"]
    for wrong in (dict(f, override_reason="none"), dict(f, complete_run_pointer="batch18.log:3"),
                  dict(f, evidence=f["evidence"][:1]),
                  {k: v for k, v in f.items() if k != "override_reason"}):
        with pytest.raises(ValueError):
            send(tmp_path, "observation", wrong)
    assert send(tmp_path, "observation", f)["status"] == "VALID"
    assert send(tmp_path, "reflection", inputs["reflection"])["test_status"] == "VALID"
    send(tmp_path, "integrate", inputs["integrate"])


def test_plan_separation_and_both_wrong_action_risks(tmp_path, inputs):
    until(tmp_path, inputs, "plan")
    p = inputs["plan"]
    for missing in ("under_claim", "under_rival", "error_limits"):
        with pytest.raises(ValueError, match="unexpected"):
            send(tmp_path, "plan", {k: v for k, v in p.items() if k != missing})
    with pytest.raises(ValueError, match="logical"):
        send(tmp_path, "plan", dict(p, under_rival="pass"))
    # Illustrative numeric maps, independent of the census example's logical rule.
    numerical = dict(p, under_claim={"pass": .8, "fail": .1, "uncertain": .1},
                     under_rival={"pass": .05, "fail": .85, "uncertain": .1},
                     error_limits={"false_pass": .05, "false_fail": .1})
    for changes in [
        {"under_claim": numerical["under_rival"]},
        {"under_claim": {"pass": .31146, "fail": .68854, "uncertain": 0}},
        {"under_rival": {"pass": .11, "fail": .89, "uncertain": 0}},
        {"under_rival": {"pass": .01, "fail": .89, "uncertain": .2}},
        {"under_rival": {"pass": False, "fail": 1, "uncertain": 0}},
        {"responses": dict(p["responses"], uncertain=p["responses"]["fail"])},
    ]:
        with pytest.raises(ValueError):
            send(tmp_path, "plan", numerical | changes)
    assert send(tmp_path, "plan", numerical)["review_requested"] is True


def test_evidence_disjoint_including_uncited_context_and_returns(tmp_path, inputs):
    a = inputs["identify"]
    other = dict(a["instances"][0], source_pointer="other.log:3")
    send(tmp_path, "identify", dict(a, instances=a["instances"] + [other]))
    send(tmp_path, "notice", dict(inputs["notice"], verdict="RETURN_TO_MAKER",
                                 disposition_reason="Check pointer.", framing_corrections="Dropped other."))
    inputs["question"]["evidence"] = inputs["question"]["evidence"][:2]
    until(tmp_path, inputs, "plan")
    p = inputs["plan"]
    for source in ("batch.log", "batch.log:1-11", "batch.log:9", "other.log:3", "census.txt",
                   "batch.log:5-6", "batch.log:10–8", "./batch.log:1", "x/../batch.log:1-11"):
        with pytest.raises(ValueError):
            send(tmp_path, "plan", dict(p, results_pointer=source))
    for ranges in (["batch.log:1-3"], ["batch.log:1-12"]):
        with pytest.raises(ValueError):
            send(tmp_path, "plan", dict(p, results_pointer="batch.log:12-22", discovery_ranges=ranges))
    result = send(tmp_path, "plan", dict(p, results_pointer="batch.log:12-22",
                                         discovery_ranges=["batch.log:1–11"]))
    assert "batch.log:1–11" in result["discovery_pointers"]


@pytest.mark.parametrize("phase", ["investigation", "observation"])
def test_cannot_change_run_or_erase_deviations(tmp_path, inputs, phase):
    inputs["investigation"]["deviations"] = "Duplicate row."
    until(tmp_path, inputs, phase)
    p = inputs[phase]
    if phase == "investigation":
        send(tmp_path, phase, p)
        send(tmp_path, "observation", RETURN)
        with pytest.raises(ValueError, match="deviations"):
            send(tmp_path, phase, dict(p, deviations="none"))
    for source in ("batch19-rerun.log:1", "batch18.log:12", "batch.log:9", "batch18.log:11-12"):
        new = dict(p["evidence"][0], source_pointer=source)
        with pytest.raises(ValueError, match="outside"):
            send(tmp_path, phase, dict(p, evidence=p["evidence"] + [new]))


@pytest.mark.parametrize("step", STEPS[1:])
def test_stop_at_each_open_step(tmp_path, inputs, step):
    until(tmp_path, inputs, step)
    with pytest.raises(ValueError):
        record(tmp_path, "close", '{"reason":" "}')
    record(tmp_path, "close", '{"reason":"Insufficient allowance."}')
    assert "Insufficient allowance." in (tmp_path / "closed.txt").read_text(encoding="utf-8")
    with pytest.raises(ValueError, match="closed"):
        send(tmp_path, step, inputs[step])


@pytest.mark.parametrize("decision", ["CLEAR", "HOLD", "close"])
def test_one_revision_after_hold(tmp_path, inputs, decision):
    until(tmp_path, inputs, "plan-check")
    hold = {"review": "HOLD", "source_check": "Typo in pointer."}
    send(tmp_path, "plan-check", hold)
    p = inputs["plan"]
    if decision == "close":
        record(tmp_path, "close", '{"reason":"No revision."}')
    else:
        with pytest.raises(ValueError, match="identical"):
            send(tmp_path, "plan", p)
        with pytest.raises(ValueError, match="overlap"):
            send(tmp_path, "plan", dict(p, terms_pointer="census.txt:1-2",
                                        results_pointer="census.txt:3-6"))
        updated = dict(p, results_pointer="batch18.log")
        with pytest.raises(ValueError, match="still required"):
            record(tmp_path, "plan", json.dumps(updated), exploratory=True)
        revised = send(tmp_path, "plan", updated)
        assert revised["review_requested"]
        assert json.loads((tmp_path / "plan.json").read_text())["results_pointer"] == p["results_pointer"]
        with pytest.raises(ValueError, match="expected plan-check"):
            send(tmp_path, "investigation", inputs["investigation"])
        send(tmp_path, "plan-check", inputs["plan-check"] if decision == "CLEAR" else hold)
    if decision == "CLEAR":
        assert send(tmp_path, "investigation", inputs["investigation"])["plan"] == revised
    else:
        for phase in ("plan", "plan-check", "investigation"):
            with pytest.raises(ValueError, match="closed"):
                send(tmp_path, phase, inputs[phase])


def test_gate_time_and_linked_restart(tmp_path, inputs):
    root = tmp_path / "root"
    until(root, inputs, "gate")
    for key in ("identify_notice_seconds", "gate_seconds"):
        with pytest.raises(ValueError):
            send(root, "gate", {k: v for k, v in inputs["gate"].items() if k != key})
    assert send(root, "gate", dict(inputs["gate"], gate_seconds=6.01))["overrun"]
    with pytest.raises(ValueError, match="closed"):
        send(root, "question", inputs["question"])
    child = tmp_path / "child"
    record(child, "start", None, parent=root)
    with pytest.raises(ValueError, match="expected identify"):
        send(child, "question", inputs["question"])
    until(child, inputs, "plan")
    assert send(child, "plan", inputs["plan"])["prior_attempts"] == 0


ITERATE = {"verdict": "ITERATE", "source_check": "An unresolved comparison.",
           "next_phase": "investigation", "open_question": "Another unit?"}


@pytest.mark.parametrize("target", ["identify", "question", "hypothesize", "investigation"])
def test_serial_lineage_carries_counts_and_limits(tmp_path, inputs, target):
    # Synthetic state transitions. The source IDs stand for different reserved runs.
    inputs["plan"]["attempt_limit"] = 5
    inputs["reflection"].update(finding="AMBIGUOUS", proposed_update="none")
    inputs["integrate"] = dict(ITERATE, next_phase=target)
    parent = None
    for index in range(3):
        case = tmp_path / str(index)
        if parent:
            with pytest.raises(ValueError, match="cannot lower"):
                record(case, "start", None, parent=parent, prior_nulls=0)
            record(case, "start", None, parent=parent)
            with pytest.raises(ValueError, match="already has"):
                record(tmp_path / "fork", "start", None, parent=parent)
        start = {"identify": "identify", "question": "question",
                 "hypothesize": "question", "investigation": "plan"}[target]
        for name in STEPS[STEPS.index(start) if parent else 0:STEPS.index("plan")]:
            send(case, name, inputs[name])
        p = inputs["plan"]
        with pytest.raises(ValueError, match="unexpected"):
            send(case, "plan", dict(p, prior_nulls=0, prior_attempts=0))
        if parent:
            with pytest.raises(ValueError, match="overlap"):
                send(case, "plan", p)
            with pytest.raises(ValueError, match="cannot increase"):
                send(case, "plan", dict(p, attempt_limit=6))
        source = f"test-{index}.log"
        plan = send(case, "plan", dict(p, results_pointer=source))
        assert plan["prior_attempts"] == plan["prior_nulls"] == index
        assert str(tmp_path) not in json.dumps(plan)
        send(case, "plan-check", inputs["plan-check"])
        for phase in ("investigation", "observation"):
            packet = inputs[phase]
            items = [dict(i, source_pointer=source + ":" + i["source_pointer"].split(":")[1])
                     for i in packet["evidence"]]
            send(case, phase, dict(packet, evidence=items))
        if index == 1:
            send(case, "reflection", dict(inputs["reflection"], finding="FALSIFIED_IN_SCOPE"))
            send(case, "integrate", RETURN)
        send(case, "reflection", inputs["reflection"])
        if index < 2:
            send(case, "integrate", inputs["integrate"])
            # Reusing even the first result as confirmation on the third test must fail.
            p["results_pointer"] = "test-0.log"
        else:
            with pytest.raises(ValueError, match="three null"):
                send(case, "integrate", inputs["integrate"])
            h = send(case, "integrate", {"verdict": "RECORD_UNRESOLVED", "source_check": "Third null."})
            assert h["mapped_response"] == p["responses"]["uncertain"]
            assert h["recommendation_only"] and "bounded_update" not in h
            with pytest.raises(ValueError, match="no follow-up"):
                record(tmp_path / "fourth", "start", None, parent=case)
        parent = case


def test_pasted_records_open_parent_and_attempt_exhaustion(tmp_path, inputs):
    root, copy = tmp_path / "root", tmp_path / "copy"
    until(root, inputs, "plan")
    copy.mkdir()
    for name in ("A1", "B1", "gate", "C1", "D1"):
        shutil.copy(root / f"{name}.json", copy)
    with pytest.raises(ValueError, match="missing case history"):
        send(copy, "plan", inputs["plan"])
    shutil.copy(root / "case.json", copy)
    with pytest.raises(ValueError, match="original case"):
        send(copy, "plan", inputs["plan"])
    with pytest.raises(ValueError, match="still open"):
        record(tmp_path / "new", "start", None, parent=root)
    for step in STEPS[STEPS.index("plan"):-1]:
        send(root, step, inputs[step])
    for packet in (ITERATE, inputs["integrate"] | ITERATE | {"verdict": "INTEGRATE_AND_ITERATE"}):
        with pytest.raises(ValueError, match="attempt limit"):
            send(root, "integrate", packet)


def test_caveats_and_no_unproposed_update(tmp_path, inputs):
    inputs["notice"]["base_rate_note"] = "unknown"
    inputs["gate"]["delete"] = "All retained pending approval."
    inputs["investigation"]["deviations"] = "Duplicate noted."
    inputs["observation"]["limits"] = "Reported side effect."
    inputs["reflection"]["proposed_update"] = "none"
    sent = {p: send(tmp_path, p, inputs[p]) for p in STEPS[:-1]}
    for key in ("question", "plan"):
        assert sent[key]["base_rate_note"] == "unknown"
        assert sent[key]["exclusions"] == inputs["gate"]["delete"]
    assert sent["reflection"]["deviations"] == inputs["investigation"]["deviations"]
    assert sent["reflection"]["observation_limits"] == inputs["observation"]["limits"]
    assert "comparison" not in sent["reflection"]
    with pytest.raises(ValueError, match="no warranted"):
        send(tmp_path, "integrate", inputs["integrate"])
    send(tmp_path, "integrate", RETURN)
    send(tmp_path, "reflection", dict(inputs["reflection"], proposed_update="One timeout."))
    with pytest.raises(ValueError, match="new or revised"):
        send(tmp_path, "integrate", inputs["integrate"])


@pytest.mark.parametrize("status", ["INVALID", "NOT_RUN"])
def test_unsupported_official_ruling_survives(tmp_path, inputs, status):
    ruling = "PASS (issued earlier)"
    inputs["investigation"]["execution"] = status
    inputs["observation"].update(status=status, official_verdict=ruling)
    inputs["reflection"].update(finding=status, proposed_update="none")
    until(tmp_path, inputs, "observation")
    if status == "NOT_RUN":
        with pytest.raises(ValueError):
            send(tmp_path, "observation", dict(inputs["observation"], status="VALID",
                                              override_reason="Done later.",
                                              complete_run_pointer=inputs["plan"]["results_pointer"]))
    for step in ("observation", "reflection"):
        packet = send(tmp_path, step, inputs[step])
        assert packet["official_verdict"] == ruling and not packet["ruling_supported_by_valid_test"]
    final = send(tmp_path, "integrate", {"verdict": "RECORD_UNRESOLVED", "source_check": "No test."})
    assert final["official_verdict"] == ruling and final["test_status"] == status


def test_free_exploration_requires_explicit_waiver(tmp_path, inputs):
    until(tmp_path, inputs, "plan")
    plan = json.loads(record(tmp_path, "plan", json.dumps(inputs["plan"]), exploratory=True))
    assert not plan["review_requested"]
    assert send(tmp_path, "investigation", inputs["investigation"])["plan"] == plan
