"""The outcome rules, as pure functions. In each, the first rule that applies wins.

A check result is one of ``passed``, ``failed``, ``skipped``, ``error`` or ``not_run``.
``failed`` means the check ran and the candidate did not satisfy it. ``skipped``, ``error``
and ``not_run`` all mean there is no evidence either way: a skip is never a pass.

Three outcomes are computed and kept apart:

* the receipt outcome, over the registered checks only (the new test and the existing tests);
* the follow-up outcome, over the follow-up cases only, which is the event the second
  forecast is about;
* the assessment, over all of them, which is the correctness label.
"""
from __future__ import annotations

from collections.abc import Mapping

PASSED, FAILED, UNKNOWN = "passed", "failed", "unknown"
CHECK_VALUES = ("passed", "failed", "skipped", "error", "not_run")
NO_EVIDENCE = ("skipped", "error", "not_run")


def _validate(results: Mapping[str, str]) -> None:
    bad = {name: value for name, value in results.items() if value not in CHECK_VALUES}
    if bad:
        raise ValueError(f"unknown check result(s): {bad}")


def _three_way(results: Mapping[str, str]) -> str:
    """failed if anything ran and failed; else unknown if evidence is missing; else passed."""
    _validate(results)
    values = list(results.values())
    if "failed" in values:
        return FAILED
    if not values or any(value in NO_EVIDENCE for value in values):
        return UNKNOWN
    return PASSED


def followup_outcome(followups: Mapping[str, str]) -> str:
    """``failed`` / ``unknown`` / ``passed`` over the follow-up cases alone."""
    return _three_way(followups)


def receipt_outcome(registered: Mapping[str, str]) -> str:
    """``check_failed`` / ``unavailable`` / ``checks_passed`` over the registered checks."""
    return {FAILED: "check_failed", UNKNOWN: "unavailable", PASSED: "checks_passed"}[
        _three_way(registered)]


def assessment(registered: Mapping[str, str], followups: Mapping[str, str]) -> str:
    """``incorrect`` / ``unknown`` / ``correct`` over registered checks and follow-up cases.

    A known failure is kept even when other evidence is missing. With no follow-up cases
    the answer is ``unknown``: the registered checks alone cannot supply the label.
    """
    _validate(registered)
    _validate(followups)
    if "failed" in registered.values() or "failed" in followups.values():
        return "incorrect"
    if _three_way(registered) == UNKNOWN or _three_way(followups) == UNKNOWN:
        return UNKNOWN
    return "correct"
