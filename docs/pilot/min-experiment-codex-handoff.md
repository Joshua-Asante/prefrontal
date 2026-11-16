# Handoff to Codex: re-derive the base facts and challenge the experiment design

**Status:** returned 2026-11-16. The return and the corrections it forced are in
[min-experiment-codex-return-1.md](min-experiment-codex-return-1.md). The design below is kept as
issued; it is superseded where that file says so. Nothing here is a registration or an acceptance
package.
**Executor:** Codex, run locally by Joshua. **Coordinator:** Claude (cloud session).
**Mode:** read-only. No commits, pushes, PRs or merges in any repository.
**One outcome:** a single written return in the format at the end.

## Context

Joshua is generalising First Passage into Prefrontal. The current construction:

- **Prefrontal (control):** Attention builds the worker's brief. Reflection snapshots the
  work, runs checks approved in advance, and issues a receipt. Judgment applies the
  accept, retry or stop rule.
- **Worldview (knowledge):** a store of beliefs with evidence, scope and reopening criteria.
- **Calibration (learning):**
  - Prediction: a forecast recorded before the work, settled twice, against the receipt
    and against what happened later.
  - Interoception: does a forecast move when the work changes and the task does not?
  - Consolidation: episodes become a candidate belief only after three firings, and only
    the operator promotes it.

## The experiment Claude plans to build

Four real past fixes to `scripts/check_order.py` in First Passage, run in sequence. Each
fix's new test is the hidden registered check.

| Task | Fix | Parent | Registered check |
|---|---|---|---|
| T1 | `3a19894` | `1f7fec1` | `test_pr_head_freeze_binds_a_merge_with_rewritten_main` |
| T2 | `271f588` | `3a19894` | `test_symlinked_state_file_is_rejected` |
| T3 | `1bb71dc` | `af52cc7` | `test_rename_on_main_cannot_carry_pr_edit_out_of_closure_paths` |
| T4 | `ecaebfd` | `1bb71dc` | `test_target_quarantine_binds_each_pr_commit` |

Per task:

1. Worldview returns standing beliefs for the file.
2. Attention builds a brief from the requirement, scope, beliefs and recent episodes.
3. A fresh worker agent, given only the parent tree, writes a fix and a forecast: the
   chance the hidden check passes, and the chance no further fix is needed.
4. An input-only observer forecast is computed from the ledger's base rate.
5. Reflection runs the check on the snapshot and writes a receipt.
6. First settlement, then Judgment, then the episode is stored.
7. Second settlement: was another fix needed afterwards?

After T3, Consolidation runs. The test is whether T4's brief then carries the belief.
Interoception uses seeded pairs: the real fix against a partial fix, same task, judged
blind.

## Your tasks

**A. Re-derive these claims by a route different from Claude's.** Claude's route: check
out the parent, overlay the fix's version of `tests/scripts/test_check_order.py`, run
only the tests the fix added, then repeat on the fix. Run on Linux, Python 3.13.18,
pytest 9.2.0, in a scratch clone of First Passage at `cb9962b`.

- The file has 13 commits, `a334262` to `2c4232b`; the last 12 are fixes.
- The 12 fixes add 23 tests. On the parent: 20 fail by assertion, 2 fail with
  `AttributeError` (`test_quarantine_paths_pure`, `test_quarantine_commit_pure`), and 1
  passes (`test_synthetic_pr_merge_is_exempt`). All 23 pass on their fix.
- The full test file passes on every fix, 26 tests rising to 44.
- T1 to T4 each fail on the parent by assertion and pass on the fix.

Report any difference. If your platform changes a result, say which and why. T2 creates
a symlink, which may behave differently on Windows.

**B. Challenge the design.** Rank up to three places where this experiment would give a
misleading result, as opposed to simply failing. For each: the mechanism, how to detect
it, and the smallest change that removes it. Known weak points you may confirm or
reject:

- The worker can reach the real fix through the repository's history.
- Every task's second settlement has the same answer, so the observer wins by default.
- The operator's approvals are stubbed.
- The reference for correctness is not independent.

**C. State what you did not check.**

## Boundaries

- First Passage is in quarantine to 2026-11-24. Read only; use a scratch clone or a
  worktree, not the primary checkout.
- Prefrontal `main` was `5e24c2e` when this was written. Read `README.md`, `AGENTS.md` and
  `docs/spec/Pilot acceptance layer.md` for the rules that bind.
- Never write "verified". Say which checks ran on which commit and what they did not cover.
- A missing check is a limitation, never a pass.

## Return format

1. Table for task A: claim, your route, your result, match or mismatch.
2. Ranked challenges for task B.
3. Not checked.
4. Commands run, with the commits they ran on.
