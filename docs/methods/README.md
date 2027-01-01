# Pinned methods

Prefrontal's Inquiry faculty uses INQHIORI and its Discipline faculty uses The Order
([goals.md](../goals.md#mission-and-structure)). The copies here are pinned byte for byte, so a
contract can name the exact text that governs it. Pinned by Joshua's ruling of 2026-12-13: "Pin
both under docs/methods/, with version, date, source and SHA-256."

| Method | Version and date | File | Source | SHA-256 |
| --- | --- | --- | --- | --- |
| The Order | v8, 2026-12-18 | [the-order-v8-2026-12-18.md](the-order-v8-2026-12-18.md) | [Original v8 draft](sources/The-Order-v8-draft.md) | `18bf9bfa60475d4fd8622013bc1c7ff3156ac6f678d4ae222f3abc28e5ad77a0` |
| INQHIORI | General Edition, 2026-12-18 | [inqhiori-general-edition-2026-12-18.html](inqhiori-general-edition-2026-12-18.html) | [General Edition with the v8 handoff](#v8-approval) | `aca5331cff738ea54b4ea873f9fb0e807579a733c3661b60fdcfb1043d3ad02f` |
| The Order | v7, frozen 2026-12-13 | [the-order-v7-2026-12-13.md](the-order-v7-2026-12-13.md) | Markdown export of the Claude doc [The Order — v7](https://claude.ai/artifact/M5D7qoh5Bqmm34icPDD4pn) | `97e951885373617a70483d2d7d78cdcc568b14ca481840f91a75efe5e5ecd1a2` |
| INQHIORI | General Edition, 2026-12-01 | [inqhiori-general-edition-2026-12-01.html](inqhiori-general-edition-2026-12-01.html) | The published page [INQHIORI](https://claude.ai/artifact/5QksnjuUNpCTDsvGZRTMww), its `index.html` as served | `1a8ca984c4b0dc079ed1a78d4e7eab5c6e188128784d62c12dc93372c7e9af7b` |

Hashes cover the bytes stored by Git. The repository uses LF line endings. To check all four
copies from the repository root, run `sha256sum docs/methods/the-order-*.md docs/methods/inqhiori-*.html`.

## Identify and Notice

For new INQHIORI handoffs, use the [Maker and Checker skill](../../.claude/skills/inqhiori-handoff/SKILL.md)
between source review and Gate. Only a passing Notice verdict reaches Gate.
The [dry run](../../tests/inqhiori/README.md) includes both packets and their raw records.
This procedure leaves pinned editions and existing contracts intact.

Joshua set these limits in the 2026-12-27 handoff.

> Spotting a pattern requires at least 2 distinct instances.

> The Checker receives **only** the Maker's structured Handoff Packet plus direct access to the raw primary sources.

> If a candidate fails twice, dismiss it and move on.

## After Gate

Joshua extended the independent checks on 2026-12-27.

> Make the same maker-checker boundary between these phases -- Question (maker), Hypothesize (checker), Investigation (maker), Observation (checker), Reflection (maker), Integrate and/or Iterate (checker).

Use the [four pairs](../../.claude/skills/inqhiori-handoff/SKILL.md) with a
fresh Checker per review and one return per pair. A returned packet permits
a correction to the record. It grants no trial, spend or belief promotion.
The [independent review and dry run](../../tests/inqhiori/README.md#question-through-integrate)
cover the historical plan failure, the pre-outcome check and the final
disposition. The helper records linked attempts.

## Inquiry tiers

On 2026-12-28 Joshua accepted the proposed isolation, blind tally,
long-record citation and clock changes, two tiers and a new prospective audit.

> Agreed. Implement the five changes, preserve all four Maker–Checker boundaries, rerun the regression tests and supervised prospective audit, then commit the changes and package the updated INQHIORI skill as a ZIP.

Light work ends at Notice with a pattern only. Full work requires all
four handoffs and independent plan review before a test. The earlier
exploratory waiver is retired for new cases. Existing contracts and
pinned editions stand. The synthetic audit grants no pilot or merge authority.

## Live controller

Joshua requested the [local model controller](../../.claude/skills/inqhiori-handoff/live.md)
on 2026-12-28. A fresh chat alone cannot restrict its tools. The supervisor
grants each isolated role one read of approved primary evidence. The
synthetic rehearsal grants no authority to run a real-data pilot.

> Agreed. Implement the minimal live controller with one read-only evidence tool, preserve all four Maker–Checker boundaries, run the regression tests and live synthetic rehearsal, then commit and package the updated INQHIORI skill as a ZIP.

## Supervised custody

On 2026-12-28 Joshua requested authenticated custody, durable audit and
independent checking on unfamiliar synthetic records. The
[live protocol](../../.claude/skills/inqhiori-handoff/live.md) retains
all four boundaries. No permission to release real records follows.

> Agreed. Fix the three remaining weaknesses, preserve all four Maker–Checker boundaries, rerun the regression tests and expanded live synthetic rehearsal, then commit and package the updated INQHIORI skill as a ZIP.

## Blind Checker rehearsal

Joshua requested separate service identities, independent retention and a
blind rehearsal on 2026-12-28. The previous demonstration used one account
and programmed refusals. Preserve all four handoffs and keep real data closed.

> Agreed. Fix the three remaining weaknesses, preserve all four Maker–Checker boundaries, rerun the regression tests and a blind synthetic rehearsal with live Checkers handling holds and returns, then commit and package INQHIORI as a ZIP.

## Offline Checker qualification

Joshua requested the following on 2026-12-28. Keep the four independent
handoffs. Score both raw decisions and their evidence. A contained error
still fails qualification. Real records remain closed.

> Agreed. Fix the evaluation format, preserve all four Maker–Checker boundaries, rerun regression tests and qualify a stronger offline Checker on 30 blind pairs and 12 supervised synthetic cases, then commit and package INQHIORI as a ZIP.

## Exposed Checker comparison

Joshua requested the following on 2026-12-28. Report the paired results
as development evidence. A later qualification needs fresh cases.

> Agreed. Implement the five corrections, preserve all four Maker–Checker boundaries, rerun the regression tests and exposed cases with the same local model, compare results, then commit and package the updated INQHIORI skill as a ZIP.

## Checker evaluation repairs

Joshua requested the repairs and an independent review on 2026-12-28.
Keep supervised registration and replay consistent, require independent
counts, record the relevant facts before decisions and score each dimension
separately. Exposed comparisons remain development evidence.

> Proceed with the fixes in your priority order, keep working on it until all 4 priorities are complete. When you are done, submit to opus 5.6 through the claude key available for review. When it is done reviewing, return it's review and your subsequent recommendations

## v8 approval

On 2026-12-18 Joshua approved the v8 draft and the matching INQHIORI handoff in ChatGPT.

> I like this version of the Order better. Let's save this version, and also save the corresponding change in INQHIORI

For new work, apply The Order v8 when the result will decide whether to commit more resources,
put a system into use or rely on a claim for a consequential decision. Exploration, feasibility
checks and repairs within existing permissions and budgets need no separate contract.
An existing dated INQHIORI record can serve as the commitment.

## How each copy was checked

- **The Order v8.** The source link preserves the draft saved before Joshua’s approval.
  The draft and the final text differ only on lines 1 and 3, which remove the draft label
  and replace the review notice with the date. Lines 5–37, starting at **Purpose**, match
  byte for byte (2,306 bytes including the final newline). To reproduce the comparison,
  run `git diff --no-index docs/methods/sources/The-Order-v8-draft.md docs/methods/the-order-v8-2026-12-18.md`.
  The draft’s SHA-256 was measured during review, after approval. It is
  `c593157b66f83f3847e143246545ea9b745af8e910750da2fbfd7bbf52e32991`.
  The comparison checks the text. The quote above records the decision.
- **INQHIORI, 2026-12-18.** Compared with the December 1 General Edition, only the edition
  date and the handoff in “Where it sits” changed.
- **The Order v7.** Its expected hash was recorded when Joshua froze it on 2026-12-13 (on the
  Notion page "The Order v7 — frozen method", which says the hash covers the exported file). On
  2026-12-14 the doc was exported again as Markdown (4,950 bytes) and hashed: the hash matched,
  so the export was added unchanged. The ruling required this check before import. A local file
  named `The Order.md`, dated 2026-12-12 and headed "v7 draft", hashes differently and is not
  this version.
- **INQHIORI, 2026-12-01.** No hash was recorded for it before. The page headed "general edition ·
  2026-12-01" was read on 2026-12-14 at artifact version `1796175872-b1d2`. The artifact server
  listed its `index.html` with the hash above, and a local hash of the saved bytes (8,506 bytes)
  gave the same value. It is an HTML page: its fonts load from Google Fonts, and the text is all
  in the file.

## Versions and contracts

- **The Order v4** is kept as historical context. The pilot spec cites it
  ([Pilot acceptance layer.md](../spec/Pilot%20acceptance%20layer.md), sources), and that
  citation stays: existing contracts keep the versions that governed them ("Existing contracts
  retain their governing versions"). v4 is not pinned here.
- New work uses The Order v8 and INQHIORI General Edition of 2026-12-18. Name the governing
  versions in any new contract. Keep older versions for existing contracts, including v7 stops.
- Add each new version as a separate file and row. Never edit a pinned file.

## Notice and Observation forms

Joshua, 2026-12-29

> Agreed. Fix the Notice and Observation forms, preserve all four Maker–Checker boundaries, rerun regression tests and the 24 exposed cases on the same 4B model, compare results, then commit and package INQHIORI as a ZIP.

Use the previous 4B run as the historical control. Keep the original
tally prompt and independent count. Track wrong proposed advances before
screening, including deliberate faults. The exposed cases are for
development only. Fresh qualification and real data remain on hold.

## Measurement corrections

Joshua, 2026-12-29, on the recommendations following the review of 773d834

> proceed with these recommended fixes

Separate the full-window base rate from the citation threshold, record
blind target lines before classification and check interpretation and
overrides separately. Repeat the exposed development comparison on
the same 4B model. Keep fresh qualification and real data on hold.

## PR 137 review corrections

Joshua, 2026-12-30, following the combined Claude and Gemini review

> Agreed. Implement the four fixes in priority order, preserve all four Maker–Checker boundaries, rerun regression tests and the 24 exposed cases on the same 4B model, compare results, then update PR #137 and request fresh Claude and Gemini reviews.

Apply the common decision check, enforce independent reads and restart limits,
separate evidence from wording and extend the grader controls. The exposed
comparison cannot qualify a Checker or authorize a real-data pilot.

## Bounded evidence windows

Joshua, 2026-12-30

> Agreed. Fix both open Codex findings, preserve all four Maker–Checker boundaries, rerun regression tests and the 24 exposed cases on the same 4B model, compare results, then update PR #137 and request fresh Claude and Gemini reviews.

Use the granted interval for Notice. In Observation compare every line
while distinguishing context from a missing decisive quote. Preserve the
independent count, three-excerpt limit and all four handoffs.

## Blind measurement and logical findings

Joshua, 2026-12-30

> Agreed. Fix both findings, preserve all four Maker–Checker boundaries, expand and rerun the regression tests, then update PR #137 and request fresh independent Codex and Claude reviews on the same head.

Give the blind readers only the registered measurement name alongside
their existing inputs. Check the name before disclosure. Derive the
direction of a logical result from the frozen tally and leave statistical
interpretation to independent review. Keep the real-data pilot on hold.

## Route while INQHIORI is paused

On 2027-01-01 Joshua asked for advice on INQHIORI's direction and wrote "INQHIORI remains
paused." At 02:47 UTC he was asked on a decision card "Use The Order v8 plus one independent
plan check while INQHIORI is paused?" He chose "Yes, use the simpler route", Claude's
recommendation. The card said: "Consequential questions get one independent check of the plan
before results are seen. INQHIORI stays paused and nothing is built."

Until INQHIORI reopens, a question that needs The Order v8 also gets this check:

- **Who:** someone who did not frame the question. Nobody checks their own plan.
- **When:** after the plan is written and before anyone sees the deciding results.
- **What it asks:** what else could produce the same result, and would the planned action
  still be right if that were the cause?

The independent check of the result that v8 already requires stays. The who and what lines
are Claude's wording, from the [decision memo](https://claude.ai/artifact/FXPYmSc1qxDQxYk9N1PYr9)
posted with the card.

The failure this guards against: the [ai-agents replay](../../experiments/ai-agents-replay/RESULTS.md)
counted agents that knowingly followed the old rule, so its registered next step did not fit
what the result meant.

This reopens nothing. INQHIORI's own rules, both tiers, the pinned methods, existing contracts
and the merge rules are unchanged, and no run or spending is authorized.

### Blind first look

On 2027-01-01 at 03:07 UTC Joshua was asked on a decision card "Add a blind first look to the
plan check, for hard-to-undo decisions only?" He chose "Yes, hard-to-undo only", Claude's
recommendation. The card said: "The reviewer records a view before seeing the plan when the
action is hard to undo or you ask."

This is the first stage of the plan check above, not a second check. Use it when the planned
action would be hard to undo, or when Joshua asks. If unsure, treat the action as hard to undo.

- **Who:** the AI that did not write the plan, in a fresh session, or a person. The reviewer
  has seen neither the plan nor the results.
- **Before seeing the plan,** the reviewer gets Joshua's goal in his own words, the decision to
  be made, the limits and the original sources. The reviewer records:
  1. the strongest other explanation for the result we hope to see;
  2. a result that could lead us to the wrong action;
  3. whether the goal itself assumes something unproven.
- **After that is saved,** the reviewer sees the plan and answers the plan check's two questions,
  reporting either "no objection" or specific objections.
- **Objections:** the maker fixes or answers each one once. Joshua settles what remains. "No
  objection" is not permission to act.
- **No independent reviewer:** record the plan as unchecked and do not take the action. Joshua
  may override this on the record. An override is not a check.

Keep the plan off GitHub and out of project memory until the first answers are saved, because a
fresh session could read it there. The final plan then becomes v8's dated commitment, and the
independent check of the result stays.

The steps are Claude's wording, from the
[draft recommendation](https://claude.ai/artifact/MyXBb1GhUKgqeCC24sUpg3) posted with the card.
The failure this guards against is a reviewer who accepts the plan's framing. No case here has
shown that the ordinary check misses it: in the ai-agents replay, the registration had already
named the other explanation. The pinned copy of The Order v8 is unchanged.
