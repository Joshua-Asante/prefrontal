"""Pure, advisory decisions. Explicit facts in, one scoped recommendation out."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from .methods import route
from .validation import choice, fields, flag, instant, names, number, revision, text


@dataclass(frozen=True)
class Progress:
    """Facts derived from replay. A standalone snapshot has no implicit history."""

    now: datetime | None = None
    head: str | None = None
    origins: tuple[str, ...] | None = None
    candidate_observation: str | None = None
    pending: tuple[str, ...] = ()
    conflicts: tuple[str, ...] = ()
    instruction_mismatch: bool = False
    completed: bool = False
    failed_action: bool = False
    shutdown_confirmed: bool = False
    measurement_error: bool = False


def _decision(facts: dict) -> tuple[str, str]:
    state = choice(facts["decision"], "open settled invariant uncertain", "decision")
    if "batch" not in facts:
        return state, "The question is already settled." if state == "settled" else ""
    batch = facts["batch"]
    fields(batch, "rule", "needed usable remaining", name="batch")
    rule = choice(batch["rule"], "count uncertain registered", "rule")
    for key in ("needed", "usable", "remaining"):
        if batch.get(key) is not None:
            number(batch[key], key, 1 if key == "needed" else 0)
    if state != "open":
        raise ValueError("supply a batch only for an open question")
    if rule == "registered" or facts.get("work") == "statistical":
        return "uncertain", "Consult the registered stopping rule."
    if rule != "count" or any(batch.get(k) is None for k in ("needed", "usable", "remaining")):
        return "uncertain", "A fixed count rule and explicit affordable bounds are missing."
    usable, left, needed = batch["usable"], batch["remaining"], batch["needed"]
    if usable >= needed:
        return "settled", f"{usable} usable observations meet the threshold of {needed}."
    if usable + left < needed:
        return "unreachable", (f"Even with all {left} remaining observations, "
                               f"{usable + left} would fall short of {needed}.")
    return "open", f"{usable} usable and {left} remaining can still reach {needed}."


def _prerequisite(item: dict, commit: str) -> tuple[str, str] | None:
    fields(item, "name critical environment evidence", name="requirement")
    name = text(item["name"], "name")
    flag(item["critical"], "critical")
    environment = text(item["environment"], "environment")
    proof = item["evidence"]
    if proof is None:
        return "check", f"{name} has no representative check."
    fields(proof, "revision environment representative outcome ref", name="evidence")
    observed = text(proof["environment"], "evidence environment")
    source = text(proof["ref"], "evidence reference")
    representative = flag(proof["representative"], "representative")
    result = choice(proof["outcome"], "passed failed error", "outcome")
    if revision(proof["revision"]) != commit or observed != environment:
        return "recheck", f"{name} evidence ({source}) predates this revision or environment."
    if not representative:
        return "check", f"{name} needs a check on the actual route ({source} is a proxy)."
    if result == "error":
        return "recheck", f"{name} measurement failed ({source}). The result is unknown."
    if result == "failed":
        return "repair", f"{name} failed under representative conditions ({source})."
    return None


def _receipt(receipt, commit: str, warnings: list[str]) -> tuple[str, str] | None:
    if receipt is None:
        warnings.append("No Attention run is linked. Premises were not checked.")
        return None
    fields(receipt, "disposition commit", "run point flags results unlinked", name="receipt")
    disposition = choice(receipt["disposition"], "continue hold", "receipt disposition")
    if "run" in receipt:
        text(receipt["run"], "run")
    if "point" in receipt:
        choice(receipt["point"], "dispatch prepare", "receipt point")
    flags, results = receipt.get("flags", []), receipt.get("results", [])
    if not isinstance(flags, list) or not isinstance(results, list):
        raise ValueError("receipt flags and results must be lists")
    reasons = []
    for item in flags:
        fields(item, "premise status", "successor", name="flag")
        reasons.append(f"{text(item['premise'], 'premise')} is {text(item['status'], 'status')}")
    for item in results:
        fields(item, "example premise result", name="result")
        text(item["example"], "example")
        text(item["premise"], "premise")
        if choice(item["result"], "passed failed error untested", "example result") != "passed":
            reasons.append(f"{item['example']} is {item['result']}")
    for premise in names(receipt.get("unlinked", []), "unlinked"):
        warnings.append(f"No linked example for {premise}.")
    if revision(receipt["commit"]) != commit:
        return "recheck", "The receipt covers a different revision."
    if disposition == "hold" or reasons:
        return "hold", "Attention holds this work. " + (". ".join(reasons) or "Check its receipt.")
    return None


def judge(context: dict, *, progress: Progress = Progress()) -> dict:
    """Evaluate a snapshot. Never consume an attempt, write a record or execute an action."""
    fields(context, "schema scope goal step revision authorized owed decision receipt",
           "stop budget requirements assessment batch candidate seen_origins quiet deadline as_of "
           "work stakes inquiry commitment finding confirmation permission")
    if number(context["schema"], "schema") != 1:
        raise ValueError("unsupported schema")
    for key in ("scope", "goal", "step"):
        text(context[key], key)
    commit = revision(context["revision"])
    authorized = flag(context["authorized"], "authorized")
    stop = flag(context.get("stop", False), "stop")
    owed = names(context["owed"], "owed")
    decision, explanation = _decision(context)
    warnings = []
    remaining = None
    if "budget" in context:
        budget = context["budget"]
        fields(budget, "limit used", name="budget")
        remaining = number(budget["limit"], "limit") - number(budget["used"], "used")
        if remaining < 0:
            warnings.append(f"Used {budget['used']} attempts against a limit of {budget['limit']}.")
            remaining = 0

    receipt_issue = _receipt(context["receipt"], commit, warnings)
    requires = context.get("requirements", [])
    if not isinstance(requires, list):
        raise ValueError("requirements must be a list")
    blockers = []
    for item in requires:
        issue = _prerequisite(item, commit)
        if issue and item["critical"]:
            blockers.append(issue)
        elif issue:
            warnings.append(issue[1])
    assessment = text(context["assessment"], "assessment") if "assessment" in context else None
    origins = progress.origins
    if "seen_origins" in context:
        origins = tuple(names(context["seen_origins"], "seen_origins"))
    if "candidate" in context:
        source = context["candidate"]
        fields(source, "kind origin", name="candidate")
        choice(source["kind"], "source cohort", "candidate kind")
        text(source["origin"], "origin")
    if "quiet" in context:
        quiet = context["quiet"]
        fields(quiet, "until poll_owed", name="quiet")
        until = instant(quiet["until"])
        flag(quiet["poll_owed"], "poll_owed")
    deadline = instant(context["deadline"]) if "deadline" in context else None
    now = instant(context["as_of"]) if "as_of" in context else progress.now
    methods, step = route(context, now)

    def advise(action: str, reason: str, trigger: str, *missing: str) -> dict:
        # A higher-priority action can settle the question or stop work without
        # satisfying its prerequisites. Keep every critical gap in both views.
        gaps = list(missing) + [message for _, message in blockers]
        return {
            "schema": 1, "advisory": True, "scope": context["scope"], "goal": context["goal"],
            "step": context["step"], "revision": commit, "owed": owed, "decision": decision,
            "action": action, "reason": reason, "trigger": trigger, "missing": gaps,
            "remaining": remaining, "assessment": assessment, "warnings": warnings,
            "methods": methods, "commitment_source": context.get("commitment", {}).get("source"),
            "deadline": context.get("deadline"), "stop_condition": context.get("commitment", {}).get("stop"),
        }

    if stop:
        if progress.shutdown_confirmed:
            return advise("stop", "Shutdown was observed. The stop remains in force.",
                          "Wait for explicit authority to reopen.")
        return advise("stop", "The operator stopped this scope.", "Confirm the observed shutdown.")
    limit = None
    limit_trigger = "Report the limit and any unresolved work."
    if deadline and now and now >= deadline:
        limit = "The deadline has arrived."
        warnings.append(f"{limit} No new work may start.")
    elif remaining == 0:
        limit = "The shared allowance is exhausted. No new charged attempts may start."
        limit_trigger = ("Check the current order for explicitly prepaid, authorized steps. "
                         "Report the limit and any unresolved work.")
        warnings.append(limit)
    if progress.conflicts:
        return advise("hold", "Reports conflict.", "Reconcile with the original sources.",
                      *progress.conflicts)
    if progress.instruction_mismatch:
        return advise("check", "The latest instruction differs from the saved plan.",
                      "Record the current plan before continuing.", "Current instruction and scope")
    if progress.pending:
        return advise("confirm", "An action or attempt is still unconfirmed.",
                      "Inspect the existing outcome without starting a retry.", *progress.pending)

    # Reporting a conclusion costs no new attempt. A later broken reading cannot
    # undo a conclusive count, but neither can closure override a failed control.
    stale_plan = progress.head is not None and progress.head != commit
    method_issue = step and step.action in ("hold", "recheck", "check", "reframe")
    if (not owed and authorized and not stale_plan and not receipt_issue
            and not progress.failed_action and not method_issue):
        if decision == "settled":
            return advise("finish", explanation, "Report the decision and supporting evidence.")
        if decision in ("unreachable", "invariant"):
            return advise("park", explanation or "No reachable outcome changes the next action.",
                          "Reconsider only with decision-changing evidence and authority.")
    if limit:
        return advise("stop", limit, limit_trigger)
    if not authorized:
        return advise("hold", "The proposed step lacks authority.", "Check the operator instruction.",
                      "Permission for the proposed step")
    if stale_plan:
        return advise("recheck", "The proposed step covers an older revision.",
                      "Refresh the plan and checks at HEAD.", progress.head)
    if receipt_issue:
        return advise(*receipt_issue, "Obtain a current dispatch receipt.", receipt_issue[1])
    if progress.measurement_error:
        return advise("recheck", "The last measurement failed. It supplies no negative result.",
                      "Repair the measurement within the remaining allowance.", "Usable measurement")
    if progress.failed_action:
        return advise("repair", "The last action failed to achieve its intended effect.",
                      "Identify the cause and change the approach before retrying.", "Observed effect")
    if method_issue:
        return advise(step.action, step.reason, step.trigger, *step.missing)
    if progress.completed:
        return advise("check", "This step has already been carried out.",
                      "Identify a distinct next step for the remaining work.", "New step")
    if blockers:
        action, reason = blockers[0]
        return advise(action, reason, "Obtain a passing check on the current route.")
    if decision == "uncertain":
        gap = explanation or "The decision rule or remaining opportunities are uncertain."
        if not owed:
            return advise("check", gap, "Clarify the rule or bounds.", gap)
        warnings.append(gap)
    if (deadline or "quiet" in context) and now is None:
        return advise("check", "No current time was supplied.", "Recheck with a current clock.",
                      "Current time")
    if "quiet" in context and not quiet["poll_owed"] and now < until:
        if deadline and deadline <= until:
            return advise("wait", "No change is possible before the deadline.", context["deadline"])
        return advise("wait", "The source guarantees no change before release.", quiet["until"])
    if "candidate" in context:
        if origins is None:
            return advise("check", "The earlier source identities are missing.",
                          "Compare the candidate with the project history.", "Prior origins")
        if progress.candidate_observation:
            return advise("check", f"Observation {progress.candidate_observation} from "
                          f"{source['origin']} arrived during this proposal.",
                          "Assess its origin, revision and result before another retrieval.",
                          "Assessment of the new observation")
        if source["origin"] in origins:
            return advise("redirect", f"Reusing {source['origin']} cannot add an independent {source['kind']}.",
                          "Find independent evidence.", "Independent origin")
    if step:
        return advise(step.action, step.reason, step.trigger, *step.missing)
    if owed:
        return advise("proceed", "An explicit deliverable is still owed.",
                      "Confirm delivery or recheck at the next material change.")
    return advise("proceed", explanation or "The authorized step can inform the open question.",
                  "Reassess when the next observation arrives.")
