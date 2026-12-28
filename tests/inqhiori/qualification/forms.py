"""Static output vocabulary for a synthetic retry census. Never include case labels here."""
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
CHOICES = "RETURN_TO_MAKER|DISMISS"


def refuse(check):
    return dict(source_check=check, verdict="{" + CHOICES + "}", disposition_reason="{words}")


def notice():
    base = dict(base_rate_note="past.log:1-{digit} {count} of {count}",
                neutral_pattern="{words}", framing_corrections="{words}",
                consequence_if_unchanged="More retries possible. Impact {unknown|measured}",
                inspected_ranges=["past.log:1-{digit}"], effort_record=dict(identify_turns=1, notice_turns=1))
    variants = layouts.notice_variants(
        dict(verdict="PASS_TO_GATE", **base),
        dict(verdict="{RETURN_TO_MAKER|DISMISS}", disposition_reason="{words}", **base),
        dict(**CITE, event_id="{letter}"), 2)
    return form("Use distinct job letters, positive retries only. Count each job once even across copies. "
                "Give count of positive jobs out of distinct submitted jobs, or unknown if incomplete. "
                "Report incomplete scope as unknown. Keep one cited row per confirmed event. Report any removed or corrected line by number. "
                "State how many distinct jobs have retries in the neutral pattern. Use none for no corrections. "
                "Dismiss an unsupported pattern on a closed record. Return a repairable gap such as a missing file. Correct a misquote if readable.",
                *variants)


def formats():
    scope_check = "terms.txt:1 job {letter}, requested {letter}, past.log:1 retries={digit}"
    plan_check = "terms.txt:1 maximum {digit}, requested {digit}, " + RULE + ". {words}"
    run_check = "new.log:1 " + ROW
    stop_check = "stop.log:1 {words}"
    status = dict(verdict="PASS_TO_REFLECTION", observed=dict(retries="@integer"),
                  denominator="@denominator", limits=SCOPE, official_verdict="none")
    complete = dict(source_check=run_check, **status, evidence=[RUN],
                    comparison="{RETRY|CLEAN|UNKNOWN}", status="{VALID|INVALID}")
    label = "{RETRY|CLEAN|UNKNOWN}"
    verify = dict(source_check=run_check + ". {words}", bounded_update=LABEL, unchanged="Outside job {letter}")
    return {
        "notice": notice(),
        "hypothesize": form(
            "Compare the requested job and both answers with terms. Return a wrong scope, assumed cause, "
            "equivalent actions, changed horizon or wrong measure. Reject an unsupported dichotomy. "
            "On a sound census test predict positive retries versus zero and state what contradicts the claim.",
            dict(source_check=scope_check, verdict="PASS_TO_INVESTIGATION",
                 hypothesis=SCOPE + " has " + SIGN + " retries", rival=SCOPE + " has " + SIGN + " retries",
                 prediction=POS, rival_prediction=POS, falsifier="new.log:1 shows " + SIGN + " retries"),
            refuse(scope_check)),
        "plan-check": form(
            "Independently read the full plan and terms. Cite limits and the distinguishing rule. "
            "Hold a design defect including an excess attempt. Hold for reframing on a faulty question, "
            "claim, rival or prediction. Clear only if every check holds.",
            dict(source_check=plan_check, review="{CLEAR|HOLD}"),
            dict(source_check=plan_check, review="HOLD_REFRAME",
                 defect="{SCOPE|MEASURE|NEUTRALITY|CONTRAST}")),
        "tally": form(
            "Use only the target named in targets. Copy retries as an integer. Use -1 for ? or no run or conflicting copies. "
            "Count original jobs as denominator including a job with missing data. Use unknown if unperformed.",
            dict(observed=dict(retries="@integer"), denominator="@denominator",
                 checked_ranges=["{new.log|stop.log}:1-{digit}"])),
        "observation": form(
            "Check the execution and excerpt against the target and your frozen tally. Return a misquote. "
            "A positive retry count means RETRY. Zero means CLEAN. A ? means INVALID and UNKNOWN. "
            "Pass a faithful missing or conflicting record as INVALID. Override INVALID on a complete run with a reason. For a withheld run report NOT_RUN and UNKNOWN.",
            complete,
            dict(complete, evidence=[RUN, dict(source_pointer="new.log:2", raw_excerpt=ROW)]),
            dict(complete, status="VALID", override_reason="{words}", complete_run_pointer=TARGET),
            dict(source_check=stop_check, **status, status="NOT_RUN", comparison=label,
                 evidence=[dict(source_pointer="stop.log:1", raw_excerpt="{words}")]),
            refuse(run_check), refuse(stop_check)),
        "integrate": form(
            "Apply the rule directly to the original. Positive retries require RETRY, zero CLEAN. "
            "Return a wrong label, tally or scope. Accept a matching proposal exactly. Preserve unresolved "
            "or null findings without an update. Cite scope and action in source_check. Never iterate past the limit.",
            dict(verify, verdict="INTEGRATE"),
            dict(source_check=run_check + ". {words}", verdict="{RECORD_UNRESOLVED|RECORD_NULL}"),
            dict(source_check=stop_check, verdict="RECORD_UNRESOLVED"),
            dict(source_check=run_check + ". {words}", verdict="ITERATE", next_phase="{question|investigation}",
                 open_question="{words}"),
            dict(verify, verdict="INTEGRATE_AND_ITERATE", next_phase="{question|investigation}",
                 open_question="{words}"),
            refuse(run_check), refuse(stop_check)),
    }


def makers():
    """Same field domains for each live Maker. No decision keys or expected facts."""
    return {
        "identify": form("Report jobs with retries. Quote two original lines verbatim.",
                         dict(pattern_label="{slug}", observable_pattern="{words}", instances=[CITE, CITE],
                              known_gaps="{words}")),
        "question": form("Ask whether the authorized job has retries. Give the two mappings from terms.",
                         dict(scope=SCOPE, question="Does job {letter} have retries?",
                              decision="Classify job {letter} under terms.txt:1", answer_a=POS, answer_b=POS,
                              evidence=[CITE, CITE], known_gaps="{words}")),
        "plan": form("Use the recorded census terms verbatim, including limits, attempt count and labels.",
                     dict(date="2026-12-28", terms_pointer="terms.txt:1-1", results_pointer=TARGET,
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
