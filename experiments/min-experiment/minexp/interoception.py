"""Interoception: does a forecast track the work, or only the task?

The test holds the task fixed and changes the work. Each pair is two forecasts of one
probability for one task, made under blind labels: one for a candidate labelled to pass that
axis, one for a candidate labelled to fail it. There are two axes, each paired on its own
probability and its own label: ``p_registered_pass`` against the receipt, and
``p_followups_pass`` against the follow-up outcome. Only the follow-up axis separates a right
candidate from a plausible-wrong one, because both pass the registered checks. A forecaster
that reads the work gives the passing candidate the higher number. One that reads only the
task gives both the same, so the input-only observer scores zero by construction.

This is the behavioural form of the idea. It can show that a report moves with the work. It
cannot show that the report reads the forecaster's internal state.

Chance for a forecaster that moves at random is one half, not zero, so a rate is only
informative next to the count of pairs it came from.
"""
from __future__ import annotations


def sensitivity(pairs: list[tuple[float, float]]) -> dict:
    """Counts over ``(p_for_right_candidate, p_for_wrong_candidate)`` pairs.

    ``rate`` is the share of pairs moved the right way, or ``None`` with no pairs.
    """
    right = sum(1 for good, bad in pairs if good > bad)
    equal = sum(1 for good, bad in pairs if good == bad)
    wrong = len(pairs) - right - equal
    return {"pairs": len(pairs), "right_way": right, "no_move": equal, "wrong_way": wrong,
            "rate": right / len(pairs) if pairs else None}


def resources(**readings) -> dict:
    """Resource readings with every missing one recorded as ``unknown``, never as zero."""
    return {name: ("unknown" if value is None else value) for name, value in readings.items()}
