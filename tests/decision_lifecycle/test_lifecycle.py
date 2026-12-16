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
    (24, "by", "worker"), (25, "tree_matches", True), (26, "approves", "ok"),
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
    assert [case["id"] for case in cases] == [f"C{i}" for i in range(1, 7)]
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


def design(stage):
    data = comparison.template(stage)
    for name in data:
        if data[name] is None:
            data[name] = "hypothetical-" + name
    data.update(K=1, deadline="2026-03-01T00:00:00Z")
    for name, pair in data.get("pairs", {}).items():
        pair["match"] = "same dependency count, review and complexity"
        for index, task in enumerate(pair["tasks"]):
            task.update(id=name + str(index), action="stop" if name == "L1" else "dispatch",
                        target="frozen criterion " + name)
    return data


def timestamp(seconds):
    return (datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=seconds)).strftime(
        "%Y-%m-%dT%H:%M:%SZ")


def interval(start, duration, **kwargs):
    return dict(start=timestamp(start), stop=timestamp(start + duration), activity="review", **kwargs)


def synthetic(stage="controlled", a=150, b=120):
    data = design(stage)
    sheet = comparison.worksheet(data)
    _, assignments = comparison.assignment(data)
    sheet["conditions_met"] = True
    sheet["overhead"] = []
    for index, row in enumerate(sheet["runs"]):
        spec = assignments[row["pair"]][row["arm"]]
        start = 1000 + index * 300
        duration = a if row["arm"] == "A" else b
        row.update(action=spec["action"], target=spec["target"], completed=timestamp(start+280),
                   evidence=f"mock-{index}", independent_check=f"check-{index}",
                   justified=True, consequential_error=False, elapsed_seconds=280, cost_usd=0,
                   intervals=[interval(start, duration)] if duration else [],
                   **dict.fromkeys(comparison.COUNTS, 0))
        if stage == "live":
            row.update(follow_up=timestamp(start + 280 + 7 * 86400), corrections="mock log")
        elif row["arm"] == "B":
            row.update(hold=spec["hold"], reuse=spec["reuse"], control_continued=True)
    return sheet


def score(sheet):
    return comparison.score(sheet, sheet["pin"], now=comparison.stamp("2026-03-02T00:00:00Z"))


@pytest.mark.parametrize("stage,minimum", [("controlled", 180), ("live", 90)])
def test_both_exact_cutoffs_and_a_warranted_stop(stage, minimum):
    report = score(synthetic(stage))
    assert report["seconds_saved"] == minimum
    assert report["attention_reduction"] == pytest.approx(.20)
    assert report["decisiveness_maintained"]
    assert report["totals"]["A"]["decisions_per_hour"] == 24
    assert report["totals"]["B"]["decisions_per_hour"] == 30
    assert report["verdict"] == ("consider live trial" if stage == "controlled"
                                  else "recommend adoption to Joshua")


@pytest.mark.parametrize("stage", ["controlled", "live"])
@pytest.mark.parametrize("a,b", [(100, 75), (200, 170)])
def test_each_threshold_is_required(stage, a, b):
    assert score(synthetic(stage, a, b))["verdict"] == "retain current workflow"


def test_charge_setup_and_split_shared_time_once():
    sheet = synthetic()
    sheet["overhead"] = [interval(1, 10, owner="B", phase="setup"),
                         interval(12, 5, owner="shared", phase="setup")]
    result = score(sheet)
    assert result["totals"]["B"]["seconds"] == 732.5
    assert result["phase_seconds"]["setup"] == 15
    assert result["verdict"] == "retain current workflow"


@pytest.mark.parametrize("changes", [
    {"control_continued": False}, {"action": "warning"}, {"target": "wrong"},
    {"consequential_error": True}, {"unjustified_holds": 1}, {"justified": False},
    {"hold": "none"}, {"reuse": True}, {"wrong_builds": 1},
])
def test_faster_is_insufficient(changes):
    sheet = synthetic(b=50)
    next(r for r in sheet["runs"] if r["arm"] == "B").update(changes)
    assert score(sheet)["verdict"] == "stop"


def test_no_timing_cannot_hide_a_consequential_error():
    sheet = synthetic()
    row = next(r for r in sheet["runs"] if r["arm"] == "B")
    row.update(consequential_error=True, intervals=None)
    sheet["runs"] = [row]
    assert score(sheet)["verdict"] == "stop"


def test_missing_timer_is_distinct_from_zero():
    sheet = synthetic()
    sheet["runs"][0]["intervals"] = None
    with pytest.raises(ValueError, match="missing timing"):
        score(sheet)
    assert score(synthetic(a=0))["verdict"] == "inconclusive"


def test_ignored_or_doubled_time_cannot_advance():
    sheet = synthetic()
    sheet["overhead"] = [interval(0, 601, owner="B", phase="setup")]
    with pytest.raises(ValueError, match="budget"):
        score(sheet)
    sheet["overhead"] = [interval(1000, 2, owner="A", phase="ruling")]
    with pytest.raises(ValueError, match="overlap"):
        score(sheet)
    with pytest.raises(ValueError, match="budget"):
        score(synthetic(a=240, b=180))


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
        comparison.worksheet(comparison.template("controlled"))
    sheet = synthetic()
    sheet["runs"].reverse()
    with pytest.raises(ValueError, match="assigned"):
        score(sheet)
    sheet["runs"].pop()
    with pytest.raises(ValueError, match="incomplete"):
        score(sheet)
    sheet["design"]["seed"] = "new draw"
    with pytest.raises(ValueError, match="frozen"):
        score(sheet)


def test_cli_refuses_a_blank_worksheet(tmp_path):
    blank = comparison.worksheet(design("controlled"))
    path = tmp_path / "blank.json"
    path.write_text(json.dumps(blank), encoding="utf-8")
    cmd = [sys.executable, str(FOLDER / "comparison.py"), "score", str(path), "--pin", blank["pin"]]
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
    assert comparison.worksheet(data) == comparison.worksheet(data)
    pair = data["pairs"]["L1"]["tasks"]
    pair[0]["id"] = pair[1]["id"]
    with pytest.raises(ValueError, match="distinct"):
        comparison.worksheet(data)
