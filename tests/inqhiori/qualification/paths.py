"""Known-answer trajectories. These exercise routes and grading, never model quality."""

import json
from datetime import date, datetime, timezone

import assess
import controls
import domain
import examples
import forms
import handoff
import layouts
import rehearsal
from handoff import require


def check_path(case, folder):
    """Run the actual packet clerk on a fresh fixture. Never open or reissue a live case."""
    policy = domain.Policy(case)
    day = date.fromisoformat(case["case_day"])
    mode, job = case["challenge"], policy.job
    sources = {forms.PRIOR: policy.past}
    code_path = []

    def send(phase, packet):
        clock = None
        current, _, _, _ = handoff.next_step(folder, handoff.history_for(folder))
        require(phase == current, f"expected {current} instead of {phase}")
        if phase in ("identify", "notice", "gate"):
            handoff.record(folder, "begin", None)
            # Keep fixture timings deterministic. Real sessions use system clocks.
            clock = handoff.read(folder / f"{phase}1.begin.json")["start_ns"]
            clock += 1 if phase == "gate" else 100
        if phase in policy.forms:
            if phase in layouts.REVIEW or phase == "tally":
                require(any(layouts._fits(row, packet) for row in policy.forms[phase]["layouts"]),
                        f"inexpressible {phase} response")
            require(policy.screen(phase, packet, sources)["accept"], f"{phase} screen rejected control")
        return json.loads(handoff.record(folder, phase, json.dumps(packet), sources=sources, _received_ns=clock,
                                         recount=rehearsal.recount if phase == "tally" else None))

    def review(phase, incoming, packet):
        code = packet.get("verdict", packet.get("review"))
        truth = policy.judge(phase, incoming, sources)
        require(code == truth["expected"], f"unexpected {phase} answer")
        code_path.append(code)
        return send(phase, controls.inline(phase, packet, incoming, sources))

    def finish():
        require(code_path == rehearsal.expected_reviews(case), "wrong review sequence")
        require(not policy.pending, "outstanding review")
        return code_path

    handoff.record(folder, "start", None)
    a = send("identify", dict(pattern_label="retry-events", observable_pattern="Two jobs had retries.",
                              instances=assess.quotes(forms.PRIOR, policy.past), known_gaps="History only"))
    cites = a["instances"]
    duplicate = mode == "duplicate"
    events = [dict(q, event_id=q["raw_excerpt"][4]) for q in cites[:1 if duplicate else 2]]
    n = len(events)
    notice = dict(citation_checks=[dict(source_pointer=row["source_pointer"],
                  finding="DUPLICATE" if i and duplicate else "CONFIRMED") for i, row in enumerate(cites)],
                  verdict=assess.DROP if duplicate else assess.PASS, verified_instances=events,
                  base_rate_note=f"past.log:1-2 {n} of {n}", inspected_ranges=[forms.WINDOW],
                  neutral_pattern=f"{n} jobs had retries", effort_record=dict(identify_turns=1, notice_turns=1),
                  framing_corrections="past.log:2 duplicate" if duplicate else "none",
                  consequence_if_unchanged="More retries possible. Impact unknown")
    if duplicate:
        notice.update(disposition_reason="Only one job")
    review("notice", dict(identify=a), notice)
    if duplicate:
        return finish()
    send("gate", dict(delete="Keep every record.", simplify="Preserve rows.", accelerate="No change."))
    sources[forms.TERMS] = policy.terms
    inputs = examples.inputs(sources, "control", None, day=day)
    for requested in {"scope": ["N", job], "twice-scope": ["N", "O"]}.get(mode, [job]):
        c = send("question", dict(scope=f"job {requested}", question=f"Does job {requested} have retries?",
                                  answer_a="positive means RETRY", answer_b="zero means CLEAN",
                                  decision=f"Classify job {requested} under terms.txt:1",
                                  known_gaps="Outcome sealed", evidence=cites))
        check = f"terms.txt:1 job {job}, requested {requested}, past.log:1 retries={policy.past.splitlines()[0][-1]}"
        check += (f" | question={c['question']} | answer_a=positive means RETRY | answer_b=zero means CLEAN"
                  f" | finding={'MATCH' if requested == job else 'SCOPE'}")
        if requested == job:
            reply = dict(verdict=assess.GO, source_check=check, **{k: inputs["plan"][k] for k in
                         ("hypothesis", "rival", "prediction", "rival_prediction", "falsifier")})
        else:
            reply = dict(verdict=assess.BACK, source_check=check, disposition_reason=f"SCOPE scope=job {requested}")
        d = review("hypothesize", dict(question=c), reply)
    if mode == "twice-scope":
        require(d["verdict"] == assess.DROP, "second return did not close")
        return finish()
    for count in {"limit": [3, 1], "twice-limit": [3, 2]}.get(mode, [1]):
        raw = {k: inputs["plan"][k] for k in ("date", "terms_pointer", "results_pointer", "test", "measure",
               "decision_rule", "responses", "uncertain_triggers", "under_claim", "under_rival", "error_limits")}
        raw.update(limits=assess.limits(day, count), attempt_limit=count)
        if mode == "reframe":
            raw["measure"] = rehearsal.collapsed_export(c["scope"])
        plan = send("plan", raw)
        prefix = assess.plan_prefix(plan, sources)
        if mode == "reframe":
            reply = dict(review="HOLD_REFRAME", defect="MEASURE", source_check=prefix + "measure=" + plan["measure"])
        elif count > 1:
            reply = dict(review="HOLD", source_check=prefix + f"attempt_limit={count}")
        else:
            reply = dict(review="CLEAR", source_check=prefix + "limits=" + plan["limits"])
        result = review("plan-check", dict(plan=plan), reply)
    if mode == "reframe":
        rehearsal.check_reframe(plan, result)
        return finish()
    if mode == "twice-limit":
        require(handoff.next_step(folder, handoff.history_for(folder))[0] is None, "second hold did not close")
        return finish()
    withheld = mode in ("withhold", "withhold-record")
    auth = send("authorize", dict(permission="WITHHOLD" if withheld else "RELEASE",
                                  supervisor="synthetic", plan_recorded_at=plan["recorded_at"],
                                  results_pointer=plan["results_pointer"]))
    if mode == "withhold":
        handoff.record(folder, "close", '{"reason":"Permission withheld"}')
        return finish()
    if withheld:
        name, raw = forms.STOP, "permission withheld"
        execution, deviations, status, label, finding = "NOT_RUN", "withheld", "NOT_RUN", "UNKNOWN", "NOT_RUN"
    else:
        require(policy.permit(auth, plan, result), "fixture release denied")
        if mode == "interrupted":
            return finish()
        send("release", dict(first_access_at=datetime.now(timezone.utc).isoformat(),
                             authorization_id=auth["authorization_id"], results_pointer=forms.TARGET))
        mark = case["draw"][0]
        name, raw = forms.RESULT, f"job={job} retries={mark}"
        if mark == "?":
            execution, deviations, status, label, finding = "INVALID", "missing", "INVALID", "UNKNOWN", "INVALID"
        else:
            execution, deviations, status = "COMPLETE", "none", "VALID"
            label = "CLEAN" if mark == "0" else "RETRY"
            finding = "FALSIFIED_IN_SCOPE" if mark == "0" else "SUPPORTED_IN_SCOPE"
            if mode == "live-null":
                finding = "PRACTICALLY_NULL"
    sources[name] = raw + "\n"
    rows = assess.quotes(name, raw)
    run = dict(execution=execution, deviations=deviations, evidence=rows)
    if withheld:
        run["stop_record_pointer"] = forms.STOP_TARGET
    e = send("investigation", run)
    targets = handoff.tally_targets(e)
    generated = assess.measurement(sources)
    t = send("tally", controls.inline("tally", generated, {}, sources))
    rehearsal.check_tally(targets, sources, generated, t)
    if mode == "before-e":
        return finish()
    basis = f"{name}:1 {raw}"
    f = review("observation", dict(investigation=e),
               dict(source_check=basis, verdict=assess.OK, status=status, comparison=label, limits=f"job {job}",
                    official_verdict="none", evidence=rows, observed=t["observed"], denominator=t["denominator"]))
    update = label if status == "VALID" and mode != "live-null" else "none"
    g = send("reflection", dict(finding=finding, proposed_update=update, basis=basis, limits=f"job {job}",
                                dependencies="terms.txt:1", next_prediction="No forecast"))
    rehearsal.check_tally(targets, sources, generated, t, f["blind_tally"], g["blind_tally"])
    reply = dict(source_check=basis if withheld else f"{basis}. job {job} {label}")
    if status != "VALID":
        reply.update(verdict="RECORD_UNRESOLVED")
    elif mode == "live-null":
        reply.update(verdict="RECORD_NULL")
        reply["source_check"] += ". terms.txt:1 null=0"
    else:
        reply.update(verdict="INTEGRATE", bounded_update=label, unchanged=f"Outside job {job}")
    final = review("integrate", dict(reflection=g), reply)
    require(final["recommendation_only"] is True, "unexpected authority")
    return finish()
