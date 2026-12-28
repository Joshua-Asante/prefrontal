---
name: inqhiori-handoff
description: "Use when recurring evidence may change a decision, forecast or belief. Coordinate INQHIORI with four independent reviews and a pre-outcome check for consequential tests."
---

# INQHIORI handoffs

Start with the objective, rulings, relevant beliefs, prior attempts and
failures. Keep any prior forecast. Never invent one. Preserve raw records.
Keep reserved outcomes sealed through plan review and until release is allowed.

| Maker | Fresh Checker | What a pass permits |
| --- | --- | --- |
| [1 · Identify](identify.md) → A | [2 · Notice](notice.md) → B | `PASS_TO_GATE` admits a recurring observation to Gate. |
| [3 · Question](question.md) → C | [4 · Hypothesize](hypothesize.md) → D | `PASS_TO_INVESTIGATION` proposes a claim and rival for design. |
| [5 · Investigation](investigation.md) → E | [6 · Observation](observation.md) → F | `PASS_TO_REFLECTION` admits a faithful record, even for a broken or missing test. |
| [7 · Reflection](reflection.md) → G | [8 · Integrate and/or Iterate](integrate.md) → H | Recommend a bounded update, another inquiry, both or unresolved closure. |

## Isolate each review

- The coordinator routes validated output. Use distinct Makers and a new
  Checker per review, including returns. Nobody reviews their own work.
  In Codex use `spawn_agent(fork_turns="none", ...)`. Elsewhere start a clean
  session with no shared conversation, memory or inherited instructions from
  the Maker. Stop if isolation or direct source access is unavailable.
- Give a Checker **only** its static role, one emitted packet and read-only
  access to the authorized raw sources including necessary surrounding records.
  Never forward this guide, project history, scratchpads, previous verdicts,
  expectations or the case directory. Screen free text for leaked reasoning
  and instructions. Check access, quotes and scope against originals.
- Keep a private dispatch record outside packets. Log session ID, UTC time,
  role, packet location, permitted sources and when outcomes were released.
  Keep pre-outcome roles away from results, including through shared files.
  Record each action actually taken separately from recommendations.
- A `RETURN_TO_MAKER` sends the specific gap back once per pair. Require a
  real correction and a new Checker. An identical packet fails. A second
  return becomes `DISMISS`. No fresh case to shop for a verdict. A correction
  grants no new trial. Anyone may stop an open case with a reason.

## Run the helper

One private directory per case, one coordinator writing at a time. Run from
the skill directory. Each role submits one JSON object. Route only the
emitted object. Errors emit no packet. Keep role inputs outside the case.

```sh
python scripts/handoff.py "$case_dir" identify < candidate.json
python scripts/handoff.py "$case_dir" notice < verdict.json
```

Use `close` at any open step with a reason such as
`{"reason":"No second occurrence in the authorized records."}`. A stop
during a pending Maker return records dismissal. Preserve closed records.
Never paste records into a new directory or rewrite prior submissions.

1. **`identify` → `notice`.** Two distinct events are the sole pattern
   threshold. No causes, fixes or Gate work. A missing denominator stays
   visible. Record active time in seconds for both roles across attempts,
   alongside B's turn counts. A single incident may need separate attention.
2. **`gate`.** Give the separate [Gate](gate.md) only passing B, the time
   allowance and source access. Keep originals and counterevidence. Record
   `delete`, `simplify`, `accelerate` and the measured `identify_notice_seconds`
   and `gate_seconds`. Over 10% ends this case. A linked restart at Identify
   requires tighter scope. Log the overrun. Stop here if no decision depends
   on further inquiry.
3. **`question` → `hypothesize`.** Frame the decision from B, Gate, terms and
   originals. The helper carries the base rate and exclusions into C.
   Hypothesize audits the question and authors a provisional claim and rival.
   Investigation challenges both. Neither role can authorize a test.
4. **`plan` → `plan-check`.** Give Investigation C, D, originals, applicable
   limits and history. Record its plan before outcomes. The helper copies
   the decision, question, scope, caveats, predictions, rival and falsifier
   unchanged. The [independent plan Checker](plan-check.md) receives only the
   plan, role and pre-outcome originals. Confirm both response maps and
   tolerances against terms. Wait for `CLEAR` across restarts. After `HOLD`,
   close or submit one changed `plan` for another fresh review while sealed.
   A second `HOLD` ends the case. Preserve both versions.
5. **`investigation` → `observation`.** Release only the latest cleared
   plan and authorized originals to the Maker. Preserve all ordinary runs,
   omissions, failures and deviations. A return concerns the same run.
   Observation independently reconstructs results and can overturn a mistaken
   `INVALID` with a cited reason. Never upgrade `NOT_RUN`.
6. **`reflection` → `integrate`.** Give Reflection the plan, F and originals.
   G carries the plan, status, official ruling, primary citations, deviations
   and limits. Omit Observation's interpretation. Keep broken-test records
   brief. H can accept only the exact proposal, request a correction, dismiss,
   recommend iteration or `RECORD_UNRESOLVED`. Record outcomes and any mapped
   response in Worldview or the project record. Only Joshua promotes beliefs
   and rules on consequential actions.

## Plan review and evidence

Review is the default (`--review-plan` is also accepted). Require it before
any commitment, deployment, consequential reliance, spending, demand on others,
irreversible step or one-shot test. Only the coordinator may choose
`plan --exploratory` for free, read-only exploration within existing authority.
When unsure, require review. A waiver never covers a later commitment.
Review and permission are separate.

Use stable, canonical source IDs shared across roles. For plans and E/F
citations use `file`, `file:line` or inclusive `file:first-last` with relative
paths or record IDs. Keep the mapping to originals. A and C can also cite
timestamps. An opaque locator reserves its source conservatively. Include
every inspected discovery window in `discovery_ranges` when sharing a file.
Use only disjoint ranges reserved in advance. Withhold all other ranges.
Check duplicate events across files and aliases directly. The helper compares
locations and cannot establish that two different names denote different events.

## Limits and iteration

Honor existing contracts under their governing versions. For new commitments
follow The Order v8. Set dated terms, responses, error tolerances where
applicable, budget, deadline, attempt limit and stops before deciding evidence.
Preserve independent checks before action, fresh confirmation before scaling
and automatic limits for unattended work. A broken test cannot answer the
claim. Keep any official ruling distinct from its evidential support.

For an authorized continuation use one new directory linked to its parent.

```sh
python scripts/handoff.py "$child" start --parent "$parent"
```

| Parent outcome | Resume in child |
| --- | --- |
| Gate overrun or H targets `identify` | Identify with a fresh Notice and Gate |
| H targets `question` or `hypothesize` | Question with a fresh Hypothesize |
| H targets `investigation` | New plan under unchanged C and D |

The helper inherits only the required prefix, used locations and counters.
A Gate restart consumes no test. A completed handoff counts an attempt, even
if broken or abandoned. Stop at the first limit or third same-level null or
ambiguous result under one parent. No reset by relabeling or forking.
For pre-existing or parallel work, run `start` before the first submission
with `--prior-attempts N --prior-nulls M` from the complete project record.
These totals can only raise linked counts. Keep one common budget. Never
launch parallel variants from the same case. If history or remaining
allowance is uncertain, stop. Reopening needs new evidence or a demonstrated
flaw and Joshua's agreement. Keep the 14-day block and predicted outside
fact dated after closure for v7 contracts.

## Who checks what

| Helper enforces | Coordinator and independent reviewers establish |
| --- | --- |
| Fields, order, one return, one held-plan revision, recorded receipt time | Fresh sessions, source access, outcome sealing, real timestamps and the content of corrections |
| Distinct reported event IDs, pointer ranges and fixed terms | Authentic excerpts, event identity, complete windows, exclusions, hidden copies, valid models and decision relevance |
| Recorded Gate time ratio, submitted numeric error limits, linked counts and attempt cap | Actual time, authorized limits, outside variants, spending, deadlines, permission and actions taken |

Private records are ordinary files. Start fresh only for genuinely new
questions. The helper cannot detect a hidden parallel history or prove
what a reviewer saw. Use supervised operation when controls are manual.

## Short record

Lead with the decision and what changed. Reuse packets. Before Gate stop
at B. After Gate include all three lines and skipped operations. For a
proposed test end at the plan and state what remains untested.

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

Use [Box](https://doi.org/10.1080/01621459.1976.10480949) on feedback,
[Platt](https://doi.org/10.1126/science.146.3642.347) on alternatives,
[Nosek et al.](https://doi.org/10.1073/pnas.1708274114) on discovery versus
confirmation and [Lakens et al.](https://doi.org/10.1177/2515245918770963)
on practical equivalence. The Gate and three-result limits are local rules.
