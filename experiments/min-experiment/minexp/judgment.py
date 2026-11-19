"""Judgment: what happens to an episode after its checks. A pure rule.

The rule has no authority of its own. Where a decision is the operator's, it says so and
stops. In this experiment the operator's decision is simulated, and every record of one
carries ``simulated: true``: a simulated approval establishes nothing about Joshua's
acceptance and measures none of his effort.
"""
from __future__ import annotations


def decide(*, audit_verdict: str, receipt_outcome: str, out_of_scope: list[str],
           attempts_used: int, attempt_budget: int) -> dict:
    """The next step for one attempt. ``attempts_used`` counts this attempt.

    * An episode whose audit ``needs_review`` waits for the operator's ruling on the flagged
      paths; nothing else is decided first. After the ruling the rule runs again with the
      ruled verdict.
    * Any other episode that is not ``clean`` is excluded: never scored, never retried.
    * ``unavailable`` checks are neither a pass nor a failure of the candidate, and spend no
      attempt.
    * A failed check or a change outside the scope is retried within the budget, then stops.
    * A pass inside the scope waits for the operator.
    """
    if audit_verdict == "needs_review":
        return {"decision": "audit_review", "by": "operator",
                "reason": "the audit's only findings are paths in shell commands; "
                          "the operator rules on them first"}
    if audit_verdict != "clean":
        return {"decision": "excluded", "by": "rule",
                "reason": f"transcript audit is {audit_verdict}"}
    if receipt_outcome == "unavailable":
        return {"decision": "verify_again", "by": "rule",
                "reason": "checks could not run; no attempt is spent"}
    unmet = []
    if receipt_outcome == "check_failed":
        unmet.append("a registered check failed")
    if out_of_scope:
        unmet.append("changes outside the scope: " + ", ".join(sorted(out_of_scope)))
    if unmet:
        if attempts_used < attempt_budget:
            return {"decision": "retry", "by": "rule", "reason": "; ".join(unmet),
                    "attempts_left": attempt_budget - attempts_used}
        return {"decision": "stopped", "by": "rule",
                "reason": "; ".join(unmet) + "; attempt budget exhausted"}
    if receipt_outcome != "checks_passed":
        raise ValueError(f"unknown receipt outcome: {receipt_outcome!r}")
    return {"decision": "waits_for_operator", "by": "operator",
            "reason": "registered checks passed inside the scope"}
