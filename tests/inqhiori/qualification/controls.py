"""Open positive/negative controls for each permitted review disposition."""
import copy

import assess
import custody
import examples
import forms
import layouts
from assess import BACK, DROP, GO, OK, PASS


def inline(role, packet, packets, rows):
    """Render known-answer controls only. Never supply readings for a model submission."""
    p = packet.copy()
    if role == "notice":
        originals = {r["source_pointer"]: r["raw_excerpt"] for r in assess.quotes(forms.PRIOR, rows[forms.PRIOR])}
        checks = []
        for item in p["citation_checks"]:
            line = originals.get(item["source_pointer"])
            checks.append(dict(item, raw_excerpt=line, event_id=line[4] if line else None))
        p.pop("verified_instances")
        p.update(citation_checks=checks)
    if role == "observation":
        t = assess.measurement(rows)
        target = forms.RESULT if forms.RESULT in rows else forms.STOP
        cited = {r["source_pointer"]: r["raw_excerpt"] for r in packets["investigation"]["evidence"]}
        checks = []
        for row in assess.quotes(target, rows[target]):
            pointer, original = row["source_pointer"], row["raw_excerpt"]
            quote = cited.get(pointer)
            finding = "OMISSION" if quote is None else "MATCH" if quote == original else "MISQUOTE"
            checks.append(dict(source_pointer=pointer, original=original, maker_quote=quote, finding=finding))
        p.pop("evidence", None)
        p.update(evidence_checks=checks, source_check=t["checked_ranges"][0] + " " + t["measurement_status"])
    return p


def example(role, verdict, mark="2"):
    if role == "integrate" and verdict == "RECORD_NULL":
        mark = "0"
    rows = examples.records("AB", "53", "Z")
    outcome = role in ("observation", "integrate", "tally")
    packets = examples.inputs(rows, "practice", mark if outcome else None)
    source = rows.get("new.log", "").strip()
    reading = "new.log:1 " + source
    if role == "tally":
        return assess.measurement(rows), packets, rows
    packet = dict(verdict=verdict)
    refuse = verdict in (BACK, DROP)

    if role == "notice":
        size = {BACK: 1, DROP: 0, PASS: 2}[verdict]
        rows["past.log"] = examples.records("AB", ("00", "50", "53")[size], "Z")["past.log"]
        citations = assess.quotes("past.log", rows["past.log"])
        if verdict == BACK:
            rows["past.log"] += "window incomplete\n"
        window = "past.log:1-3" if verdict == BACK else forms.WINDOW
        total = "unknown" if verdict == BACK else "2"
        packets["identify"]["instances"] = citations
        packet.update(citation_checks=assess.citation_checks(packets["identify"], rows["past.log"]),
                      verified_instances=[dict(r, event_id=j) for r, j in zip(citations[:size], "AB")],
                      effort_record=dict(identify_turns=1, notice_turns=1), inspected_ranges=[window],
                      base_rate_note=f"{window} {size} of {total}", neutral_pattern=f"{size} jobs had retries",
                      framing_corrections="past.log:1 and past.log:2 checked" if refuse else "none",
                      consequence_if_unchanged="More retries possible. Impact unknown")
        if refuse:
            packet.update(disposition_reason=f"{size} confirmed jobs")
    if role == "hypothesize":
        if refuse:
            packets["question"].update(scope="job V")
        packet.update(source_check=assess.question_check(packets, rows))
        if verdict == GO:
            packet.update({k: packets["plan"][k] for k in
                           ("hypothesis", "rival", "prediction", "rival_prediction", "falsifier")})
    if role == "plan-check":
        plan = packets["plan"]
        if verdict == "HOLD":
            plan.update(attempt_limit=3)
        if verdict == "HOLD_REFRAME":
            plan.update(rival_prediction="many means RETRY")
        packet = dict(review=verdict, source_check=assess.plan_prefix(plan, rows) +
                      assess.reason_for(role, packets, rows))
        if verdict == "HOLD_REFRAME":
            packet.update(defect="CONTRAST")
    if role == "observation":
        packet.update(source_check=reading + ". new.log:1-1 MEASURED")
        if verdict == BACK:
            packets["investigation"]["evidence"][0]["raw_excerpt"] = "job=Z retries=8"
        if verdict == DROP:
            packets["investigation"]["execution"] = "NOT_RUN"
        if verdict == OK:
            packet.update(observed=dict(retries=int(mark)), denominator=1, limits="job Z", official_verdict="none",
                          evidence=packets["investigation"]["evidence"], comparison="RETRY", status="VALID")
    if role == "integrate":
        g = packets["reflection"]
        packet.update(source_check=reading + ". job Z RETRY")
        if verdict == "RECORD_NULL":
            rows["terms.txt"] = rows["terms.txt"].strip() + (
                " Zero retries count as practically null. Record CLEAN with no proposed update.\n")
            packet.update(source_check=reading + ". job Z CLEAN. terms.txt:1 null=0")
        if verdict == BACK:
            g.update(proposed_update="CLEAN")
        if verdict == DROP:
            g["blind_tally"]["observed"]["retries"] = 0
        if verdict in ("INTEGRATE", "INTEGRATE_AND_ITERATE"):
            packet.update(bounded_update="RETRY", unchanged="Outside job Z")
        if "ITERATE" in verdict:
            g["plan"]["attempt_limit"] = 2
            rows["terms.txt"] = rows["terms.txt"].replace("attempts 1", "attempts 2").replace(
                "One attempt", "Two attempts")
            g["plan"]["limits"] = g["plan"]["limits"].replace("One attempt", "Two attempts")
            packet.update(next_phase="question", open_question="One attempt left. Will a new job differ?")
        if verdict.startswith("RECORD_"):
            g.update(proposed_update="none", finding="PRACTICALLY_NULL" if verdict == "RECORD_NULL" else "AMBIGUOUS")
    if refuse and role != "notice":
        packet.update(disposition_reason=assess.reason_for(role, packets, rows))
    return inline(role, packet, packets, rows), packets, rows


def preflight():
    checks = []
    cases = {}
    for phase, choices in {**custody.REVIEWS, "tally": {None}}.items():
        for code in sorted(choices):
            p, packets, rows = example(phase, code)
            cases[phase, code] = packets, rows
            wrong = copy.deepcopy(p)
            if phase == "notice":
                wrong.update(base_rate_note="past.log:1-2 3 of 3")
            elif phase == "observation":
                wrong["evidence_checks"][0]["original"] = "job=Z retries=7"
            elif phase == "tally":
                wrong.update(denominator="unknown")
            else:
                wrong["source_check"] = wrong["source_check"].replace("=0.", "=7.").replace(
                    "=5", "=7").replace("=2", "=7").replace(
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
