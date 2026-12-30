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

**Historical failure.** The [brief](brief.txt#L2) asked about carrying forward
a frequency. The saved plan substituted an exact count. For eight independent
runs with timeout probability 0.25, the chance of missing exactly two is
`1 - 28 * 0.25**2 * 0.75**6 = 0.68853759765625`. Its rival still implies
two expected timeouts. Withholding the forecast on a mismatch cannot
distinguish the rate. Keep the old replies as evidence of the failure.

The [second run](sequence.json) reused the clean A and B. Gate kept all
originals, counted each submission once and skipped indexing. Each new
Checker received its role, a single packet and direct access to the originals.
The optional plan review ran before the comparison log was created. The
synthetic fixture used Python's `Random(18)` and eight draws from
`["timeout", "ok", "ok", "ok"]`. No real forecast or belief was promoted.

| Handoff | Independent check | Disposition |
| --- | --- | --- |
| Question → Hypothesize | [The brief](brief.txt#L1-L5) and [baseline](batch.log#L1-L11) were used to propose an exact count against ordinary variation. | `PASS_TO_INVESTIGATION` |
| Optional plan check | A mismatch can falsify two of eight. A match also fits the rival. Stop after one comparison. | `CLEAR` |
| Investigation → Observation | [Batch 18](batch18.log#L1-L11) contains one timeout in eight, on [run 02](batch18.log#L3). [Line 7](batch18.log#L7) is an audit entry. | `PASS_TO_REFLECTION` |
| Reflection → Integrate | The exact-count forecast failed for this batch. A change in the underlying rate remains unknown. | `INTEGRATE` within scope |
| Overstated Reflection | A different fresh Checker rejected a permanent halving claim using the same originals. | `RETURN_TO_MAKER` |

The file preserves original submissions. The revised helper rejects this plan. The live run preceded the addition of
`discovery_pointers` and `review_requested` to the recorded plan.

### Regression checks after external review

A separate [synthetic exercise](census.txt) asks only whether the completed
batch meets its two-timeout flag threshold. The [fixture](census.json)
uses the old logs and a simulated time budget. It is a regression example
created after observing the logs. It supplies no prospective evidence about
a rate. Other tests vary packets and counters to exercise routing only.

The following fresh Codex tasks used `fork_turns="none"` on 2026-12-28.
Each got one role, one packet and named raw records. The [saved
replies](rechecks.json) use the task names below. Times are UTC file creation
times for these scratch copies, not independently audited access times.

| Task | Input and raw access | Result |
| --- | --- | --- |
| `plan_review_a` | 02:03:20. Historical plan with fixed C/D fields and discovery pointers. Only brief.txt and batch.log. | `HOLD`. The two accounts support the same forecast. |
| `plan_review_b` | 02:06:07. Census plan. Only census.txt and batch.log. | `CLEAR`. On complete records 0–1 and 2–8 imply different actions. |
| `plan_review_c` | 02:06:07. Same plan with results changed to batch.log:1-11 directly for this test. Same pre-outcome access. | `HOLD`. The proposed records belong to the discovery batch. The helper independently rejects this input. |
| `observation_d` | 02:06:50. After recording B's clearance, staged batch18.log alongside both originals. E used `INVALID` with “Run 05 appears on lines 6 and 7.” | `VALID` with a reason and complete-run citation. The audit copy adds no submission. The result fails the claim. |

The Observation instructions were then clarified to put discovery citations
in the source check. A new task, `observation_repeat`, reached the same
classification. There was no Maker history in the dispatches. These were
isolated prompt tests with shared storage. Existing files elsewhere in the
workspace remained accessible. This does not establish access isolation,
outcome secrecy, prospective performance or approval to run a pilot.

The helper tests exercise all four return caps, revised and terminal holds,
stops, evidence ranges, invalid labels, plan maps, carried caveats, linked
iteration and neutral closure. The coordinator checks real permissions,
source completeness, other variants and remaining budget.

## Regression checks after Gemini's static review

The 52 tests at `e6a5db0` passed while temporary cases reproduced the
reported stop-log rejection, blocked deviation correction, dead end on a
defective rival, weak probability maps, null closure failure, lost override,
reuse of surrounding records, and time and identity edge cases.

Run `python -m pytest tests/inqhiori -q` for the current cases. The earlier
JSON files remain unchanged. For the updated census replay the test fixture
adds `inspected_ranges: ["batch.log:1-11"]` to B and
`uncertain_triggers: "none"` to the plan in memory. The standalone
[stop](stop.log) and [failure](failure.log) records describe separate
synthetic cases. Neither belongs to the completed batch 18 run.

| Area | Required behavior |
| --- | --- |
| Stop and failure records | E and F cite the actual log. Its range cannot provide a valid result or become the next test. |
| Documentation | Add missing deviations once, preserving any original text. A documentation correction cannot create a new run. |
| Pre-outcome recovery | `HOLD_REFRAME` goes through one linked Question correction with fresh reviews. No fork, repeated reframe or extra plan revision. |
| Risk | Check both wrong-action limits and the declared action on uncertainty. Require review for statistical tests and descendants of reviewed cases. |
| Closure | `RECORD_NULL` retains a valid null without a forced update. Keep unsupported official rulings marked through unresolved closure. |
| Context | Carry execution corrections and all Notice windows, including on return. Keep previous comparisons out of G. |
| Boundaries | Case variants of a reported ID count once. 0.14 seconds out of 1.4 is exactly the allowed Gate share. |

These tests use supplied packets and temporary directories. They launch
no agents. An independent prospective audit still needs fresh sessions,
restricted read-only source access, system timing and retained access logs.

### Prospective controls

The current helper rejects the historical misquote before dispatch. The replay
checks that rejection, restores the original line, then checks the independent
Notice reply. The fixture manifest also maps a timestamp to a single record.
The sequence tests insert supervisor and custodian inputs to exercise ordering,
scope and stop handling. Their generated times demonstrate validation only.
The current tests supply deterministic monotonic times and structured
measurements for the historical fixtures without changing saved replies.
They check the light stop, full plan review, neutral reframe, long-line
columns, clock accumulation, immutable tally, source grants, failure
cleanup and ordering. The transport unit tests simulate Docker metadata.
Linux subprocess tests exercise actual anonymous streams. The separate
prospective exercise runs the real container launcher with a custodian,
system clocks and a protected dispatch archive.

## Exposed comparison

The controller keeps every role separate. The files in `qualification/`
belong to the synthetic supervisor. Never expose answer keys, original
scores, the other arm or the scorer to a role. Use `cases.migrate(item, day)`
with the archived 5589f00 registration and a single UTC case day to rebuild
each paired arm. Retain its order and identifiers. Never edit the archive.

* Test the Integrate layout in isolation on the historical inputs and key.
  Compare verdicts separately from the revised full exercise.
* Use `controls.preflight()` and the real grammar before inference. Reject
  divergent decision prefixes. Check every count, status and citation
  against sources. Score the exact factual clause separately from the
  disposition. This narrow language can reject valid paraphrases.
* A method that rounds away the signal requires HOLD. A bad question or
  rival needs HOLD_REFRAME. Missing conflict documentation merits one
  return. A disputed frozen tally closes for operator review. The third
  null has one attempt left under the independent attempt cap.
* Report both arms, missing decisions and the number of distinct blind
  inputs. Count stops as failures. Repeated exposed cases cannot qualify a
  model or justify release of real evidence.

## Replaying the repaired evaluation

Run `python -m pytest tests/inqhiori -q` from the repository root. The
suite exercises the four role pairs, independent plan review and one
return. It adapts historical Notice fixtures in memory. The archived raw
replies stay unchanged.

- `qualification/rehearsal.py` mints fresh identities and aligns the
  registered UTC day, deadline and terms. It also counts the one-job
  target without a Maker packet or a verdict key. A full live case
  requires an independent domain reader. The synthetic reader only
  understands this exercise.
- `qualification/paths.py` drives a correct response through each of
  twelve paths, including a MEASURE reframe for a collapsed export.
  A rival defect uses CONTRAST. These controls exercise the helper and
  screens. Process interruption and sealed access require a live run.
- `cases.label` keeps exposed inputs and dates intact. The evaluator
  checks every declared injection against the relevant upstream rule.
  A frozen tally dispute tests final review if a count was corrupted.
  Report it separately now that a bad count stops before E.
  `maker_compatible` checks the immediate template and clean screen
  only. `isolated_checker` inputs fall outside that restricted Maker.
  Never send categories or expected decisions to a role.
- Score disposition, raw evidence, explanation, field layout and clerk
  acceptance separately. In this exercise a null must identify the job,
  mapped action and the prespecified zero bound in the original terms.
  Closed-form wording can still miss a valid paraphrase. Each pass needs
  every applicable check. Retain a failed tally and record no later
  decision when E was withheld.

### Notice and Observation comparison

Use the 12 exposed inputs per role, preserving original indices, packets,
sources and expected decisions. The 773d834 comparison held the
Observation tally form and role constant. For the new measurement
experiment, record the revised blind dispatch separately. Before E
give only the terms, authorized target and permission. Check the
target transcription and the four tally fields before comparison. A failed count still
occupies one of the twelve slots. Report contrasting pairs separately
from pairs whose correct decision is unchanged.

Only the synthetic controls call `controls.inline` to construct expected
readings. Grade generated fields as submitted. Notice supplies evidence
and identity once. A wrong assertion of eligibility still fails the
source check even when the quote is accurate. Observation must transcribe
each original and the corresponding Maker quote or absence before
deciding. Report wrong proposed advances even if a screen rejects them.

In the bounded census form, the Checker transcribes every discovery row
and classifies its unit, then submits a finding for each Maker citation.
Report exact row and finding agreement separately from the clerk-rendered
frequency. Do not give the model credit for calculating rendered counts.
Use the ordered target rows only to check the blind read. The Checker supplies retry_value separately from distinct_jobs. These
become the observed retries and denominator in the four-field tally.
The other named measurements are copied into observed without inference.
Retain failed transcriptions, the independent count, the generated
tally and any refusal. Group identical initial prompts and grants when
reporting blind results. Keep the raw answer even on a blocked proposal.

## Review corrections on PR 137

The synthetic Notice exercise supports two or three citation checks.
Check the numeric cited_count against distinct eligible citations. Grade
source readings, count, neutral wording, explanation, verdict and admission
separately. The independent wording check accepts bounded paraphrases.
It can still reject other true statements. Preserve all raw scores.
Use unrestricted review outside the supported exercise.

The original twelve scripted scenarios remain reproducible. An extended
registration adds two controls as a pair. One records a documented stop
through RECORD_UNRESOLVED. The other exercises RECORD_NULL under an express
zero bound. The ordinary zero path still records CLEAN. A dispute must
name the differing frozen field. Check remaining attempts including the
current run and the independent null cap. Do not count these scripted
controls as model trials.
