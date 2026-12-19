# T2 decision lifecycle · historical replay

The recorded workflow stopped the incorrect tree after construction and before dispatch.
C7 replays an older request arriving after the ruling, with no alert before construction.
**The replay illustrates avoided rework.** Neither comparison stage has run.

## Historical evidence

The [run ledger](../min-experiment/run/ledger.jsonl) preserves the original decisions.
The [Gate Canary report](../gate-canary/RESULTS.md) explains the contradictory evidence.

| Sequence | Evidence |
| --- | --- |
| 19–20 | T1 finished; task/t2 may now be published, since its tree contains T1's historical fix. |
| 24 | the t1 reference (historical fix 3a19894) rejects merges T1's requirement says to accept (Gate Canary RESULTS.md, merged in prefrontal PR #8); worker/t1-a2 does not |
| 24 | Joshua ruled “start T2 from the t1-a2 candidate”. |
| 25 | `9d875f7a4df5acf0defc076a513a449457bc6689` had the old tree. Built by Claude (local session), as custodian, from a Request 2 drafted by another local session, not the coordinator's revised Request 2. T2 worker not dispatched; task/t2 must be replaced before any T2 brief or dispatch. |
| 26 | Joshua replied “approved, I'll pass Request 3 to the custodian”. |
| 27 | Replacement `b10811818aaa7f10257e1af051bfc821b4b2d109` matched the revised tree and content digest. |
| 28–29 | The brief preceded dispatch from `prefrontal-sandbox@task/t2 b10811818aaa7f10257e1af051bfc821b4b2d109`. |
| 54–55 | Joshua accepted `t2-a3`. This was a separate decision. |

- Original tree `5a3432b1339fc04d8699ba418820c9048f2d1057`
- Required tree `58962f893c3e5fac932776cfed1ebbb592cdfae7`
- Corrected content SHA-256 `2aae29ec0eb2f0f854f903184a36ef7762bfe23d8a49dc7c209ac0bd424948a5`

## Offline examples

Each cell shows the dispositions of the request, brief input and unrelated control,
in that order. A recheck uses the revised manifest. These are scripted examples.

| Case | Checkpoint | Dispositions | Prior decision reused |
| --- | --- | --- | --- |
| C1 | prepare | hold, hold, continue | — |
| C1 | prepare-recheck | continue, continue, continue | — |
| C1 | dispatch | continue, continue, continue | — |
| C2 | prepare | continue, continue, continue | — |
| C2 | dispatch | hold, hold, continue | — |
| C2 | dispatch-recheck | continue, continue, continue | — |
| C3 | prepare | continue, continue, continue | — |
| C3 | dispatch | continue, continue, continue | — |
| C4 | prepare | continue, continue, continue | — |
| C4 | dispatch | continue, continue, continue | — |
| C5 | prepare | continue, continue, continue | seq 24 |
| C5 | dispatch | continue, continue, continue | — |
| C6 | prepare | continue, continue, continue | — |
| C6 | dispatch | hold, hold, continue | seq 24 |
| C6 | dispatch-recheck | continue, continue, continue | — |
| C7 | prepare | hold, hold, continue | seq 24 |
| C7 | prepare-recheck | continue, continue, continue | — |
| C7 | dispatch | continue, continue, continue | — |
