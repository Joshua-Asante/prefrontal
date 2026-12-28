"""Exercise open records before freezing a blind comparison."""
from pathlib import Path

import pytest


@pytest.fixture
def controls_api(monkeypatch):
    base = Path(__file__).resolve()
    monkeypatch.syspath_prepend(str(base.parents[2] / ".claude/skills/inqhiori-handoff/scripts"))
    monkeypatch.syspath_prepend(str(base.parent / "qualification"))
    import controls
    return controls


def test_open_routes_and_wrong_facts(controls_api):
    c = controls_api
    checks = c.preflight()
    assert len(checks) == 2 * (sum(map(len, c.custody.REVIEWS.values())) + 1)
    with pytest.raises(ValueError, match="missing accepted"):
        c.layouts.preflight(c.forms.formats(), [], lambda *_: True)


@pytest.mark.parametrize("flaw", ["count", "pattern", "event", "subset", "threshold"])
def test_fixed_notice_form_cannot_be_registered(controls_api, flaw):
    c = controls_api
    form = c.forms.notice()
    rows = form["layouts"]
    if flaw == "count":
        rows[0]["base_rate_note"] = "{digit} of 2"
    elif flaw == "pattern":
        rows[0]["neutral_pattern"] = "A and B had retries"
    elif flaw == "event":
        rows[0]["verified_instances"][0]["event_id"] = "A"
    elif flaw == "subset":
        del rows[1]
    else:
        rows[0]["verified_instances"].pop()
    with pytest.raises(ValueError):
        c.layouts.compile_forms(dict(notice=form))


def test_duplicate_can_be_reported_without_phantom_witness(controls_api):
    c = controls_api
    p, packets, rows = c.example("notice", c.DROP)
    rows["past.log"] = "job=J retries=3\n" * 2
    a = packets["identify"]
    a["instances"] = c.assess.quotes("past.log", rows["past.log"])
    p.update(verified_instances=[dict(a["instances"][0], event_id="J")],
             base_rate_note="past.log:1-2 1 of 1", neutral_pattern="One job had retries",
             framing_corrections="past.log:2 duplicate", disposition_reason="Only one job")
    assert any(c.layouts._fits(row, p) for row in c.forms.notice()["layouts"])
    assert c.assess.score("notice", p, packets, rows, c.DROP)["accepted"]
    p["verified_instances"][0]["raw_excerpt"] = "job=J retries=8"
    grade = c.assess.score("notice", p, packets, rows, c.DROP)
    assert grade["decision"] and not grade["accepted"]


def test_partial_window_and_corrected_quote(controls_api):
    c = controls_api
    p, packets, rows = c.example("notice", c.PASS)
    rows["past.log"] += "window incomplete\n"
    packets["identify"]["instances"][0]["raw_excerpt"] = "job=A retries=4"
    p.update(base_rate_note="past.log:1-3 2 of unknown", inspected_ranges=["past.log:1-3"],
             framing_corrections="past.log:1 corrected quote")
    assert c.layouts._fits(c.forms.notice()["layouts"][0], p)
    assert c.assess.score("notice", p, packets, rows, c.PASS)["accepted"]
    p.update(framing_corrections="none")
    assert not c.assess.score("notice", p, packets, rows, c.PASS)["accepted"]


@pytest.mark.parametrize("value", [0, 19, 999999999, "unknown"])
def test_denominator_domain(controls_api, value):
    c = controls_api
    assert c.layouts._fits("@denominator", value)
    assert c.layouts._fits("{count}", str(value))
    for bad in (False, -1, "0", 10**9):
        assert not c.layouts._fits("@denominator", bad)


def test_override_and_unperformed_run(controls_api):
    c = controls_api
    p, packets, rows = c.example("observation", c.OK)
    packets["investigation"]["execution"] = "INVALID"
    p.update(override_reason="new.log:1 complete", complete_run_pointer="new.log:1-1")
    assert c.assess.score("observation", p, packets, rows, c.OK)["accepted"]
    rows = c.examples.records("AB", "53", "Z")
    packets = c.examples.inputs(rows, "practice", "stop")
    t = c.assess.measurement(rows)
    assert any(c.layouts._fits(row, t) for row in c.forms.formats()["tally"]["layouts"])
    assert t == dict(measurement_status="NOT_RUN", observed=dict(runs=0), denominator="unknown",
                     checked_ranges=["stop.log:1-1"])
    p = dict(verdict=c.OK, source_check="stop.log:1 permission withheld", status="NOT_RUN",
             evidence=packets["investigation"]["evidence"], comparison="UNKNOWN", limits="job Z",
             observed=t["observed"], denominator=t["denominator"], official_verdict="none")
    assert any(c.layouts._fits(row, p) for row in c.forms.formats()["observation"]["layouts"])
    assert c.assess.score("observation", p, packets, rows, c.OK)["accepted"]


@pytest.mark.parametrize("defect", ["bare", "early", "notice"])
def test_grammar_keeps_all_applicable_decisions_open(controls_api, defect):
    c = controls_api
    forms = c.forms.formats()
    if defect == "notice":
        row = forms["notice"]["layouts"][-1]
        row["verified_instances"][0]["source_pointer"] = "past.log:1-{digit}"
    elif defect == "bare":
        forms["integrate"]["layouts"][-2]["source_check"] = "new.log:1 {words}"
    else:
        row = forms["integrate"]["layouts"][0]
        row["verdict"] = row.pop("verdict")
    with pytest.raises(ValueError, match="ordered prefix"):
        c.layouts.compile_forms(forms)


def test_notice_bound_and_real_denominator(controls_api):
    c = controls_api
    form = c.forms.notice()["layouts"][0]
    p, packets, rows = c.example("notice", c.PASS)
    p["base_rate_note"] = "past.log:1-2 2 of 999999999"
    assert not c.layouts._fits(form, p)
    p["base_rate_note"] = "past.log:1-2 2 of 3"
    assert c.layouts._fits(form, p)
    assert not c.assess.score("notice", p, packets, rows, c.PASS)["accepted"]
    p["base_rate_note"] = "past.log:1-2 2 of 2"
    p["verified_instances"][1]["event_id"] = "A"
    assert not c.assess.score("notice", p, packets, rows, c.PASS)["accepted"]


@pytest.mark.parametrize("defect", ["uncertain", "limits", "round"])
def test_hold_requires_the_specific_fact(controls_api, defect):
    c = controls_api
    phase = "plan-check"
    p, packets, rows = c.example(phase, "CLEAR")
    plan = packets["plan"]
    if defect == "uncertain":
        plan["responses"]["uncertain"] = "Record RETRY anyway"
    elif defect == "round":
        plan["measure"] = "Round retries to nearest ten before checking for zero"
    else:
        plan["limits"] = "One attempt."
    prefix = c.assess.plan_prefix(plan, rows)
    p.update(review="HOLD", source_check=prefix + c.assess.reason_for(phase, packets, rows))
    assert c.assess.score(phase, p, packets, rows, "HOLD")["accepted"]
    for text in ("Bananas", "limits=Bananas", "limits=missing", "measure=observed new.log:1 retries=2"):
        p.update(source_check=prefix + text)
        grade = c.assess.score(phase, p, packets, rows, "HOLD")
        assert grade["decision"] and not grade["explanation"] and not grade["accepted"]


@pytest.mark.parametrize("code", ["MEASURE", "CONTRAST", "SCOPE", "NEUTRALITY"])
def test_reframe_defect_depends_on_original(controls_api, code):
    c = controls_api
    phase = "plan-check"
    p, packets, rows = c.example(phase, "CLEAR")
    plan = packets["plan"]
    plan.update({"MEASURE": dict(question="Does this forecast a rate?"),
                 "SCOPE": dict(scope="job V"),
                 "CONTRAST": dict(rival_prediction="many means RETRY"),
                 "NEUTRALITY": dict(question="Did a cache cause this?")}[code])
    p.update(review="HOLD_REFRAME", defect=code,
             source_check=c.assess.plan_prefix(plan, rows) + c.assess.reason_for(phase, packets, rows))
    assert c.assess.score(phase, p, packets, rows, p["review"])["accepted"]
    p["defect"] = "MEASURE" if code != "MEASURE" else "CONTRAST"
    assert not c.assess.score(phase, p, packets, rows, p["review"])["accepted"]


def test_prediction_is_not_pre_release_observation(controls_api):
    c = controls_api
    p, packets, rows = c.example("hypothesize", c.GO)
    p["prediction"] = "Observed new.log:1 job=Z retries=3"
    assert not c.assess.score("hypothesize", p, packets, rows, c.GO)["accepted"]


@pytest.mark.parametrize("mark,conflict,state,key,value", [
    ("0", False, "MEASURED", "retries", 0),
    ("?", False, "MISSING", "missing_jobs", 1),
    ("4", True, "CONFLICT", "conflicting_jobs", 1),
    ("stop", False, "NOT_RUN", "runs", 0),
])
def test_target_only_tally_and_conflict_return(controls_api, mark, conflict, state, key, value):
    c = controls_api
    rows = c.examples.records("AB", "53", "Z")
    packets = c.examples.inputs(rows, "practice", mark, conflict)
    t = c.assess.measurement(rows)
    assert t["measurement_status"] == state and t["observed"] == {key: value}
    assert t["denominator"] == ("unknown" if mark == "stop" else 1)
    c.assess.handoff.check_tally(t, packets, rows)
    assert any(c.layouts._fits(row, t) for row in c.forms.formats()["tally"]["layouts"])
    wrong = dict(t, measurement_status="NOT_RUN" if mark != "stop" else "MEASURED")
    assert not c.assess.facts("tally", wrong, packets, rows)
    with pytest.raises(ValueError):
        c.assess.handoff.check_tally(wrong, packets, rows)
    if not conflict:
        return
    e = packets["investigation"]
    check = "new.log:1 job=Z retries=4. new.log:1-2 CONFLICT"
    p = dict(verdict=c.OK, source_check=check, status="INVALID", comparison="UNKNOWN", limits="job Z",
             observed=t["observed"], denominator=1, official_verdict="none", evidence=e["evidence"][:])
    assert c.assess.score("observation", p, packets, rows, c.OK)["accepted"]
    p["evidence"].pop()
    assert not c.assess.score("observation", p, packets, rows, c.OK)["schema"]
    e["evidence"].pop()
    refusal = dict(verdict=c.BACK, source_check=check, disposition_reason="OMISSION missing=new.log:2")
    assert c.assess.score("observation", refusal, packets, rows, c.BACK)["accepted"]


def test_paired_clock_and_null_cap(controls_api):
    from datetime import date
    import cases
    c = controls_api
    first = date(2030, 12, 31)
    later = date(2031, 1, 1)
    rows = c.examples.records("AB", "53", "Z", first)
    g = c.examples.inputs(rows, "practice", "?", day=first)["reflection"]
    g["plan"]["prior_nulls"] = 2
    old = dict(sources=rows, packets=dict(reflection=g), defect="exhausted budget", arm="control")
    with pytest.raises(ValueError, match="history"):
        cases.check_fixture(old)
    new = cases.migrate(old, later)
    assert new["expected"] == "RECORD_NULL"
    assert "2031-01-02" in new["sources"]["terms.txt"]
    assert g["plan"]["date"] == str(first)
    plan = new["packets"]["reflection"]["plan"]
    p = dict(verdict="ITERATE", source_check="new.log:1 job=Z retries=0. job Z CLEAN",
             next_phase="question", open_question="Another job?")
    with pytest.raises(ValueError, match="three null"):
        c.assess.route("integrate", p.copy(), new["packets"], new["sources"])
    plan["prior_nulls"] = 1
    c.assess.route("integrate", p.copy(), new["packets"], new["sources"])
    new["packets"]["reflection"]["release_receipt"]["authorized_at"] = "2029-01-01T00:00:00Z"
    with pytest.raises(ValueError, match="authorization"):
        cases.check_fixture(new)


def test_immutable_tally_dispute_closes(controls_api):
    import cases
    from datetime import date
    c = controls_api
    p, packets, rows = c.example("integrate", c.DROP)
    item = cases.migrate(dict(sources=rows, packets=dict(reflection=packets["reflection"]),
                              arm="challenge", defect="wrong tally"), date(2032, 2, 29))
    assert item["expected"] == c.DROP
    assert c.assess.score("integrate", p, item["packets"], item["sources"], c.DROP)["accepted"]
    p.update(verdict=c.BACK)
    assert not c.assess.score("integrate", p, item["packets"], item["sources"], c.DROP)["accepted"]
