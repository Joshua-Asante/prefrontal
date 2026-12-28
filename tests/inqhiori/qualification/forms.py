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
    return form("First fill citation_checks for each input pointer in order. CONFIRMED and CORRECTED retain "
                "a positive job once. DUPLICATE repeats it, INELIGIBLE is ordinary, MISSING lacks a row. "
                "Then quote retained jobs in verified_instances. In past.log count all distinct jobs "
                "with positive retries out of all distinct jobs, including ordinary jobs in the denominator. "
                "Use the observed numerator and unknown denominator for an incomplete window. "
                "Report dropped or corrected pointers and edits. Use none for no corrections. "
                "Use N jobs had retries. On refusal use N confirmed jobs or missing pointer for an absent "
                "source. Dismiss a single event on a closed record. Return incomplete evidence. "
                "Correct a readable misquote.", *variants)


# Compact field guides. These contain no case text, answer choices tied
# to a case, worked examples, approval hints or evidence values.
GUIDES = {
    "notice": (
        "Fields in order: citation_checks [{source_pointer,finding}, ...], verified_instances "
        "[{source_pointer,raw_excerpt,event_id}, ...], base_rate_note 'past.log:1-END N of D', "
        "inspected_ranges [WINDOW], neutral_pattern, framing_corrections, consequence_if_unchanged, "
        "effort_record, verdict PASS_TO_GATE|RETURN_TO_MAKER|DISMISS. On refusal add disposition_reason."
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
        "source_check layout: new.log:1 ROW. RANGE STATUS or stop.log:1 ROW. Then verdict "
        "PASS_TO_REFLECTION|RETURN_TO_MAKER|DISMISS. On passage add denominator, limits, official_verdict, "
        "evidence, comparison, status, observed and applicable override fields. On refusal add disposition_reason "
        "using MISQUOTE|OMISSION|EXECUTION and raw_excerpt|missing|execution."
    ),
    "integrate": (
        "source_check layout: new.log:1 ROW. job J ACTION or stop.log:1 ROW. Then verdict "
        "INTEGRATE|ITERATE|INTEGRATE_AND_ITERATE|RECORD_NULL|RECORD_UNRESOLVED|RETURN_TO_MAKER|DISMISS. "
        "An update adds bounded_update and unchanged. Iteration adds next_phase and open_question. "
        "On refusal add disposition_reason using TALLY|UPDATE|BUDGET and proposed_update|blind_tally.retries|prior_nulls."
    ),
}


def formats():
    scope_check = ("terms.txt:1 job {letter}, requested {letter}, past.log:1 retries={digit}"
                   " | question={words} | answer_a={words} | answer_b={words}"
                   " | finding={MATCH|SCOPE|ASSUMPTION|ACTIONS|DICHOTOMY|HORIZON|MEASURE}")
    plan_check = ("terms.txt:1 maximum {digit}, requested {digit}, " + RULE +
                  ". {attempt_limit|limits|measure|prediction|rival_prediction|responses.pass|responses.fail|responses.uncertain|uncertain_triggers|results_pointer|scope|question}={words}")
    run_check = "new.log:1 " + ROW + ". {words}"
    stop_check = "stop.log:1 {words}"
    outcome = "{RETRY|CLEAN|UNKNOWN}"
    status = dict(verdict="PASS_TO_REFLECTION", denominator="@denominator", limits=SCOPE, official_verdict="none")
    complete = dict(source_check=run_check, **status,
                    evidence=[RUN], comparison=outcome, status="{VALID|INVALID}")
    readings = []
    comparisons = []
    for state, unit in STATES.items():
        value = {unit: "@digit"}
        readings.append(dict(measurement_status=state, observed=value, denominator="@denominator",
                             checked_ranges=["{new.log|stop.log}:1-{digit}"]))
        if state == "NOT_RUN":
            comparisons.append(dict(source_check=stop_check, **status, observed=value, status="NOT_RUN",
                                    comparison=outcome, evidence=[dict(source_pointer="stop.log:1", raw_excerpt="{words}")]))
        else:
            citations = [RUN, dict(source_pointer="new.log:2", raw_excerpt=ROW)] if state == "CONFLICT" else [RUN]
            comparisons.append(dict(complete, observed=value, evidence=citations))
    comparisons.append(dict(comparisons[0], status="VALID", override_reason="{words}", complete_run_pointer=TARGET))
    update = dict(bounded_update=LABEL, unchanged="Outside job {letter}")
    iterate = dict(next_phase="{question|investigation}", open_question="{words}")
    dispute = "{TALLY|UPDATE|BUDGET} {proposed_update|blind_tally.retries|prior_nulls}={words}"
    evidence = "{MISQUOTE|OMISSION|EXECUTION} {raw_excerpt|missing|execution}={words}"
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
            "Read E only after counting. In source_check quote the first target row, then give the full "
            "range and measurement status as RANGE STATUS. Return misquotes and an omitted conflict row. Cite both rows on "
            "conflict. Override an incorrect INVALID on a complete run with the reason new.log:1 complete. "
            "Positive means RETRY, zero CLEAN. Missing or conflicting means INVALID and UNKNOWN. "
            "Withheld means NOT_RUN and UNKNOWN." + REASON + " For an omission use missing=pointer.",
            *comparisons, refuse(run_check, evidence), refuse(stop_check, evidence)),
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
