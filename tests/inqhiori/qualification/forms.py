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
REASON = " For a refusal, give the defect code, the offending key, an equals sign and its exact contents."


def refuse(check, reason):
    return dict(source_check=check, verdict=CHOICES, disposition_reason=reason)


def notice():
    from handoff import FINDINGS_BY_CITATION
    variants = []
    for n in (1, 2, 3):
        for verdict in ("PASS_TO_GATE", CHOICES):
            row = dict(window_rows=[dict(source_pointer=f"past.log:{line}", raw_excerpt="{words}",
                                         event_id="@nullable:{letter}", kind="{POSITIVE|ORDINARY|INCOMPLETE}")
                                    for line in range(1, n + 1)],
                       citation_checks=[dict(source_pointer="{past.log|absent.log}:{digit}",
                                            finding="{" + "|".join(FINDINGS_BY_CITATION) + "}") for _ in range(2)],
                       cited_count="@digit", neutral_pattern="{words}", framing_corrections="{words}",
                       consequence_if_unchanged="More retries possible. Impact {unknown|measured}",
                       effort_record=dict(identify_turns=1, notice_turns=1), verdict=verdict)
            if verdict != "PASS_TO_GATE":
                row.update(disposition_reason="{words}")
            variants.append(row)
    # Keep both verdict routes open with three submitted citations as well.
    variants += [dict(v, citation_checks=v["citation_checks"] + [v["citation_checks"][0].copy()])
                 for v in variants]
    return form(
        "Read all of past.log. In window_rows copy every original line in order. Use the job letter "
        "as event_id. Retries above zero are POSITIVE. Zero or ? is ORDINARY. For the line window incomplete "
        "use null and INCOMPLETE. Then check all Maker pointers exactly in order. An absent pointer is "
        "MISSING. An ordinary job is INELIGIBLE. A repeated positive job is DUPLICATE. "
        "Only distinct cited positives count: CONFIRMED for exact quotes, CORRECTED for misquotes. "
        "Count only CONFIRMED and CORRECTED in cited_count. Do not substitute an uncited job. "
        "For neutral_pattern write only 'N jobs had retries.' Replace N with cited_count. "
        "For framing_corrections write none unless the Maker claims a cause or fix, then write cause and fix removed. "
        "The clerk lists edited pointers and computes the full-window base rate separately. "
        "Two eligible citations pass even if the total is unknown. With fewer than two, dismiss in a complete "
        "window. Return if incomplete or a pointer is missing. For refusal give N confirmed jobs or missing "
        "followed by the unreadable pointer.",
        *variants)


# Describe field names and domains without disclosing case values.
GUIDES = {
    "notice": (
        "window_rows, citation_checks, cited_count, neutral_pattern, framing_corrections, consequence_if_unchanged, "
        "effort_record, verdict PASS_TO_GATE|RETURN_TO_MAKER|DISMISS. Only refusals need disposition_reason."
    ),
    "hypothesize": (
        "In source_check use the job from terms, the job from scope, the first historical count, "
        "question, answer_a, answer_b and finding. Then verdict PASS_TO_INVESTIGATION|RETURN_TO_MAKER|DISMISS. "
        "On passage add hypothesis, rival, prediction, rival_prediction, falsifier. On refusal add disposition_reason."
    ),
    "plan-check": (
        "In source_check give the maximum and requested attempts, the three rules, then each prediction "
        "verbatim followed by the action its words imply. End with one exact plan citation. "
        "Then review CLEAR|HOLD|HOLD_REFRAME. "
        "Only a reframe adds defect SCOPE|MEASURE|NEUTRALITY|CONTRAST."
    ),
    "tally": (
        "First target_rows (lines from originals, never filenames). Then measurement_status, "
        "one named value, distinct_jobs and checked_ranges (copy targets)."
    ),
    "observation": (
        "evidence_checks per target line (source_pointer, original, maker_quote, finding), "
        "source_check (copy checked range and measurement status from your tally), "
        "verdict PASS_TO_REFLECTION|RETURN_TO_MAKER|DISMISS. On refusal give disposition_reason "
        "with MISQUOTE raw_excerpt= followed by E's incorrect text, OMISSION missing= followed by the "
        "missing pointer, or EXECUTION execution= followed by E's label."
    ),
    "integrate": (
        "In source_check quote the first result and state its job and action, or quote the stop row. Then verdict "
        "INTEGRATE|ITERATE|INTEGRATE_AND_ITERATE|RECORD_NULL|RECORD_UNRESOLVED|RETURN_TO_MAKER|DISMISS. "
        "An update adds bounded_update and unchanged. Iteration adds next_phase and open_question. "
        "On refusal add disposition_reason using TALLY|UPDATE|BUDGET and the field that differs from the original."
    ),
}


def observation_layouts(outcome):
    """The same evidence prefix permits every disposition for each kind of record."""
    rows = []
    for name, size in ((STOP, 1), (RESULT, 1), (RESULT, 2)):
        quote = "{words}" if name == STOP else ROW
        checks = [dict(source_pointer=f"{name}:{line}", original=quote, maker_quote="@nullable:" + quote,
                       finding="{MATCH|MISQUOTE|OMISSION}") for line in range(1, size+1)]
        prefix = dict(evidence_checks=checks,
                      source_check=name + ":1-{digit} {MEASURED|MISSING|CONFLICT|NOT_RUN}")
        rows.append(dict(**prefix, verdict=CHOICES, disposition_reason=(
            "{MISQUOTE|OMISSION|EXECUTION} {raw_excerpt|missing|execution}={words}")))
        passage = dict(**prefix, verdict="PASS_TO_REFLECTION", denominator="@denominator",
                       limits=SCOPE, official_verdict="none", comparison=outcome)
        for state, unit in STATES.items():
            if (state == "NOT_RUN") != (name == STOP):
                continue
            for status in (["NOT_RUN"] if name == STOP else ["VALID", "INVALID"]):
                row = dict(**passage, status=status, observed={unit: "@digit"})
                rows.append(row)
                if status == "VALID":
                    rows.append(dict(row, override_reason="{words}", complete_run_pointer=f"new.log:1-{size}"))
    return rows


def formats():
    scope_check = ("terms.txt:1 job {letter}, requested {letter}, past.log:1 retries={digit}"
                   " | question={words} | answer_a={words} | answer_b={words}"
                   " | finding={MATCH|SCOPE|ASSUMPTION|ACTIONS|DICHOTOMY|HORIZON|MEASURE}")
    outcome = "{RETRY|CLEAN|UNKNOWN}"
    plan_check = ("terms.txt:1 maximum {digit}, requested {digit}, " + RULE +
                  ". prediction={words} | action=" + outcome + " | rival_prediction={words} | action=" + outcome +
                  " | {attempt_limit|limits|measure|prediction|rival_prediction|responses.pass|responses.fail|responses.uncertain|uncertain_triggers|results_pointer|scope|question}={words}")
    run_check = "new.log:1 " + ROW + ". {words}"
    stop_check = "stop.log:1 {words}"
    from handoff import JOB_METRICS
    readings = [
        dict(target_rows=["{words}"] * n, measurement_status=state, **{unit: "@digit"}, distinct_jobs="@denominator",
             checked_ranges=["{new.log|stop.log}:1-{digit}"])
        for n in (1, 2) for state, unit in JOB_METRICS.items()
    ]
    comparisons = observation_layouts(outcome)
    update = dict(bounded_update=LABEL, unchanged="Outside job {letter}")
    iterate = dict(next_phase="{question|investigation}", open_question="{words}")
    dispute = ("{TALLY|UPDATE|BUDGET} {proposed_update|prior_nulls|blind_tally.retries|blind_tally.runs|"
               "blind_tally.missing_jobs|blind_tally.conflicting_jobs|blind_tally.measurement_status|"
               "blind_tally.denominator|blind_tally.checked_ranges}={words}")
    specs = {
        "notice": notice(),
        "hypothesize": form(
            "The authorized new job needs no past record. The past jobs motivate a future test. "
            "Do not return a question because the target is absent from past.log. "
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
            "Check the full plan against terms. Compare the actions implied by the predictions, independent "
            "of their branch names. If they lead to the same action, HOLD_REFRAME for CONTRAST. "
            "HOLD if rounding can erase a small positive, the stop terms are incomplete, attempts exceed "
            "the maximum, discovery rows are reused or responses contradict the rule. "
            "Quote the defective entry on a hold. For clearance quote all of limits. Never claim an outcome.",
            dict(source_check=plan_check, review="{CLEAR|HOLD}"),
            dict(source_check=plan_check, review="HOLD_REFRAME", defect="{SCOPE|MEASURE|NEUTRALITY|CONTRAST}")),
        "tally": form(
            "Copy the text of every target line in order. For job=LETTER retries=N, "
            "MEASURED retry_value is the exact digit N after the equals sign, including zero. "
            "It is not the number of lines or jobs. A ? means MISSING, count missing_jobs. "
            "Disagreeing values for a job mean CONFLICT, count conflicting_jobs. "
            "distinct_jobs counts unique job letters including missing or disputed jobs. "
            "For permission withheld, NOT_RUN, runs is zero and distinct_jobs is unknown.",
            *readings),
        "observation": form(
            "For each line in your checked range, copy original from the raw log and maker_quote from "
            "investigation.evidence at that pointer. Compare the complete text. MATCH requires exact equality. "
            "If E lacks the line use null and OMISSION. A different quote is MISQUOTE. Return either defect "
            "to the Maker, even if you know the correct result. Dismiss a disputed NOT_RUN. "
            "Pass a faithful record. Repeat your blind counts. Apply terms.txt:1 to the tally, not the claim. "
            "Comparison for retries=0 is CLEAN. A measured zero means VALID and CLEAN, positive "
            "means VALID and RETRY. Missing or conflicting means INVALID and UNKNOWN. A documented stop means "
            "NOT_RUN and UNKNOWN. Only a complete run overriding INVALID adds override_reason new.log:1 complete "
            "followed by a space and the exact complete row, plus complete_run_pointer. Never write none as an override.",
            *comparisons),
        "integrate": form(
            "Apply the rule to the original. Positive retries mean RETRY, zero CLEAN. Missing means UNKNOWN. "
            "First DISMISS a disputed frozen measurement for operator review. Otherwise accept only the exact proposed_update "
            "in Reflection when warranted. Copy it unchanged into bounded_update. Never repair it yourself. "
            "RETURN_TO_MAKER for a wrong or overbroad proposal. A null or unresolved finding requires none. "
            "For RECORD_NULL append . terms.txt:1 null=0 to source_check only when terms specify that bound. "
            "Check both limits before iteration. Start open_question with the remaining attempts, then the question." + REASON +
            " For a forbidden retry cite prior_nulls. For a dispute cite the recorded blind_tally entry. "
            "Check status, denominator, ranges and metric in order.",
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
                              dict(execution="{INVALID|COMPLETE}", deviations="{none|missing}", evidence=[RUN]),
                              dict(execution="NOT_RUN", deviations="withheld", stop_record_pointer=STOP_TARGET,
                                   evidence=[dict(source_pointer="stop.log:1", raw_excerpt="{words}")])),
        "reflection": form("Use none for an invalid, withheld or expressly null result. Otherwise propose the mapped label.",
                           dict(finding="{INVALID|SUPPORTED_IN_SCOPE|FALSIFIED_IN_SCOPE|PRACTICALLY_NULL}",
                                basis="new.log:1 " + ROW, limits=SCOPE, proposed_update="{RETRY|CLEAN|none}",
                                dependencies="terms.txt:1", next_prediction="{words}"),
                           dict(finding="NOT_RUN", basis="stop.log:1 {words}", limits=SCOPE, proposed_update="none",
                                dependencies="terms.txt:1", next_prediction="{words}")),
    }
