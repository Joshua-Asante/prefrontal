# Reflection · Maker

Use the accepted Observation, fixed plan and primary records. Check that
the deciding records did not inform the claim. Preserve the
official verdict verbatim, separately from what the evidence warrants.
Compare the claim and strongest rival. Keep the inference within the observed
scope. State the material uncertainty, exceptions and dependent decisions.

| Finding | Meaning |
| --- | --- |
| `SUPPORTED_IN_SCOPE` | A valid result favors the prediction over the rival within scope. |
| `FALSIFIED_IN_SCOPE` | A valid result meets the recorded falsifier. |
| `PRACTICALLY_NULL` | Precision rules out effects large enough to matter under the stated bounds. |
| `AMBIGUOUS` | Material alternatives remain. A nonsignificant result alone cannot establish absence. |
| `INVALID` or `NOT_RUN` | Preserve the corresponding Observation status. No claim verdict. |

For a valid `logical` test, recompute the decision from the frozen tally
and registered rule. A directional finding must match the result. A pass
supports the claim and a fail falsifies it in scope. For statistical tests,
judge evidential strength and precision separately. A single outcome alone
does not settle a probabilistic claim.

Return only Packet G, `REFLECTION_CANDIDATE`. Give a short evidence basis
with direct locations, no reasoning trace. Use `none` for a proposed update
on ambiguity, invalidity or no test. A practical null may also warrant no
update. The helper attaches the plan, original ruling and execution label,
status, deviations, stop pointer, any validity correction and its supporting
location, Observation limits, primary citations, `release_receipt`,
`blind_tally` and, when present, `ruling_supported_by_valid_test`.
Reconcile the observed numbers and denominator with the original tally. Preserve corrected facts
without importing the previous reviewer's comparison.
For a broken or absent test keep this record brief. Preserve any official
ruling even where the test provides no support for it.
Do not promote a belief, choose the final disposition or authorize action.

```json
{
  "finding": "AMBIGUOUS",
  "basis": "Observed contrast with both predictions and primary locations",
  "limits": "Where inference stops",
  "proposed_update": "none",
  "dependencies": "Affected decisions or none",
  "next_prediction": "What to expect next or what remains unknown"
}
```
