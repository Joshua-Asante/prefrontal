---
name: inqhiori-handoff
description: "Coordinate INQHIORI from Identify through Integrate or Iterate. Use four Maker and independent Checker pairs, a separate Gate, direct primary evidence and one return per pair."
---

# INQHIORI handoffs

Start with the objective, rulings, relevant beliefs and prior attempts,
including failures. Inspect the original evidence. Keep any prior forecast
with it. Never invent one. Protect reserved outcomes until the plan is fixed
and access is permitted.

The coordinator keeps the case record and routes the work. Use a distinct
Maker and **a fresh Checker for every review**, including a return. Never let
a Checker review its own work in a later phase. One role file per dispatch.

| Maker | Checker | What a pass permits |
| --- | --- | --- |
| [1 · Identify](identify.md) → A | [2 · Notice](notice.md) → B | `PASS_TO_GATE` admits a recurring observation to Gate. |
| [3 · Question](question.md) → C | [4 · Hypothesize](hypothesize.md) → D | `PASS_TO_INVESTIGATION` proposes a falsifiable claim and rival for design. |
| [5 · Investigation](investigation.md) → E | [6 · Observation](observation.md) → F | `PASS_TO_REFLECTION` admits a faithful record, including a failed or missing test. |
| [7 · Reflection](reflection.md) → G | [8 · Integrate and/or Iterate](integrate.md) → H | `INTEGRATE`, `ITERATE` or `INTEGRATE_AND_ITERATE` recommends a disposition. |

## Context and returns

- Give the Maker the relevant accepted inputs below and primary sources. No
  self-approval. Before dispatch, screen all fields for reasoning traces,
  scratchpads, instructions and chat. Check pointers against authorized
  originals. Never use a summary, Maker notes or the private case as evidence.
  Cite decisive excerpts and point to complete records for independent reading.
- In Codex use `spawn_agent(fork_turns="none", ...)`. Give each Checker
  **only** its static role, the single emitted Maker packet and read-only
  access to its raw sources with surrounding records. Do not pass this guide,
  prior reviews, expectations or shared memory. If isolation or a source check
  is unavailable, do not advance. Keep deciding evidence sealed until permitted.
- Route only the validated output. `RETURN_TO_MAKER` sends the specific gap
  back once per pair. Require a revised Maker packet and a new Checker.
  The helper converts a second return to `DISMISS`. Dismissal ends the case
  with the reason and records intact. If the Maker cannot correct it, use
  `close` instead of fabricating a review. No relabeling or fresh case to retry.
  A documentation correction never authorizes retesting.

## Run the helper

Use one private directory per case across all phases and resumptions, one
coordinator writing at a time. From this skill's directory, submit one JSON
object per step. The output is the packet to use. Keep the case directory
outside all role inputs. Use a separate file for the single emitted packet.

```sh
python scripts/handoff.py "$case_dir" identify < candidate.json
python scripts/handoff.py "$case_dir" notice < verdict.json
```

Substitute each command below in order. `close` takes no input. Errors
emit no packet. Do not forward rejected material. This checks shape, order,
return limits and selected cross-packet constraints. The coordinator enforces
isolation, source access, permissions and timing. Reviewers check meaning.

1. **`identify` → `notice`.** Two distinct events are the only pattern
   threshold. No causes, fixes or Gate work. Unknown denominator travels with B.
   A single incident can need immediate attention outside this loop.
2. **`gate`.** Send only passing B and source access to the separate Gate.
   Apply the [Delete, Simplify, Accelerate rules](gate.md). Preserve originals
   and counterevidence. Cap Gate at 10% of Identify plus Notice effort alone.
   Record its actual three lines as `{"delete":"…","simplify":"…","accelerate":"…"}`.
   State why an operation was skipped. This command never performs Gate.
3. **`question` → `hypothesize`.** Use the retained sources, B and Gate
   record to frame the question. The Checker challenges its premise before
   creating a claim. Investigation independently checks that the comparison
   can separate the predictions. No finding or execution authority follows.
4. **`plan` → optional `plan-check`.** Give Investigation the accepted C
   and D, governing terms and primary sources. Record its plan **before**
   opening outcomes. The helper binds the exact question and predictions.
   For costly, consequential or one-shot tests, consider a fresh
   [plan Checker](plan-check.md) with only that plan and its pre-outcome
   sources. Select it with `plan --review-plan` in place of `plan`. Submit
   its reply with `plan-check`. Keep outcomes sealed until `CLEAR`, even
   across restarts. `HOLD` blocks execution. Neither a plan nor a review
   grants permission. Never shop for a different ruling.
5. **`investigation` → `observation`.** Release the recorded plan to the
   Investigation Maker only within authority and limits. The helper attaches
   it to E. Every return concerns the same run. Keep the complete primary
   record available, including ordinary outcomes, omissions and deviations.
6. **`reflection` → `integrate`.** Give Reflection the recorded plan, F and
   original records. The helper attaches the plan, original ruling and F's
   citations to G. Record every outcome, even unresolved ones, in Worldview
   or the project record. H closes this handoff. Keep any proposed update,
   permission, mapped response and actual action separate. Only Joshua
   promotes beliefs and rules on consequential actions.

## Limits and iteration

Honor existing contracts under their governing versions. For new tests use
The Order v8 when deciding a further commitment, deployment or consequential
reliance. Keep a dated decision, thresholds, responses, prior attempts,
budget, deadline and stops before deciding evidence. Preserve any additional
registration requirements. Exploration within existing permissions needs no
separate contract. Require independent checks before consequential action,
fresh confirmation before scaling and automatic limits for unattended work.

Iteration is a recommendation. Record the target and unresolved distinction.
Check permission, parent rulings and remaining allowance before continuing.
Stop at the first binding limit or three null or ambiguous hypotheses under
the same parent at the same level. Reopening a stopped question needs a
demonstrated flaw or new evidence and Joshua's agreement.

For an authorized iteration only, link a new private case to its parent in
the project record. The coordinator carries forward these unchanged records
from the accepted case, including both attempts where present.

| H target | Records copied into the new case | Resume at |
| --- | --- | --- |
| `identify` | None | Identify and a fresh Notice before Gate |
| `question` or `hypothesize` | A, B and `gate.json` | Question, then a fresh Hypothesize even for an unchanged question |
| `investigation` | A through D and `gate.json` | A new Investigation plan for the same question and predictions |

If inputs changed, go back to their Maker. Never copy a prior plan, results,
plan review or approval into a fresh test. Derive prior counts from the parent
record, including the current attempt, abandoned and parallel variants. Keep
the common budget. Use fresh evidence if prior results informed the change.
Preserve existing waiting periods. For v7 contracts, retain the 14-day block
and require the previously predicted outside fact dated after closure.

## Write the shortest useful record

Lead with the decision and what changed. Reuse existing records. Before Gate, stop at the handoff packets. After Gate, include all three gate lines and explain any skipped operation. For a proposed test, end at the plan and identify what remains untested.

```text
Decision / parent / prior attempts
Expected → noticed · source · Notice verdict, base rate and effort
D — exclusions, proof or pending approval
S — representation and what it preserves
A — index or reason to skip
Question · claim vs rival · distinguishing prediction
Test / threshold / stop / mapped actions
Observed · independent check · verdict and limits
Belief proposal · next prediction · dependencies · action actually taken
```

## Method references

Use [Box](https://doi.org/10.1080/01621459.1976.10480949) for feedback between predictions and evidence, [Platt](https://doi.org/10.1126/science.146.3642.347) for competing explanations, [Nosek et al.](https://doi.org/10.1073/pnas.1708274114) for separating discovery from testing, and [Lakens et al.](https://doi.org/10.1177/2515245918770963) for practical equivalence. Treat the 10% budget and three-result stop as local operating rules.
