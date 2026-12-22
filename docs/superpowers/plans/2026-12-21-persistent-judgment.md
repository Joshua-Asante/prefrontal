# Persistent judgment implementation plan

> **For agentic workers:** Execute with superpowers:executing-plans. Preserve the behavioral contract and integration owner. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give a fresh agent one grounded next step without dropping unfinished work.

**Architecture:** One pure decision function consumes explicit facts. A local adapter replays named events alongside Attention and Worldview in the checked ledger. JSON and the human brief render the same advice.

**Tech Stack:** Python 3.14, standard library, Git and pytest for tests.

**Spec:** Joshua's 2026-12-21 handoff, `Prefrontal-handoff-20261221/DESIGN.md` and
`CHECKS.md`, captured below as observable requirements. Keep the original diagnostics separate.

## Global constraints

On 2026-12-21 Joshua replied **"I authorize, continue to completion"** after being asked
whether to build the local advisory prototype across A, B and C. This authorizes the
prototype, combined local checks and preparation for independent review. It leaves
operational adoption, external requests, spending, publishing, deployments, live trials
and automatic enforcement outside this work. Philadelphia and First Passage stay parked.
Goal 4's completion criteria, prior contracts, the frozen methods and PR #96's comparison
stay unchanged.

Use the source of GitHub main `2c4e38ce687154b66d36a7627f3d2065b8b6211a`. Local snapshot
`4261667` starts at `75dd423` and adds the eight changed paths from the GitHub comparison.
Each matches its GitHub blob. The Git histories differ. Isolate this branch from other
writers, including PRs #60, #74, #84 and #96 touching the rulings log.

---

## Roadmap and combined acceptance

A supplies the recommendation. B reconstructs its inputs after interruption. C adds
method selection and a portable skill. The inline coordinator accepts the combination
only after exercising both premature stopping and wasteful continuation, unresolved
effects, shared limits, supersession and a new stop across processes. Approval, evidence
of execution and independent review are distinct. A successful check cannot grant authority.

### A. Decide from the facts

**Selected outcome:** Keep a promised matrix after early exclusion. End optional sampling
when bounds settle the question. Require current, representative evidence only where critical.
**Prerequisites:** The live authorization above, existing `attention/stale.py` receipt
semantics and the ten paired fixtures have been read. A uses pairs 1–5.
**Ownership:** Codex implements inline and coordinates the return and combined checks.
**Verification:** At the candidate tree run `python -m pytest tests/judgment/test_decisions.py tests/attention/test_receipts.py -q`.
Compare human and JSON through `python -m judgment judge --input -` with and without `--json`.
Check all 55 horizons and all 256 five-of-eight sequences against full delivery.
**Checkpoint:** Report both outputs, test results, tree identity and any lost obligation
to Joshua in session before selecting B.
**Return boundary:** Return on traceable decisions or an actual contract conflict.
No persistence or job control in A.

- [x] First make the CLI fail a paired test with the same receipt and changed `owed`.
  `assert [judge(c)["action"] for c in pair] == ["proceed", "finish"]`.
- [x] Implement `judge(context: dict) -> dict` in `judgment/decision.py`, expose it from
  `judgment/__init__.py` and use `judgment/__main__.py` for strict JSON input and output.
  The coordinator supplies scope, revision, task, eligibility, limits and prerequisites.
  Preserve the reason, outstanding work, gaps, trigger and scope in both modes.
- [x] Compare reachability with all possible completions. Check stale examples,
  best effort, uncertain bounds and an actual-route failure. Save the local outcome.

### B. Resume without resetting

**Selected outcome:** A second process recovers the latest instruction, outstanding work,
evidence identities, action state and shared allowance. A direct stop applies first.
**Prerequisites:** A's return accepted before B. `worldview/ledger.py` has an append API
and head anchor. Attention and Worldview ignore unrelated entry kinds. One writer only.
**Ownership:** Codex implements and coordinates replay and combined acceptance inline.
**Verification:** At the candidate tree run `python -m pytest tests/judgment tests/attention tests/worldview -q`.
Exercise pairs 6–10, a damaged anchor, conflicting reports, failed and repeated checks,
supersession, unrelated work and interruption between an action and evidence of its effect.
**Checkpoint:** Report the revision and comparisons from disposable repositories to Joshua
before selecting C. Identify fixture, operator, agent and tool facts.
**Return boundary:** Return on durable recovery or a need to rewrite history. No migration,
service, concurrent writers or process controller.

- [x] Start with restart assertions such as `assert resumed["action"] == "confirm"`
  after an action was taken but its outcome is missing. Exercise a fresh Python process
  in `tests/judgment/test_replay.py`.
- [x] In `judgment/history.py`, validate each proposed event and replay existing events
  before `ledger.append`. One stable attempt costs one unit across variants. Keep copies,
  failed measurements and contradictory evidence visible. Only observed effects close work.
- [x] Use `record`, `brief` and `resume` in the same CLI. Check the current Git revision,
  regenerate any linked dispatch receipt, reconcile the latest operator instruction
  and pass the resulting facts to `judge`. Never execute the suggested action.
- [x] Compare the first and restarted processes, including an acknowledged stop without
  exit evidence, a newer operator instruction and an unaffected scope. Save the outcome.

### C. Use from a fresh environment

**Selected outcome:** A reader can recover the next step and method using the project
record and latest instruction alone. Leave a local package for the other agent.
**Prerequisites:** Accept A and B first. The existing kit, INQHIORI General Edition and
The Order v8 of December 18, and the trial brief are available.
**Ownership:** Codex coordinates the inline build and combined checks. Independent
review belongs to Claude. Joshua retains all operational decisions.
**Verification:** Run `python -m pytest tests -q -ra` and `git diff --check 4261667 HEAD`.
Replay documented examples through both output modes and a fresh process. Report the
exact candidate, limitations, failures, skips and expected versus observed actions.
**Checkpoint:** Give Joshua the local review path and results in the session.
**Return boundary:** Stop at the local review candidate. No outward request, live
comparison, rollout, self-review or claim of improved judgment.

- [x] In `tests/judgment/test_methods.py`, drive a direct repair, a missing measurement
  and a consequential test. Check that `"The Order v8" in result["methods"]` for the last
  case and require a sufficient dated commitment before deciding evidence.
- [x] Route the same facts through `judgment/methods.py` and the pure evaluator. Include
  uncertainty, rival explanations, independent checks, shared attempts and authority.
- [x] Write `judgment/skills/persistent-judgment/SKILL.md`, the Markdown fallback,
  examples and instructions under `judgment/`. Keep the published kit intact.
- [x] Perform combined checks and leave reproduction steps and a separate proposal
  for future unseen cases. Process replay measures software behavior only.

## Independent review

On 2026-12-21 Joshua extended the original return boundary for this review only.

> I authorize you to have Claude independently review your work. Fix any issues, have Claude check the fixes and continue to completion. Call Claude through the CLI if possible

**Selected outcome:** A local candidate with independent evidence for the exact head.
The roadmap and the preserved A–C candidate stay separate from this correction cycle.
**Prerequisites:** Use the clean candidate `3da44b1c00b18cf4c7147f384abbda2db7c5c2e6`,
the original handoff and its scope, plus Claude Code in a read-only session.
**Ownership:** Claude independently checks behavior. Codex reproduces findings, makes
scoped fixes and owns the combined checks. Joshua retains operational decisions.
**Verification:** For each confirmed defect, reproduce before fixing and run focused
regressions. Repeat the combined suite, original fixture comparison, checked diff
and full test collection at the final head. Have Claude assess every changed head
against its predecessor and the original requirements.
**Checkpoint:** Retain the original reports, dispositions, head IDs, test outcomes
and intervening failures with the local review materials.
**Return boundary:** Return the reviewed candidate and any unresolved limits.
No publication, PR, merge, paid evaluation, rollout or automated enforcement.
