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
