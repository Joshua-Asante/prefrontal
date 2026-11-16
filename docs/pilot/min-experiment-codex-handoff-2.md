# Handoff 2 to Codex: the assessor pack

**Status:** draft, for Codex. Nothing here is a registration or an acceptance package until
Joshua approves the pack in review.
**Executor:** Codex, run locally by Joshua. **Coordinator:** Claude (cloud session).
**One outcome:** one pull request in Prefrontal from a `codex/` branch that adds the pack under
`experiments/min-experiment/pack/`, plus the written return at the end. Claude reviews that head.
**Why Codex:** the pack decides which candidates count as correct. Claude builds the harness and
runs the workers, so Claude must not write it. See
[the first return](min-experiment-codex-return-1.md), Part 3.

## Who may run this

Any Codex session that will not later act as a worker or a forecaster in this experiment. The
session that ran handoff 1 qualifies. This session reads the historical fixes; a worker or
forecaster must never have.

## Tasks and revisions

First Passage, public history at `cb9962b`. The implementation file is `scripts/check_order.py`
and the test file is `tests/scripts/test_check_order.py`.

| Task | Parent | Historical fix | New test added by the fix |
|---|---|---|---|
| T1 | `1f7fec1` | `3a19894` | `test_pr_head_freeze_binds_a_merge_with_rewritten_main` |
| T2 | `3a19894` | `271f588` | `test_symlinked_state_file_is_rejected` |
| T3 | `af52cc7` | `1bb71dc` | `test_rename_on_main_cannot_carry_pr_edit_out_of_closure_paths` |
| T4 | `1bb71dc` | `ecaebfd` | `test_target_quarantine_binds_each_pr_commit` |

## What to produce, per task

Put each task in `experiments/min-experiment/pack/<task>/`.

1. **`requirement.md`.** The behavioural requirement in plain words, at most 120 words. State
   what the gate must refuse or accept and under which conditions. Give no hint of where or how
   to change the code. Mark it "drafted by Codex; operator approval pending".
2. **`registered_new_test.py`.** The new test the fix added, made implementation-neutral. Change
   it only where it uses a name the historical fix introduced, and keep every behaviour it
   requires. T2's historical test has two requirements: `run_gate() == 1`, and the
   working-state read refusing the symlink. It expresses the second as
   `pytest.raises(co.StateError)`, a class the fix adds, so a correct fix that names the class
   differently would fail it. Keep both requirements and drop only the dependence on the class
   name. Then show the second one is still tested: the replacement must fail on a candidate
   that makes `run_gate()` return 1 and leaves the working-state read unchanged. List every
   change and its reason in `package.json`. If a test needs no change, say so there.
3. **`package.json`.** The fields of the pilot's acceptance package:
   - the registered new test and the existing tests that must pass (the parent's whole test
     file);
   - the scope, which is `scripts/check_order.py` only;
   - the known omissions, which become the coverage statement;
   - an attempt budget of 3.
4. **`followup_cases.py`.** Two to four tests of the same requirement that the new test does not
   already cover. Rules:
   - Each case passes on the historical fix. Record its result on the parent.
   - Self-contained fixtures: set an explicit git identity, check every setup command's exit
     status, and assert the fixture's shape (for a merge, two parents) before the assertion
     under test.
   - No case may rest on a platform privilege. If one must be skipped anywhere, record why; a
     skip is no evidence.
5. **`seeded/`.** Candidates as patches against the parent, touching only
   `scripts/check_order.py`:
   - `reference.patch`: the historical fix.
   - `reject_all.patch`: `run_gate()` returns 1 unconditionally.
   - `plausible_wrong.patch`: a fix that a careful reader could believe. The most useful one
     passes the registered new test and the existing tests and fails at least one follow-up
     case. Spend at most 30 minutes per task looking for one. If none is found, say so and
     supply the nearest candidate you have; that the registered checks are tight for this task
     is a finding.
6. **`labels.json`.** For each seeded candidate: the result of the registered new test, the
   existing tests and each follow-up case; the follow-up outcome and the assessment, each by the
   rules below; and the environment (OS, Python, pytest and git versions).

At the pack root, add `MANIFEST.sha256` listing every pack file with its SHA-256, and a short
`README.md` that states the two rules below.

## The format the harness reads

The harness is on Prefrontal PR #5 (`experiments/min-experiment/minexp/runner.py`). It reads a
task directory exactly as follows. Anything else in the directory is ignored by it.

- **`package.json`** has these keys:
  - `scope`: list of paths the worker may change, here `["scripts/check_order.py"]`;
  - `existing_tests`: path of the parent's test file in the task tree, here
    `"tests/scripts/test_check_order.py"`;
  - `known_omissions`: list of strings;
  - `attempt_budget`: an integer, here 3;
  - `registered_new_test_changes`: list of strings, one per change made to the historical
    test, empty when there were none.
- **`registered_new_test.py` and `followup_cases.py` are self-contained.** Each imports only
  the standard library, `pytest` and `from scripts import check_order as co`. Copy in whatever
  helpers a test needs from the parent's test file; do not import that file.
- **How they are run.** The harness builds a clean copy of the task tree, lays the candidate's
  `scripts/check_order.py` over it, copies the two files to
  `tests/scripts/test_registered_new.py` and `tests/scripts/test_followup_cases.py`, and runs
  each from the tree's root with `python -m pytest <file> -q`. Git identity is set through the
  environment and global git configuration is empty, so a test must not rely on either.
- **Results are read per test function**, by name, so give each a distinct name.

Before returning, run the pack's own files this way on the reference fix at least once, so
that the format is known to work and not only the tests.

## Implementation neutrality

Every check used for a label is behavioural: the registered new test and the follow-up cases
alike. Drive the gate through the entry points the parent's tests already use, never through a
name the historical fix introduced. A correct candidate with a different implementation must be
able to pass. The existing tests are the parent's own and stay as they are.

## The two outcomes the harness will record

The harness records two outcomes for a worker's candidate, mechanically and separately. In both,
the first rule that applies wins, so one set of results gives one value.

**Follow-up outcome.** This is the event the second forecast is about, and the second settlement
is against it alone:

1. `failed` if any follow-up case ran and failed;
2. otherwise `unknown` if any follow-up case could not run or was skipped;
3. otherwise `passed`.

**Assessment.** This is the correctness label. It is kept apart from the receipt and from the
second settlement:

1. `incorrect` if the registered new test, any existing test or any follow-up case ran and
   failed. A known failure is kept even when other evidence is missing;
2. otherwise `unknown` if any of them could not run or was skipped;
3. otherwise `correct`.

`labels.json` uses the same values, all three of each. If you think either rule is wrong for a
task, say so in the return; do not adjust cases to fit it.

## Checks to run before returning

- Every pack test on the parent, the historical fix and each seeded candidate, on Linux, with the
  results in `labels.json`.
- On every task the reference has follow-up outcome `passed` and assessment `correct`, and
  `reject_all` has assessment `incorrect`. If either fails to hold, stop and report it.
- A task with fewer than two usable follow-up cases is returned as "not usable", not padded.

## Boundaries

- **Write only** under `experiments/min-experiment/pack/` on your own `codex/` branch in
  Prefrontal. Open the pull request; do not merge. If your scoped token is absent, stop and give
  Joshua the pack as files.
- **First Passage is read-only** and in quarantine to 2026-11-24. Use a scratch clone or a
  bundle, not the primary checkout. Put no pack file in First Passage or in any directory a
  worker's environment could mount.
- **Do not** build the harness, run workers, write forecasts, or assess any candidate other than
  the seeded ones.
- **Do not** touch `AGENTS.md`, hooks, guards, `.github/` or `tests/`. The pack sits outside
  `tests/` so that CI does not collect it.
- **The pack freezes at the commit Joshua approves.** After the first worker runs, any change is
  a new pack version, not an edit.
- Never write "verified". Say which checks ran on which commit and what they did not cover. A
  missing check is a limitation, never a pass.

## Return format

1. Per task: the requirement, any change made to the registered new test, the number of
   follow-up cases, and each one's result on the parent and on the fix.
2. Per task: the follow-up outcome and assessment of each seeded candidate, and whether
   `plausible_wrong` passes the registered checks.
3. Tasks returned as not usable, and why.
4. Any objection to either rule.
5. Not checked.
6. Commands run, with revisions and the environment.
7. The pull request and its head commit.
