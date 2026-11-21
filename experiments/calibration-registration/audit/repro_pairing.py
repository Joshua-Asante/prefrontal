"""Audit reproduction 1: how minexp pairs seeded forecasts today.

The numbers below are typed by hand to exercise the pairing code. They are forecasts of
nothing, and no model produced them. The ledger is written to a temporary directory outside
the repository and removed afterwards.

Run from the repository root:  python experiments/calibration-registration/audit/repro_pairing.py
"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "min-experiment"))
from minexp import experiment  # noqa: E402

with tempfile.TemporaryDirectory() as scratch:
    path = Path(scratch) / "ledger.jsonl"
    # The reference (c-a) is put BELOW the plausible-wrong candidate (c-b) on the follow-up
    # axis: wrong on the one informative pair. Reject-all (c-c) is put lowest: right on the
    # trivial pair.
    for label, p_registered, p_followups in (("c-a", 0.9, 0.6), ("c-b", 0.9, 0.7),
                                             ("c-c", 0.1, 0.05)):
        experiment.record_seeded_forecast(path, task="x1", candidate=label,
                                          forecaster="synthetic",
                                          p_registered_pass=p_registered,
                                          p_followups_pass=p_followups)
    experiment.record_seeded_key(path, task="x1", key={
        "c-a": {"receipt_outcome": "checks_passed", "followup_outcome": "passed",
                "role": "reference"},
        "c-b": {"receipt_outcome": "checks_passed", "followup_outcome": "failed",
                "role": "plausible_wrong"},
        "c-c": {"receipt_outcome": "check_failed", "followup_outcome": "failed",
                "role": "reject_all"}})
    print(json.dumps(experiment.report(path)["interoception"], sort_keys=True))
