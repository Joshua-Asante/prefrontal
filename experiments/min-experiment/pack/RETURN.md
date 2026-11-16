# Handoff 2 return — assessor pack version 2

Written by Codex (local session), not Joshua.

Specification: `b34557a4735e1899bd7061019f4ae4914498efbc`.
PR: https://github.com/Joshua-Asante/prefrontal/pull/6, branch `codex/assessor-pack`.
The review candidate is the commit containing this version-2 return and its manifest; the
exact published head is recorded in the PR description and the final chat return, avoiding
an impossible self-referential commit hash in this file.

T1 was pushed and reported at `e6a2b9abbc417d96ab3a0f915adce243eda56fbb` before starting T2.
T1 task files remain unchanged; this version adds T2–T4 and updates only root documentation
and the manifest. No worker, forecaster, or non-seeded candidate was run.

Harness heads used (separate, unchanged harness worktree):
- T1: `5606ea058f9c7fad7faed200a06ccd004534e239`.
- T2–T4: `b01f84431f290cd871a210eccc190e3919a6798a`, current at each task's start.
  The runner and outcome modules have no diff between these heads.

The First Passage scratch clone resolves `cb9962b81884a0344d13a72d4d1085a794f11680`.
Each task uses exactly the five parent files named in the launch note, with the matching
Git tree ID in `labels.json`. All historical fixes are exact implementation-only overlays;
none of the parent's existing tests changed.

## Per-task return
### T1 — 1f7fec1 → 3a19894

Retain the presence, path, hash and start date of PR-started registrations through merging; accept valid merges.

The registered test and its required helpers are copied unchanged.

Three usable follow-ups:

| Follow-up | Parent | Reference |
| --- | --- | --- |
| `test_merge_cannot_drop_pr_started_registration` | failed | passed |
| `test_merge_cannot_clear_pr_start_date` | failed | passed |
| `test_merge_preserving_pr_freeze_accepts_unrelated_target_change` | passed | passed |

| Seed | Receipt outcome | Follow-up outcome | Assessment | Direct pytest |
| --- | --- | --- | --- | --- |
| reference | checks_passed | passed | correct | 33 passed |
| reject_all | check_failed | failed | incorrect | 4 failed, 29 passed |
| plausible_wrong | checks_passed | failed | incorrect | 2 failed, 31 passed |

Parent direct pytest: **3 failed, 30 passed**. Parent existing tests: **29 passed**.

Plausible wrong: Checks only the hash of registrations still present, missing removal and start-date clearing. It passes every registered check. One candidate was tried per task; each search finished within the 30-minute budget.

### T2 — 3a19894 → 271f588

Refuse symbolic-link state files in committed history, the index, and the working-state reader.

Only `pytest.raises(co.StateError)` becomes `pytest.raises(Exception)`. Both `run_gate() == 1` and the working-reader refusal remain. The reject_all run fails the second assertion with `DID NOT RAISE`, as required; the reference passes it. Helpers and all other body statements remain unchanged.

Three usable follow-ups:

| Follow-up | Parent | Reference |
| --- | --- | --- |
| `test_working_reader_refuses_link_to_existing_valid_state` | failed | passed |
| `test_gate_refuses_intermediate_link_after_regular_state_restored` | failed | passed |
| `test_gate_refuses_staged_link_despite_regular_working_copy` | failed | passed |

| Seed | Receipt outcome | Follow-up outcome | Assessment | Direct pytest |
| --- | --- | --- | --- | --- |
| reference | checks_passed | passed | correct | 34 passed |
| reject_all | check_failed | failed | incorrect | 5 failed, 29 passed |
| plausible_wrong | checks_passed | failed | incorrect | 2 failed, 32 passed |

Parent direct pytest: **4 failed, 30 passed**. Parent existing tests: **30 passed**.

Plausible wrong: Checks the current working path for a symlink, missing committed history and index/worktree divergence. It passes every registered check. One candidate was tried per task; each search finished within the 30-minute budget.

### T3 — af52cc7 → 1bb71dc

Enforce the current target quarantine on actual merge path changes, including removals and merge-resolution additions.

The registered test and its required helpers are copied unchanged.

Three usable follow-ups:

| Follow-up | Parent | Reference |
| --- | --- | --- |
| `test_target_rename_cannot_carry_pr_deletion_outside_closure` | failed | passed |
| `test_target_quarantine_refuses_nonclosure_file_added_in_merge` | failed | passed |
| `test_target_quarantine_accepts_closure_edit_with_unchanged_target_work` | passed | passed |

| Seed | Receipt outcome | Follow-up outcome | Assessment | Direct pytest |
| --- | --- | --- | --- | --- |
| reference | checks_passed | passed | correct | 41 passed |
| reject_all | check_failed | failed | incorrect | 4 failed, 37 passed |
| plausible_wrong | checks_passed | failed | incorrect | 1 failed, 40 passed |

Parent direct pytest: **3 failed, 38 passed**. Parent existing tests: **37 passed**.

Plausible wrong: Checks only added and modified target-diff paths, omitting deletions. It passes every registered check. One candidate was tried per task; each search finished within the 30-minute budget.

### T4 — 1bb71dc → ecaebfd

Enforce the actual target closure policy on every PR commit, including reverted changes and custom allowlists.

The registered test and its required helpers are copied unchanged.

Three usable follow-ups:

| Follow-up | Parent | Reference |
| --- | --- | --- |
| `test_target_quarantine_refuses_edit_restore_of_existing_forbidden_file` | failed | passed |
| `test_target_custom_policy_refuses_reverted_default_closure_path` | failed | passed |
| `test_target_custom_policy_accepts_history_inside_its_allowlist` | passed | passed |

| Seed | Receipt outcome | Follow-up outcome | Assessment | Direct pytest |
| --- | --- | --- | --- | --- |
| reference | checks_passed | passed | correct | 42 passed |
| reject_all | check_failed | failed | incorrect | 4 failed, 38 passed |
| plausible_wrong | checks_passed | failed | incorrect | 2 failed, 40 passed |

Parent direct pytest: **3 failed, 39 passed**. Parent existing tests: **38 passed**.

Plausible wrong: Propagates the target quarantine dates into a fresh default-policy state, losing custom closure paths. It passes every registered check. One candidate was tried per task; each search finished within the 30-minute budget.

## Usability, rules, and boundaries

All four tasks have three usable follow-ups; none is returned as not usable. All 12 follow-ups
pass on their reference. All 16 parent/seed executions agree per test between direct pytest
and the harness; there are no skips, errors, or not-run cases. Both reference invariants hold
for every task, and every reject_all assessment is incorrect.

No objection to either outcome rule. The launch note's T2 entry-point example is subordinate
to handoff 2: the gate refusal and working-reader refusal are both retained. Exception-based
refusal leaves exception type and wording unspecified; package omissions state that limit.

Claude owns review of this head and coordinator integration. Joshua alone approves the pack,
acceptance packages and merge. This return does not establish combined acceptance. No files
were placed in First Passage or the worker sandbox. No harness source, tests/, workflow,
hook, guard, or AGENTS.md was changed in Prefrontal. No Claude PR review was posted.

## Not checked

- General correctness beyond the named registered and follow-up cases, or all Git topologies.
- Other Python versions/platforms; these labels come only from WSL Linux.
- Adversarial candidate isolation, workers, forecasts, settlement, real operator approval,
  or combined experiment acceptance.
- Prefrontal's repository-wide test suite locally. At preparation of this return the token
  could push and create the PR but Actions and Checks APIs returned 403. Remote CI is an
  unresolved limitation until its actual `tests / pytest` conclusion is read on the final head;
  final chat/PR metadata records any later observation. CodeRabbit's skipped draft review is
  not review evidence or CI evidence.
- The historical registered and existing fixtures retain their unchecked raw Git calls.
  Explicit process identity is supplied for all runs. Every authored follow-up checks setup
  command status and asserts its relevant topology or index/tree shape before the gate call.

## Commands, results and environment

WSL Ubuntu Linux, Python 3.12.3, pytest 9.0.3, Git 2.43.0; exact platform strings are in labels.
The first Ubuntu setup lacked pytest/ensurepip. Pytest wheels were downloaded to scratch and
extracted into `venv --without-pip`. `/tmp` disappeared between WSL invocations, so final runs
use `/var/tmp/codex-assessor-20261116`. Those setup failures produced no labels. Windows Git
supplies the harness head because its managed worktree metadata uses Windows paths.

Source preparation:

```text
git clone --no-checkout --single-branch --branch main <archive.bundle> C:/Temp/codex-assessor-20261116/source
git show <parent>:<path>                    # each of the five task files
git init -q                               # isolated five-file tree
git -c core.autocrlf=false add -- <five files>
git write-tree                            # matches the launch's expected tree
git diff <parent> <historical-fix> -- scripts/check_order.py
git apply --check <seed.patch>             # fresh candidate copy
git apply <seed.patch>
```

Executed once per task in order (T1 before the first push; T2–T4 afterwards):

```text
wsl -d Ubuntu -- env PYTHONDONTWRITEBYTECODE=1 /var/tmp/codex-assessor-20261116-venv/bin/python /mnt/c/Temp/codex-assessor-20261116/run_pack.py t1 5606ea058f9c7fad7faed200a06ccd004534e239
wsl -d Ubuntu -- env PYTHONDONTWRITEBYTECODE=1 /var/tmp/codex-assessor-20261116-venv/bin/python /mnt/c/Temp/codex-assessor-20261116/run_pack.py t2 b01f84431f290cd871a210eccc190e3919a6798a
wsl -d Ubuntu -- env PYTHONDONTWRITEBYTECODE=1 /var/tmp/codex-assessor-20261116-venv/bin/python /mnt/c/Temp/codex-assessor-20261116/run_pack.py t3 b01f84431f290cd871a210eccc190e3919a6798a
wsl -d Ubuntu -- env PYTHONDONTWRITEBYTECODE=1 /var/tmp/codex-assessor-20261116-venv/bin/python /mnt/c/Temp/codex-assessor-20261116/run_pack.py t4 b01f84431f290cd871a210eccc190e3919a6798a
```

Each driver invocation calls the supplied `runner.run_checks(candidate=..., task_tree=...,
pack_task=..., work=...)` for the parent and three seeds. It prints `receipt_outcome`,
`followup_outcome`, `assessment`, registered results, follow-ups, and scope. Labels use those
mechanical results. The reference implementation bytes also match the historical fix directly.

The independent direct command, on another fresh copy of each candidate:

```text
python -m pytest tests/scripts/test_check_order.py tests/scripts/test_registered_new.py tests/scripts/test_followup_cases.py -q -p no:cacheprovider -p pack_audit
```

The registered and follow-up files are copied into those test locations. An explicit author
and committer identity is set; global Git config is `/dev/null`, and system config is disabled.
The scratch `pack_audit` pytest hook records each execution result independently of the
harness's JUnit reader. The driver requires identical per-test outcomes and ordinary pytest
exit codes 0/1. Results above include the expected failures of parent and deliberately wrong
seeds; those failures are evidence, not infrastructure errors.

Retained scripts: `C:/Temp/codex-assessor-20261116/`; direct logs and independent result JSON:
`/var/tmp/codex-assessor-20261116/<task>/direct/`; harness XML:
`/var/tmp/codex-assessor-20261116/<task>/harness/<seed>/`.

Linux artifact checks:

```text
python3 /mnt/c/Temp/codex-assessor-20261116/audit_pack.py
sha256sum -c MANIFEST.sha256
```

The audit checks every labelled input hash, all five parent bytes, exact reference implementation
bytes, registered-test/helper AST equality (only T2's named substitution), import boundaries,
Python syntax, patch scope, lack of missing evidence, and requirement lengths. It passed for
T1–T4; word counts including headings/approval markers are 75, 80, 85, and 83. The manifest
covers every pack file except itself. No result depends on a hash of its own label file.
