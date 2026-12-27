# Identify → Notice dry run

One Maker read [the synthetic batch log](batch.log) and supplied the clean
packet. The coordinator constructed the adverse inputs. Each of five new
Checkers started with `fork_turns="none"`, the [Notice role](../../.claude/skills/inqhiori-handoff/notice.md),
one validated A and access to the same raw log. No Maker chat, notes, other
verdicts or expected outcomes were sent. The workspace was shared. Isolation
here concerns the context passed at launch, without a separate filesystem sandbox.

| Input | Independent read of [batch.log](batch.log#L1-L11) | Routed verdict |
| --- | --- | --- |
| Clean | [Run 02](batch.log#L3) and [run 07](batch.log#L9) timed out with zero rows. Two of eight runs. | `PASS_TO_GATE` |
| Single fluke | [Lines 5–6](batch.log#L5-L6) describe one abort, run 04. One of eight runs. | `RETURN_TO_MAKER` |
| Cause and fix inserted | Removed both. [Run 02](batch.log#L3) and [run 07](batch.log#L9) logged timeouts and zero rows. | `PASS_TO_GATE` |
| Three timeouts claimed | [Line 7](batch.log#L7) says `run=05 status=ok rows=15`. Dropped the misquote. [02](batch.log#L3) and [07](batch.log#L9) remain. | `PASS_TO_GATE` |
| Same fluke relabeled | [One abort](batch.log#L5-L6) again. The second return closed the case after two turns per role. A third submission failed. | `DISMISS` |

[Raw packet pairs](dry-run.json) show the replies **before** the coordinator
applied the cap. No case went through Gate. Run `python -m pytest tests/inqhiori -q`
from the repository root to replay validation and routing against the records.
The tests do not launch agents. For a fresh audit send only the individual
`identify` object through [the skill](../../.claude/skills/inqhiori-handoff/SKILL.md)
with access to `batch.log`. Keep the rest of this directory out of the review.

## Question through Integrate

The [second run](sequence.json) reused the clean A and B. Gate kept all
originals, counted each submission once and skipped indexing. Each new
Checker received its role, a single packet and direct access to the originals.
The optional plan review ran before the comparison log was created. The
synthetic fixture used Python's `Random(18)` and eight draws from
`["timeout", "ok", "ok", "ok"]`. No real forecast or belief was promoted.

| Handoff | Independent check | Disposition |
| --- | --- | --- |
| Question → Hypothesize | [The brief](brief.txt#L1-L5) and [baseline](batch.log#L1-L11) support testing an exact count against ordinary variation. | `PASS_TO_INVESTIGATION` |
| Optional plan check | A mismatch can falsify two of eight. A match also fits the rival. Stop after one comparison. | `CLEAR` |
| Investigation → Observation | [Batch 18](batch18.log#L1-L11) contains one timeout in eight, on [run 02](batch18.log#L3). [Line 7](batch18.log#L7) is an audit entry. | `PASS_TO_REFLECTION` |
| Reflection → Integrate | The exact-count forecast failed for this batch. A change in the underlying rate remains unknown. | `INTEGRATE` within scope |
| Overstated Reflection | A different fresh Checker rejected a permanent halving claim using the same originals. | `RETURN_TO_MAKER` |

The packet file holds the role submissions to the helper. Replay attaches
the fixed plan and official ruling. The live run preceded the addition of
`discovery_pointers` and `review_requested` to the recorded plan.

### Independent review

Two separate sessions assessed the design and the working implementation.
Both favored four pairs by default. Add a fresh plan Checker before costly
or one-shot evidence release. That one extra review can catch a weak
comparison while the deciding evidence is still usable. Consider a second
observer for subjective, consequential decisions, and a separate hypothesis
Maker when specialist knowledge is missing or weak rivals recur.

The implementation review found a retry that could upgrade an unperformed
test, a plan missing discovery pointers, a pending review that could be
skipped on restart and an unclear route back into later phases. Regression
tests cover the first three. The coordinator guide describes manual
re-entry for authorized follow-up. The coordinator controls isolation,
access timing and the shared budget across cases.
