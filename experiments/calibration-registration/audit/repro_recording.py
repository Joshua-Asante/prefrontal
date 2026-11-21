"""Audit reproduction 2: what the seeded-forecast recording code accepts and omits.

The numbers below are typed by hand. They are forecasts of nothing, and no model produced
them. The ledger is written to a temporary directory outside the repository and removed.

Run from the repository root:  python experiments/calibration-registration/audit/repro_recording.py
"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "min-experiment"))
from minexp import experiment, ledger  # noqa: E402

with tempfile.TemporaryDirectory() as scratch:
    path = Path(scratch) / "ledger.jsonl"

    def record(label, forecaster, p_followups):
        experiment.record_seeded_forecast(path, task="x1", candidate=label,
                                          forecaster=forecaster, p_registered_pass=0.9,
                                          p_followups_pass=p_followups)

    # A. Labels that all but name a role.
    for label in ("Reference", "ref", "plausible-wrong"):
        record(label, "probe", 0.5)
        print("A accepted label:", label)

    # B. A second forecast of the same candidates under another forecaster name.
    record("c-a", "m", 0.6)
    record("c-b", "m", 0.7)
    record("c-a", "m-retry", 0.8)
    record("c-b", "m-retry", 0.7)
    print("B second try under a new forecaster name: accepted")

    # C. A malformed value.
    before = len(ledger.read(path))
    try:
        record("c-c", "m", 1.5)
    except experiment.prediction.ForecastError as exc:
        print("C refused:", exc, "| entries before and after:", before, len(ledger.read(path)))

    # D. A key that leaves out the plausible-wrong label.
    experiment.record_seeded_key(path, task="x1", key={
        "c-a": {"receipt_outcome": "checks_passed", "followup_outcome": "passed"}})
    report = experiment.report(path)["interoception"]
    print("D", json.dumps({name: report[name]["followups"] | {
        "unpaired_forecasts": report[name]["unpaired_forecasts"]} for name in ("m", "m-retry")},
        sort_keys=True))

    # E. What an entry holds.
    entries = ledger.read(path)
    print("E forecast body keys:", sorted(ledger.of_kind(entries, "seeded_forecast")[0]),
          "| entry keys:", sorted(entries[0]))
