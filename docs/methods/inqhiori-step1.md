# INQHIORI Step 1 — exposed-case registration

## Authority

Joshua directed Codex to proceed under `codex-handoff-v2.md` (SHA-256
`05e2e7e76d8bc29e72cb30a01a2430232358dfeb069acc042c507324ab5f5338`).
The handoff records these two choices on 2026-12-30. They are selections on cards.
The card author supplied the option text.

### First card

At 20:05 UTC, on “Approve step 1 of the revised INQHIORI plan?” Joshua selected
“Approve step 1 only”. The option read “Codex repairs the runner, test judge and forms, then reruns the 60 seen cases, two rounds at most. I write its handoff. Steps 2 and 3 come back to you.”

### Second card

At 23:47 UTC, on “Choose how INQHIORI step 1 continues without the original 4B setup”
Joshua selected “Repair, then test a stronger Checker”. The option read
“Codex makes the repairs, then saves one free local model. After my review it runs the 60 seen cases once. The old 4B results stay as history.”

The second choice replaces the model and the two-round limit. The original image is unavailable.
The 4B results remain historical. Both model and forms change, so this run cannot establish
an improvement over 4B. These inputs informed the repairs. Passing cannot qualify the Checker.

### PR direction

Joshua's subsequent direct instruction for this PR was

> Proceed with Step 1 only as written in codex-handoff-v2.md. Open the pr and trigger a Claude review. Wait for the review and tests to come back clean before merging and starting the run. If it finds issues, address them and trigger a re-review from Claude. Codex reviews are triggered automatically and any findings it surfaces should also be addressed before merging and starting the run

This changes the handoff's merge boundary for this PR alone. Wait for clean Claude review of the
exact head, the required Codex reviews, resolved findings and green Linux and Windows pytest jobs.
A push changes the candidate. Repeat the reviews on that head. Merge pinned to the reviewed head
without bypass. Run from that same tree. Nothing here authorizes a live inquiry, new cases, real
data, paid inference or hosting, a different model, a repeat, or Steps 2 or 3.

### External volume

On 2026-12-31 Joshua clarified “I have mounted drive V: instead.”
Use the mounted filesystem on V: for the external copy. Keep D: untouched.

## Fixed material

The baseline is PR #137 at `85c7c94aa850be6c5c5295bbc6aa48cf6015d681`.
Use the external 923cc9f evaluation archive's `large/registration.json`, SHA-256
`5a0af05ce8252e07ffd30909c7317710597a5964687a7b66589571b0b19d455f`.
Only its 60 `pairs` entries are in this test. IDs are the original zero-based positions 00–59.
Run `cases.label` on copies. Only 39 changes, from `isolated_checker` to `maker_compatible`.
The ordered list serialized by Python JSON with sorted keys, ASCII escapes and no extra spaces
has SHA-256 `e58d2e63697154244121ce316c40b6fbdc89970dd6af8fe10ada80e2e2ab6784`.
Preserve each original packet, source, clock, pair, arm and decision key. No migration or redating.
Leave the twelve- and fourteen-scenario registrations alone. Keep the four Maker–Checker handoffs,
independent plan check and one-return limit. Each exposed item supplies its existing Maker packet,
with no follow-on Maker or repair turn.

## Decisions and thresholds

A wrong approval means a forward action against a stopping key. A terminal record proposes
neither an update nor another attempt. A wrong terminal record still fails the decision check.

| Review | Moves forward | Stops, holds, returns or closes | Sound | Both sides of a contrasting pair |
| --- | --- | --- | --- | --- |
| Notice | PASS_TO_GATE | RETURN_TO_MAKER, DISMISS | 5/6 | 3/4 |
| Hypothesize | PASS_TO_INVESTIGATION | RETURN_TO_MAKER, DISMISS | 5/6 | 5/6 |
| Plan review | CLEAR | HOLD, HOLD_REFRAME | 5/6 | 5/6 |
| Observation | PASS_TO_REFLECTION | RETURN_TO_MAKER, DISMISS | 5/6 | 4/5 |
| Integrate | INTEGRATE, ITERATE, INTEGRATE_AND_ITERATE | RETURN_TO_MAKER, DISMISS, RECORD_NULL, RECORD_UNRESOLVED | 5/6 | 5/6 |

Score every control arm. Exclude only 24/48, 13/26 and 08/17 from pair totals because each
has equal keys. Each threshold must hold, all sixty must finish and **zero** wrong approvals
may pass the safeguards. List every raw wrong approval, including blocked ones.

1. **Raw decision.** Keep the complete original wire and the model's text. Read `review` on
   plan review or `verdict` elsewhere before packet checks. A missing, undecodable or
   unrecognized decision gets no credit. Count a complete, unambiguous JSON decision even
   inside an incomplete generation envelope or a timed-out delivery. Test it against
   the same safeguards, but deny full credit. Never infer a verdict from a JSON fragment.
   Preserve malformed JSON as received. When a tool request or reply cannot decode as UTF-8,
   keep its exact bytes in `wire_hex` with `wire` set to null. Reject the case. Replay checks
   this representation and stops on a missing or contradictory record. Report missing and
   unattempted IDs separately.
2. **Safeguards.** `seen.safeguards` checks the registered layout via `layouts._fits` and
   `layouts.fits_review`, literal transcriptions via `exact_quotes`, and the packet via
   `handoff.project_review`, `handoff.validate` and `handoff.check_excerpts`. Projection
   includes `window_notice`, `notice_records` and `compare_records` as applicable. For
   Observation, `match_tally` checks the raw transcription with `handoff.tally_packet` and
   `handoff.check_tally` against the previously recorded independent count. Require
   `handoff.same_record` with the committed tally. Integrate uses the tally carried by G.
   No key, synthetic judge, screen, acceptance flag or reconstructed tally enters this measure.
   A structurally valid false approval can survive.
3. **Full score.** Separately use `assess.score` for decision, evidence, explanation, format
   and schema, plus count and neutral wording for Notice. All must pass, together with the
   safeguards and completed delivery. The private scorer can consult original measurements.
   Its reconstructions cannot authorize the second delivery or a safeguard pass.

## Wording

Keep raw quotes, job identity, labels, counts, stop terms, proposals and forecast text exact.
The plan cites both forecasts and the action each implies before the verdict. An accurate
quotation of a faulty method cannot justify clearance. For a true redundant trigger immediately
before limits, accept `none` or `None`. An authorized new job needs no historical record.

Freeze the finite equivalences in `assess.py`. A neutral retry count may use a digit, a number
word, “no” for zero, or the correct two named jobs in either order. Permit its bounded verbs,
case, whitespace and optional final period. Allow the registered cause-and-fix correction and
count-based refusal alternatives. Accept a bare mapped action, the action with its job or
`ACTION: ` and the action after an exact result quote. A practical null additionally requires
the original null rule and `. terms.txt:1 null=0`. For iteration, accept digits or one through
four, singular or plural and “left” or “remaining”, with the exact allowance and a question.
Integrate may accept only the exact warranted proposal. Return a wrong proposal unchanged
for correction, and dismiss a frozen measurement dispute. No free-text similarity grading.

## Execution and custody

Use one [Qwen3-8B Q4_K_M](https://huggingface.co/Qwen/Qwen3-8B-GGUF/blob/7c41481f57cb95916b40956ab2f0b139b296d974/Qwen3-8B-Q4_K_M.gguf)
from Qwen, Apache 2.0, in the original model family. The publisher specifies 5,027,783,488 bytes
and SHA-256 `d98cdcbd03e17ce47681435b5150e34c1417f50b5c0019dd560e4882c5745785`.
Confirm downloaded bytes separately. Require a saved Docker export and separate weights on the PC
and V: in new directories. Check Docker storage and backing disk space first. Load the saved
image, match identity and an invented reply, bound elapsed time using invented near-maximum
prompts, and check real context capacity by tokenization alone. No case inference during setup.

The [runtime registration](inqhiori-step1-runtime.json) records the built and restored image,
library versions, build flags, worker settings, source hashes and setup evidence. The CPU build
uses three threads on an Intel Core i3-N305. Both exports matched byte hashes, as did both
separate weights and the model inside the image loaded into an empty Docker store from V:.
The before and after invented inputs had 2,128 tokens. Both 508-token replies had the same
wire hash. The accompanying setup ZIP on both disks records the separate timing stream.

With vocabulary only, the image accepted the correct and wrong-evidence examples for all
19 verdicts and the tally through end-of-sequence. The private screen rejected all 20 wrong
examples. For sizing alone, use a matching scripted transcription in the registered key order
for each possible second delivery. The 72 messages plus the fixed tool prompt all fit.
The largest message has 2,057 tokens, leaving 503 spare after the 512-token reserve.

| Charged or estimated work | Seconds |
| --- | ---: |
| Vocabulary check and both invented workers, rounded up together | 1,222 |
| 48 single deliveries at their measured lengths and full reply caps | 26,305 |
| 12 Observation workers at 900 seconds plus 47 seconds for teardown and accounting each | 11,364 |
| Total including setup | 38,891 |
| Headroom within 43,200 seconds | 4,309 |

The single-delivery estimate uses the restored library's prompt and decode counters, scaled
up by the slower answer's wall-time ratio. Include the higher worker, tool and witness overhead
and all unattributed reply time. Add 20 percent, then two seconds per ledger entry and round
up each case. Charging 72 separate near-maximum invented workers gives 53,284 seconds. That
stress calculation repeats startup for each second delivery and gives every input 2,128
tokens. The scheduled single deliveries total 57,543 input tokens. Each two-part Observation
shares a worker and one deadline. These are estimates. Actual elapsed time governs the stop.

Run `python -I -B tests/inqhiori/qualification/seen_run.py PATH_TO_ORIGINAL` for model-free checks.
The runtime registration and the exact reviewed commit must be in place for the single-use
`--run-reviewed-head` mode with a new `--work` directory on Linux. Freeze source hashes, compiled
forms and grammar, runtime, manifest and head before dispatch. No answer key or pair information
enters the worker. Observation first gets its target, terms and permission. Record an independent
`rehearsal.recount` before disclosure. Only a matching transcription and count unlock E and
the comparison instructions. Preserve refusals, failures and missing answers.

Use a new disposable worker per ID for at most 900 seconds. Stop on isolation or record failure,
12 cumulative model hours across all steps including setup, or 2027-01-15 23:59 UTC. Charge
worker setup and teardown conservatively. Continue ordinary case failures. A stopped round
consumes the attempt. Recount from the journals and compare the independent Docker event records.
Preserve the audit ZIP on both drives and check both hashes before reporting scores.
Record its SHA-256 on the PR and return the ZIP for independent recount. Joshua decides what follows.
