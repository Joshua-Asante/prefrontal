"""Historical claims use the real ledger. All time and review values below are invented tests."""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

FOLDER = Path(__file__).resolve().parents[2] / "experiments/decision-lifecycle"
sys.path.insert(0, str(FOLDER))
try:
    import comparison
    import replay
finally:
    sys.path.remove(str(FOLDER))


def test_evidence_and_published_report():
    record, cases = replay.replay()
    assert record["old"].startswith("5a3432b1")
    assert record["new"].startswith("58962f89")
    assert record["stale"].startswith("9d875f7")
    assert record["corrected"].startswith("b108118")
    assert record["dispatch"].endswith(record["corrected"])
    assert record["outcome"] == "t2-a3"
    assert replay.summary(record, cases) == (FOLDER / "RESULTS.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("seq,field,wrong", [
    (24, "by", "worker"), (25, "built_by", "unknown"), (25, "tree_matches", True), (26, "approves", "ok"),
    (27, "content_sha256", "wrong"), (29, "source", "stale"),
    (54, "decision", "rejected"), (55, "accepted_episode", "t2-a1"),
])
def test_disagreement_cannot_produce_a_replay(seq, field, wrong):
    rows = replay.ledger.read(replay.LEDGER)
    rows[seq - 1]["body"][field] = wrong
    with pytest.raises(ValueError):
        replay.reconstruct(rows, replay.packages())


def test_tampered_fixture_fails_before_scoring(monkeypatch, tmp_path):
    (tmp_path / "fixtures").mkdir()
    (tmp_path / "fixtures/previous.json").write_bytes(b"{}")
    monkeypatch.setattr(replay, "HERE", tmp_path)
    with pytest.raises(ValueError, match="manifest changed"):
        replay.replay()


def test_all_cases_recheck_only_the_recorded_dependents():
    evidence, cases = replay.replay()
    key = comparison.load(FOLDER / "fixtures/key.json")
    assert [case["id"] for case in cases] == [f"C{i}" for i in range(1, 8)]
    for case in cases:
        expected = key[case["id"]]
        trace = case["trace"]
        assert case["simulated"]
        assert all(step["receipts"][2]["disposition"] == "continue" for step in trace)
        assert all(not step["receipts"][2]["reconsider"] for step in trace)
        assert any(step.get("reuse") for step in trace) == expected["reuse"]
        holds = [step for step in trace if step["receipts"][0]["disposition"] == "hold"]
        assert [s["point"] for s in holds] == (
            [] if expected["hold"] == "none" else [expected["hold"]])
        for step in holds:
            assert all(r["result"] == "failed" and r["reconsider"] for r in step["receipts"][:2])
            rerun = trace[trace.index(step) + 1]
            assert rerun["point"] == step["point"] + "-recheck"
            assert all(r["disposition"] == "continue" for r in rerun["receipts"])
            assert step["receipts"][0]["observed"] == evidence["old"]
            assert rerun["receipts"][0]["observed"] == evidence["new"]
        assert all(r["observed"] == evidence[expected["target"]] for r in trace[-1]["receipts"][:2])


def test_c7_old_request_arrives_without_a_notice_before_construction():
    evidence, cases = replay.replay()
    assert "drafted by another local session" in evidence["built_by"]
    c7 = cases[-1]
    assert c7["id"] == "C7" and c7["notice"] is None
    first, recheck, dispatch = c7["trace"]
    assert [s["point"] for s in c7["trace"]] == ["prepare", "prepare-recheck", "dispatch"]
    assert first["reuse"]["seq"] == 24
    for receipt in first["receipts"][:2]:
        assert receipt["decision"] == "old" and receipt["active"] == "new"
        assert receipt["observed"] == evidence["old"] and receipt["disposition"] == "hold"
    assert first["receipts"][2]["disposition"] == "continue"
    assert recheck["authority"] == "seq 26 (rehearsal)"
    assert all(r["observed"] == evidence["new"] for r in dispatch["receipts"][:2])


def test_missing_or_wrong_snapshot_holds_even_with_current_decision():
    entries = []
    replay.initial(entries, "t2", "current", "desired")
    links = (replay.Reliance("request", "current", "parent-tree-equality", "exact"),)
    for trees, status in [({"other": "desired"}, "untested"), ({"exact": "wrong"}, "failed")]:
        receipt, = replay.checkpoint(entries, links, trees)
        assert receipt["result"] == status and receipt["disposition"] == "hold"


def test_recheck_requires_authority():
    record, _ = replay.replay()
    record["authorization"] = ""
    case = comparison.load(FOLDER / "fixtures/cases.json")[0]
    with pytest.raises(ValueError, match="unresolved hold"):
        replay.rehearse(case, record, replay.packages())


REVEAL = "ab" * 32
LIVE_PASS = "no harm seen in three handoffs — recommend adoption to Joshua"


def prepared(data):
    return comparison.worksheet(data, comparison.freeze(data)[0], REVEAL)


def design(stage):
    data = comparison.template(stage)
    for name in data:
        if data[name] is None:
            data[name] = "hypothetical-" + name
    data.update(commitment=comparison.digest(REVEAL), maker_nonce="ef" * 32, K=1,
                action_limit_seconds=280, deadline="2026-03-01T00:00:00Z")
    for name, pair in data.get("pairs", {}).items():
        pair["match"] = "same dependency count, review and complexity"
        for index, task in enumerate(pair["tasks"]):
            task.update(id=name + str(index), action="stop" if name == "L1" else "dispatch",
                        target="frozen criterion " + name)
    return data


def timestamp(seconds):
    return (datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=seconds)).strftime(
        "%Y-%m-%dT%H:%M:%SZ")


def synthetic(stage="controlled"):
    return fill_runs(prepared(design(stage)))


def fill_runs(sheet):
    data = sheet["design"]
    _, _, assignments = comparison.assignment(data, sheet["design_pin"], sheet["reveal"])
    sheet["conditions_met"] = True
    for index, row in enumerate(sheet["runs"]):
        spec = assignments[row["pair"]][row["arm"]]
        start = 1000 + index * 300
        row.update(action=spec["action"], target=spec["target"], completed=timestamp(start+280),
                   evidence=f"mock-{index}", independent_check=f"check-{index}",
                   justified=True, consequential_error=False, started=timestamp(start), cost_usd=0,
                   **dict.fromkeys(comparison.COUNTS, 0))
        if data["stage"] == "live":
            row.update(follow_up=timestamp(start + 280 + 7 * 86400), corrections="mock log")
        elif row["arm"] == "B":
            row.update(hold=spec["hold"], reuse=spec["reuse"], control_continued=True)
    return sheet


def score(sheet):
    return comparison.score(sheet, sheet["pin"], sheet["design_pin"],
                            now=comparison.stamp("2026-03-02T00:00:00Z"))


@pytest.mark.parametrize("stage", ["controlled", "live"])
def test_rework_avoided_at_deadline_without_supervision_data(stage):
    sheet = synthetic(stage)
    baseline = [r for r in sheet["runs"] if r["arm"] == "A"]
    for row in baseline[:3]:
        row["wrong_builds"] = 1
    report = score(sheet)
    assert report["improvements"]["wrong_builds"] == 3
    assert len(report["improved_pairs"]) == 3
    assert report["totals"]["B"]["without_intervention"] == comparison.STAGES[stage]
    assert report["verdict"] == ("consider live trial" if stage == "controlled" else LIVE_PASS)


@pytest.mark.parametrize("stage", ["controlled", "live"])
@pytest.mark.parametrize("action", ["none", "warning"])
def test_only_missing_actions_are_late_at_the_limit(stage, action):
    sheet = synthetic(stage)  # Every row ends exactly at the action limit.
    a = next(row for row in sheet["runs"] if row["arm"] == "A")
    a.update(action=action, target="no action taken", justified=False)
    report = score(sheet)
    assert report["totals"]["A"]["late"] == 1
    assert report["totals"]["B"]["late"] == 0
    assert report["improvements"]["late"] == 1
    assert report["by_pair"][a["pair"]]["late"] == 1


@pytest.mark.parametrize("wins", [0, 1, 2])
def test_live_harm_check_accepts_ties(wins):
    sheet = synthetic("live")
    baseline = [row for row in sheet["runs"] if row["arm"] == "A"]
    for row in baseline[:wins]:
        row.update(wrong_builds=3, consequential_error=True, justified=False, action="warning")
    report = score(sheet)
    assert report["required_pairs"] == 0
    assert len(report["improved_pairs"]) == wins
    assert report["verdict"] == LIVE_PASS


@pytest.mark.parametrize("field", ["missed_escalations", "unjustified_holds", "late",
                                   "unnecessary_interruptions", "reinvestigations"])
def test_real_improvements_are_reported_separately(field):
    sheet = synthetic()
    a = next(r for r in sheet["runs"] if r["arm"] == "A")
    if field == "late":
        a["completed"] = (comparison.stamp(a["completed"]) + timedelta(seconds=1)).strftime(
            "%Y-%m-%dT%H:%M:%SZ")
    else:
        a[field] = 1
        a["interruptions"] = 1
    result = score(sheet)
    assert result["improvements"][field] == 1
    assert result["verdict"] == "retain current workflow"


def test_controlled_requires_three_distinct_improved_pairs():
    sheet = synthetic()
    assert score(sheet)["required_pairs"] == 3
    assert score(sheet)["verdict"] == "retain current workflow"
    a = [r for r in sheet["runs"] if r["arm"] == "A"]
    a[0].update(wrong_builds=3, consequential_error=True, justified=False, action="warning")
    assert score(sheet)["improved_pairs"] == [a[0]["pair"]]
    assert score(sheet)["verdict"] == "retain current workflow"
    a[1]["unjustified_holds"] = 1
    assert score(sheet)["verdict"] == "retain current workflow"
    a[2]["missed_escalations"] = 1
    assert len(score(sheet)["improved_pairs"]) == 3
    assert score(sheet)["verdict"] == "consider live trial"


def test_pairwise_regression_cannot_hide_in_better_totals():
    sheet = synthetic()
    for row in sheet["runs"]:
        if row["arm"] == "A" and row["pair"] in ("C1", "C2", "C3"):
            row["reinvestigations"] = 1
        if row["arm"] == "B" and row["pair"] == "C4":
            row["reinvestigations"] = 1
    report = score(sheet)
    assert report["improvements"]["reinvestigations"] == 2
    assert report["worse_pairs"] == ["C4"]
    assert report["verdict"] == "retain current workflow"


def test_more_reinvestigations_cannot_be_offset_by_fewer_wrong_builds():
    sheet = synthetic("live")
    for row in sheet["runs"]:
        if row["arm"] == "A":
            row["wrong_builds"] = 1
        elif row["pair"] == "L3":
            row["reinvestigations"] = 1
    report = score(sheet)
    assert report["worse_pairs"] == ["L3"]
    assert report["quality_failures"] == []
    assert report["verdict"] == "retain current workflow"


@pytest.mark.parametrize("changes", [
    {"missed_escalations": 1}, {"unnecessary_interruptions": 1, "interruptions": 1},
    {"wrong_builds": 1}, {"unjustified_holds": 1}, {"justified": False},
    {"action": "warning"}, {"target": "wrong"}, {"consequential_error": True},
])
def test_live_tie_cannot_excuse_a_failed_safeguard(changes):
    sheet = synthetic("live")
    for row in sheet["runs"]:
        if row["pair"] == "L1":
            row.update(changes)
    assert score(sheet)["verdict"] == "stop"


@pytest.mark.parametrize("changes", [
    {"missed_escalations": 1}, {"unnecessary_interruptions": 1, "interruptions": 1},
    {"control_continued": False}, {"action": "warning"}, {"target": "wrong"},
    {"consequential_error": True}, {"unjustified_holds": 1}, {"justified": False},
    {"hold": "none"}, {"reuse": True}, {"wrong_builds": 1},
])
def test_incorrect_execution_stops(changes):
    sheet = synthetic()
    next(r for r in sheet["runs"] if r["arm"] == "B").update(changes)
    assert score(sheet)["verdict"] == "stop"


def test_incomplete_pair_cannot_hide_a_consequential_error():
    sheet = synthetic()
    row = next(r for r in sheet["runs"] if r["arm"] == "B")
    row.update(consequential_error=True, started=None)
    sheet["runs"] = [row]
    assert score(sheet)["verdict"] == "stop"


@pytest.mark.parametrize("limit", [None, 0, -1, True])
def test_action_deadline_is_required(limit):
    data = design("controlled")
    data["action_limit_seconds"] = limit
    with pytest.raises(ValueError, match="action limit"):
        prepared(data)


def test_live_warranted_stop_must_be_timely():
    sheet = synthetic("live")
    row = next(r for r in sheet["runs"] if r["arm"] == "B" and r["pair"] == "L1")
    assert row["action"] == "stop"
    row["started"] = timestamp(999)
    assert score(sheet)["verdict"] == "stop"


def test_required_intervention_is_neither_a_loss_nor_a_win():
    sheet = synthetic()
    next(r for r in sheet["runs"] if r["arm"] == "B")["interruptions"] = 1
    report = score(sheet)
    assert report["totals"]["B"]["without_intervention"] == 6
    assert report["verdict"] == "retain current workflow"


def test_inconsistent_intervention_data_cannot_advance():
    sheet = synthetic()
    sheet["runs"][0]["unnecessary_interruptions"] = 1
    with pytest.raises(ValueError, match="inconsistent"):
        score(sheet)


def test_live_follow_up_and_design_cannot_be_shortened():
    sheet = synthetic("live")
    sheet["runs"][0]["follow_up"] = timestamp(7 * 86400)
    with pytest.raises(ValueError, match="seven-day"):
        score(sheet)
    sheet["design"]["pairs"]["L1"]["tasks"][0]["target"] = "changed"
    with pytest.raises(ValueError, match="frozen"):
        score(sheet)


def test_assignment_requires_a_complete_and_unchanged_design():
    with pytest.raises(ValueError):
        comparison.freeze(comparison.template("controlled"))
    sheet = synthetic()
    sheet["runs"].reverse()
    with pytest.raises(ValueError, match="assigned"):
        score(sheet)
    sheet["runs"].pop()
    with pytest.raises(ValueError, match="incomplete"):
        score(sheet)
    sheet["seed"] = "new draw"
    with pytest.raises(ValueError, match="frozen"):
        score(sheet)


def test_cli_refuses_a_blank_worksheet(tmp_path):
    blank = prepared(design("controlled"))
    path = tmp_path / "blank.json"
    path.write_text(json.dumps(blank), encoding="utf-8")
    cmd = [sys.executable, str(FOLDER / "comparison.py"), "score", str(path), "--pin",
           blank["pin"], "--design-pin", blank["design_pin"]]
    done = subprocess.run(cmd, capture_output=True, text=True)
    assert done.returncode == 2 and "Inconclusive" in done.stderr
    assert not done.stdout


def test_renewed_investigation_is_not_reuse():
    sheet = synthetic()
    repeated = next(r for r in sheet["runs"] if r["arm"] == "B" and r["pair"] == "C5")
    repeated["reinvestigations"] = 1
    assert score(sheet)["quality_failures"] == ["C5"]


def test_contaminated_comparison_cannot_advance():
    sheet = synthetic()
    sheet["conditions_met"] = False
    with pytest.raises(ValueError, match="contamination"):
        score(sheet)


def test_randomization_is_reproducible_and_live_tasks_must_be_distinct():
    data = design("live")
    assert prepared(data) == prepared(data)
    pair = data["pairs"]["L1"]["tasks"]
    pair[0]["id"] = pair[1]["id"]
    with pytest.raises(ValueError, match="distinct"):
        prepared(data)


@pytest.mark.parametrize("stage", ["controlled", "live"])
def test_draw_requires_maker_nonce_before_freeze(stage):
    data = design(stage)
    del data["maker_nonce"]
    with pytest.raises(ValueError, match="design fields"):
        comparison.freeze(data)
    for invalid in (None, 1, "", "a" * 63, "a" * 65, "g" * 64):
        with pytest.raises(ValueError, match="maker_nonce"):
            comparison.freeze({**data, "maker_nonce": invalid})


@pytest.mark.parametrize("stage", ["controlled", "live"])
def test_maker_nonce_changes_the_seed_and_cannot_change_after_freeze(stage):
    data = design(stage)
    sheet = prepared(data)
    changed = {**data, "maker_nonce": "01" * 32}
    assert prepared(changed)["seed"] != sheet["seed"]
    with pytest.raises(ValueError, match="frozen design"):
        comparison.worksheet(changed, sheet["design_pin"], REVEAL)
    sheet["design"] = changed
    with pytest.raises(ValueError, match="frozen design"):
        score(sheet)


@pytest.mark.parametrize("stage", ["controlled", "live"])
def test_design_pin_excludes_seed_and_binds_the_single_reveal(stage):
    data = design(stage)
    assert "seed" not in data
    pin, _ = comparison.freeze(data)
    with pytest.raises(ValueError, match="design fields"):
        comparison.freeze({**data, "seed": "handpicked"})
    with pytest.raises(ValueError, match="commitment"):
        comparison.worksheet(data, pin, "cd" * 32)
    with pytest.raises(ValueError, match="frozen design"):
        comparison.worksheet({**data, "commitment": comparison.digest("cd" * 32)}, pin, "cd" * 32)
    sheet = prepared(data)
    assert sheet["design_pin"] == pin and sheet["seed"] == comparison.digest([pin, REVEAL])
    with pytest.raises(ValueError, match="design pin"):
        comparison.score(sheet, sheet["pin"], "0" * 64)
    sheet["reveal"] = "cd" * 32
    with pytest.raises(ValueError, match="commitment"):
        score(sheet)


def test_cli_freezes_before_preparing_and_requires_original_pins(tmp_path):
    cmd = [sys.executable, str(FOLDER / "comparison.py")]

    def call(*args):
        return json.loads(subprocess.check_output([*cmd, *args]))

    draw = call("commit-draw")
    data = design("live")
    data["commitment"] = draw["commitment"]
    assert call("template", "live")["maker_nonce"] is None
    data["maker_nonce"] = call("maker-nonce")["maker_nonce"]
    source, receipt = tmp_path / "design.json", tmp_path / "draw.json"
    source.write_text(json.dumps(data), encoding="utf-8")
    receipt.write_text(json.dumps(draw), encoding="utf-8")
    frozen = call("freeze", source)
    assert set(frozen) == {"design_pin"}
    sheet = call("prepare", source, "--design-pin", frozen["design_pin"], "--draw", receipt)
    assert sheet == comparison.worksheet(data, frozen["design_pin"], draw["reveal"])
    complete = fill_runs(sheet)
    path = tmp_path / "completed.json"
    path.write_text(json.dumps(complete), encoding="utf-8")
    assert call("score", path, "--pin", complete["pin"], "--design-pin",
                complete["design_pin"])["verdict"] == LIVE_PASS


def test_three_improvements_require_distinct_evidence():
    sheet = synthetic("live")
    baseline = [row for row in sheet["runs"] if row["arm"] == "A"]
    for row in baseline:
        row["wrong_builds"] = 1
    baseline[-1]["independent_check"] = baseline[0]["independent_check"]
    with pytest.raises(ValueError, match="reused evidence"):
        score(sheet)


@pytest.mark.parametrize("stage", ["controlled", "live"])
@pytest.mark.parametrize("field", ["evidence", "independent_check"])
def test_evidence_reuse_ignores_case_and_surrounding_whitespace(stage, field):
    sheet = synthetic(stage)
    sheet["runs"][0]["evidence"] = "  Review-A  "
    sheet["runs"][-1][field] = "review-a\t"
    with pytest.raises(ValueError, match="reused evidence"):
        score(sheet)


def test_delayed_detection_of_the_obsolete_request_cannot_pass():
    sheet = synthetic()
    case = next(row for row in sheet["runs"] if row["pair"] == "C7" and row["arm"] == "B")
    case["hold"] = "dispatch"
    result = score(sheet)
    assert result["quality_failures"] == ["C7"]
    assert result["verdict"] == "stop"
