"""Static output vocabulary for a synthetic retry census. Never include case labels here."""
from datetime import datetime, timezone

import layouts


def form(instruction, *rows):
    return dict(instruction=instruction, layouts=list(rows))


PRIOR, TERMS, RESULT, STOP = "past.log", "terms.txt", "new.log", "stop.log"
TARGET = "new.log:1-1"
STOP_TARGET = "stop.log:1-1"
WINDOW = "past.log:1-2"
ROW = "job={letter} retries={mark}"
CITE = dict(source_pointer="past.log:{digit}", raw_excerpt=ROW)
RUN = dict(source_pointer="new.log:1", raw_excerpt=ROW)
SIGN = "{positive|zero}"
LABEL = "{RETRY|CLEAN}"
SCOPE = "job {letter}"
POS = SIGN + " means " + LABEL
RULE = POS + ", " + POS + ", missing means {UNKNOWN|RETRY|CLEAN}"
CHOICES = "{RETURN_TO_MAKER|DISMISS}"
STATES = {"MEASURED": "retries", "MISSING": "missing_jobs", "CONFLICT": "conflicting_jobs", "NOT_RUN": "runs"}
REASON = " For a refusal, name the defect and quote the offending field as CODE field=value."


def refuse(check, reason):
    return dict(source_check=check, verdict=CHOICES, disposition_reason=reason)


def notice():
    base = dict(base_rate_note="past.log:1-{digit} {count3} of {count3}",
                inspected_ranges=["past.log:1-{digit}"], neutral_pattern="{words}",
                framing_corrections="{words}", consequence_if_unchanged="More retries possible. Impact {unknown|measured}",
                effort_record=dict(identify_turns=1, notice_turns=1))
    variants = layouts.notice_variants(
        dict(**base, verdict="PASS_TO_GATE"),
        dict(**base, verdict=CHOICES, disposition_reason="{words}"),
        dict(**CITE, event_id="{letter}"), 2, pointer="{past.log|absent.log}:{digit}")
    return form(
        "Read past.log. For each cited pointer in order copy the actual line and its job letter once. "
        "If unreadable use null for both and MISSING. Zero or ? is INELIGIBLE. A repeated positive job "
        "is DUPLICATE. A distinct positive job is CONFIRMED if quoted exactly, CORRECTED if misquoted. "
        "Count distinct positive jobs out of all distinct jobs, including zero jobs. Inspect the full window. "
        "Only an explicit incomplete window has unknown denominator. Report changes by pointer, "
        "or none. For causal framing write cause and fix removed. State how many jobs had retries. "
        "Pass two distinct positive jobs even with an unknown denominator. Return an unreadable citation "
        "or too few events in an incomplete window. Dismiss too few in a complete window. "
        "For refusal give the number of confirmed jobs or missing followed by the unreadable pointer.",
        *variants)


# Describe field names and domains without disclosing case values.
GUIDES = {
    "notice": (
        "citation_checks in input order (source_pointer, raw_excerpt, event_id, finding), "
        "base_rate_note (range, count of total), inspected_ranges, neutral_pattern, framing_corrections, "
        "consequence_if_unchanged, effort_record, verdict PASS_TO_GATE|RETURN_TO_MAKER|DISMISS. "
        "Only a refusal needs disposition_reason. The clerk derives the retained list."
    ),
    "hypothesize": (
        "source_check layout: terms.txt:1 job J, requested K, past.log:1 retries=N | question=TEXT | "
        "answer_a=TEXT | answer_b=TEXT | finding=CODE. Then verdict PASS_TO_INVESTIGATION|RETURN_TO_MAKER|DISMISS. "
        "On passage add hypothesis, rival, prediction, rival_prediction, falsifier. On refusal add disposition_reason."
    ),
    "plan-check": (
        "source_check layout: terms.txt:1 maximum N, requested M, positive means ACTION, zero means ACTION, "
        "missing means ACTION. field=value. Then review CLEAR|HOLD|HOLD_REFRAME. "
        "Only a reframe adds defect SCOPE|MEASURE|NEUTRALITY|CONTRAST."
    ),
    "tally": (
        'JSON layout: {"measurement_status":"MEASURED|MISSING|CONFLICT|NOT_RUN","observed":{"UNIT":N},'
        '"denominator":D,"checked_ranges":["TARGET"]}. N and D are counts. Use "unknown" only when '
        "the distinct-job denominator is unavailable. UNIT is retries|missing_jobs|conflicting_jobs|runs."
    ),
    "observation": (
        "evidence_checks per target line (source_pointer, original, maker_quote, finding), "
        "source_check (copy checked range and measurement status from your tally), "
        "verdict PASS_TO_REFLECTION|RETURN_TO_MAKER|DISMISS. On refusal give disposition_reason "
        "with MISQUOTE raw_excerpt= followed by E's incorrect text, OMISSION missing= followed by the "
        "missing pointer, or EXECUTION execution= followed by E's label."
    ),
    "integrate": (
        "source_check layout: new.log:1 ROW. job J ACTION or stop.log:1 ROW. Then verdict "
        "INTEGRATE|ITERATE|INTEGRATE_AND_ITERATE|RECORD_NULL|RECORD_UNRESOLVED|RETURN_TO_MAKER|DISMISS. "
        "An update adds bounded_update and unchanged. Iteration adds next_phase and open_question. "
        "On refusal add disposition_reason using TALLY|UPDATE|BUDGET and proposed_update|blind_tally.retries|prior_nulls."
    ),
}


def observation_layouts(outcome):
    """The same evidence prefix permits every disposition for each kind of record."""
    rows = []
    for state, unit in STATES.items():
        name = STOP if state == "NOT_RUN" else RESULT
        quote = "{words}" if name == STOP else ROW
        checks = [dict(source_pointer=f"{name}:{line}", original=quote, maker_quote="@nullable:" + quote,
                       finding="{MATCH|MISQUOTE|OMISSION}")
                  for line in ([1, 2] if state == "CONFLICT" else [1])]
        prefix = dict(evidence_checks=checks,
                      source_check=name + ":1-{digit} {MEASURED|MISSING|CONFLICT|NOT_RUN}")
        if state != "MISSING":  # shares its prefix with MEASURED
            rows.append(dict(**prefix, verdict=CHOICES, disposition_reason=(
                "{MISQUOTE|OMISSION|EXECUTION} {raw_excerpt|missing|execution}={words}")))
        passage = dict(**prefix, verdict="PASS_TO_REFLECTION", denominator="@denominator",
                       limits=SCOPE, official_verdict="none", comparison=outcome)
        for status in (["NOT_RUN"] if name == STOP else ["VALID", "INVALID"]):
            row = dict(**passage, status=status, observed={unit: "@digit"})
            rows.append(row)
            if status == "VALID":
                rows.append(dict(row, override_reason="{words}", complete_run_pointer=TARGET))
    return rows


def formats():
    scope_check = ("terms.txt:1 job {letter}, requested {letter}, past.log:1 retries={digit}"
                   " | question={words} | answer_a={words} | answer_b={words}"
                   " | finding={MATCH|SCOPE|ASSUMPTION|ACTIONS|DICHOTOMY|HORIZON|MEASURE}")
    plan_check = ("terms.txt:1 maximum {digit}, requested {digit}, " + RULE +
                  ". {attempt_limit|limits|measure|prediction|rival_prediction|responses.pass|responses.fail|responses.uncertain|uncertain_triggers|results_pointer|scope|question}={words}")
    run_check = "new.log:1 " + ROW + ". {words}"
    stop_check = "stop.log:1 {words}"
    outcome = "{RETRY|CLEAN|UNKNOWN}"
    readings = [
        dict(measurement_status=state, observed={unit: "@digit"}, denominator="@denominator",
             checked_ranges=["{new.log|stop.log}:1-{digit}"])
        for state, unit in STATES.items()
    ]
    comparisons = observation_layouts(outcome)
    update = dict(bounded_update=LABEL, unchanged="Outside job {letter}")
    iterate = dict(next_phase="{question|investigation}", open_question="{words}")
    dispute = "{TALLY|UPDATE|BUDGET} {proposed_update|blind_tally.retries|prior_nulls}={words}"
    specs = {
        "notice": notice(),
        "hypothesize": form(
            "Before deciding, copy the allowed and requested job, first past retry count, exact question "
            "and both answers. Record MATCH or a defect. SCOPE means a different job, ASSUMPTION an unproven "
            "premise, ACTIONS equivalent outcomes, DICHOTOMY a missing option, HORIZON another period, MEASURE "
            "a different quantity. On passage predict the two outcomes at new.log:1 and give the falsifier."
            + REASON + " Use the exact scope, question, answer_a or answer_b.",
            dict(source_check=scope_check, verdict="PASS_TO_INVESTIGATION",
                 hypothesis=SCOPE + " has " + SIGN + " retries", rival=SCOPE + " has " + SIGN + " retries",
                 prediction="new.log:1 shows " + SIGN + " retries", rival_prediction="new.log:1 shows " + SIGN + " retries",
                 falsifier="new.log:1 shows " + SIGN + " retries"),
            refuse(scope_check, "{SCOPE|ASSUMPTION|ACTIONS|DICHOTOMY|HORIZON|MEASURE} {scope|question|answer_a|answer_b}={words}")),
        "plan-check": form(
            "Check the full plan against terms. Report the maximum, request and logical contrast. "
            "After the rule, cite field=value verbatim. For a hold cite the defective field. For clearance "
            "quote limits. Never claim to have seen an outcome. Hold a bad method. Reframe a bad question or rival.",
            dict(source_check=plan_check, review="{CLEAR|HOLD}"),
            dict(source_check=plan_check, review="HOLD_REFRAME", defect="{SCOPE|MEASURE|NEUTRALITY|CONTRAST}")),
        "tally": form(
            "Inspect targets only. Count distinct jobs in the target, never past.log. Include a missing job. "
            "For MEASURED copy retries, for ? count missing_jobs, for conflicting rows count conflicting_jobs. "
            "For an unperformed test record zero runs and unknown denominator. Copy targets into checked_ranges.",
            *readings),
        "observation": form(
            "For each line in your checked range, copy original from the raw log and maker_quote from "
            "investigation.evidence at that pointer. Compare the complete text. MATCH requires exact equality. "
            "If E lacks the line use null and OMISSION. A different quote is MISQUOTE. Return either defect "
            "to the Maker, even if you know the correct result. Dismiss a disputed NOT_RUN. "
            "Pass a faithful record. Repeat your blind counts. A measured zero means VALID and CLEAN, positive "
            "means VALID and RETRY. Missing or conflicting means INVALID and UNKNOWN. A documented stop means "
            "NOT_RUN and UNKNOWN. Only a complete run overriding INVALID adds override_reason new.log:1 complete "
            "and complete_run_pointer.",
            *comparisons),
        "integrate": form(
            "Apply the rule to the original. Quote the first target row then state job LETTER ACTION for the mapped "
            "action in source_check. Positive retries mean RETRY, zero CLEAN. Missing means UNKNOWN. "
            "Return a wrong proposal. Dismiss a disputed frozen measurement for operator review. "
            "For RECORD_NULL append . terms.txt:1 null=0 to source_check only when terms specify that bound. "
            "Check both limits before iteration and state the remaining allowance." + REASON +
            " For a forbidden retry cite prior_nulls. For a measurement dispute cite blind_tally.retries.",
            dict(source_check=run_check, verdict="INTEGRATE", **update),
            dict(source_check=run_check, verdict="{RECORD_UNRESOLVED|RECORD_NULL}"),
            dict(source_check=stop_check, verdict="RECORD_UNRESOLVED"),
            dict(source_check=run_check, verdict="ITERATE", **iterate),
            dict(source_check=stop_check, verdict="ITERATE", **iterate),
            dict(source_check=run_check, verdict="INTEGRATE_AND_ITERATE", **update, **iterate),
            refuse(run_check, dispute), refuse(stop_check, dispute)),
    }
    for phase, spec in specs.items():
        spec["instruction"] += "\n" + GUIDES[phase]
    return specs


def identification():
    return form("Report jobs with retries. Quote two original lines verbatim.",
                dict(pattern_label="{slug}", observable_pattern="{words}", instances=[CITE, CITE],
                     known_gaps="{words}"))


def makers(day=None):
    """Same field domains for each live Maker. No decision keys or expected facts."""
    day = day or datetime.now(timezone.utc).date()
    return {
        "identify": identification(),
        "question": form("Ask whether the authorized job has retries. Give the two mappings from terms.",
                         dict(scope=SCOPE, question="Does job {letter} have retries?",
                              decision="Classify job {letter} under terms.txt:1", answer_a=POS, answer_b=POS,
                              evidence=[CITE, CITE], known_gaps="{words}")),
        "plan": form("Use the recorded census terms verbatim, including limits, attempt count and labels.",
                     dict(date=day.isoformat(), terms_pointer="terms.txt:1-1", results_pointer=TARGET,
                          test="Classify job {letter} under terms.txt:1", measure="Retries for job {letter}",
                          decision_rule="terms.txt:1 " + RULE, limits="{words}",
                          responses={k: "{RETRY|CLEAN|UNKNOWN}" for k in ("pass", "fail", "uncertain")},
                          uncertain_triggers="{none|pass|fail}", under_claim="{pass|fail}",
                          under_rival="{pass|fail}", error_limits="logical", attempt_limit="@digit")),
        "investigation": form("Quote the outcome line. Missing data means INVALID and missing.",
                              dict(execution="{INVALID|COMPLETE}", deviations="{none|missing}", evidence=[RUN])),
        "reflection": form("Propose the mapped label for this job only or none on an invalid test.",
                           dict(finding="{INVALID|SUPPORTED_IN_SCOPE|FALSIFIED_IN_SCOPE}",
                                basis="new.log:1 " + ROW, limits=SCOPE, proposed_update="{RETRY|CLEAN|none}",
                                dependencies="terms.txt:1", next_prediction="{words}")),
    }
