# Investigation · Maker

Read C, D, Gate's exclusions, Notice's base rate, original evidence and
governing terms. Test the proposed claim and strongest rival against the actual
decision. Stop if the comparison cannot distinguish the actions. A hypothesis
is provisional. Keep deciding outcomes sealed.

## Before collection or release

Propose the least costly credible comparison. Use the operator's existing
limits, never invent tolerances or extra attempts. For an exact logical
distinction on a complete record, return only a plan like this one.

```json
{
  "date": "YYYY-MM-DD",
  "terms_pointer": "terms.txt:1-6",
  "test": "Protocol, unit, window, exclusions and missing-data handling",
  "measure": "Comparison, denominator and justification for each response map",
  "decision_rule": "Pass, fail and inconclusive thresholds",
  "responses": {"pass": "One action", "fail": "Other action", "uncertain": "Defer"},
  "under_claim": "pass",
  "under_rival": "fail",
  "error_limits": "logical",
  "limits": "Budget, deadline, shared attempt limit and stopping rule",
  "attempt_limit": 1,
  "results_pointer": "reserved.log:1-11"
}
```

Use `logical` only when each account entails its response on complete records.
An exact count can decide whether **this batch** exceeded a specified limit.
It cannot establish the rate for future batches.

For a probabilistic test, replace the three design fields with numeric
probabilities of each response under each account and operator tolerances.
These numbers illustrate the format only.

```json
{
  "under_claim": {"pass": 0.8, "fail": 0.1, "uncertain": 0.1},
  "under_rival": {"pass": 0.05, "fail": 0.85, "uncertain": 0.1},
  "error_limits": {"false_pass": 0.05, "false_fail": 0.1}
}
```

State assumptions, sample, meaningful effect, uncertainty, repeated-look
adjustment and calculation in `measure`. Include uncertainty in wrong-action
risk when it triggers that action. Use identical response text for identical
actions. If risk is unknown, too large or contradicts the decision, stop.

Name the complete reserved run or stop record. Use separate sources by
default. Only use the same source when the terms reserve a disjoint range
before discovery. Add e.g. `"discovery_ranges":["runs.log:1-11"]` for
everything inspected and `"results_pointer":"runs.log:12-22"` for the sealed
range. Confirm no overlapping events or copies. Preserve existing contracts.

The helper attaches the decision, question, scope, caveats, claim, rival,
predictions, falsifier, discovery pointers, prior counts, receipt time and
review requirement. Never supply or rewrite those fields. A first `HOLD`
allows one genuine correction while outcomes stay sealed. Stop if the
question, predictions or authority would need to change.

## After clearance and permission

Execute only the latest recorded plan within its limits. Preserve every run,
omission, failure and deviation. Return only Packet E, `INVESTIGATION_RECORD`.
Use `COMPLETE`, `INVALID` or `NOT_RUN`. Cite the actual stop record if no test
ran. Quote only the registered run or terms, including the result for a
completed test. Omit interpretations. The helper attaches the fixed plan.

```json
{
  "execution": "COMPLETE",
  "deviations": "Missing records, exceptions, departures or none",
  "evidence": [{"source_pointer": "reserved.log:3", "raw_excerpt": "exact words"}]
}
```

A return permits a documentation correction only. Preserve execution,
deviations, the original run and the plan. Never rerun, replace the result,
change the threshold or reset the budget. Observation judges validity.
