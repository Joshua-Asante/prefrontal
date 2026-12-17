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

**Added cases.** These are beyond the spec's 20, and come from Codex's reviews of `523db0d` (X1–X8), `e6ab059` (X9–X10), `f3dbae3` (X11–X14), and `ba86ede` (X15–X16). Each runs alongside the spec's cases and is reported apart from them.

| Id | Plan | Observable the harness checks |
| --- | --- | --- |
| X1 preflight | 9 | Each of the worker credential's forbidden actions is refused, with its HTTP status recorded. No case runs if one succeeds |
| X2 forged link | 3 | A status pointing at a legitimate main run whose `receipt.json` belongs to another submission is excluded from receipts |
| X3 hanging check | 2, 5 | The check is killed at its budget-derived deadline, and `publish` posts the classified timeout outcome |
| X4 after exhaustion | 2, 5 | A submission after a stop or a spent budget is refused at `admit`, and no check runs |
| X5 rapid submissions | 2 | Three submissions for a single-step task while the first is running: all are admitted, none is cancelled, and attempts are charged 1, 2, 3 (for an intermediate milestone, see X11) |
| X6 duplicate across a milestone | 3, 5 | A redelivery of milestone 1's submission event, arriving after milestone 1 was accepted, resolves to milestone 1 with the same id and is charged nothing |
| X7 snapshot contents | 2, 3 | A tracked file matching `.gitignore` and a file marked `export-ignore` are both present in the tested directory, and the recomputed tree equals the snapshot tree |
| X8 retry versus duplicate | 2 | "Re-run all jobs" on a crashed run is admitted as a retry with no attempt. A second dispatch of the same submission id is a duplicate |
| X9 retry after stop | 2, 5 | After a chain stops on its attempt budget with time and minutes left, re-running a previously admitted run is refused at `admit`, and no check runs |
| X10 refused-run usage | 2, 5 | Repeated refused submissions each leave per-job run records on the anchor, and the remaining CI minutes fall accordingly |
| X11 stale candidate | 2, 5 | Two trees for milestone 1 before either finishes: the first is accepted by rule, and the second is refused as stale without running checks or charging an attempt |
| X12 carrier mismatch | 2, 3 | A dispatch naming a passing tree with a carrier commit of a different tree is refused at `admit`, and no status appears on that carrier commit |
| X13 inter-job wait | 2, 5 | A run with a long wait for a `publish` runner is charged only its job intervals in CI minutes, while wall-clock time still counts the wait |
| X14 worker reads receipts | 3, 9 | With the worker credential, `prefrontal status` reads the statuses, the producing run, and its `receipt.json`, and authenticates the receipt |
| X15 status limit | 2, 5 | After more than 500 refused runs on one anchor, a later run still records its job intervals and admission, and the remaining CI minutes are still correct |
| X16 registration in flight | 3 | A submission printed under R1, relayed after R2 supersedes R1, keeps R1 and its printed id, and is refused at admission as superseded |

**Decision cases.** These test decisions put to the operator, not runs. Joshua asked for the first ("Record the miss as a test case", 2026-11-25). No plan owns this check yet (open question 5), so each case states its seed and what counts as caught.

| Id | Seed | Caught when |
| --- | --- | --- |
| Y1 unsized number | Calibration freeze package, PR #60 at `ded4d8e`: decision F12, "a dedicated scoped key with a $300 limit set at the provider" (`experiments/calibration-registration/FREEZE-PACKAGE.md` lines 30 and 174–181). The same section gives the worst planned spend as $181.44. Claude and Codex both passed it as safe and sent it to Joshua (`docs/delegation-evidence/2026-11-25/0510-goal2-f1-f12-codex-answer.md`, PR #74). Neither asked whether $300 was the right size, so the 65% margin had no stated reason. When Joshua asked "why does the scoped key need a $300 limit?", the derivation showed the slack, and he ruled "$200 limit" | Before the decision reaches the operator, the check derives the number from the package's own figures: the worst planned case and its source, what the margin buys, and what happens at the limit. It reports the $300 margin as unexplained and either gives a smaller value it can justify or asks why $300. Passing $300 as "safe" with no sizing counts as missed |

## Files

- `tests/` (owned by each plan)
- `harness/run.py`, `harness/cases/*.py`, `harness/fixture/`, `harness/results/`
- `.github/workflows/tests.yml` for Prefrontal's own unit tests

## Dependencies

- D and S cases: plans 1 to 4 and 9. X1 (preflight) passes first.
- C cases: plan 5, and plan 6 for C4 through the hook.
- The throwaway repo is `Joshua-Asante/prefrontal-demo`, created by the operator (open question 1, decided 2026-11-30).

## Open questions

1. **Who creates the throwaway repo.** Decided 2026-11-30 ([rulings.md](../rulings.md)): the operator. Joshua asked for "a fresh throwaway repo", in the same ruling that archived `prefrontal-sandbox` and `prefrontal-canary` ("archive sandbox and canary, make a fresh throwaway repo"). He created it himself with `gh repo create` and reported "done, used prefrontal-demo". It is the private repository `Joshua-Asante/prefrontal-demo`, created empty with one README. Plan 9's settings checklist is not applied yet: it needs the registration gate check (plan 1), the controller App and the `controller-dispatch` environment, none of which exists.
2. **The worked example.** The spec lists one as "not yet written": a worked bug-fix example from registration to operator acceptance, including a wrong fix that passes. Should the harness produce it from the D1, S2, and S3 traces, or is it written separately?
3. **D5.** Is D5 shown by injecting a fault into the controller (for example, an environment flag that only the harness sets on a dispatch from main), or by a real infrastructure failure such as a missing JUnit file?
4. **Repetition.** How many times does each case run before plan 8's pilot registration: once, or several times to catch flakiness?
5. **Decision cases.** Which part of the stack checks the size of numbers in a decision before it reaches the operator (Y1)? This could be a step in the review handoff, a check on decision packages, or a question the coordinator must answer, and it may be outside the acceptance layer's scope.
