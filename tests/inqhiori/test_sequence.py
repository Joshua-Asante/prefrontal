"""Exercise the revised workflow and retain the historical comparison as a counterexample."""

import json
import math
import runpy
import shutil
from unittest.mock import patch
from datetime import datetime, timezone
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parents[1] / ".claude/skills/inqhiori-handoff/scripts/handoff.py"
record = runpy.run_path(str(SCRIPT))["record"]
STEPS = ("identify", "notice", "gate", "question", "hypothesize", "plan", "plan-check",
         "authorize", "release", "investigation", "observation", "reflection", "integrate")
RETURN = {"verdict": "RETURN_TO_MAKER", "source_check": "batch.log:3",
          "disposition_reason": "Check a missing citation."}


@pytest.fixture
def inputs(runs):
    first = runs["clean"]
    # Extend historical packets in memory only. Preserve original replies on disk.
    data = first | json.loads((HERE / "census.json").read_text(encoding="utf-8"))
    data["notice"]["inspected_ranges"] = ["batch.log:1-11"]
    data["plan"]["uncertain_triggers"] = "none"
    data.update(authorize={"supervisor": "fixture", "permission": "RELEASE"}, release={})
    data["gate"].pop("gate_seconds")
    data["gate"].pop("identify_notice_seconds")
    data["observation"].update(comparison="Record no flag.", observed={"timeouts": 1}, denominator=8)
    return data


def stop_fixture(inputs):
    rows = (HERE / "stop.log").read_text().splitlines()
    evidence = [dict(source_pointer=f"stop.log:{i}", raw_excerpt=rows[i-1]) for i in (2, 1, 3)]
    inputs["investigation"].update(execution="NOT_RUN", stop_record_pointer="stop.log:1-3", evidence=evidence)
    inputs["observation"].update(evidence=evidence[:1], source_check="stop.log:2", limits="Not run",
                                 comparison="Leave unclassified.")


def count_batch(targets, sources):
    """Independent fixture reader. Exclude the audit copy by requiring a status."""
    name = targets[0].split(":")[0]
    rows = sources[name].read_text().splitlines()
    if name in ("stop.log", "failure.log"):
        assert "results=not-created" in rows[1] or "reason=missing-submission" in rows[1]
        state = "NOT_RUN" if "results=not-created" in rows[1] else "MISSING"
        return dict(measurement_status=state, observed={"runs": 0}, denominator="unknown", checked_ranges=targets)
    results = {row.split()[0]: row.split()[1] for row in rows if " status=" in row}
    assert rows[-1] == "batch=18 closed" and len(results) == 8
    return dict(measurement_status="MEASURED", observed={"timeouts": list(results.values()).count("status=timeout")},
                denominator=len(results), checked_ranges=targets)


def send(case, phase, packet, review=False, *, seconds=None):
    # Deterministic supervisor clock, never supplied by a role.
    if phase in ("identify", "notice", "gate"):
        duration = seconds if seconds is not None else (6 if phase == "gate" else 30)
        active = any(not f.with_name(f.name.replace(".begin.", ".time.")).exists()
                     for f in case.glob("*.begin.json"))
        if not active and not (case / "closed.txt").exists():
            with patch.dict(record.__globals__, monotonic_ns=lambda: 1_000_000):
                record(case, "begin", None)
    if phase == "authorize":
        name = "plan2.json" if (case / "plan2.json").exists() else "plan.json"
        plan = json.loads((case / name).read_text())
        packet = dict(plan_recorded_at=plan["recorded_at"], results_pointer=plan["results_pointer"]) | packet
    if phase == "release":
        auth = json.loads((case / "authorization.json").read_text())
        packet = dict(authorization_id=auth["authorization_id"], results_pointer=auth["results_pointer"],
                      first_access_at=datetime.now(timezone.utc).isoformat()) | packet
    sources = {name: HERE / name for name in ("batch.log", "census.txt", "brief.txt")}
    sources["other.log"] = HERE / "batch.log"
    if (case / "release.json").exists():
        sources.update({name: HERE / name for name in ("batch18.log", "stop.log", "failure.log")})
        sources.update({f"test-{i}.log": HERE / "batch18.log" for i in range(3)})
    if phase == "observation" and not (case / "closed.txt").exists():
        attempt = 2 if (case / "E2.json").exists() else 1
        e = case / f"E{attempt}.json"
        if e.exists() and not (case / f"tally{attempt}.json").exists():
            original = json.loads(e.read_text())
            targets = record.__globals__["tally_targets"](original)
            stop = "stop_record_pointer" in original
            unperformed = original["execution"] == "NOT_RUN"
            tally = dict(measurement_status="NOT_RUN" if unperformed else "MISSING" if stop else "MEASURED",
                         observed={"runs": 0} if stop or unperformed else {"timeouts": 1},
                         denominator="unknown" if stop or unperformed else 8, checked_ranges=targets)
            if unperformed:  # This fixture's stop records that no results file was created.
                sources.pop(original["plan"]["results_pointer"].split(":")[0], None)
            record(case, "tally", json.dumps(tally), sources=sources, recount=count_batch)
    if phase in ("identify", "notice", "gate"):
        with patch.dict(record.__globals__, monotonic_ns=lambda: 1_000_000 + round(duration * 1e9)):
            return json.loads(record(case, phase, json.dumps(packet), sources=sources))
    return json.loads(record(case, phase, json.dumps(packet), review_plan=review, sources=sources,
                             recount=count_batch if phase == "tally" else None))


def permit(case, data):
    send(case, "authorize", data["authorize"])
    send(case, "release", data["release"])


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
    for key in ("question", "decision", "scope", "answer_a", "answer_b"):
        assert sent["plan"][key] == sent["question"][key]
    for key in ("hypothesis", "rival", "prediction", "rival_prediction", "falsifier"):
        assert sent["plan"][key] == sent["hypothesize"][key]
    assert sent["plan"]["recorded_at"].endswith("+00:00")
    assert "batch.log:3" in sent["plan"]["discovery_pointers"]
    assert sent["investigation"]["plan"] == sent["reflection"]["plan"] == sent["plan"]
    assert "source_check" not in sent["plan"]
    assert "comparison" not in sent["reflection"]
    assert sent["observation"]["verdict"] == "PASS_TO_REFLECTION"
    assert sent["observation"]["observed"] == {"timeouts": 1} and sent["observation"]["denominator"] == 8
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
        correction = dict(original, evidence=original["evidence"][:2] + [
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
    permit(tmp_path, inputs)
    e = inputs["investigation"]
    with pytest.raises(ValueError, match="unexpected"):
        send(tmp_path, "investigation", dict(e, plan=dict(plan, decision_rule="new")))
    completed = e.copy()
    if status == "NOT_RUN":
        stop_fixture(inputs)
    send(tmp_path, "investigation", dict(e, execution=status))
    send(tmp_path, "observation", RETURN)
    with pytest.raises(ValueError, match="expected investigation"):
        send(tmp_path, "plan", inputs["plan"])
    with pytest.raises(ValueError, match="original execution"):
        send(tmp_path, "investigation", completed)
    send(tmp_path, "investigation", dict(e, execution=status, evidence=e["evidence"][:2]))
    with pytest.raises(ValueError, match="cannot upgrade|unexpected"):
        send(tmp_path, "observation", inputs["observation"])
    if status == "NOT_RUN":
        inputs["observation"].update(observed={"runs": 0}, denominator="unknown")
    send(tmp_path, "observation", dict(inputs["observation"], status=status, comparison="Leave unclassified."))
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
    decision = "RECORD_NULL" if finding == "PRACTICALLY_NULL" else "RECORD_UNRESOLVED"
    h = send(tmp_path, "integrate", {"verdict": decision, "source_check": "Limit met."})
    assert h["verdict"] == decision and h["test_status"] == "VALID"
    assert "bounded_update" not in h
    if finding == "PRACTICALLY_NULL":
        assert h["finding"] == finding and "mapped_response" not in h
    with pytest.raises(ValueError, match="closed"):
        send(tmp_path, "integrate", ITERATE)


@pytest.mark.parametrize("decision", ["ITERATE", "INTEGRATE_AND_ITERATE"])
def test_iteration_only_recommends_a_target(tmp_path, inputs, decision):
    inputs["plan"]["attempt_limit"] = 2
    until(tmp_path, inputs, "integrate")
    packet = inputs["integrate"] if decision == "INTEGRATE_AND_ITERATE" else {}
    packet.update(verdict=decision, source_check="batch18.log:3", next_phase="question",
                  open_question="What would distinguish the rival if a follow-up is authorized?")
    expected = dict(packet, recommendation_only=True)
    if decision == "INTEGRATE_AND_ITERATE":
        expected["update_check"] = "OPERATOR_REVIEW_REQUIRED"
    assert send(tmp_path, "integrate", packet) == expected
    with pytest.raises(ValueError, match="closed"):
        send(tmp_path, "plan", inputs["plan"])


@pytest.mark.parametrize("verdict", ["INTEGRATE", "INTEGRATE_AND_ITERATE"])
def test_unmapped_update_stays_pending_on_disk_and_cannot_start_a_child(tmp_path, inputs, verdict):
    parent, child = tmp_path / "parent", tmp_path / "child"
    inputs["plan"]["attempt_limit"] = 2
    # A near match is still prose. The Checker cannot declare it checked.
    inputs["reflection"]["proposed_update"] = "Record no flag. "
    until(parent, inputs, "integrate")
    packet = dict(inputs["integrate"], verdict=verdict, bounded_update="Record no flag. ")
    if verdict == "INTEGRATE_AND_ITERATE":
        packet.update(next_phase="question", open_question="Which records would distinguish the claims?")
    with pytest.raises(ValueError, match="unexpected packet fields"):
        send(parent, "integrate", dict(packet, update_check="MATCHED_RESPONSE"))
    saved = send(parent, "integrate", packet)
    assert saved == dict(packet, recommendation_only=True, update_check="OPERATOR_REVIEW_REQUIRED")
    assert json.loads((parent / "H1.json").read_text()) == saved
    with pytest.raises(ValueError, match="operator review|no follow-up"):
        record(child, "start", None, parent=parent)
    assert not (child / "case.json").exists() and not (parent / "child.json").exists()


def test_unchecked_prior_combined_recommendation_cannot_start_a_child(tmp_path, inputs):
    inputs["plan"]["attempt_limit"] = 2
    until(tmp_path, inputs, "integrate")
    # A packet saved before the repair carries no response check.
    prior = dict(inputs["integrate"], verdict="INTEGRATE_AND_ITERATE", recommendation_only=True,
                 next_phase="question", open_question="Does this hold for other batches?")
    (tmp_path / "H1.json").write_text(json.dumps(prior))
    with pytest.raises(ValueError, match="operator review"):
        record(tmp_path / "child", "start", None, parent=tmp_path)
    assert not (tmp_path / "child.json").exists()


@pytest.mark.parametrize("wrong", ["Simulate flag.", "Leave unclassified."])
def test_census_response_allows_only_the_matching_combined_recommendation(tmp_path, inputs, wrong):
    parent, child = tmp_path / "parent", tmp_path / "child"
    inputs["plan"]["attempt_limit"] = 2
    inputs["reflection"]["proposed_update"] = wrong
    until(parent, inputs, "integrate")
    packet = dict(inputs["integrate"], verdict="INTEGRATE_AND_ITERATE", bounded_update=wrong,
                  next_phase="question", open_question="Would a different batch reach two timeouts?")
    with pytest.raises(ValueError, match="registered response"):
        send(parent, "integrate", packet)
    assert not (parent / "H1.json").exists()
    send(parent, "integrate", RETURN)
    send(parent, "reflection", dict(inputs["reflection"], proposed_update="Record no flag."))
    saved = send(parent, "integrate", dict(packet, bounded_update="Record no flag."))
    assert saved["update_check"] == "MATCHED_RESPONSE" and saved["recommendation_only"]
    record(child, "start", None, parent=parent)
    assert json.loads((child / "case.json").read_text())["prior_attempts"] == 1


@pytest.mark.parametrize("threshold,correct,wrong", [
    ("1.0", "Simulate flag.", "Record no flag."),
    ("1.01", "Record no flag.", "Simulate flag."),
])
def test_statistical_update_uses_the_threshold_even_when_direction_is_for_review(
        tmp_path, inputs, threshold, correct, wrong):
    inputs["plan"].update(decision_rule=f"Pass if timeouts >= {threshold}, otherwise fail",
                          under_claim={"pass": .8, "fail": .1, "uncertain": .1},
                          under_rival={"pass": .05, "fail": .85, "uncertain": .1},
                          error_limits={"false_pass": .05, "false_fail": .1})
    inputs["observation"]["comparison"] = correct
    inputs["reflection"]["proposed_update"] = wrong
    until(tmp_path, inputs, "integrate")
    with pytest.raises(ValueError, match="registered response"):
        send(tmp_path, "integrate", dict(inputs["integrate"], bounded_update=wrong))
    send(tmp_path, "integrate", RETURN)
    send(tmp_path, "reflection", dict(inputs["reflection"], proposed_update=correct))
    result = send(tmp_path, "integrate", dict(inputs["integrate"], bounded_update=correct))
    assert result["update_check"] == "MATCHED_RESPONSE"


@pytest.mark.parametrize("reply", ["observation_d", "observation_repeat"])
def test_fresh_checker_replies_and_invalid_override(tmp_path, inputs, reply):
    checks = json.loads((HERE / "rechecks.json").read_text(encoding="utf-8"))
    assert checks["plan_review_a"]["review"] == checks["plan_review_c"]["review"] == "HOLD"
    assert "68.85%" in checks["plan_review_a"]["source_check"]
    assert "batch.log:1–11" in checks["plan_review_c"]["source_check"]
    inputs["plan-check"] = checks["plan_review_b"]
    inputs["investigation"].update(execution="INVALID", deviations="Run 05 appears on lines 6 and 7.")
    inputs["observation"] = dict(checks[reply], observed={"timeouts": 1}, denominator=8)
    check_quotes(inputs)
    until(tmp_path, inputs, "observation")
    f = inputs["observation"]
    # Retain the archived review and adapt its free text to the new wire contract.
    f["comparison"] = "Record no flag."
    row = next(i for i in f["evidence"] if i["source_pointer"].startswith("batch18.log:"))
    f["override_reason"] += " " + row["source_pointer"] + " " + row["raw_excerpt"]
    for wrong in (dict(f, override_reason="none"), dict(f, complete_run_pointer="batch18.log:3"),
                  dict(f, evidence=f["evidence"][:1]),
                  {k: v for k, v in f.items() if k != "override_reason"}):
        with pytest.raises(ValueError):
            send(tmp_path, "observation", wrong)
    assert send(tmp_path, "observation", f)["status"] == "VALID"
    g = send(tmp_path, "reflection", inputs["reflection"])
    assert g["test_status"] == "VALID" and g["maker_execution"] == "INVALID"
    assert g["override_reason"] == f["override_reason"]
    assert g["complete_run_pointer"] == f["complete_run_pointer"]
    assert "comparison" not in g and "source_check" not in g
    send(tmp_path, "integrate", inputs["integrate"])


def test_plan_separation_and_both_wrong_action_risks(tmp_path, inputs):
    until(tmp_path, inputs, "plan")
    p = inputs["plan"]
    for missing in ("under_claim", "under_rival", "error_limits", "uncertain_triggers"):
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
                                 citation_checks=inputs["notice"]["citation_checks"] +
                                 [dict(source_pointer="other.log:3", finding="DUPLICATE")],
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
        permit(tmp_path, inputs)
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
            record(root, "gate", json.dumps(dict(inputs["gate"], **{key: 1})))
    assert send(root, "gate", inputs["gate"], seconds=6.01)["overrun"]
    with pytest.raises(ValueError, match="closed"):
        send(root, "question", inputs["question"])
    child = tmp_path / "child"
    for window in (None, "batch.log:1-11", "batch.log:1-12", "other.log:2-10"):
        with pytest.raises(ValueError, match="narrow"):
            record(child, "start", None, parent=root, restart_window=window)
    record(child, "start", None, parent=root, restart_window="batch.log:2-10")
    inputs["notice"]["inspected_ranges"] = ["batch.log:2-10"]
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
        permit(case, inputs)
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
    if status == "NOT_RUN":
        stop_fixture(inputs)
    inputs["investigation"]["execution"] = status
    inputs["observation"].update(status=status, official_verdict=ruling, comparison="Leave unclassified.")
    if status == "NOT_RUN":
        inputs["observation"].update(observed={"runs": 0}, denominator="unknown")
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
    assert final["ruling_supported_by_valid_test"] is False


def test_free_exploration_cannot_waive_full_review(tmp_path, inputs):
    until(tmp_path, inputs, "plan")
    with pytest.raises(ValueError, match="full inquiries require"):
        record(tmp_path, "plan", json.dumps(inputs["plan"]), exploratory=True)
    assert send(tmp_path, "plan", inputs["plan"])["review_requested"]
    with pytest.raises(ValueError, match="expected plan-check"):
        send(tmp_path, "authorize", inputs["authorize"])


@pytest.mark.parametrize("status,filename", [("NOT_RUN", "stop.log"), ("INVALID", "failure.log")])
def test_separate_stop_or_failure_record(tmp_path, inputs, status, filename):
    root = tmp_path / "root"
    inputs["plan"]["attempt_limit"] = 2
    until(root, inputs, "investigation")
    record_range = filename + ":1-3"
    rows = (HERE / filename).read_text(encoding="utf-8").splitlines()
    excerpt = {"source_pointer": filename + ":2", "raw_excerpt": rows[1]}
    e = dict(inputs["investigation"], stop_record_pointer=record_range,
             execution=status, evidence=[excerpt], deviations="See stop record.")
    with pytest.raises(ValueError, match="completed run"):
        send(root, "investigation", dict(e, execution="COMPLETE"))
    for bad in ("batch.log:4", "census.txt", "batch18.log:1-3"):
        with pytest.raises(ValueError, match="overlaps"):
            send(root, "investigation", dict(e, stop_record_pointer=bad))
    with pytest.raises(ValueError, match="outside"):
        send(root, "investigation", dict(e, evidence=[dict(excerpt, source_pointer=filename + ":4")]))
    assert send(root, "investigation", e)["stop_record_pointer"] == record_range
    send(root, "observation", RETURN)
    with pytest.raises(ValueError, match="original stop"):
        send(root, "investigation", dict(e, stop_record_pointer=filename + ":1-2"))
    send(root, "investigation", dict(e, deviations="See stop record.\nNo complete comparison."))
    f = dict(inputs["observation"], status=status, official_verdict=" None ", evidence=[excerpt],
             source_check=record_range, observed={"runs": 0}, denominator="unknown",
             comparison="Leave unclassified.", limits="Stopped.")
    valid = dict(f, status="VALID")
    if status == "INVALID":
        valid.update(complete_run_pointer=inputs["plan"]["results_pointer"], override_reason="Check.")
    with pytest.raises(ValueError, match="outside|cannot upgrade"):
        send(root, "observation", valid)
    with pytest.raises(ValueError, match="actual run or stop"):
        send(root, "observation", dict(f, evidence=inputs["observation"]["evidence"]))
    out = send(root, "observation", f)
    assert out["stop_record_pointer"] == record_range
    expected = [record_range]
    if status == "INVALID":
        expected.append(inputs["plan"]["results_pointer"])
    assert out["blind_tally"]["checked_ranges"] == expected
    assert "ruling_supported_by_valid_test" not in out
    g = send(root, "reflection", dict(inputs["reflection"], finding=status,
                                     proposed_update=" NONE ", basis=rows[1]))
    assert g["stop_record_pointer"] == record_range and g["maker_execution"] == status
    assert "ruling_supported_by_valid_test" not in g
    send(root, "integrate", ITERATE)
    child = tmp_path / "child"
    record(child, "start", None, parent=root)
    with pytest.raises(ValueError, match="overlap"):
        send(child, "plan", dict(inputs["plan"], results_pointer=record_range))


@pytest.mark.parametrize("before", ["none", "Earlier deviation."])
def test_documentation_adds_deviations_without_erasing(tmp_path, inputs, before):
    inputs["investigation"]["deviations"] = before
    until(tmp_path, inputs, "observation")
    send(tmp_path, "observation", RETURN)
    e = inputs["investigation"]
    note = "Run 08 was missing."
    if before != "none":
        for erased in ("none", note, before + " Actually ignore this.", before + "\n "):
            with pytest.raises(ValueError, match="preserve original deviations"):
                send(tmp_path, "investigation", dict(e, deviations=erased))
        note = before + "\n" + note
    send(tmp_path, "investigation", dict(e, deviations=note))
    assert json.loads((tmp_path / "E1.json").read_text())["deviations"] == before
    send(tmp_path, "observation", dict(inputs["observation"], status="INVALID", limits=note, comparison="Leave unclassified."))
    g = send(tmp_path, "reflection", dict(inputs["reflection"], finding="INVALID",
                                         proposed_update="none"))
    assert g["deviations"] == g["observation_limits"] == note


REFRAME = {"review": "HOLD_REFRAME", "defect": "CONTRAST", "source_check": "The rival leaves the action unchanged."}


@pytest.mark.parametrize("second", ["CLEAR", "HOLD", "HOLD_REFRAME", "RETURN_TO_MAKER"])
def test_linked_reframe_costs_one_correction_and_no_new_run(tmp_path, inputs, second):
    root, child = tmp_path / "root", tmp_path / "child"
    record(root, "start", None, prior_attempts=1, prior_nulls=1)
    inputs["plan"].update(attempt_limit=3, discovery_ranges=["prior.log:1-8"])
    until(root, inputs, "plan-check")
    reply = send(root, "plan-check", REFRAME)
    assert reply["recorded_at"].endswith("+00:00")
    with pytest.raises(ValueError, match="closed"):
        send(root, "plan", inputs["plan"])
    record(child, "start", None, parent=root)
    with pytest.raises(ValueError, match="already has"):
        record(tmp_path / "fork", "start", None, parent=root)
    with pytest.raises(ValueError, match="expected question"):
        send(child, "plan", inputs["plan"])
    c = send(child, "question", inputs["question"])
    assert c["exclusions"] == inputs["gate"]["delete"] and "reframe" not in c
    if second == "RETURN_TO_MAKER":
        assert send(child, "hypothesize", RETURN)["verdict"] == "DISMISS"
        with pytest.raises(ValueError, match="closed"):
            send(child, "question", inputs["question"])
        return
    with pytest.raises(ValueError, match="unchanged question"):
        send(child, "hypothesize", dict(inputs["hypothesize"], source_check="Different citations."))
    d = dict(inputs["hypothesize"], rival="Fewer than two timeouts in the eight submitted IDs.")
    send(child, "hypothesize", d)
    p = inputs["plan"]
    del p["discovery_ranges"]
    with pytest.raises(ValueError, match="overlap"):
        send(child, "plan", dict(p, results_pointer="prior.log:4"))
    with pytest.raises(ValueError, match="cannot increase"):
        send(child, "plan", dict(p, attempt_limit=4))
    with pytest.raises(ValueError, match="inherited"):
        record(child, "plan", json.dumps(p), exploratory=True)
    plan = send(child, "plan", p)
    assert plan["prior_attempts"] == plan["prior_nulls"] == 1
    assert plan["rival"] == d["rival"] and "prior.log:1-8" in plan["discovery_pointers"]
    assert "reframe" not in plan and "source_check" not in plan
    with pytest.raises(ValueError, match="expected plan-check"):
        send(child, "investigation", inputs["investigation"])
    send(child, "plan-check", REFRAME if second == "HOLD_REFRAME" else dict(inputs["plan-check"], review=second))
    if second == "CLEAR":
        permit(child, inputs)
        assert send(child, "investigation", inputs["investigation"])["plan"] == plan
    else:
        with pytest.raises(ValueError, match="closed"):
            send(child, "plan", p)
        with pytest.raises(ValueError, match="already used|no follow-up"):
            record(tmp_path / "third", "start", None, parent=child)


def test_no_reframe_after_local_revision_or_question_return(tmp_path, inputs):
    first, other = tmp_path / "first", tmp_path / "other"
    until(first, inputs, "plan-check")
    send(first, "plan-check", dict(inputs["plan-check"], review="HOLD"))
    send(first, "plan", dict(inputs["plan"], test="Revision."))
    send(first, "plan-check", REFRAME)
    until(other, inputs, "hypothesize")
    send(other, "hypothesize", RETURN)
    send(other, "question", dict(inputs["question"], known_gaps="Corrected."))
    for step in ("hypothesize", "plan"):
        send(other, step, inputs[step])
    send(other, "plan-check", REFRAME)
    for parent in (first, other):
        with pytest.raises(ValueError, match="already used"):
            record(parent / "child", "start", None, parent=parent)


def test_check_design_counts_uncertainty_by_action(tmp_path, inputs):
    until(tmp_path, inputs, "plan")
    p = inputs["plan"]
    with pytest.raises(ValueError, match="declared action"):
        send(tmp_path, "plan", dict(p, responses=dict(p["responses"], uncertain=" RECORD NO FLAG. ")))
    with pytest.raises(ValueError, match="declare the action"):
        send(tmp_path, "plan", dict(p, uncertain_triggers="maybe"))
    numerical = dict(p, under_claim={"pass": .8, "fail": .1, "uncertain": .1},
                     under_rival={"pass": .05, "fail": .85, "uncertain": .1},
                     responses={"pass": "Carry", "fail": "Withhold", "uncertain": "Defer"},
                     error_limits={"false_pass": .05, "false_fail": .1})
    for key in numerical["error_limits"]:
        for bad in (.5, .99, 1):
            limits = dict(numerical["error_limits"], **{key: bad})
            with pytest.raises(ValueError, match="below 0.5"):
                send(tmp_path, "plan", dict(numerical, error_limits=limits))
    with pytest.raises(ValueError, match="decisive probability"):
        send(tmp_path, "plan", dict(numerical, under_claim={"pass": .02, "fail": 0, "uncertain": .98},
                                    under_rival={"pass": .01, "fail": .01, "uncertain": .98}))
    for action, text in (("fail", "Withhold the forecast and log gap."), ("pass", "Carry and log.")):
        mapped = dict(numerical["responses"], uncertain=text)
        with pytest.raises(ValueError, match="wrong-action"):
            send(tmp_path, "plan", dict(numerical, responses=mapped, uncertain_triggers=action))
    with pytest.raises(ValueError, match="statistical"):
        record(tmp_path, "plan", json.dumps(numerical), exploratory=True)
    assert send(tmp_path, "plan", numerical)["review_requested"]


@pytest.mark.parametrize("legacy", [True, False])
def test_no_results_inside_notices_uncited_window(tmp_path, inputs, legacy):
    if legacy:
        del inputs["notice"]["inspected_ranges"]
    inputs["question"]["evidence"] = inputs["question"]["evidence"][1:3]
    until(tmp_path, inputs, "plan")
    p = inputs["plan"]
    slices = ["batch.log:3", "batch.log:9"]
    with pytest.raises(ValueError, match="overlap"):
        send(tmp_path, "plan", dict(p, results_pointer="batch.log:4-8", discovery_ranges=slices))
    other = dict(p, results_pointer="batch.log:12-22", discovery_ranges=["batch.log:1-11"])
    if legacy:
        with pytest.raises(ValueError, match="overlap"):
            send(tmp_path, "plan", other)
    else:
        sent = send(tmp_path, "plan", other)
        assert "batch.log:1-11" in sent["discovery_pointers"]


def test_first_notice_window_survives_correction(tmp_path, inputs):
    until(tmp_path, inputs, "notice")
    send(tmp_path, "notice", dict(inputs["notice"], verdict="RETURN_TO_MAKER",
                                  disposition_reason="Explain the gap.",
                                  inspected_ranges=["batch.log:1-11", "prior.log:1-20"]))
    inputs["identify"]["known_gaps"] = "No earlier records."
    until(tmp_path, inputs, "plan")
    with pytest.raises(ValueError, match="overlap"):
        send(tmp_path, "plan", dict(inputs["plan"], results_pointer="prior.log:16"))


@pytest.mark.parametrize("seconds,overrun", [(.14, False), (.1400001, True)])
def test_exact_gate_boundary(tmp_path, inputs, seconds, overrun):
    for name in ("identify", "notice"):
        send(tmp_path, name, inputs[name], seconds=.7)
    result = send(tmp_path, "gate", inputs["gate"], seconds=seconds)
    assert result["overrun"] is overrun


def test_review_propagates_through_gate_overrun(tmp_path, inputs):
    root, child, linked = tmp_path / "root", tmp_path / "child", tmp_path / "linked"
    inputs["plan"]["attempt_limit"] = 2
    until(root, inputs, "integrate")
    send(root, "integrate", dict(ITERATE, next_phase="identify"))
    record(child, "start", None, parent=root)
    until(child, inputs, "gate")
    send(child, "gate", inputs["gate"], seconds=7)
    record(linked, "start", None, parent=child, restart_window="batch.log:2-10")
    inputs["notice"]["inspected_ranges"] = ["batch.log:2-10"]
    until(linked, inputs, "plan")
    p = dict(inputs["plan"], results_pointer="fresh.log")
    with pytest.raises(ValueError, match="inherited"):
        record(linked, "plan", json.dumps(p), exploratory=True)
    assert send(linked, "plan", p)["prior_attempts"] == 1


def test_null_record_is_not_a_route_to_close_an_update_or_a_failed_test(tmp_path, inputs):
    until(tmp_path, inputs, "reflection")
    g = dict(inputs["reflection"], finding="PRACTICALLY_NULL")
    send(tmp_path, "reflection", g)
    h = {"verdict": "RECORD_NULL", "source_check": "No action."}
    with pytest.raises(ValueError, match="without an update"):
        send(tmp_path, "integrate", h)
    send(tmp_path, "integrate", RETURN)
    send(tmp_path, "reflection", dict(g, finding="AMBIGUOUS", proposed_update=" None "))
    with pytest.raises(ValueError, match="without an update"):
        send(tmp_path, "integrate", h)
    assert send(tmp_path, "integrate", dict(RETURN, verdict="DISMISS"))["verdict"] == "DISMISS"


def test_access_order_and_factual_receipt_only(tmp_path, inputs):
    until(tmp_path, inputs, "authorize")
    e = inputs["investigation"]
    with pytest.raises(ValueError, match="expected authorize"):
        send(tmp_path, "investigation", e)
    for bad in ({"permission": "CLEAR"}, {"results_pointer": "other.log"},
                {"plan_recorded_at": "yesterday"}, {"supervisor": "none"}):
        with pytest.raises(ValueError):
            send(tmp_path, "authorize", inputs["authorize"] | bad)
    auth = send(tmp_path, "authorize", inputs["authorize"])
    with pytest.raises(ValueError, match="expected release"):
        send(tmp_path, "investigation", e)
    for bad in ({"authorization_id": "other"}, {"results_pointer": "other.log"},
                {"first_access_at": auth["cleared_at"]}, {"first_access_at": "2999-01-01T00:00:00Z"},
                {"first_access_at": "2026-01-01T00:00:00"}, {"review": "CLEAR"}):
        with pytest.raises(ValueError):
            send(tmp_path, "release", bad)
    access = send(tmp_path, "release", {})
    with pytest.raises(ValueError, match="expected investigation"):
        send(tmp_path, "release", {})
    with pytest.raises(ValueError, match="unexpected"):
        send(tmp_path, "investigation", dict(e, release_receipt=auth))
    packet = send(tmp_path, "investigation", e)
    send(tmp_path, "observation", inputs["observation"])
    g = send(tmp_path, "reflection", inputs["reflection"])
    receipt = packet["release_receipt"]
    assert receipt == g["release_receipt"] == auth | access
    assert receipt["plan_recorded_at"] <= receipt["cleared_at"] <= receipt["authorized_at"]
    assert receipt["authorized_at"] <= receipt["first_access_at"]
    assert "source_check" not in json.dumps(receipt)


def test_cross_case_replay_rejected_on_resume(tmp_path, inputs):
    a, b = tmp_path / "a", tmp_path / "b"
    for case in (a, b):
        until(case, inputs, "investigation")
    shutil.copy(a / "release.json", b)
    with pytest.raises(ValueError, match="does not match"):
        send(b, "investigation", inputs["investigation"])
    shutil.copy(a / "authorization.json", b)
    with pytest.raises(ValueError, match="scope mismatch"):
        send(b, "investigation", inputs["investigation"])


def test_withheld_results_require_independent_stop_record(tmp_path, inputs):
    until(tmp_path, inputs, "authorize")
    send(tmp_path, "authorize", dict(inputs["authorize"], permission="WITHHOLD"))
    with pytest.raises(ValueError, match="expected investigation"):
        send(tmp_path, "release", {})
    for status in ("NOT_RUN", "COMPLETE", "INVALID"):
        with pytest.raises(ValueError, match="withheld"):
            send(tmp_path, "investigation", dict(inputs["investigation"], execution=status))
    quote = {"source_pointer": "stop.log:2", "raw_excerpt": (HERE / "stop.log").read_text().splitlines()[1]}
    e = dict(inputs["investigation"], execution="NOT_RUN", evidence=[quote], stop_record_pointer="stop.log")
    reply = json.loads(record(tmp_path, "investigation", json.dumps(e), sources={"stop.log": HERE / "stop.log"}))
    assert reply["release_receipt"]["first_access_at"] is None
    assert not (tmp_path / "release.json").exists()


@pytest.mark.parametrize("phase", ["identify", "notice", "question", "investigation", "observation", "reflection"])
def test_exact_excerpts_required_at_each_step(tmp_path, inputs, phase):
    until(tmp_path, inputs, phase)
    packet = inputs[phase]
    if phase == "observation":
        send(tmp_path, "tally", {"measurement_status": "MEASURED", "observed": {"timeouts": 1}, "denominator": 8,
                                 "checked_ranges": [inputs["plan"]["results_pointer"]]})
    with pytest.raises(ValueError, match="outside granted originals"):
        record(tmp_path, phase, json.dumps(packet))
    if phase == "reflection":  # G inherits F verbatim, also compare with the current originals.
        with pytest.raises(ValueError, match="differs"):
            record(tmp_path, phase, json.dumps(packet), sources={"batch18.log": "other\n" * 11})
    else:
        key = {"identify": "instances", "notice": "verified_instances"}.get(phase, "evidence")
        before = packet[key][-1]
        if phase == "notice":
            packet["framing_corrections"] = "Edited."
            packet["citation_checks"][-1]["finding"] = "CORRECTED"
        for quote in (before["raw_excerpt"][:-1], "made up"):
            packet[key][-1] = dict(before, raw_excerpt=quote)
            with pytest.raises(ValueError, match="differs"):
                send(tmp_path, phase, packet)
        packet[key][-1] = before
        if phase == "notice":
            packet["citation_checks"][-1]["finding"] = "CONFIRMED"
    send(tmp_path, phase, packet)


def test_reject_full_log_or_long_excerpts(tmp_path, inputs):
    until(tmp_path, inputs, "investigation")
    e = inputs["investigation"]
    rows = (HERE / "batch18.log").read_text().splitlines()
    for items in ([dict(source_pointer=f"batch18.log:{n}", raw_excerpt=line)
                   for n, line in enumerate(rows, 1)],
                  [dict(source_pointer="batch18.log:1-2", raw_excerpt="\n".join(rows[:2]))],
                  [dict(source_pointer="batch18.log:2", raw_excerpt="a" * 201)]):
        with pytest.raises(ValueError, match="short single-line"):
            send(tmp_path, "investigation", dict(e, evidence=items))
    assert send(tmp_path, "investigation", e)["evidence"] == e["evidence"]


def test_light_is_terminal_and_preserves_one_return(tmp_path, inputs, runs):
    case = tmp_path / "light"
    record(case, "start", None, tier="light")
    for phase in ("identify", "notice"):
        record(case, phase, json.dumps(runs["fluke"][phase]), sources={"batch.log": HERE / "batch.log"})
    for phase in ("identify", "notice"):
        out = json.loads(record(case, phase, json.dumps(inputs[phase]), sources={"batch.log": HERE / "batch.log"}))
    assert out["pattern_only"] and out["effort_record"]["notice_turns"] == 2
    assert not list(case.glob("*.time.json"))
    for phase in ("gate", "question", "authorize", "plan", "release"):
        with pytest.raises(ValueError, match="closed"):
            record(case, phase, "{}")
    with pytest.raises(ValueError, match="light inquiry ends"):
        record(tmp_path / "child", "start", None, parent=case)


def test_blind_tally_before_f_and_consistency_through_g(tmp_path, inputs):
    until(tmp_path, inputs, "observation")
    f = inputs["observation"]
    with pytest.raises(ValueError, match="expected tally"):
        record(tmp_path, "observation", json.dumps(f))
    t = dict(measurement_status="MEASURED", observed={"timeouts": 1}, denominator=8, checked_ranges=["batch18.log:1-11"])
    for bad in ({"ok": True}, dict(t, observed={}), dict(t, denominator=True),
                dict(t, observed={"timeouts": True}), dict(t, checked_ranges=["batch18.log:3"]),
                dict(t, observed={"timeouts": float("inf")}), dict(t, denominator=-1)):
        with pytest.raises(ValueError):
            send(tmp_path, "tally", bad)
    assert send(tmp_path, "tally", t) == t
    with pytest.raises(ValueError, match="expected observation"):
        send(tmp_path, "tally", t)
    for bad in (dict(f, observed={"timeouts": 2}), dict(f, denominator=7),
                dict(f, observed={"timeouts": True})):
        with pytest.raises(ValueError, match="blind tally"):
            send(tmp_path, "observation", bad)
    out = send(tmp_path, "observation", f)
    g = send(tmp_path, "reflection", inputs["reflection"])
    assert g["blind_tally"] == out["blind_tally"] == json.loads((tmp_path / "tally1.json").read_text()) == t
    assert "comparison" not in g and "source_check" not in g


def test_long_record_and_exact_column(tmp_path, inputs):
    until(tmp_path, inputs, "investigation")
    prefix = "Δοκιμή "
    line = prefix + "status=timeout " + "x" * 230
    sources = {"batch18.log": line}
    example = dict(source_pointer="batch18.log:1", raw_excerpt="status=timeout", start_column=len(prefix)+1)
    def cite(item):
        e = dict(inputs["investigation"], evidence=[item])
        return json.loads(record(tmp_path, "investigation", json.dumps(e), sources=sources))
    for bad in (dict(example, start_column=0), dict(example, start_column=True),
                dict(example, start_column=1), dict(example, raw_excerpt="status=ok"),
                dict(example, source_pointer="batch18.log:1-2"),
                {k:v for k,v in example.items() if k != "start_column"}):
        with pytest.raises(ValueError):
            cite(bad)
    assert cite(example)["evidence"] == [example]


def test_no_manual_times_or_restarts_and_accumulate_returns(tmp_path, inputs, runs):
    with pytest.raises(ValueError, match="supervisor clock"):
        record(tmp_path, "identify", json.dumps(inputs["identify"]), sources={"batch.log": HERE / "batch.log"})
    for pair in (runs["fluke"], inputs):
        for step in ("identify", "notice"):
            send(tmp_path, step, pair[step], seconds=1)
    with pytest.raises(ValueError, match="unexpected"):
        record(tmp_path, "gate", json.dumps(inputs["gate"] | dict(identify_notice_seconds=900, gate_seconds=1)))
    record(tmp_path, "begin", None)
    with pytest.raises(ValueError, match="clock already"):
        record(tmp_path, "begin", None)
    out = json.loads(record(tmp_path, "gate", json.dumps(inputs["gate"])))
    assert out["identify_notice_seconds"] == 4 and out["gate_seconds"] > 0


def test_reframe_delivers_only_neutral_constraint(tmp_path, inputs):
    root, child = tmp_path / "first", tmp_path / "child"
    until(root, inputs, "plan-check")
    for bad in (None, "PRIVATE", "use proposed rival"):
        with pytest.raises(ValueError):
            send(root, "plan-check", dict(REFRAME, defect=bad))
    send(root, "plan-check", dict(REFRAME, defect="MEASURE", source_check="PRIVATE"))
    record(child, "start", None, parent=root)
    hint = json.loads((child / "case.json").read_text())["constraint"]
    assert "rate" in hint and "PRIVATE" not in hint
    c = send(child, "question", inputs["question"])
    assert "constraint" not in c and "PRIVATE" not in json.dumps(c)


def test_no_unconfirmed_count_or_false_stop_after_release(tmp_path, inputs):
    until(tmp_path, inputs, "investigation")
    with pytest.raises(ValueError, match="separate stop"):
        send(tmp_path, "investigation", dict(inputs["investigation"], execution="NOT_RUN"))
    completed = inputs["investigation"]["evidence"][0]
    stop_fixture(inputs)
    e = inputs["investigation"]
    with pytest.raises(ValueError, match="cannot cite a result"):
        send(tmp_path, "investigation", dict(e, evidence=[e["evidence"][0], completed]))
    send(tmp_path, "investigation", e)
    t = dict(measurement_status="NOT_RUN", observed={"runs": 0}, denominator="unknown",
             checked_ranges=["stop.log:1-3"])
    with pytest.raises(ValueError, match="conflicts with a result"):
        send(tmp_path, "tally", t)
    with pytest.raises(ValueError, match="independent recount required"):
        record(tmp_path, "tally", json.dumps(t), sources={"stop.log": HERE / "stop.log"})
    assert not (tmp_path / "tally1.json").exists()


def test_correct_shape_wrong_number_fails_before_e_delivery(tmp_path, inputs):
    until(tmp_path, inputs, "observation")
    t = dict(measurement_status="MEASURED", observed={"timeouts": 1}, denominator=8,
             checked_ranges=["batch18.log:1-11"])
    for bad in (dict(t, observed={"timeouts": 0}), dict(t, observed={"timeouts": 1.0}),
                dict(t, denominator="unknown"), dict(t, denominator=0), dict(t, measurement_status="MISSING")):
        with pytest.raises(ValueError, match="independent recount"):
            send(tmp_path, "tally", bad)
    assert not (tmp_path / "tally1.json").exists()


def test_no_unchecked_comparison_or_unknown_rule(tmp_path, inputs):
    until(tmp_path, inputs, "plan")
    for rule in ("A different rule", "Pass at 3-8 timeouts, fail at 0-1, uncertain on incomplete or conflicting data.",
                 "census.txt:1 positive means RETRY, zero means CLEAN, missing means UNKNOWN"):
        with pytest.raises(ValueError, match="decision rule|partition"):
            send(tmp_path, "plan", dict(inputs["plan"], decision_rule=rule))
    for phase in ("plan", "plan-check", "authorize", "release", "investigation"):
        send(tmp_path, phase, inputs[phase])
    for claim in ("Two or more timeouts. The threshold was met.", "Simulate flag."):
        with pytest.raises(ValueError, match="comparison"):
            send(tmp_path, "observation", dict(inputs["observation"], comparison=claim))
    assert send(tmp_path, "observation", inputs["observation"])["comparison"] == "Record no flag."


def test_gate_overrun_carries_spent_return(tmp_path, inputs):
    root, child = tmp_path / "root", tmp_path / "child"
    send(root, "identify", inputs["identify"])
    back = dict(inputs["notice"], verdict="RETURN_TO_MAKER", disposition_reason="Clarify coverage.")
    send(root, "notice", back)
    inputs["identify"]["known_gaps"] += " Only this window."
    until(root, inputs, "gate")
    assert send(root, "gate", inputs["gate"], seconds=13)["overrun"]
    record(child, "start", None, parent=root, restart_window="batch.log:3-9")
    send(child, "identify", inputs["identify"])
    with pytest.raises(ValueError, match="exact restart"):
        send(child, "notice", back)
    back["inspected_ranges"] = ["batch.log:3-9"]
    assert send(child, "notice", back)["verdict"] == "DISMISS"


@pytest.mark.parametrize("rule", [
    "Pass if events >= 2, otherwise fail",
    "Pass at 2-8 events, fail at 0-1, uncertain on incomplete or conflicting data.",
])
def test_required_metric_is_checked_before_recording_or_revealing_e(tmp_path, inputs, rule):
    inputs["plan"]["decision_rule"] = rule
    until(tmp_path, inputs, "observation")
    # The real log has one timeout. The fixture reader calls it timeouts.
    # Two agreeing readers with the wrong key cannot freeze that mismatch.
    with pytest.raises(ValueError, match="wrong decision metric"):
        send(tmp_path, "observation", inputs["observation"])
    assert not (tmp_path / "tally1.json").exists()
    assert not (tmp_path / "F1.json").exists()
    expected = dict(measurement_status="MEASURED", observed={"events": 1},
                    denominator=8, checked_ranges=["batch18.log:1-11"])
    with pytest.raises(ValueError, match="independent recount"):
        send(tmp_path, "tally", expected)
    assert not (tmp_path / "tally1.json").exists()
    calls = []

    def reader(targets, sources, *, metric):
        calls.append(metric)
        tally = count_batch(targets, sources)
        return dict(tally, observed={metric: tally["observed"]["timeouts"]})

    originals = {"batch18.log": HERE / "batch18.log", "census.txt": HERE / "census.txt"}
    record(tmp_path, "tally", json.dumps(expected), sources=originals, recount=reader)
    assert calls == ["events"]
    f = send(tmp_path, "observation", dict(inputs["observation"], observed=expected["observed"]))
    assert f["blind_tally"] == expected and f["status"] == "VALID"
    assert not (tmp_path / "E2.json").exists()


@pytest.mark.parametrize("rule,passes", [
    ("Pass if timeouts >= 1, otherwise fail.", True),
    ("Pass if timeouts >= 1.01, otherwise fail", False),
    ("Pass at 1-8 timeouts, fail at 0-0, uncertain on incomplete or conflicting data", True),
    ("Pass at 2-8 timeouts, fail at 0-1, uncertain on incomplete or conflicting data.", False),
    ("census.txt:1 positive means YES, zero means NO, missing means UNKNOWN", True),
])
def test_logical_direction_is_derived_from_tally_on_both_attempts(tmp_path, inputs, rule, passes):
    plan = inputs["plan"]
    plan.update(decision_rule=rule, responses={"pass": "YES", "fail": "NO", "uncertain": "UNKNOWN"})
    inputs["observation"]["comparison"] = "YES" if passes else "NO"
    update = "Batch 18 had one timeout."
    inputs["reflection"]["proposed_update"] = inputs["integrate"]["bounded_update"] = update
    until(tmp_path, inputs, "reflection")
    good, bad = ("SUPPORTED_IN_SCOPE", "FALSIFIED_IN_SCOPE")
    if not passes:
        good, bad = bad, good
    for attempt in (1, 2):
        with pytest.raises(ValueError, match="logical prediction"):
            send(tmp_path, "reflection", dict(inputs["reflection"], finding=bad))
        assert not (tmp_path / f"G{attempt}.json").exists()
        g = send(tmp_path, "reflection", dict(inputs["reflection"], finding=good,
                                               basis=f"batch18.log:3, reading {attempt}"))
        assert g["finding"] == good and "comparison" not in g
        if attempt == 1:
            send(tmp_path, "integrate", RETURN)
    assert send(tmp_path, "integrate", inputs["integrate"])["recommendation_only"]


def test_logical_check_leaves_statistical_interpretation_to_review(tmp_path, inputs):
    inputs["plan"].update(under_claim={"pass": .8, "fail": .1, "uncertain": .1},
                          under_rival={"pass": .05, "fail": .85, "uncertain": .1},
                          error_limits={"false_pass": .05, "false_fail": .1})
    until(tmp_path, inputs, "reflection")
    # A probabilistic comparison is not a logical implication. H must still review G.
    g = send(tmp_path, "reflection", dict(inputs["reflection"], finding="SUPPORTED_IN_SCOPE"))
    assert g["finding"] == "SUPPORTED_IN_SCOPE"
    assert send(tmp_path, "integrate", RETURN) == RETURN


def test_existing_mismeasured_key_cannot_be_reclassified_as_invalid(tmp_path, inputs):
    inputs["plan"]["decision_rule"] = "Pass if events >= 2, otherwise fail"
    until(tmp_path, inputs, "observation")
    # Simulate a tally saved before this check was introduced.
    old = count_batch(["batch18.log:1-11"], {"batch18.log": HERE / "batch18.log"})
    (tmp_path / "tally1.json").write_text(json.dumps(old))
    with pytest.raises(ValueError, match="wrong decision metric"):
        send(tmp_path, "observation", dict(inputs["observation"], status="INVALID",
                                          comparison="Leave unclassified."))
    assert not (tmp_path / "F1.json").exists()


def test_scripted_dispatch_gives_both_readers_only_the_public_request(tmp_path, inputs, monkeypatch):
    monkeypatch.syspath_prepend(str(SCRIPT.parent))
    import channel
    until(tmp_path, inputs, "observation")
    originals = {name: (HERE / name).read_text() for name in ("batch.log", "batch18.log", "census.txt")}
    tally = count_batch(["batch18.log:1-11"], {"batch18.log": HERE / "batch18.log"})
    reads = []

    def reader(targets, raw, *, metric):
        assert set(raw) == {"batch18.log", "census.txt"}
        reads.append((targets, metric))
        return tally

    def worker(program, bundle, log, begin, on_tally, on_reply, *, timeout):
        assert set(bundle) == {"role", "originals", "targets", "metric"}
        assert set(bundle["originals"]) == {"batch18.log", "census.txt"}
        assert bundle["metric"] == "timeouts" and bundle["targets"] == tally["checked_ranges"]
        assert inputs["plan"]["decision_rule"] not in json.dumps(bundle)
        followup = on_tally(json.dumps(tally).encode())
        assert reads == [(bundle["targets"], bundle["metric"])]
        assert followup["tally"] == tally and set(followup["packets"]) == {"investigation"}
        return on_reply(json.dumps(inputs["observation"]).encode(), 1)

    monkeypatch.setattr(channel, "isolated", worker)
    f = channel.dispatch(tmp_path, {"observation": "fixture"}, originals, {"observation": list(originals)},
                         lambda _: None, recount=reader)
    assert f["blind_tally"] == tally


def test_failed_private_reader_is_not_retried(tmp_path, inputs):
    until(tmp_path, inputs, "observation")
    calls = []

    def reader(targets, sources, *, metric):
        calls.append(metric)
        raise TypeError("private count failed")

    sources = {"batch18.log": HERE / "batch18.log"}
    reading = count_batch(["batch18.log:1-11"], sources)
    with pytest.raises(TypeError, match="private count failed"):
        record(tmp_path, "tally", json.dumps(reading), sources=sources, recount=reader)
    assert calls == ["timeouts"] and not (tmp_path / "tally1.json").exists()
