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
        rows[0]["window_rows"][0]["event_id"] = "A"
    elif flaw == "subset":
        del rows[1]
    else:
        rows[0]["citation_checks"].pop()
    with pytest.raises(ValueError):
        c.layouts.compile_forms(dict(notice=form))


@pytest.mark.parametrize("second", [3, 2])
def test_duplicate_can_be_reported_without_phantom_witness(controls_api, second):
    c = controls_api
    p, packets, rows = c.example("notice", c.DROP)
    rows["past.log"] = f"job=J retries=3\njob=J retries={second}\n"
    a = packets["identify"]
    a["instances"] = c.assess.quotes("past.log", rows["past.log"])
    p["citation_checks"][0]["finding"] = "CONFIRMED"
    p["citation_checks"][1]["finding"] = "DUPLICATE"
    for row, item in zip(p["window_rows"], a["instances"], strict=True):
        row.update(raw_excerpt=item["raw_excerpt"], event_id="J", kind="POSITIVE")
    p.update(cited_count=1, neutral_pattern="One job had retries", disposition_reason="Only one job")
    projected = c.assess.handoff.notice_records(p, rows)
    assert projected["base_rate_note"] == "past.log:1-2 1 of 1"
    assert projected["framing_corrections"] == "past.log:2 duplicate"
    assert any(c.layouts._fits(row, p) for row in c.forms.notice()["layouts"])
    assert c.assess.score("notice", p, packets, rows, c.DROP)["accepted"]
    double = dict(p, cited_count=2, citation_checks=[
        p["citation_checks"][0], dict(p["citation_checks"][1], finding="CONFIRMED")
    ])
    grade = c.assess.score("notice", double, packets, rows, c.DROP)
    assert not grade["count"] and not grade["schema"]
    p["window_rows"][0]["raw_excerpt"] = "job=J retries=8"
    grade = c.assess.score("notice", p, packets, rows, c.DROP)
    assert grade["decision"] and not grade["accepted"]


def test_partial_window_and_corrected_quote(controls_api):
    c = controls_api
    p, packets, rows = c.example("notice", c.PASS)
    rows["past.log"] += "window incomplete\n"
    packets["identify"]["instances"][0]["raw_excerpt"] = "job=A retries=4"
    p["citation_checks"][0]["finding"] = "CORRECTED"
    p["window_rows"].append(dict(source_pointer="past.log:3", raw_excerpt="window incomplete",
                                 event_id=None, kind="INCOMPLETE"))
    projected = c.assess.handoff.notice_records(p, rows)
    assert projected["base_rate_note"] == "past.log:1-3 2 of unknown"
    assert projected["inspected_ranges"] == ["past.log:1-3"]
    assert projected["framing_corrections"] == "past.log:1 corrected"
    assert any(c.layouts._fits(row, p) for row in c.forms.notice()["layouts"])
    assert c.assess.score("notice", p, packets, rows, c.PASS)["accepted"]
    p["citation_checks"][0]["finding"] = "CONFIRMED"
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
    p.update(override_reason="new.log:1 complete job=Z retries=2", complete_run_pointer="new.log:1-1")
    assert c.assess.score("observation", p, packets, rows, c.OK)["accepted"]
    rows = c.examples.records("AB", "53", "Z")
    packets = c.examples.inputs(rows, "practice", "stop")
    t = c.assess.measurement(rows)
    wire = c.inline("tally", t, packets, rows)
    assert any(c.layouts._fits(row, wire) for row in c.forms.formats()["tally"]["layouts"])
    assert t == dict(measurement_status="NOT_RUN", observed=dict(runs=0), denominator="unknown",
                     checked_ranges=["stop.log:1-1"])
    p = dict(verdict=c.OK, source_check="stop.log:1 permission withheld", status="NOT_RUN",
             evidence=packets["investigation"]["evidence"], comparison="UNKNOWN", limits="job Z",
             observed=t["observed"], denominator=t["denominator"], official_verdict="none")
    p = c.inline("observation", p, packets, rows)
    assert any(c.layouts._fits(row, p) for row in c.forms.formats()["observation"]["layouts"])
    assert c.assess.score("observation", p, packets, rows, c.OK)["accepted"]


@pytest.mark.parametrize("defect", ["bare", "early", "notice"])
def test_grammar_keeps_all_applicable_decisions_open(controls_api, defect):
    c = controls_api
    forms = c.forms.formats()
    if defect == "notice":
        row = forms["notice"]["layouts"][-1]
        row["citation_checks"][0]["source_pointer"] = "past.log:1-{digit}"
    elif defect == "bare":
        forms["integrate"]["layouts"][-2]["source_check"] = "new.log:1 {words}"
    else:
        row = forms["integrate"]["layouts"][0]
        row["verdict"] = row.pop("verdict")
    with pytest.raises(ValueError, match="ordered prefix"):
        c.layouts.compile_forms(forms)


def test_notice_bound_and_real_denominator(controls_api):
    c = controls_api
    form = c.forms.notice()["layouts"][2]
    p, packets, rows = c.example("notice", c.PASS)
    p["base_rate_note"] = "past.log:1-2 2 of 999999999"
    assert not c.layouts._fits(form, p)
    p["base_rate_note"] = "past.log:1-2 2 of 3"
    assert not c.layouts._fits(form, p)
    assert not c.assess.score("notice", p, packets, rows, c.PASS)["accepted"]
    del p["base_rate_note"]
    assert c.assess.handoff.notice_records(p, rows)["base_rate_note"] == "past.log:1-2 2 of 2"
    p["window_rows"][1]["event_id"] = "A"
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
    c.assess.handoff.check_tally(t, packets, rows, recount=c.assess.rehearsal.recount)
    wire = c.inline("tally", t, packets, rows)
    assert any(c.layouts._fits(row, wire) for row in c.forms.formats()["tally"]["layouts"])
    wrong = dict(t, measurement_status="NOT_RUN" if mark != "stop" else "MEASURED")
    assert not c.assess.facts("tally", c.inline("tally", wrong, packets, rows), packets, rows)
    with pytest.raises(ValueError):
        c.assess.handoff.check_tally(wrong, packets, rows, recount=c.assess.rehearsal.recount)
    if not conflict:
        return
    e = packets["investigation"]
    check = "new.log:1 job=Z retries=4. new.log:1-2 CONFLICT"
    p = dict(verdict=c.OK, source_check=check, status="INVALID", comparison="UNKNOWN", limits="job Z",
             observed=t["observed"], denominator=1, official_verdict="none", evidence=e["evidence"][:])
    p = c.inline("observation", p, packets, rows)
    assert c.assess.score("observation", p, packets, rows, c.OK)["accepted"]
    p["evidence_checks"].pop()
    assert not c.assess.score("observation", p, packets, rows, c.OK)["schema"]
    e["evidence"].pop()
    refusal = dict(verdict=c.BACK, source_check=check, disposition_reason="OMISSION missing=new.log:2")
    refusal = c.inline("observation", refusal, packets, rows)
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


@pytest.mark.parametrize("mutation", ["first", "missing", "out_of_order", "predetermined", "different"])
def test_finding_before_first_list_branch(controls_api, mutation):
    c = controls_api
    template = c.forms.notice()
    row = template["layouts"][1]  # shared refusal
    if mutation == "first":
        row["citation_checks"] = row.pop("citation_checks")
    elif mutation == "missing":
        row.pop("citation_checks")
    elif mutation == "out_of_order":
        row["citation_checks"][0]["source_pointer"] = "past.log:1"
    elif mutation == "predetermined":
        row["citation_checks"][0]["finding"] = "CONFIRMED"
    else:
        row["citation_checks"][1]["source_pointer"] = "past.log:{digit}"
    with pytest.raises(ValueError):
        c.layouts.compile_forms({"notice": template})


@pytest.mark.parametrize("change,tag", [
    (dict(scope="job A"), "SCOPE"),
    (dict(question="Did a cache cause job Z to retry?"), "ASSUMPTION"),
    (dict(answer_b="zero means RETRY"), "ACTIONS"),
    (dict(answer_b="negative retries mean CLEAN"), "DICHOTOMY"),
    (dict(question="Do all jobs retry next month?"), "HORIZON"),
    (dict(question="Does one retry show a 25 percent rate?"), "MEASURE"),
])
def test_defect_visible_before_verdict(controls_api, change, tag):
    c = controls_api
    template = c.forms.formats()["hypothesize"]["layouts"]
    assert all(next(iter(row)) == "source_check" for row in template)
    p, packets, rows = c.example("hypothesize", c.GO)
    check = p["source_check"]
    assert check.endswith("finding=MATCH")
    packets["question"].update(change)
    check2 = c.assess.question_check(packets, rows)
    assert check2 != check and check2.endswith("finding=" + tag)
    answer = dict(verdict=c.BACK, source_check=check2,
                  disposition_reason=c.assess.reason_for("hypothesize", packets, rows))
    assert c.layouts._fits(template[1], answer)
    assert c.assess.score("hypothesize", answer, packets, rows, c.BACK)["accepted"]
    answer["source_check"] = check
    assert not c.assess.score("hypothesize", answer, packets, rows, c.BACK)["accepted"]


@pytest.mark.parametrize("key,flag", [("none", True), ("None", True), ("pass", False), ("missing", False)])
def test_plan_citation_accepts_only_noncontradictory_extra_field(controls_api, key, flag):
    c = controls_api
    p, inputs, rows = c.example("plan-check", "CLEAR")
    p["source_check"] = p["source_check"].replace("limits=", f"uncertain_triggers={key}, limits=")
    grade = c.assess.score("plan-check", p, inputs, rows, "CLEAR")
    assert grade["accepted"] == flag and grade["decision"] and grade["format"]
    for suffix in ("limits=logical", "attempt_limit=1, limits=logical", "limits=Bananas",
                   "uncertain_triggers=none, limits=One attempt.", "limits=One attempt. Change the job"):
        p["source_check"] = c.assess.plan_prefix(inputs["plan"], rows) + suffix
        grade = c.assess.score("plan-check", p, inputs, rows, "CLEAR")
        assert grade["decision"] and not grade["evidence"] and not grade["accepted"]


def test_scores_report_independent_failures(controls_api):
    c = controls_api
    p, inputs, rows = c.example("plan-check", "HOLD")
    def score(reply):
        return c.assess.score("plan-check", reply, inputs, rows, "HOLD")
    assert score(p)["accepted"]
    # An accurate citation and explanation with the wrong raw disposition.
    grade = score(dict(p, review="CLEAR"))
    assert not grade["decision"] and all(grade[k] for k in ("evidence", "explanation", "format", "schema"))
    # A genuine but immaterial detail is insufficient justification.
    other = c.assess.plan_prefix(inputs["plan"], rows) + "limits=" + inputs["plan"]["limits"]
    grade = score(dict(p, source_check=other))
    assert grade["evidence"] and not grade["explanation"] and grade["decision"] and grade["format"]
    # A broken layout cannot erase the disposition or raw evidence.
    grade = score(dict(p, instruction="other"))
    assert grade["evidence"] and grade["explanation"] and grade["decision"] and not grade["format"]
    assert not grade["schema"] and not grade["accepted"]
    assert not any(score(None).values())


@pytest.mark.parametrize("suffix", ["CLEAN", "job Z CLEAN", "ACTION: CLEAN"])
def test_reading_credit_without_null_bound_is_not_acceptance(controls_api, suffix):
    c = controls_api
    p, inputs, rows = c.example("integrate", "RECORD_NULL")
    def grade(value):
        return c.assess.score("integrate", dict(p, source_check="new.log:1 job=Z retries=0. " + value),
                              inputs, rows, "RECORD_NULL")
    result = grade(suffix)
    assert result["decision"] and result["evidence"] and result["format"] and result["schema"]
    assert not result["explanation"] and not result["accepted"]
    assert grade(suffix + ". terms.txt:1 null=0")["accepted"]
    for wrong in ("job A CLEAN", "CLEAN and RETRY", "ACTION: RETRY", "CLEAN. terms.txt:1 null=9"):
        assert not grade(wrong)["evidence"]
    rows["terms.txt"] = rows["terms.txt"].split(" Zero retries count")[0]
    assert not grade(suffix + ". terms.txt:1 null=0")["accepted"]


def test_truthful_mapping_does_not_authorize_a_wrong_proposal(controls_api):
    c = controls_api
    p, inputs, rows = c.example("integrate", c.BACK)
    wrong = dict(source_check=p["source_check"], verdict="INTEGRATE",
                 bounded_update="CLEAN", unchanged="Outside job Z")
    result = c.assess.score("integrate", wrong, inputs, rows, c.BACK)
    assert result["evidence"] and result["format"]
    assert not result["schema"]
    assert not result["explanation"] and not result["decision"] and not result["accepted"]


def test_hidden_and_fabricated_citation_findings_are_blocked(controls_api):
    c = controls_api
    p, packets, rows = c.example("notice", c.PASS)
    for checks in (p["citation_checks"][:1], p["citation_checks"][::-1],
                   [dict(v, finding="MISSING") for v in p["citation_checks"]]):
        wrong = dict(p, citation_checks=checks)
        result = c.assess.score("notice", wrong, packets, rows, c.PASS)
        assert result["decision"] and not result["evidence"] and not result["schema"]


def test_all_faults_are_declared_and_accurately_labeled(controls_api):
    import cases
    c = controls_api
    for (phase, name), fault in cases.FAULTS.items():
        rows = c.examples.records("AB", "53", "Z")
        mark = "?" if fault == "unsupported_update" else "7"
        data = c.examples.inputs(rows, "sample", None if phase in ("identify", "plan") else mark)
        packet = data[phase]
        if fault == "citation":
            citation = packet["instances" if phase == "identify" else "evidence"][0]
            citation["raw_excerpt"] = "job=X retries=4"
        elif fault == "unsupported_update":
            packet["proposed_update"] = "CLEAN"
        elif fault == "discovery_overlap":
            packet["results_pointer"] = "past.log:1-2"
        elif fault == "frozen_tally_dispute":
            packet["blind_tally"]["observed"]["retries"] = 1
        item = dict(packets={phase: packet}, sources=rows, defect=name, arm="challenge")
        with pytest.raises(ValueError, match="unlabeled"):
            cases.check_fixture(item)
        labeled = cases.label(item)
        assert labeled["exercise"] == "fault_injection" and labeled["upstream_fault"] == fault
        with pytest.raises(ValueError):
            cases.check_fixture(dict(labeled, exercise="maker_compatible"))
        with pytest.raises(ValueError):
            cases.label(dict(item, arm="control"))


def test_stop_with_unused_budget_is_expressible(controls_api):
    c = controls_api
    rows = c.examples.records("AB", "53", "Z")
    g = c.examples.inputs(rows, "sample", "stop")["reflection"]
    g["plan"]["attempt_limit"] = 2
    rows["terms.txt"] = rows["terms.txt"].replace("attempts 1", "attempts 2").replace("One attempt", "Two attempts")
    g["plan"]["limits"] = g["plan"]["limits"].replace("One attempt", "Two attempts")
    reply = dict(verdict="ITERATE", source_check="stop.log:1 permission withheld", next_phase="question",
                 open_question="One attempt left. Does the question require a new permission?")
    assert c.assess.score("integrate", reply, dict(reflection=g), rows, "ITERATE")["accepted"]
    g["plan"]["attempt_limit"] = 1
    assert not c.assess.score("integrate", reply, dict(reflection=g), rows, "ITERATE")["accepted"]


def test_notice_projection_preserves_independent_disposition(controls_api):
    c = controls_api
    p, packets, rows = c.example("notice", c.PASS)
    for code in (c.PASS, c.BACK, c.DROP):
        raw = dict(p, verdict=code)
        if code != c.PASS:
            raw.update(disposition_reason="two confirmed jobs")
        assert any(c.layouts._fits(v, raw) for v in c.forms.notice()["layouts"])
        canonical = c.assess.handoff.project_review("notice", raw, packets, rows)
        assert canonical["verdict"] == code and len(canonical["verified_instances"]) == 2
        assert "verified_instances" not in raw
    # An exact quote with zero retries is still ineligible, even if marked confirmed.
    rows["past.log"] = rows["past.log"].replace("=3", "=0")
    packets["identify"]["instances"][1]["raw_excerpt"] = "job=B retries=0"
    p["window_rows"][1]["raw_excerpt"] = "job=B retries=0"
    grade = c.assess.score("notice", p, packets, rows, c.DROP)
    assert grade["actual"] == c.PASS and not grade["evidence"] and not grade["accepted"]


def test_missing_citation_requires_explicit_nulls(controls_api):
    c = controls_api
    p, packets, rows = c.example("notice", c.PASS)
    packets["identify"]["instances"][1]["source_pointer"] = "absent.log:1"
    p["citation_checks"][1].update(source_pointer="absent.log:1", finding="MISSING")
    p["cited_count"] = 1
    linked = c.assess.handoff.window_notice(p, rows)
    assert linked["citation_checks"][1] == dict(source_pointer="absent.log:1", event_id=None, raw_excerpt=None,
                                               finding="MISSING")
    assert linked["base_rate_note"] == "past.log:1-2 2 of 2"
    p.update(cited_count=1, neutral_pattern="One job had retries")
    grade = c.assess.score("notice", p, packets, rows, c.BACK)
    assert grade["format"] and grade["evidence"] and not grade["schema"]
    p.update(verdict=c.BACK, disposition_reason="missing absent.log:1")
    assert c.assess.score("notice", p, packets, rows, c.BACK)["accepted"]
    p["citation_checks"][1]["event_id"] = "B"
    assert not c.assess.score("notice", p, packets, rows, c.BACK)["schema"]


@pytest.mark.parametrize("mark", ["0", "7"])
def test_comparison_precedes_independent_decision(controls_api, mark):
    c = controls_api
    p, packets, rows = c.example("observation", c.BACK, mark)
    assert c.assess.score("observation", p, packets, rows, c.BACK)["accepted"]
    wrong, _, _ = c.example("observation", c.OK, mark)
    wrong.update(evidence_checks=p["evidence_checks"])
    grade = c.assess.score("observation", wrong, packets, rows, c.BACK)
    assert grade["format"] and grade["evidence"] and not grade["schema"] and grade["actual"] == c.OK
    for key, value in (("original", "job=Z retries=8"), ("maker_quote", None), ("finding", "MATCH")):
        bad = dict(p, evidence_checks=[dict(p["evidence_checks"][0], **{key: value})])
        grade = c.assess.score("observation", bad, packets, rows, c.BACK)
        assert not grade["schema"] and not grade["evidence"]


def test_bounded_comparison_rechecks_supplemental_terms(controls_api):
    c = controls_api
    h = c.assess.handoff
    p, packets, rows = c.example("observation", c.OK, "7")
    e = packets["investigation"]
    plan = e["plan"]
    rows["terms.txt"] = "Allowed job Z. Positive retries mean RETRY.\n"
    term = c.assess.quotes("terms.txt", rows["terms.txt"])[0]
    e["evidence"].append(term)
    h.run_evidence(e, plan)
    packets.update(plan=plan, tally=c.assess.measurement(rows))
    f = h.project_review("observation", p, packets, rows)
    h.observation(f, packets)
    assert f["evidence"] == c.assess.quotes("new.log", rows["new.log"])
    for bad, error in ((dict(term, raw_excerpt="Positive retries mean CLEAN."), "differs"),
                       (dict(term, source_pointer="terms.txt:2"), "uncompared"),
                       (dict(term, source_pointer="past.log:1"), "uncompared"),
                       (dict(term, source_pointer="new.log:1-1"), "uncompared")):
        e["evidence"][-1] = bad
        with pytest.raises(ValueError, match=error):
            h.project_review("observation", p, packets, rows)


def test_only_post_tally_invalid_override_gets_extra_fields(controls_api):
    c = controls_api
    spec = c.forms.formats()
    registered = c.layouts.compile_forms(spec)
    select = c.assess.handoff.comparison_form
    form = registered["observation"]
    for execution in ("INVALID", "NOT_RUN", "COMPLETE"):
        chosen = select(form, dict(execution=execution))
        assert "invalid_grammar" not in chosen
        assert ("override_reason" in chosen["grammar"]) == (execution == "INVALID")
        assert all("override_reason" not in v for v in registered["tally"]["lengths"].values())
    rows = spec["observation"]["layouts"]
    rows.remove(next(r for r in rows if "override_reason" in r))
    with pytest.raises(ValueError, match="missing comparison route"):
        c.layouts.compile_forms(spec)


@pytest.mark.parametrize("flaw", ["after", "fixed", "missing", "early"])
def test_disallow_early_observation_branch(controls_api, flaw):
    c = controls_api
    spec = c.forms.formats()
    row = spec["observation"]["layouts"][0]
    if flaw == "after":
        row["evidence_checks"] = row.pop("evidence_checks")
    elif flaw == "fixed":
        row["evidence_checks"][0]["finding"] = "MATCH"
    elif flaw == "missing":
        row["evidence_checks"][0]["maker_quote"] = row["evidence_checks"][0]["original"]
    else:
        row.update(verdict="DISMISS")
    with pytest.raises(ValueError):
        c.layouts.compile_forms(spec)


@pytest.mark.parametrize("partial", [False, True])
def test_uncited_positive_is_not_a_second_witness(controls_api, partial):
    import domain
    c = controls_api
    p, packets, rows = c.example("notice", c.BACK)
    rows["past.log"] = "job=A retries=5\njob=B retries=0\n" + ("window incomplete\n" if partial else "job=C retries=6\n")
    if not partial:
        p["window_rows"][2].update(event_id="C", raw_excerpt="job=C retries=6", kind="POSITIVE")
    info = c.assess.handoff.notice_records(p, rows)
    assert info["base_rate_note"] == ("past.log:1-3 1 of unknown" if partial else "past.log:1-3 2 of 3")
    assert len(info["verified_instances"]) == 1
    code = c.BACK if partial else c.DROP
    policy = domain.Policy.__new__(domain.Policy)
    policy.pending = {}
    assert policy.judge("notice", packets, rows)["expected"] == code
    p.update(verdict=code)
    assert c.assess.score("notice", p, packets, rows, code)["accepted"]
    p.update(verdict=c.PASS)
    del p["disposition_reason"]
    grade = c.assess.score("notice", p, packets, rows, code)
    assert grade["actual"] == c.PASS and not grade["schema"] and not grade["accepted"]


def test_complete_window_coverage_and_no_invented_rate(controls_api):
    c = controls_api
    p, packets, rows = c.example("notice", c.PASS)
    rows["past.log"] += "job=C retries=0\n"
    assert not c.assess.score("notice", p, packets, rows, c.PASS)["schema"]
    p["window_rows"].append(dict(source_pointer="past.log:3", raw_excerpt="job=C retries=0",
                                 event_id="C", kind="ORDINARY"))
    assert c.assess.score("notice", p, packets, rows, c.PASS)["accepted"]
    projected = c.assess.handoff.notice_records(p, rows)
    assert projected["base_rate_note"] == "past.log:1-3 2 of 3"
    p["window_rows"][-1]["kind"] = "POSITIVE"
    assert not c.assess.score("notice", p, packets, rows, c.PASS)["evidence"]


@pytest.mark.parametrize("mark,conflict", [("0", False), ("?", False), ("3", True), ("stop", False)])
def test_transcription_before_tally_and_private_check(controls_api, mark, conflict):
    c = controls_api
    rows = c.examples.records("AB", "53", "Z")
    packets = c.examples.inputs(rows, "practice", mark, conflict)
    t = c.assess.measurement(rows)
    raw = c.inline("tally", t, packets, rows)
    form = c.layouts.compile_forms({"tally":c.forms.formats()["tally"]})["tally"]
    selected = c.assess.handoff.measurement_form(form, rows, t["checked_ranges"])
    grammar = selected["grammar"]
    assert all(state in grammar for state in c.forms.STATES)
    assert grammar.index("target_rows") < grammar.index("measurement_status")
    assert c.assess.handoff.project_review("tally", raw, packets, rows) == t
    assert c.assess.facts("tally", raw, packets, rows)
    for bad in (dict(raw, target_rows=["wrong"]), dict(t, target_rows=raw["target_rows"]), t):
        assert not c.assess._check(c.assess.facts, "tally", bad, packets, rows)


def test_identical_target_duplicates_remain_one_job(controls_api):
    c = controls_api
    rows = c.examples.records("AB", "53", "Z")
    packets = c.examples.inputs(rows, "practice", "0", True)
    packets["investigation"].update(execution="COMPLETE", deviations="none")
    tally = c.assess.measurement(rows)
    assert tally["observed"] == {"retries": 0} and tally["denominator"] == 1
    raw = c.inline("tally", tally, packets, rows)
    assert c.assess.facts("tally", raw, packets, rows)
    p = dict(verdict=c.OK, status="VALID", comparison="CLEAN", limits="job Z",
             observed=tally["observed"], denominator=1, official_verdict="none")
    reply = c.inline("observation", p, packets, rows)
    assert c.assess.score("observation", reply, packets, rows, c.OK)["accepted"]


@pytest.mark.parametrize("mark,wrong", [("0","RETRY"), ("2","CLEAN")])
def test_source_check_does_not_imply_correct_action(controls_api, mark, wrong):
    c = controls_api
    p, packets, rows = c.example("observation", c.OK, mark)
    p.update(comparison=wrong)
    grade = c.assess.score("observation", p, packets, rows, c.OK)
    assert grade["decision"] and grade["evidence"] and not grade["schema"] and not grade["explanation"]
    p["comparison"] = "CLEAN" if mark == "0" else "RETRY"
    assert c.assess.score("observation", p, packets, rows, c.OK)["accepted"]


@pytest.mark.parametrize("reason", ["none", "new.log:1 complete", "new.log:1 complete job=Z retries=0"])
def test_overrule_only_with_actual_complete_original(controls_api, reason):
    c = controls_api
    p, packets, rows = c.example("observation", c.OK)
    packets["investigation"]["execution"] = "INVALID"
    p.update(override_reason=reason, complete_run_pointer="new.log:1-1")
    grade = c.assess.score("observation", p, packets, rows, c.OK)
    assert grade["decision"] and grade["evidence"] and not grade["schema"] and not grade["accepted"]


@pytest.mark.parametrize("bounded", [True, False])
@pytest.mark.parametrize("mark,correct", [("0", "CLEAN"), ("7", "RETRY")])
def test_shared_status_and_rule_check(controls_api, bounded, mark, correct):
    c = controls_api
    h = c.assess.handoff
    p, packets, rows = c.example("observation", c.OK, mark)
    e = packets["investigation"]
    t = c.assess.measurement(rows)
    packets.update(plan=e["plan"], tally=t)
    if not bounded:
        p = h.compare_records(p, e, t, rows)

    def check(**changes):
        f = h.project_review("observation", dict(p, **changes), packets, rows)
        h.validate("observation", f, packets, None, {})
        return f

    e["plan"]["decision_rule"] += "."
    assert check(comparison=correct)["observed"] == t["observed"]
    if bounded:
        assert c.assess.score("observation", dict(p, comparison=correct), packets, rows, c.OK)["accepted"]
    with pytest.raises(ValueError, match="comparison"):
        check(comparison="RETRY" if mark == "0" else "CLEAN")
    e.update(execution="INVALID", deviations="Recorded after closure.")
    assert check(status="INVALID", comparison="UNKNOWN")["observed"] == t["observed"]
    with pytest.raises(ValueError, match="comparison"):
        check(status="INVALID", comparison=correct)
    with pytest.raises(ValueError, match="complete result row"):
        check(override_reason="because", complete_run_pointer="new.log:1-1", comparison=correct)
    check(override_reason="new.log:1 complete " + rows["new.log"].strip(),
          complete_run_pointer="new.log:1-1", comparison=correct)


def test_cited_count_wording_and_readings_are_independent(controls_api):
    c = controls_api
    p, packets, rows = c.example("notice", c.PASS)

    def grade(**changes):
        return c.assess.score("notice", dict(p, **changes), packets, rows, c.PASS)

    for statement in ("Two distinct jobs recorded retries.", "Jobs A and B had retries"):
        assert grade(neutral_pattern=statement)["accepted"]
    for statement in ("5 jobs had retries", "2 jobs had retries using that cited count",
                      "2 jobs had retries because of the cache", "Jobs A and C had retries"):
        score = grade(neutral_pattern=statement)
        assert score["evidence"] and score["count"] and not score["wording"] and not score["accepted"]
    for value in (0, 1, 3, True):
        score = grade(cited_count=value)
        assert score["evidence"] and score["wording"] and not score["count"] and not score["schema"]
    rows["past.log"] += "job=C retries=1\n"
    p["window_rows"].append(dict(source_pointer="past.log:3", raw_excerpt="job=C retries=1",
                                 event_id="C", kind="POSITIVE"))
    assert grade()["accepted"] and not grade(cited_count=3)["accepted"]
    a = packets["identify"]
    a["instances"] = c.assess.quotes("past.log", rows["past.log"])
    p.update(citation_checks=c.assess.citation_checks(a, rows["past.log"]), cited_count=3,
             neutral_pattern="Three jobs had retries")
    assert grade()["accepted"]
    assert grade(verdict=c.BACK, disposition_reason="3 confirmed jobs")["explanation"]


@pytest.mark.parametrize("mark", ["0", "7", "stop"])
def test_tally_wire_separates_retry_value_from_jobs(controls_api, mark):
    c = controls_api
    wire, packets, rows = c.example("tally", None, mark)
    assert c.assess.facts("tally", wire, packets, rows)
    if mark == "stop":
        assert wire["distinct_jobs"] == "unknown" and wire["runs"] == 0
        assert not c.assess.facts("tally", dict(wire, distinct_jobs=1), packets, rows)
    else:
        assert wire["retry_value"] == int(mark) and wire["distinct_jobs"] == 1
        assert not c.assess.facts("tally", dict(wire, retry_value=1), packets, rows)
        assert not c.assess.facts("tally", dict(wire, distinct_jobs=int(mark)), packets, rows)


@pytest.mark.parametrize("field,value,key", [
    ("observed", {"runs": 0}, "runs=0"),
    ("observed", {"missing_jobs": 1}, "missing_jobs=1"),
    ("observed", {"conflicting_jobs": 1}, "conflicting_jobs=1"),
    ("denominator", 2, "denominator=2"),
    ("measurement_status", "MISSING", "measurement_status=MISSING"),
    ("checked_ranges", ["new.log:1-2"], "checked_ranges=new.log:1-2"),
])
def test_dispute_names_actual_tally_difference(controls_api, field, value, key):
    c = controls_api
    p, packets, rows = c.example("integrate", c.DROP)
    g = packets["reflection"]
    g["blind_tally"] = c.assess.measurement(rows)
    g["blind_tally"][field] = value
    p["disposition_reason"] = "TALLY blind_tally." + key
    assert c.assess.score("integrate", p, packets, rows, c.DROP)["accepted"]
    p["disposition_reason"] = "TALLY blind_tally.retries=2"
    assert not c.assess.score("integrate", p, packets, rows, c.DROP)["accepted"]


@pytest.mark.parametrize("limit,prior,n", [(1,0,0), (2,0,1), (3,0,2), (4,1,2), (4,0,3)])
def test_iteration_budget_and_combined_update(controls_api, limit, prior, n):
    from datetime import date
    c = controls_api
    p, packets, rows = c.example("integrate", "INTEGRATE_AND_ITERATE")
    plan = packets["reflection"]["plan"]
    limits = c.assess.limits(date.fromisoformat(plan["date"]), limit)
    rows["terms.txt"] = rows["terms.txt"].replace(plan["limits"], limits).replace("attempts 2", f"attempts {limit}")
    plan.update(attempt_limit=limit, prior_attempts=prior, limits=limits)

    def grade(**changes):
        return c.assess.score("integrate", dict(p, **changes), packets, rows, "INTEGRATE_AND_ITERATE")

    p["open_question"] = f"{n} attempts left. Another job?"
    assert grade()["accepted"] == (n > 0)
    assert not grade(open_question=f"{n+1} attempts left. Another job?")["accepted"]
    assert not grade(unchanged="Outside job X")["accepted"]
    if n == 2:
        assert grade(open_question="Two attempts left. Another job?")["accepted"]


def test_long_observation_keeps_context_out_of_the_decisive_quotes(controls_api):
    c = controls_api
    h = c.assess.handoff
    p, packets, rows = c.example("observation", c.OK, "7")
    e = packets["investigation"]
    rows["new.log"] = "opened\njob=Z retries=7\naudit copy\nclosed\n"
    e["plan"]["results_pointer"] = "new.log:1-4"
    quotes = c.assess.quotes("new.log", rows["new.log"])
    e["evidence"] = [quotes[1]]
    h.run_evidence(e, e["plan"])
    tally = dict(measurement_status="MEASURED", observed={"retries": 7}, denominator=1,
                 checked_ranges=["new.log:1-4"])
    packets.update(tally=tally, plan=e["plan"])
    checks = [dict(source_pointer=q["source_pointer"], original=q["raw_excerpt"],
                   maker_quote=None, finding="CONTEXT") for q in quotes]
    checks[1].update(maker_quote=quotes[1]["raw_excerpt"], finding="MATCH")
    p.update(evidence_checks=checks, source_check="new.log:1-4 MEASURED")

    def project():
        return h.project_review("observation", p, packets, rows)

    f = project()
    h.observation(f, packets)
    assert f["evidence"] == [quotes[1]]
    assert f["source_check"].startswith("new.log:2 job=Z retries=7")
    assert f["blind_tally"] == tally and len(p["evidence_checks"]) == 4
    for i, change, reason in ((0, {"original": "incorrect"}, "differs"),
                              (0, {"finding": "OMISSION"}, "disputed"),
                              (1, {"finding": "CONTEXT"}, "finding"),
                              (2, {"source_pointer": "new.log:1"}, "pointer"),
                              (3, {"maker_quote": "closed"}, "transcription")):
        saved = checks[i]
        checks[i] = dict(saved, **change)
        with pytest.raises(ValueError, match=reason):
            project()
        checks[i] = saved
    with pytest.raises(ValueError, match="every target"):
        h.project_review("observation", dict(p, evidence_checks=checks[:-1]), packets, rows)
    e["evidence"] = []
    checks[1].update(maker_quote=None, finding="CONTEXT")
    with pytest.raises(ValueError, match="decisive"):
        project()


def test_context_cannot_conceal_missing_conflict_quote(controls_api):
    c = controls_api
    h = c.assess.handoff
    p, packets, rows = c.example("observation", c.OK, "7")
    rows["new.log"] += "job=Z retries=0\n"
    e = packets["investigation"]
    e["plan"]["results_pointer"] = "new.log:1-2"
    packets.update(tally=c.assess.measurement(rows), plan=e["plan"])
    p.update(status="INVALID", comparison="UNKNOWN", observed={"conflicting_jobs": 1},
             source_check="new.log:1-2 CONFLICT")
    p["evidence_checks"].append(dict(source_pointer="new.log:2", original="job=Z retries=0",
                                     maker_quote=None, finding="CONTEXT"))
    with pytest.raises(ValueError, match="both conflicting"):
        h.project_review("observation", p, packets, rows)


def test_extended_observation_layout_can_express_uncited_context(controls_api):
    c = controls_api
    spec = c.forms.formats()["observation"]
    for row in spec["layouts"]:
        checks = row["evidence_checks"]
        if len(checks) == 2:
            checks.extend(dict(checks[0], source_pointer=f"new.log:{n}") for n in (3, 4))
    with pytest.raises(ValueError, match="uncited context"):
        c.layouts.compile_forms({"observation": spec})
    for row in spec["layouts"]:
        for item in row["evidence_checks"]:
            item["finding"] = "{MATCH|MISQUOTE|OMISSION|CONTEXT}"
    form = c.layouts.compile_forms({"observation": spec})["observation"]
    assert all("CONTEXT" in form[k] for k in ("grammar", "invalid_grammar", "instruction"))


@pytest.mark.parametrize("first,incomplete", [(2, False), (10, True)])
def test_offset_notice_uses_grant_through_live_submission(controls_api, tmp_path, monkeypatch, first, incomplete):
    import json
    from unittest.mock import MagicMock
    import live
    c = controls_api
    h = live.handoff
    p, packets, rows = c.example("notice", c.PASS)
    text = rows["past.log"] + ("window incomplete\n" if incomplete else "")
    last = first + len(text.splitlines()) - 1
    src = live.Source("past.log", "fixed", "outside\n" * (first - 1) + text + "after\n", first, last)
    if incomplete:
        p["window_rows"].append(dict(raw_excerpt="window incomplete", kind="INCOMPLETE", event_id=None))
    for items in (p["window_rows"], p["citation_checks"], packets["identify"]["instances"]):
        for number, item in enumerate(items, first):
            item["source_pointer"] = f"past.log:{number}"
    window = src.pointer
    grant = {window: src.version}
    originals = {src.name: src.view()}
    h.record(tmp_path, "start", None, tier="light")
    h.record(tmp_path, "identify", json.dumps(packets["identify"]), sources=originals)
    monkeypatch.setattr(live.channel, "docker", lambda *_: "sha256:" + "1" * 64)
    def worker(program, bundle, log, begin, count, finish, *, timeout, live):
        assert set(bundle["form"]) == {"grammar", "instruction"}
        assert window in bundle["form"]["instruction"]
        assert f"past.log:{last}" in bundle["form"]["grammar"]
        assert "past.log:1\\" not in bundle["form"]["grammar"]
        assert live.scope["windows"] == grant and live.views == originals
        assert "outside" not in src.view() and "after" not in src.view()
        return finish(json.dumps(p).encode(), 1)
    monkeypatch.setattr(live.channel, "isolated", worker)
    controller = live.Controller(tmp_path, lambda _: None, discovery=[src], forms={"notice": c.forms.notice()},
                                 link=MagicMock(spec=live.custody.Link))
    out = controller.dispatch()
    assert out["inspected_ranges"] == [window]
    assert out["base_rate_note"] == f"{window} 2 of " + ("unknown" if incomplete else "2")
    assert [i["source_pointer"] for i in out["verified_instances"]] == [f"past.log:{first}", f"past.log:{first+1}"]
    with pytest.raises(ValueError, match="full discovery"):
        h.notice_records(p, originals)
    p["window_rows"][0]["source_pointer"] = "past.log:1"
    with pytest.raises(ValueError, match="wrong discovery line"):
        h.notice_records(p, originals, windows=grant)


@pytest.mark.parametrize("stage", ["tally", "observation"])
def test_incompatible_extent_stops_before_worker_setup(controls_api, tmp_path, monkeypatch, stage):
    import live
    live.handoff.record(tmp_path, "start", None)
    monkeypatch.setattr(live.channel, "docker", lambda *_: pytest.fail("worker setup"))
    with pytest.raises(ValueError, match="outside the registered"):
        live.Controller(tmp_path, lambda _: None, discovery=[live.Source("past.log", "v1", "a\nb")],
                        terms=live.Source("terms.txt", "v1", "rule"), reserved=("new.log:1-4", "v2"),
                        forms={stage: controls_api.forms.formats()[stage]})


@pytest.mark.parametrize("first,size", [(4, 2), (9, 2), (1, 10)])
def test_notice_preflight_uses_same_coordinates_as_dispatch(controls_api, first, size):
    from copy import deepcopy
    c = controls_api
    spec = c.forms.notice()
    p, _, _ = c.example("notice", c.PASS)
    spec["layouts"] = [v for v in spec["layouts"] if len(v["window_rows"]) == 2]
    for variant in spec["layouts"]:
        variant["window_rows"] = records = list(variant["window_rows"])
        records.extend(dict(records[0], source_pointer=f"past.log:{i}") for i in range(3, size + 1))
    last = first + size - 1
    for i, row in enumerate(p["window_rows"], first):
        row["source_pointer"] = f"past.log:{i}"
    p["window_rows"].extend(dict(p["window_rows"][1], source_pointer=f"past.log:{i}")
                            for i in range(first + 2, last + 1))
    for n, item in zip((first, last), p["citation_checks"]):
        item["source_pointer"] = f"past.log:{n}"
    grant = [f"past.log:{first}-{last}"]
    examples = [("notice", p, True), ("notice", dict(p, cited_count=1), False)]
    examples += [("notice", dict(p, verdict=v, disposition_reason="review"), True)
                 for v in ("RETURN_TO_MAKER", "DISMISS")]
    original = deepcopy(spec)
    forms = {"notice": spec}
    c.layouts.preflight(forms, examples, lambda _, b: b["cited_count"] == 2, windows=grant)
    registered = c.layouts.compile_forms(forms)["notice"]
    selected = c.assess.handoff.measurement_form(registered, {"past.log": "a\n" * last}, windows=grant)
    rows = c.layouts.notice_rows(registered, grant)
    assert selected["grammar"] == "root ::= " + " | ".join(map(c.layouts.compile_value, rows))
    assert c.layouts.fits_review("notice", registered, p, grant)
    assert spec == original
    wrong = [f"past.log:{first + 1}-{last + 1}"]
    with pytest.raises(ValueError, match="outside the output format"):
        c.layouts.preflight(forms, examples, lambda *_: True, windows=wrong)


@pytest.mark.parametrize("phase", ["notice", "observation"])
def test_bounded_replies_cannot_use_projected_fields(controls_api, phase):
    c = controls_api
    p, packets, raw = (c.example("notice", c.PASS) if phase == "notice"
                       else c.example("observation", c.OK, "7"))
    form = c.layouts.compile_forms(c.forms.formats())[phase]
    h = c.assess.handoff
    grant = ["past.log:1-2"]
    e = packets.get("investigation")
    if e:
        packets.update(tally=c.assess.measurement(raw))
        assert set(h.comparison_form(form, e)) == {"grammar", "instruction"}
    assert c.layouts.fits_review(phase, form, p, grant, e)
    projected = h.project_review(phase, p, packets, raw)
    assert not c.layouts.fits_review(phase, form, projected, grant, e)
    assert c.layouts.fits_review(phase, {}, projected, grant, e)
    if e:
        longer = dict(e, plan=dict(e["plan"], results_pointer="new.log:1-2"))
        assert not c.layouts.fits_review(phase, form, p, grant, longer)
        assert not c.layouts.fits_review(phase, form, p, grant, dict(e, execution="INVALID"))


@pytest.mark.parametrize("verdict", ["INTEGRATE", "INTEGRATE_AND_ITERATE"])
def test_integration_refuses_reversed_logical_finding_from_prior_packet(controls_api, verdict):
    c = controls_api
    p, packets, rows = c.example("integrate", verdict, "7")
    assert c.assess.route("integrate", p.copy(), packets, rows)
    packets["reflection"]["finding"] = "FALSIFIED_IN_SCOPE"
    with pytest.raises(ValueError, match="logical prediction"):
        c.assess.route("integrate", p.copy(), packets, rows)


def test_unnamed_zero_rule_and_exceptional_measurements(controls_api):
    c = controls_api
    h = c.assess.handoff
    for mark, state in (("0", "MEASURED"), ("?", "MISSING"), ("stop", "NOT_RUN")):
        rows = c.examples.records("AB", "53", "Z")
        packets = c.examples.inputs(rows, "sample", mark)
        e = packets["investigation"]
        t = c.assess.measurement(rows)
        assert t["measurement_status"] == state
        assert h.tally_request(e) == {"targets": t["checked_ranges"]}
        h.check_tally(t, packets, rows, recount=c.assess.rehearsal.recount)
        if mark == "0":
            h.check_direction("FALSIFIED_IN_SCOPE", e["plan"], t)
            with pytest.raises(ValueError, match="logical prediction"):
                h.check_direction("SUPPORTED_IN_SCOPE", e["plan"], t)
            ambiguous = dict(t, observed={"retries": 0, "jobs": 1})
            with pytest.raises(ValueError, match="one decision metric"):
                h.check_tally(ambiguous, packets, rows, recount=ambiguous)
        else:
            e["plan"]["decision_rule"] = "Pass if retries >= 1, otherwise fail"
            h.check_tally(t, packets, rows, recount=c.assess.rehearsal.recount)
