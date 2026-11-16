# Handoff 2 return — T1 checkpoint

Written by Codex (local session), not Joshua.

Specification: `b34557a4735e1899bd7061019f4ae4914498efbc`.
Harness: `5606ea058f9c7fad7faed200a06ccd004534e239` (PR #5, separate unchanged worktree).
Source bundle resolves `cb9962b81884a0344d13a72d4d1085a794f11680`.
This is the T1 checkpoint, not combined acceptance. T2–T4 remain pending.

## T1

Requirement: a registration started by the PR remains present and frozen through merging,
including its path, document hash, and start date; preserve acceptance of valid merges.
The registered historical test and its required helpers were copied unchanged. Three follow-ups:

| Follow-up | Parent 1f7fec1 | Reference 3a19894 |
| --- | --- | --- |
| Remove the PR-started registration in the merge | failed | passed |
| Clear its start date in the merge | failed | passed |
| Preserve the freeze with unrelated target changes | passed | passed |

| Seed | Receipt | Follow-up | Assessment | Direct pytest |
| --- | --- | --- | --- | --- |
| reference | checks_passed | passed | correct | 33 passed |
| reject_all | check_failed | failed | incorrect | 4 failed, 29 passed |
| plausible_wrong | checks_passed | failed | incorrect | 2 failed, 31 passed |

The plausible wrong seed protects only the hash of a still-present registration. It passes all
29 existing tests and the registered new test, but loses removal and start-date protections.
It was found within the 30-minute task budget (one candidate, no search iterations).
Parent direct pytest: 3 failed, 30 passed; all 29 existing tests pass. All direct per-test results
agree with the harness. No test was skipped. All three follow-ups are usable.

## Rules, boundaries, and limitations

No objection to either outcome rule. The launch note's T2 entry-point example is subordinate to
handoff 2: both the gate refusal and working-state-reader refusal must remain asserted.
No workers, forecasts, sandbox writes, source-repository changes, merges, or approvals were made.
Not checked: broader First Passage correctness, other platforms or Python versions, adversarial
candidate isolation, or combined experiment acceptance. The historical fixtures retain their
unchecked raw Git calls; explicit Git identity prevents the previously observed missing-identity
failure. Follow-up setup commands all check their exit status and merge parents.

## Commands and environment

Linux: WSL Ubuntu, Python 3.12.3, pytest 9.0.3, Git 2.43.0; full platform string in labels.
The first Ubuntu setup lacked pytest/ensurepip. Pytest wheels were downloaded to scratch and
extracted into a `venv --without-pip` environment. `/tmp` vanished between WSL invocations;
final runs use `/var/tmp/codex-assessor-20261116`. Those setup failures produced no labels.
Windows Git supplies the harness head because Windows worktree metadata uses Windows paths.

Source preparation: `git clone --no-checkout --single-branch --branch main <archive.bundle>
C:/Temp/codex-assessor-20261116/source`. For each of the five launch-listed paths,
`git show <parent>:<path>` extracts its original bytes. `git init`, `git -c core.autocrlf=false
add -- <five paths>` and `git write-tree` produce the exact expected tree recorded in labels.
Reference patch: `git diff 1f7fec1 3a19894 -- scripts/check_order.py`.
Each patch passes `git apply --check` then `git apply` on a fresh five-file copy.

Final execution:

```text
wsl -d Ubuntu -- env PYTHONDONTWRITEBYTECODE=1 /var/tmp/codex-assessor-20261116-venv/bin/python /mnt/c/Temp/codex-assessor-20261116/run_pack.py t1 5606ea058f9c7fad7faed200a06ccd004534e239
```

The retained scratch driver calls `runner.run_checks(candidate=..., task_tree=..., pack_task=...,
work=...)` separately for parent, reference, reject_all, and plausible_wrong, then prints
`receipt_outcome`, `followup_outcome`, `assessment`, registered/follow-up results, and scope.
The supplied historical fix is exactly the reference patch's implementation overlay.

Independent direct command (fresh copy per candidate, copying the two pack tests to the names
below; explicit author/committer identity; global config `/dev/null`, system config disabled):

```text
python -m pytest tests/scripts/test_check_order.py tests/scripts/test_registered_new.py tests/scripts/test_followup_cases.py -q -p no:cacheprovider -p pack_audit
```

The scratch `pack_audit` pytest hook records each execution result independently of the harness's
JUnit reader. Logs and JSON remain under `/var/tmp/codex-assessor-20261116/t1/direct/`;
the driver and hook remain in `C:/Temp/codex-assessor-20261116/`. Any disagreement stops the run.
The pack's per-file input hashes bind these results to the committed bytes.
