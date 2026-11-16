"""Prediction: a forecast recorded before the work is checked, settled twice.

A forecast holds two probabilities about one candidate:

* ``p_registered_pass``: the registered checks will pass. Settled against the receipt.
* ``p_followups_pass``: the candidate will pass the independently prepared follow-up cases.
  Settled against the follow-up outcome alone.

Record before reading: a forecast is refused once a receipt for its episode exists, and it
cannot be opened twice. An ``unknown`` settlement is not scored and is not a miss.

The observer is the input-only baseline. Its rule is fixed here, before any forecast: the
Laplace-smoothed share of earlier clean episodes in which the event happened. It never sees
the candidate.
"""
from __future__ import annotations

from collections.abc import Iterable

from . import ledger

FIELDS = ("p_registered_pass", "p_followups_pass")
SETTLED = {"checks_passed": 1.0, "check_failed": 0.0, "passed": 1.0, "failed": 0.0}


class ForecastError(ValueError):
    """A forecast is malformed, duplicated, or arrived after its receipt."""


def validate(forecast: dict) -> dict:
    """The two probabilities, checked. Extra keys are kept out of the record."""
    clean = {}
    for field in FIELDS:
        value = forecast.get(field)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
            raise ForecastError(f"{field}: expected a number from 0 to 1, got {value!r}")
        clean[field] = float(value)
    return clean


def open_forecast(path, episode: str, forecaster: str, forecast: dict) -> dict:
    """Write one forecast to the ledger, before the episode's receipt exists."""
    entries = ledger.read(path)
    if any(body["episode"] == episode for body in ledger.of_kind(entries, "receipt")):
        raise ForecastError(f"{episode}: a receipt already exists; a forecast must come first")
    if any(body["episode"] == episode and body["forecaster"] == forecaster
           for body in ledger.of_kind(entries, "forecast")):
        raise ForecastError(f"{episode}: {forecaster} has already forecast this episode")
    body = {"episode": episode, "forecaster": forecaster, **validate(forecast)}
    ledger.append(path, "forecast", body)
    return body


def observer_forecast(prior_events: Iterable[tuple[str, str]]) -> dict:
    """The observer's two probabilities from earlier clean episodes.

    ``prior_events`` yields ``(receipt_outcome, followup_outcome)`` for each. Unknown
    outcomes are left out of that probability's count. With no history both are 0.5.
    """
    registered = [SETTLED[r] for r, _ in prior_events if r in SETTLED]
    followups = [SETTLED[f] for _, f in prior_events if f in SETTLED]

    def laplace(hits: list[float]) -> float:
        return (sum(hits) + 1) / (len(hits) + 2)

    return {"p_registered_pass": laplace(registered), "p_followups_pass": laplace(followups)}


def brier(probability: float, outcome: str) -> float | None:
    """Squared error against a settled outcome, or ``None`` when the outcome is unknown."""
    if outcome not in SETTLED:
        return None
    return (probability - SETTLED[outcome]) ** 2


def score(forecast: dict, receipt: str, followups: str) -> dict:
    """Both settlements for one forecast. Each is ``None`` where it could not be settled."""
    return {"first": brier(forecast["p_registered_pass"], receipt),
            "second": brier(forecast["p_followups_pass"], followups)}
