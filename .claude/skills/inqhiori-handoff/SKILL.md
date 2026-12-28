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
| [7 · Reflection](reflection.md) → G | [8 · Integrate and/or Iterate](integrate.md) → H | Recommend an update, another inquiry, both or closure without an update. |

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
- Keep private dispatch records outside packets. For a prospective audit,
  log the session ID, fresh-context setting, exact inputs sent, read-only
  source grants and system UTC start and end times. Keep reserved results
  inaccessible until clearance and permission. Independently retain
  append-only access and release records so another reviewer can check the
  timing. Record actions separately from recommendations.
- A `RETURN_TO_MAKER` sends the specific gap back once per pair. Require a
  real correction and a new Checker. An identical packet fails. A second
  return becomes `DISMISS`. No fresh case to shop for a verdict. A correction
  grants no new trial. Anyone may stop an open case with a reason.

For shared hosts use [the scoped transport](transport.md). Keep the live
case, originals, archive and unrelated files outside the role filesystem.
Use automatic packet transfer. Record Observation's independent tally before
giving it E. A fresh conversation alone cannot enforce file permissions.

## Run the helper

Use one coordinator per case. The CLI requires a private filesystem. Run from
the skill directory. Each role submits one JSON object. Route only the
emitted object. Errors emit no packet. Keep role inputs outside the case.

```sh
python scripts/handoff.py "$case_dir" identify --sources discovery.json < candidate.json
python scripts/handoff.py "$case_dir" notice --sources discovery.json < verdict.json
```

Supply a trusted, phase-specific `--sources` manifest for A, B, C, E, F
and G. Map canonical IDs to original UTF-8 paths relative to that manifest,
e.g. `{"batch.log":"records/batch.log"}`. For an opaque timestamp or
non-numeric locator, map that exact pointer to its original record. Never
resolve paths from packets. Keep deciding records out of pre-release grants.
Quote complete lines, including spaces. The helper compares every structured
excerpt with the specified line or a contiguous block inside the cited range.
Reviewers still inspect originals, context, completeness and free text.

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
   decision, question, both answers, scope, caveats, claim, rival, predictions
   and falsifier unchanged. The [independent plan Checker](plan-check.md) receives only the
   plan, role and pre-outcome originals. Confirm both response maps and
   tolerances against terms. Wait for `CLEAR` across restarts. After `HOLD`,
   close or submit one changed `plan` for another fresh review while sealed.
   If the question or rival itself is defective, the Checker uses
   `HOLD_REFRAME` instead. Use the linked correction below. A second hold
   ends the case. Preserve both versions.
5. **`authorize` → `release` → `investigation` → `observation`.** Follow
   the supervisor procedure below. Give the Maker the plan, permission
   record and authorized originals. Preserve all ordinary runs,
   omissions, failures and deviations. A documentation return may append
   deviations on the same run. Preserve separate stop records for broken
   or absent runs. Observation can overturn a mistaken `INVALID` with a cited
   reason and the complete original. Never upgrade `NOT_RUN`. If the record
   contradicts it, preserve the dispute and stop for operator review.
6. **`reflection` → `integrate`.** Give Reflection the plan, F and originals.
   G carries the plan, execution label, status, corrections, ruling, primary
   citations, deviations and limits. Omit Observation's comparison. Keep
   broken-test records brief. H may accept only the exact proposal, request
   a correction, recommend iteration, dismiss or close without an update
   (`RECORD_NULL` or `RECORD_UNRESOLVED`). Record outcomes and any mapped
   response in Worldview or the project record. Only Joshua promotes beliefs
   and rules on consequential actions.

## Supervisor procedure

Only the supervisor invokes these steps. Screen the plan and actual authority
before granting permission. Keep the custodian separate. A waiver still
requires a disposition.

1. Submit `authorize` with `supervisor` (short ID), `permission` (`RELEASE`
   or `WITHHOLD`), `results_pointer` and `plan_recorded_at` copied from the
   current plan. The helper adds the case, revision, clearance time (null
   on waiver), UTC authorization time and a unique authorization ID.
2. For `RELEASE`, have the custodian check that record against the active
   case, exact plan, review and deadline before first access. Stop on
   earlier access or a mismatch. Submit `release` with the custodian's
   `authorization_id`, `results_pointer` and system UTC `first_access_at`.
   The helper checks identity and order on every resume. No second release.
3. For `WITHHOLD`, keep results sealed. Close or submit only `NOT_RUN` with
   a separate primary stop record. No `release` is allowed.
4. The helper attaches factual `release_receipt` fields to E and G. Give
   F and H the corresponding original custody events for comparison, free
   of review prose. A discrepancy stops reliance on the outcome. The helper
   cannot authenticate a supervisor, check external permission or observe
   an unreported read.

## Plan review and evidence

Review is the default (`--review-plan` is also accepted). Require it before
any commitment, deployment, consequential reliance, spending, demand on others,
irreversible step, statistical design or one-shot test. Only the coordinator
may choose `plan --exploratory` for free, read-only logical exploration
within existing authority. A reviewed parent requires review throughout its
linked cases. A waiver never covers a commitment. Plan and review receipts
carry UTC timestamps. Neither grants permission or proves first access.

Use stable, canonical source IDs shared across roles. For plans and E/F
citations use `file`, `file:line` or inclusive `file:first-last` with relative
paths or record IDs. Keep the mapping to originals. A and C can also cite
timestamps. Notice reports all `inspected_ranges`, including context and
denominators. Earlier reviews still count after correction. Missing coverage
or an opaque locator reserves the whole cited source. For shared files,
include every inspected discovery window in the plan's `discovery_ranges`.
A plan cannot shrink the windows Notice recorded.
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
| First plan check gives `HOLD_REFRAME` | Correct C or D through Question, fresh Hypothesize and fresh plan review |
| H targets `question` or `hypothesize` | Question with a fresh Hypothesize |
| H targets `investigation` | New plan under unchanged C and D |

A reframe uses the one Question correction and the one plan revision.
It is available only if both remain unused and results are sealed. The
coordinator keeps the old formulation private. Carry A, B and Gate. Change
the actual question, answers, scope, claim or predictions. A new Checker
receives only the new packet, its role and originals. A further return at
Question or another hold ends this path. A regular `close` stays final.

Gate restarts and pre-outcome corrections consume no test. Count a completed
handoff as an attempt even if broken or abandoned. All linked cases count
as one question for the three-null stop, including restarts at Identify and
Question. The target phase alone never resets the counter. Stop at the first
limit or third null or ambiguous result. No reset by relabeling or forking.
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
| Fields, order, one return, one plan revision or linked reframe, receipt times | Fresh sessions, source access, outcome sealing, real timestamps and the content of corrections |
| Distinct reported event IDs, pointer ranges, structured quotes, release order and fixed terms | Authentic originals, event identity, complete windows, exclusions, hidden copies, valid models and decision relevance |
| Recorded Gate time ratio, submitted numeric error limits, linked counts and attempt cap | Actual time, authorized limits, outside variants, spending, deadlines, permission and actions taken |

CLI records are ordinary files. Start fresh only for genuinely new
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
