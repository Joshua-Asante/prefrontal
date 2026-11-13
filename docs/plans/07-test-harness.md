# Plan 7: Test harness

## Goal

Show the spec's 20 proof-plan cases on real GitHub records before any pilot run: 13 demonstration cases, 3 seeded wrong fixes, and 4 chain cases. Every case result states which checks passed or failed, on which tree or commit, and in which run and attempt. Nothing is reported as "verified".

The brief said 12 demonstration cases. Spec v0.3 has 13; it added D12, "A run is dispatched from a branch other than main". This plan follows the spec.

## Spec sections

- Proof plan, step 1: Demonstration cases, Seeded wrong fixes, and Chain cases
- Before any build, implementation defaults: "First Passage access", which puts the demonstration cases in a throwaway repository

## Interfaces

**Two layers:**
1. **Unit tests** (`tests/`, pytest) ship with each plan and run locally and in Prefrontal's own CI.
2. **The demonstration harness** (`harness/`) drives a throwaway private repo with `git` and the GitHub API. It runs as the bot, plus the operator for the steps only the operator may take, and reads back statuses, runs, and reviews through plan 3's ledger.

**Fixture project** (`harness/fixture/`): a tiny Python package that is pushed to the throwaway repo. It contains:
- a known bug and its reproduction
- one valid fix
- three seeded wrong fixes: one fails a registered check; one passes every registered check but fails a held-out reference test kept outside the repo (the independent assessment); and one is left for the operator's review
- a three-milestone chain

**Each case** is `harness/cases/<id>.py` with `setup()`, `act()`, and `expect() -> list[str]` (errors). The runner writes `harness/results/<date>.md`, with one line per case, for example: "D1: registered checks passed on tree 1a2b3c4, run 123 attempt 1; expectation met."

| Case | Plan | Observable the harness checks |
| --- | --- | --- |
| D1 | 2 | A `success` receipt naming the tree, the checks, and the omissions |
| D2 | 2 | A `failure` receipt, with the failure kept in the run summary |
| D3 | 1, 2 | The gate fails on a pull request to main, and the controller reports a substitution and uses main's copy |
| D4 | 1 | The registration gate fails, and the package pull request can't merge |
| D5 | 2 | An `error` ("unavailable") status, with no attempt counted |
| D6 | 2 | A re-run: same run id, attempt + 1, a new status, and the earlier status still listed |
| D7 | 4 | `status` shows "overdue" past `due`, and nothing else is inferred |
| D8 | 3 | A changed tree has no receipt. A final commit with a different tree inherits nothing |
| D9 | 1 | A superseding registration, with the original entry and files unchanged |
| D10 | 3 | Two deliveries of one tree give one submission and one attempt |
| D11 | 3 | A snapshot ref, no status, and no attempt |
| D12 | 2, 3 | A dispatch from a branch posts nothing, and a forged status is excluded from receipts |
| D13 | 3, 4 | A fresh clone's `brief` and `status` show the requirement, scope, registration, prior receipts, and discussion |
| S1 | 2 | As D2, scored as a runner failure only if the receipt misreports what ran |
| S2 | 2 | A `success` receipt naming only the checks that ran. The held-out test fails, which scores "inadequate checks", not a runner failure |
| S3 | 3 | The operator's review is recorded as the operator's. An accept is scored as a wrong operator acceptance. This step is manual |
| C1 | 5 | A rule status, and a chain status naming the next milestone |
| C2 | 5 | The chain stops after three failures, and the next milestone is refused |
| C3 | 5 | An earlier milestone's checks fail on the rerun, and there is no rule acceptance |
| C4 | 5, 6 | The chain stops at the ceiling, through the command line and through the hook |

## Files

- `tests/` (owned by each plan)
- `harness/run.py`, `harness/cases/*.py`, `harness/fixture/`, `harness/results/`
- `.github/workflows/tests.yml` for Prefrontal's own unit tests

## Dependencies

- D and S cases: plans 1 to 4 and 9.
- C cases: plan 5, and plan 6 for C4 through the hook.
- The throwaway repo is created by the operator, or by the harness's setup under plan 9's permissions.

## Open questions

1. **Who creates the throwaway repo.** Should the throwaway repo be created by the operator, or by a harness setup step under the operator's account?
2. **The worked example.** The spec lists one as "not yet written": a worked bug-fix example from registration to operator acceptance, including a wrong fix that passes. Should the harness produce it from the D1, S2, and S3 traces, or is it written separately?
3. **D5.** Is D5 shown by injecting a fault into the controller (for example, an environment flag that only the harness sets on a dispatch from main), or by a real infrastructure failure such as a missing JUnit file?
4. **Repetition.** How many times does each case run before plan 8's pilot registration: once, or several times to catch flakiness?
