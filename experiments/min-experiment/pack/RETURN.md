# Handoff 3 return — assessor pack version 4

Written by Codex (local session), not Joshua.

## Version 4: T2 on the accepted T1 implementation

Branch: `codex/t2-pack-v4`. The PR and exact candidate head are recorded in the chat return and
PR description; this file cannot name its own containing commit. Base and harness:
`5635013b3eeef0209542bf8b86f862dd902cc57b`. Joshua confirmed in this chat that T2 has had no
worker submission and must remain on hold. Pack approval and merging remain Joshua's.

**Parent construction.** In the First Passage scratch clone at
`cb9962b81884a0344d13a72d4d1085a794f11680`, fetched sandbox `worker/t1-a2` and resolved it to
`55d12d3e7979a0ef210e45c9cc7d711009b76032`. Used a separate index with `git read-tree --empty`,
`git update-index --add --cacheinfo 100644 <blob> <path>`, and `git write-tree`, taking the four
support files from `3a19894` and only `scripts/check_order.py` from the worker. Result:
`58962f893c3e5fac932776cfed1ebbb592cdfae7`, exactly the handoff's tree. The sandbox's `task/t2`
branch was not published when checked. The scratch fetch printed missing-object diagnostics
from archived history but exited 0; every required source blob was read and matched its pin.
Unrelated archived objects were not repaired or audited.

**Reference construction.** Historical fix `271f588` is the source of T2 behaviour, not an exact
file overlay. Its state reader, range error handling and working reader were carried onto the
accepted worker's file. `check_freeze`, `check_transition` and `_merged_sides` retain the worker's
function text. The new parent's side-read error path also records an error instead of silently
continuing. The plausible-wrong patch is unchanged; reject-all still returns 1 unconditionally.
No new plausible-wrong search was needed.

| Candidate | Receipt | Follow-ups | Assessment | Independent direct pytest |
| --- | --- | --- | --- | --- |
| parent | check_failed | failed | incorrect | 4 failed, 30 passed |
| reference | checks_passed | passed | correct | 34 passed |
| plausible_wrong | checks_passed | failed | incorrect | 2 failed, 32 passed |
| reject_all | check_failed | failed | incorrect | 5 failed, 29 passed |

All direct per-test results match the harness. No skips or unavailable checks occurred. The
parent's registered and follow-up result maps equal the old parent's maps exactly. Reject-all
fails `test_symlinked_state_file_is_rejected` at its second assertion with `DID NOT RAISE`.
Environment: WSL Linux 6.6.87.2, Python 3.12.3, pytest 9.0.3, Git 2.43.0.

**Reference review finding.** Read `t2/requirement.md`, both immutable check files, the complete
reference implementation, the worker-to-historical-parent diff, and every `_state_at` caller.
A mechanical rebase silently accepted a local merge whose `MERGE_HEAD` state was a symlink but
whose staged result was regular: it caught the read error and continued on the assumption that
`check_range` would report it. Local merges have no `tip`, so that range check does not run.
This violates the existing requirement to refuse symbolic links in inspected committed states.
The final reference records the error for every unreadable merged side. T1's registration-freeze
logic stays unchanged. The temporary probe below produced 1 failed / 1 passed on both the parent
and mechanical rebase, then 2 passed on the final reference. It is an unregistered diagnostic;
it changes neither the registered checks, the follow-ups, nor the table's mechanical labels.

Related reads: current/base and target states report read errors; commit/parent states report
through `check_range`; PR and local merge sides now report directly; the working reader rejects
both dangling and existing-target symlinks. The registered check and follow-ups exercise current,
intermediate, staged and working states. The added diagnostic covers the local merge gap and a
valid nearby merge. No other discrepancy was found in that bounded read; this is not proof of
general correctness. Four T1 pack cases and Gate Canary scenarios A–D also pass on the reference.

**Commands and evidence.** The checks below used exported Git-index bytes from this version-4
candidate and the pinned harness, before committing the documentation and labels. Label input
hashes bind the exact tested package, requirement, tests and patches; the final artifact audit
compares those hashes with the committed bytes.

```text
python -m pytest tests/scripts/test_check_order.py -q -p no:cacheprovider
# parent: 30 passed
runner.run_checks(candidate=<parent or seed>, task_tree=<five-file parent>, pack_task=<t2>, work=<fresh directory>)
# four runs; per-test results and environments in t2/labels.json
python -m pytest tests/scripts/test_check_order.py tests/scripts/test_registered_new.py tests/scripts/test_followup_cases.py -q -p no:cacheprovider -p pack_audit
# four fresh direct copies; independent pytest hook, exact per-test agreement, counts above
git apply --check <seed.patch>
# all three final patches apply to the new parent; scripts/check_order.py only
python -m pytest tests/scripts/test_t1_registered_new.py tests/scripts/test_t1_followup_cases.py -q -p no:cacheprovider
# reference with unchanged T1 pack tests copied under these names: 4 passed
python -m pytest <test_local_merge_probe.py> -q -p no:cacheprovider --tb=short
# reference: 2 passed; probe source below
python <gate-canary-driver.py> <reference-tree> <scenario-repository> <event.json>
# scripts from experiments/gate-canary/RESULTS.md @ 5635013; scenarios A–D: rc=0 each
```

Retained driver: `C:/Temp/codex-t2-handoff3-review-20261118/run_v4.py`; Linux pytest logs and
harness XML: `/var/tmp/codex-t2-pack-v4-3po4lwc4/`. `review-results.json`, `extra-results.json`,
`source.json` and the mechanical-rebase failure log remain beside the driver. The direct runner
pins Git identity and disables global/system Git configuration. `pack_audit` records pytest
reports independently of the harness's JUnit reader.

**Not checked here:** Claude's Python 3.13.18 / pytest 9.2.0 combination; native Windows symlink
execution; live worker behaviour or forecasts; general correctness outside these cases; and
T3/T4 rebasing. CI and Claude's review must be assessed on the published head. T1/T3/T4 pack
files, the T2 requirement, registered test and follow-ups remain byte-identical to the base.
No worker, forecaster, approval, merge, or change to a primary First Passage checkout occurred.

<details>
<summary>Unregistered local-merge diagnostic (save as test_local_merge_probe.py)</summary>

Run from the root of an exported candidate with `python -m pytest <saved-file> -q`. The two
cases use real Git commits and MERGE_HEAD, asserting the index and committed file modes.

```python
import json
import subprocess
from pathlib import Path

import pytest
from scripts import check_order as co

STATE = 'docs/framework/order-state.json'
EMPTY = {'version':1,'mode':'witness','step':'aim','contract':None,'quarantine':None,'registrations':[]}

@pytest.mark.parametrize('link,want', [(True,1),(False,0)], ids=['symlink-side','regular-side'])
def test_local_merge_checks_side_state(tmp_path, monkeypatch, link, want):
    def git(*args):
        return subprocess.run(['git','-c','user.name=probe','-c','user.email=probe@example.invalid',*args],cwd=tmp_path,check=True,capture_output=True,text=True).stdout.strip()
    git('init','-q','-b','main')
    state=tmp_path/STATE; state.parent.mkdir(parents=True)
    state.write_text(json.dumps(EMPTY))
    git('add','-A'); git('commit','-qm','base')
    git('checkout','-qb','pr')
    if link:
        state.unlink(); state.symlink_to(json.dumps(EMPTY,separators=(',',':')))
        assert state.is_symlink() and not state.exists()
    else:
        (tmp_path/'pr.txt').write_text('unrelated side change\n')
    git('add','-A'); git('commit','-qm','side change')
    tip=git('rev-parse','HEAD')
    git('checkout','-q','main')
    (tmp_path/'main.txt').write_text('unrelated target change\n')
    git('add','-A'); git('commit','-qm','target change')
    git('merge','--no-ff','--no-commit','pr')
    assert git('rev-parse','MERGE_HEAD')==tip
    if state.is_symlink(): state.unlink()
    state.write_text(json.dumps(EMPTY)); git('add','--',STATE)
    assert git('ls-files','-s','--',STATE).startswith('100644 ')
    assert git('ls-tree','HEAD','--',STATE).startswith('100644 ')
    assert git('ls-tree',tip,'--',STATE).startswith('120000 ' if link else '100644 ')
    monkeypatch.setattr(co,'REPO_ROOT',tmp_path)
    for key in ('GITHUB_EVENT_NAME','GITHUB_EVENT_PATH','GITHUB_BASE_REF'):
        monkeypatch.delenv(key,raising=False)
    monkeypatch.setenv('ORDER_TODAY','2026-12-05')
    assert co.run_gate()==want
```

</details>

---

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
