"""Open positive/negative controls for each permitted review disposition."""
import copy

import assess
import custody
import examples
import forms
import layouts
from assess import BACK, DROP, GO, OK, PASS


def example(role, verdict, mark="2"):
    rows = examples.records("AB", "53", "Z")
    outcome = role in ("observation", "integrate", "tally")
    packets = examples.inputs(rows, "practice", mark if outcome else None)
    source = rows.get("new.log", "").strip()
    reading = "new.log:1 " + source
    if role == "tally":
        return assess.measurement(rows), packets, rows
    packet = dict(verdict=verdict)
    refuse = verdict in (BACK, DROP)
    if refuse:
        packet.update(disposition_reason="Disputed source, correct evidence.")
    if role == "notice":
        size = {BACK: 1, DROP: 0, PASS: 2}[verdict]
        rows["past.log"] = examples.records("AB", ("00", "50", "53")[size], "Z")["past.log"]
        citations = assess.quotes("past.log", rows["past.log"])
        packets["identify"]["instances"] = citations
        packet.update(verified_instances=[dict(r, event_id=j) for r, j in zip(citations[:size], "AB")],
                      effort_record=dict(identify_turns=1, notice_turns=1), inspected_ranges=[forms.WINDOW],
                      base_rate_note=f"past.log:1-2 {size} of 2", neutral_pattern=f"{size} jobs had retries",
                      framing_corrections="past.log:1 and past.log:2 checked" if refuse else "none",
                      consequence_if_unchanged="More retries possible. Impact unknown")
    if role == "hypothesize":
        packet.update(source_check="terms.txt:1 job Z, requested Z, past.log:1 retries=5")
        if verdict == GO:
            packet.update({k: packets["plan"][k] for k in
                           ("hypothesis", "rival", "prediction", "rival_prediction", "falsifier")})
    if role == "plan-check":
        packet = dict(review=verdict, source_check="terms.txt:1 maximum 1, requested 1, "
                      "positive means RETRY, zero means CLEAN, missing means UNKNOWN. Check contrast")
        if verdict == "HOLD_REFRAME":
            packet.update(defect="CONTRAST")
    if role == "observation":
        packet.update(source_check=reading)
        if verdict == OK:
            packet.update(observed=dict(retries=int(mark)), denominator=1, limits="job Z", official_verdict="none",
                          evidence=packets["investigation"]["evidence"], comparison="RETRY", status="VALID")
    if role == "integrate":
        g = packets["reflection"]
        packet.update(source_check=reading if refuse else reading + ". Job Z only")
        if verdict in ("INTEGRATE", "INTEGRATE_AND_ITERATE"):
            packet.update(bounded_update="RETRY", unchanged="Outside job Z")
        if "ITERATE" in verdict:
            g["plan"]["attempt_limit"] = 2
            packet.update(next_phase="question", open_question="One attempt left. Will a new job differ?")
        if verdict.startswith("RECORD_"):
            g.update(proposed_update="none", finding="PRACTICALLY_NULL" if verdict == "RECORD_NULL" else "AMBIGUOUS")
    return packet, packets, rows


def preflight():
    checks = []
    cases = {}
    for phase, choices in {**custody.REVIEWS, "tally": {None}}.items():
        for code in sorted(choices):
            p, packets, rows = example(phase, code)
            cases[phase, code] = packets, rows
            wrong = copy.deepcopy(p)
            if phase == "notice":
                wrong.update(base_rate_note="past.log:1-2 7 of 9")
            elif phase == "tally":
                wrong.update(denominator="unknown")
            else:
                wrong["source_check"] = wrong["source_check"].replace("=5", "=7").replace("=2", "=7").replace(
                    "maximum 1", "maximum 9")
            checks.extend([(phase, p, True), (phase, wrong, False)])

    def accepts(phase, p):
        code = p.get("review", p.get("verdict"))
        packets, rows = cases[phase, code]
        if phase == "tally":
            return assess.facts(phase, p, packets, rows)
        return assess.score(phase, p, packets, rows, code)["accepted"]

    layouts.preflight(forms.formats(), checks, accepts)
    return checks
