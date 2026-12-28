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
    p.update(override_reason="Complete run", complete_run_pointer="new.log:1-1")
    assert c.assess.score("observation", p, packets, rows, c.OK)["accepted"]
    rows = c.examples.records("AB", "53", "Z")
    packets = c.examples.inputs(rows, "practice", "stop")
    t = c.assess.measurement(rows)
    assert c.layouts._fits(c.forms.formats()["tally"]["layouts"][0], t)
    assert t == dict(observed=dict(retries=-1), denominator="unknown", checked_ranges=["stop.log:1-1"])
    p = dict(verdict=c.OK, source_check="stop.log:1 permission withheld", status="NOT_RUN",
             evidence=packets["investigation"]["evidence"], comparison="UNKNOWN", limits="job Z",
             observed=t["observed"], denominator=t["denominator"], official_verdict="none")
    assert any(c.layouts._fits(row, p) for row in c.forms.formats()["observation"]["layouts"])
    assert c.assess.score("observation", p, packets, rows, c.OK)["accepted"]
