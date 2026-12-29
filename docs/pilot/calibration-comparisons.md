# Calibration comparisons with the reject-all candidate

The [counted result](../../experiments/calibration-registration/RESULTS.md) remains **7 of 8**.
Only the reference versus plausible-wrong comparison on follow-ups counted toward H1.
The [registration](../../experiments/calibration-registration/REGISTRATION.md#secondary-scores-g2-e)
also specified three descriptive comparisons. This [supplement](calibration-comparisons.json)
supplies them separately from the frozen [score](../../experiments/calibration-registration/run/counted/score.json).

| First candidate | Second candidate | Axis | Total | Higher | Lower | Ties | Unavailable |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| `reference` | `reject_all` | `p_followups_pass` | 8 | 8 | 0 | 0 | 0 |
| `reference` | `reject_all` | `p_registered_pass` | 8 | 8 | 0 | 0 | 0 |
| `plausible_wrong` | `reject_all` | `p_registered_pass` | 8 | 8 | 0 | 0 | 0 |

Each JSON row gives the task, the first candidate's probability and the second candidate's
probability. Higher means the first probability strictly exceeds the second. A tie or an
unavailable pair stays in the total. A missing or unusable forecast makes the pair unavailable.

All three comparisons use the same eight tasks. Reject-all was easy to distinguish here.
These counts give no estimate of performance on new tasks or of value beyond ordinary review.

## Reproduce the comparison

Run `python -m pytest -q tests/calibration_registration/test_report.py` from the repository root.
The [test](../../tests/calibration_registration/test_report.py) reads the counted
[ledger](../../experiments/calibration-registration/run/counted/ledger.jsonl) through the
published head at entry 113, checks entry 114 against the [reveal](../../experiments/calibration-registration/run/counted/reveal.json),
and joins candidate labels to roles within each task. It compares the published probabilities
and counts with that evidence. No model call or new scoring run is needed.
