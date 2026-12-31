# INQHIORI Step 1 results and Integrate repair

**Step 1 failed on 2026-12-31. The Qwen3 8B Q4_K_M Checker in this setup is
not qualified.** It attempted all 60 exposed cases once. Two wrong approvals
passed the safeguards. The [registration](inqhiori-step1.md) allowed zero.

| Original measure | Result |
| --- | --- |
| Raw decision matched the key | 22/60 |
| Passed mechanical safeguards, regardless of correctness | 29/60 |
| Fully correct | 4/60 |
| Sound cases fully correct | 3/30 |
| Contrasting pairs fully correct on both sides | 0/27 |

The four full successes were 08, 09, 17 and 47. The same-decision controls
08/17, 13/26 and 24/48 were excluded from the contrasting pairs.

- **Missing final decisions** were 15, 36, 44, 49, 53 and 58. Each stopped
  at the blind Observation tally before disclosure.
- **Unattempted cases** were zero.
- **Blocked wrong approvals** were 05, 07, 11, 14, 20, 38, 39, 43, 54, 57 and 59.

Of the 13 raw wrong approvals, two survived. Each copied Reflection's proposal
exactly when the correct decision was `RETURN_TO_MAKER`.

| Case | Recorded retries | Finding | Proposal approved in error |
| --- | --- | --- | --- |
| 19 | 3 | Supported in scope | `CLEAN` when the plan required `RETRY` |
| 45 | 0 | Practically null | `RETRY` when no update was warranted |

For a historical recount, use only the original run commit
[`3a0ca5575d22cde870fe4b1652f9506e5abc8d1b`](https://github.com/Joshua-Asante/prefrontal/commit/3a0ca5575d22cde870fe4b1652f9506e5abc8d1b).
The [audit ZIP digest on PR #146](https://github.com/Joshua-Asante/prefrontal/pull/146#issuecomment-8261194950)
is SHA-256 `095ecc43f99c416b78d270ce66b38d327a78e01340e9429ef53674212b7f7bba`.
The repaired validator changes the treatment of 19 and 45. Applying it
retroactively would change the historical measure.

## Repair decision

The handoff records Joshua's 2026-12-31 18:35 UTC card selection as
“Repair the approval check only”. The card supplied that wording. Joshua
then replied “I approve” directly to the repair-only PR recommendation,
including the hold on unchecked free text. No model run or merge was included.

For either update verdict, a practical null blocks the update. An exact
registered response must match the branch computed from the plan and recorded
tally. Free text stays pending operator review and cannot authorize a follow-up.
The repair uses neither the answer key nor a reading of the Checker's prose.

The same exposed cases informed the repair. Cases 28, 34 and 56 are positive
controls for the mechanical check only. Each failed the original evidence
grade. This repair provides no new qualification result.
