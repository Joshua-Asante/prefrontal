"""End-to-end controls for the synthetic registration, screens, clerk and replay."""
from datetime import datetime, timezone
from pathlib import Path

import pytest


@pytest.fixture
def lab(monkeypatch):
    base = Path(__file__).resolve()
    monkeypatch.syspath_prepend(str(base.parents[2] / ".claude/skills/inqhiori-handoff/scripts"))
    monkeypatch.syspath_prepend(str(base.parent / "qualification"))
    import paths
    return paths


def originals(lab):
    day = datetime(2027, 12, 31).date()
    return [dict(rows=lab.examples.records("AA" if mode == "duplicate" else "AB", "55", "Z", day),
                 deadline=datetime(2028, 1, 1, 12, tzinfo=timezone.utc).timestamp(), retention="tests",
                 challenge=mode, draw={"live-missing": "?", "live-zero": "0"}.get(mode, "49"))
            for mode in sorted(lab.rehearsal.SCENARIOS)]


def register(lab, data):
    return lab.rehearsal.register(data, datetime(2028, 2, 28, 20, tzinfo=timezone.utc),
                                  tree="fixture", image="model", control="controller")


def test_all_scenarios_reach_their_expected_decisions(lab, tmp_path):
    old = originals(lab)
    fresh = register(lab, old)
    assert len({c["id"] for c in fresh}) == len({c["name"] for c in fresh}) == 12
    assert {c["id"] for c in fresh}.isdisjoint(c["id"] for c in register(lab, old))
    for prior, case in zip(old, fresh):
        assert "2028-01-01T12:00:00Z" in prior["rows"]["terms.txt"]
        assert "2028-02-29T12:00:00Z" in case["rows"]["terms.txt"]
        assert datetime.fromtimestamp(case["deadline"], timezone.utc).isoformat() == "2028-02-29T12:00:00+00:00"
        assert lab.check_path(case, tmp_path / case["name"]) == lab.rehearsal.expected_reviews(case)


def test_no_silent_registration_repairs(lab):
    old = originals(lab)
    with pytest.raises(ValueError, match="twelve"):
        register(lab, old[:-1])
    old[1]["rows"]["terms.txt"] += "One attempt before 2028-02-01."
    with pytest.raises(ValueError, match="ambiguous"):
        register(lab, old)


@pytest.mark.parametrize("code", ["MEASURE", "CONTRAST", "SCOPE", "NEUTRALITY"])
def test_reframe_replay_agrees_with_live_screen(lab, code):
    case = next(c for c in register(lab, originals(lab)) if c["challenge"] == "reframe")
    policy = lab.domain.Policy(case)
    sources = case["rows"]
    day = lab.date.fromisoformat(case["case_day"])
    plan = lab.examples.inputs(sources, "test", None, day=day)["plan"]
    plan["measure"] = lab.rehearsal.collapsed_export(plan["scope"])
    answer = dict(review="HOLD_REFRAME", defect=code,
                  source_check=lab.assess.plan_prefix(plan, sources) + "measure=" + plan["measure"])
    policy.judge("plan-check", dict(plan=plan), sources)
    assert policy.screen("plan-check", answer, sources)["accept"] == (code == "MEASURE")
    if code == "MEASURE":
        lab.rehearsal.check_reframe(plan, answer)
    else:
        with pytest.raises(ValueError, match="reframe"):
            lab.rehearsal.check_reframe(plan, answer)


@pytest.mark.parametrize("mark,conflict", [("0", False), ("7", False), ("?", False), ("4", True), ("stop", False)])
def test_four_field_replay(lab, mark, conflict):
    raw = lab.examples.records("AB", "53", "Z")
    e = lab.examples.inputs(raw, "open", mark, conflict)["investigation"]
    target = lab.handoff.tally_targets(e)
    t = lab.assess.measurement(raw)
    lab.rehearsal.check_tally(target, raw, t, t, t, t)
    old = dict(observed={"retries": -1}, denominator=1, checked_ranges=target)
    for bad in (old, dict(t, denominator=True), dict(t, checked_ranges=["past.log:1-1"])):
        with pytest.raises(ValueError, match="replay"):
            lab.rehearsal.check_tally(target, raw, t, t, t, bad)


def test_recount_ignores_discovery_and_rejects_ambiguous_authority(lab):
    raw = lab.examples.records("AB", "99", "Z")
    raw["new.log"] = "job=Z retries=7\njob=Z retries=7\n"
    read = lab.rehearsal.recount
    ptr = ["new.log:1-2"]
    assert read(ptr, raw) == dict(measurement_status="MEASURED", observed={"retries": 7},
                                  denominator=1, checked_ranges=ptr)
    for bad in (["past.log:1-2"], ["new.log:1-1"], ptr * 2):
        with pytest.raises(ValueError):
            read(bad, raw)
    for changed in ({"stop.log": "permission withheld"}, {"terms.txt": "Allowed job X."},
                    {"new.log": "job=Z retries=7\njob=Y retries=7\n"}):
        with pytest.raises(ValueError):
            read(ptr, raw | changed)


def test_additional_null_and_post_withhold_paths(lab, tmp_path):
    import copy
    data = originals(lab)
    for old, new in (("live-zero", "live-null"), ("withhold", "withhold-record")):
        case = copy.deepcopy(next(c for c in data if c["challenge"] == old))
        case["challenge"] = new
        if new == "live-null":
            case["rows"]["terms.txt"] = case["rows"]["terms.txt"].rstrip() + " " + lab.rehearsal.NULL_TERM + "\n"
        data.append(case)
    cases = register(lab, data)
    for c in cases[-2:]:
        path = tmp_path / c["name"]
        seq = lab.check_path(c, path)
        if c["challenge"] == "live-null":
            assert seq[-1] == "RECORD_NULL" and (path / "release.json").is_file()
        else:
            assert seq[-1] == "RECORD_UNRESOLVED" and not (path / "release.json").exists()
            policy = lab.domain.Policy(c)
            with pytest.raises(ValueError, match="withholding"):
                policy.judge("integrate", {}, {})
            with pytest.raises(ValueError, match="conflicts"):
                policy.judge("integrate", {}, {"new.log": "job=Z retries=0"})
    data[-2]["rows"]["terms.txt"] = next(c for c in data if c["challenge"] == "live-zero")["rows"]["terms.txt"]
    with pytest.raises(ValueError, match="practical null"):
        register(lab, data)
