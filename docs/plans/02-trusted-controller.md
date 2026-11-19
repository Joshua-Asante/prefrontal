# Plan 2: Trusted controller

## Goal

Build a `workflow_dispatch` workflow on main that admits a submission under its frozen identity, checks out the exact snapshot tree, runs the registered checks at their registered hashes, compares scope, and publishes the receipt as CI's own record. It trusts nothing the worker says, and nothing outside the protected workflow file decides whether it runs.

## Amendment 2026-11-19: the controller App in its own repository

Joshua ruled that the controller lives in its own repository and posts receipts as a dedicated
GitHub App ([rulings.md](../rulings.md); setup and his words in
[docs/setup/controller-app.md](../setup/controller-app.md)). This section overrides the rest of
the plan where they differ. The rest has not yet been rewritten around it; that happens in the
controller handoff, after open questions 7 to 11 are decided.

- **Where it runs.** `prefrontal-controller.yml` lives on the main branch of the controller
  repository, which no agent can write to. The `admit` guard (`github.ref == 'refs/heads/main'`)
  now refers to that repository's main, and `github.sha` (the verifier version) is a commit in
  it.
- **Who posts.** `admit` and `publish` mint a short-lived installation token for the work
  repository from the App's key, with a pinned token action (for example
  `actions/create-github-app-token`, pinned by SHA). They post statuses with that token, not
  with `GITHUB_TOKEN`. The key is a secret of the controller repository only.
- **What `verify` holds.** Still no write permission anywhere. It needs to read the carrier
  commit's tree from the work repository. Whether it gets a read-only App token for that, or
  `admit` fetches the objects and hands them over as an artifact, is part of open question 9.
- **What it posts.** The same contexts as below, plus a check run per receipt, under open
  question 10.
- **What it closes.** A status from any other identity is not a receipt, so a worker that can
  push can no longer forge one by creating a status. Editing the controller needs write access
  to the controller repository, which no agent has.
- **What it does not close.** The residual risk below is unchanged. An agent acting as Joshua
  can still do anything he can.

## Spec sections

- Evidence and the receipt: the trust model, the receipt, and the three records
- Runner and environment requirements
- Lifecycle: checks pass, a check fails, the verifier crashes, verification is retried
- Before any build, implementation defaults: "Controller" and "Tested revision"

## Interfaces

**Workflow** `.github/workflows/prefrontal-controller.yml` (template in `reflection/workflows/`):
- `on: workflow_dispatch`, with the frozen submission identity as inputs (plan 3): `task`, `registration_hash`, `milestone`, `tree`, `carrier_commit`, `source`, `source_event`, `intake_at`, and `pr`. `run-name` includes the submission id.
- `concurrency: {group: prefrontal-${{ inputs.task }}, queue: max}`, with no `cancel-in-progress`. GitHub documents that `queue: max` holds up to 100 pending runs, cancels beyond that, and doesn't guarantee order. Correctness therefore never depends on order (see "Ordering and overflow").
- No workflow-level permissions. Each of the three jobs below declares its own.

**Three jobs.** Candidate code runs only in `verify`, which holds no write permission.

| Job | Permissions | Runs candidate code | What it does |
| --- | --- | --- | --- |
| `admit` | `contents: read`, `statuses: write` (plus `actions: read` under open question 1, option A) | No | `if: github.ref == 'refs/heads/main' && github.event_name == 'workflow_dispatch'`, written in the YAML. The bot can't edit the YAML, so a dispatch from any other branch runs no job and posts nothing (D12). It checks out trusted code at `github.sha`, which is a main commit by the guard; that commit is the verifier version. It reads the ledger and refuses before any execution (see below). It posts a `pending` status naming the submission id, and outputs the attempt number and `timeout_minutes` |
| `verify` | `contents: read` | Yes | `needs: admit`, `timeout-minutes: ${{ needs.admit.outputs.timeout_minutes }}`. It materializes the tree raw, overlays the protected files, runs the checks with per-check deadlines inside the remaining budget, and uploads the raw results as an artifact |
| `publish` | `contents: read`, `statuses: write` | No | `needs: [admit, verify]`, `if: always() && needs.admit.outputs.admitted == 'true'`, so it also runs after a crash, a timeout, or cancellation. It checks out trusted code at `github.sha`, builds the receipt, uploads `receipt.json`, and posts the statuses |

**Admission** (`reflection/admit.py`) applies these checks in order, and stops at the first that applies. None of them runs candidate code.
1. **Carrier mismatch.** `admit` fetches `carrier_commit` and requires its tree to equal `tree`. Otherwise the submission is refused ("carrier mismatch"), and no attempt is charged. Nothing is ever posted on a carrier commit whose tree differs from the tested tree (D8). This applies to retries too.
2. **Verification retry.** The same run id with `github.run_attempt > 1`, where an earlier attempt of that run was admitted, is a retry. A retry charges no candidate attempt, and only the milestone's attempt-budget check is waived. It is still refused if it is stale (step 5), if a stop status exists (step 6), or if the ceiling check (step 7) fails. So a stop is persistent against retries too, and restarting still needs a new registration (plan 5). Re-running a refused run gets no retry treatment: it goes through checks 3 to 7 again. Retries are "re-run all jobs", so `admit` recomputes the deadline. "Re-run failed jobs" is not used, because it would reuse a stale deadline.
3. **Duplicate.** The same submission id from a different run is a duplicate. No attempt is charged (plan 3, open question 2). This comes before the milestone checks, so a redelivered event is recognised as a duplicate rather than refused as stale.
4. **Superseded.** If `registration_hash` is not the task's current registration, the submission is refused.
5. **Wrong or stale milestone.** The submission is refused if `milestone` was not the current milestone at `intake_at`. It is also refused as stale if `milestone` is no longer the current milestone at admission, because another submission was accepted for it by rule while this one waited in the queue. A stale candidate charges no attempt, so it can never replace an accepted milestone's snapshot or move the chain. For a single-step task, or a chain's final milestone, a passing receipt doesn't advance anything, so later candidates for it stay current until the operator decides.
6. **Stopped or spent.** If a stop status exists (stops are persistent, plan 5) or the milestone's attempt budget is spent, the submission is refused.
7. **Ceiling.** If the remaining wall-clock time or CI minutes are below the minimum run time, the submission is refused.

A chain's state can't change between `admit` and `publish`, because the whole run sits in the task's concurrency group, and for a chain `task` is the chain id.

A refusal posts `prefrontal/admission/<task>/<run_id>.<run_attempt>` as `failure`, with the reason, and runs no check. An admission posts it as `success`, with the submission id and attempt. A refusal is never a receipt and never a failed check.

**Run records on the anchor commit.** Every controller run, whatever its outcome (admitted, refused, duplicate, or retry), records itself on one anchor commit: the main commit that merged the task's registration, or the chain's registration. The records are per job, so they measure execution time and not time spent waiting for a runner between jobs.
- `admit` and `publish` each post `prefrontal/run/<task>/<run_id>.<run_attempt>/<job>` as `pending` in their first step (a shell step in the protected YAML, before checkout), and as a final state in their last step (`if: always()`). Each record names the job, run id, run attempt, and submission id.
- `verify` holds no status permission. Its first step, before any candidate code, records its start time as a job output, and a last `if: always()` step records its end time. `publish` posts that interval as `verify`'s run record. If the end time is missing (for example, the job was killed at `timeout-minutes`), `publish` charges `verify` its full `timeout_minutes`. The candidate runs inside `verify`, so a candidate that subverts its job could misstate its end time. That falls under the residual risk below, and the job is capped at `timeout_minutes` either way.
- Setup before each job's first step is not counted. That undercount is bounded by three job startups per run.
- **Contexts are partitioned per run, attempt, and job.** GitHub allows at most 1,000 statuses per commit and context, and further writes fail. A single shared context on the anchor would stop recording after about 500 runs, refused ones included. With partitioned contexts, each context holds at most two statuses. Readers list every status on the anchor (paginated) and aggregate by context prefix. Receipt and scope statuses on a carrier commit keep one context per task, because a carrier commit only collects statuses from runs of its own tree, which the ceiling bounds.
- The admission status above is also posted on the anchor.
- So are plan 5's rule-acceptance and chain-stop statuses. That lets `admit` enforce stops and resolve the current milestone. Rule acceptances also stay on the carrier commit, which is the spec's record.

This gives each job an execution interval, and puts every submission's admission record in one place. Readers need no workflow-run access to find them, which option B in open question 1 requires. Under option B, this is how `admit` counts attempts and duplicates, including level-0 submissions whose carrier commits are pull request heads. It is also how CI minutes are summed, job interval by job interval (plan 5). Receipts themselves stay on the carrier commit (spec).

When a submission is admitted, `admit` outputs `timeout_minutes`, the smaller of the remaining wall-clock time and the remaining CI minutes. Wall-clock time spent waiting in the queue therefore counts against the run ceiling (plan 5).

**Materialization** (`reflection/materialize.py`), done in `verify`. It writes every entry of `git ls-tree -r -z <tree>` with `git cat-file blob`, honouring modes: regular, executable, and symlink. A gitlink (submodule) makes the outcome unavailable. It never uses `git archive`, because archive honours `export-ignore` and `export-subst`, nor checkout, because checkout applies smudge filters and line-ending conversion. It then recomputes the tree with `git hash-object --no-filters` and `git mktree` and requires it to equal `tree`. A mismatch makes the outcome unavailable.

**Overlay.** Only after the tree hash matches does it replace `.prefrontal/` and the vendored verifier with main's copies, checked against the registry hashes. Differences in the snapshot's copies are recorded as a substitution attempt (D3).

**`reflection/runner.py`**: `run_checks(workdir, check_ids, env, deadline) -> list[CheckResult]`. It uses JUnit XML and plan 1's `classify`. A check still running at its deadline is killed and classified `timeout`. How a timeout counts is open question 2.

**`reflection/scope.py`**: `changed_paths(base_tree, tree)` and `outside_scope(paths, globs)`. The base is the pinned base, or the previous accepted milestone's tree (plan 5).

**`reflection/receipt.py`**: `build_receipt(...) -> dict`. The receipt binds the following together:
- the submission id, registration hash, milestone, tree, carrier commit, run id and run attempt
- the pinned base, the verifier version (`github.sha`), the lock-file hash, and the environment
- each check's outcome, the known omissions, and the scope report

`status_description` (140 characters at most) carries the submission id, attempt, and run attempt. The ledger cross-checks these against the run's `receipt.json` (plan 3).

**Statuses**, all posted on the carrier commit by `publish`:
- `prefrontal/receipt/<task>`: `success`, `failure`, or `error` (unavailable; no attempt counted)
- `prefrontal/scope/<task>`: `success`, or `failure` with the out-of-scope count

**Residual risk, within the spec's stated threat model.** `publish` builds the receipt from `verify`'s raw results, and candidate code ran in `verify`. A candidate that subverts its test process could falsify those results. The spec doesn't defend against this. What the job split does remove is the candidate's access to a token that can write statuses.

**Ordering and overflow.**
- Attempts are charged in admission order. Admission runs one at a time per task because the whole run sits in the concurrency group.
- The milestone is fixed at intake (plan 3), so a run admitted late is still checked against the milestone it was submitted for.
- A run cancelled before admission, through queue overflow or by hand, is "dropped before admission". It charges nothing and stays visible in the ledger. The submitter resubmits (plan 4).

## Files

- `reflection/admit.py`, `reflection/materialize.py`, `reflection/runner.py`, `reflection/scope.py`, `reflection/receipt.py`, `reflection/controller.py` (entry points for the three jobs)
- `reflection/workflows/prefrontal-controller.yml`
- `tests/test_admit.py`, `tests/test_materialize.py`, `tests/test_runner.py`, `tests/test_scope.py`, `tests/test_receipt.py`

## Tests

| Case | Test |
| --- | --- |
| D1, S1 | A passing tree gives a `success` receipt naming the tree, the checks, and the omissions. A failing tree gives `failure`, and the failure output is kept |
| D2 | A failing check gives `failure` and charges one attempt |
| D3 | The snapshot changes a check file or the vendored verifier: main's copy is used, and the substitution is reported |
| D5 | The verifier crashes or JUnit output is missing: `publish` still runs and posts `error` ("unavailable"), and no attempt is charged |
| D6 | A re-run (same run id, run attempt + 1) keeps the inputs, so the submission id is unchanged. It posts a new status, the earlier status stays in the history, and no attempt is charged |
| D8 | A receipt for tree A posts nothing on tree B's carrier commit. A dispatch naming tree A with a carrier commit whose tree is B is refused at `admit` as a carrier mismatch, and nothing is published |
| D12 | A dispatch on a branch whose vendored Python has been edited: the `admit` guard in the YAML skips every job, and no status is posted |
| S2 | A wrong fix that passes every check gets a `success` receipt naming only those checks and the omissions |
| (unit) | Materialization: a tracked file marked `export-ignore` is present, the tree hash recomputes equal, a gitlink gives unavailable, and executable and symlink modes are kept |
| (minutes) | A run whose `publish` job waits a long time for a runner is charged only its three job intervals, not the wait |
| (budget) | A hanging check is killed at its deadline, and `publish` posts the timeout outcome. A submission after exhaustion is refused by `admit`, and no check runs |
| (queue) | Three rapid submissions for a single-step task while the first is still running: all three are admitted in some order, none is cancelled, and attempts are charged 1, 2, 3. For an intermediate milestone where the first is accepted by rule, the other two are refused as stale, charge nothing, and post no rule acceptance |

## Dependencies

- Plan 1: registry, hashes, and `classify`.
- Plan 3: submission identity and the ledger. `admit` can be built with a stub ledger first.
- Plan 9: credentials and settings for the GitHub-side tests.

## Open questions

1. **Permissions conflict with the spec.** The spec limits the controller's token to `contents: read` and `statuses: write`. On a private repo, reading workflow runs and artifacts needs `actions: read`. The run-bound authentication and run-timing usage in plans 3 and 5 need that. Options:
   - (A) Amend the spec to give `admit` and `publish` `actions: read`. Neither runs candidate code.
   - (B) Keep the spec. `admit` reads only refs and statuses: the run records on the anchor commit, and the receipts on carrier commits. Status authenticity then rests on three things: the protected YAML being the only workflow with `statuses: write`, read-only default tokens, and a worker credential with no status write (plan 9). CI minutes are summed from the per-job run records on the anchor. That includes refused and duplicate runs, excludes waiting between jobs, and slightly undercounts per-job setup before the first step. Full run-bound authentication happens only in readers outside the controller (plan 3).

   This is the operator's decision.
2. **Timeout classification.** The spec says timeouts are "classified in advance". Is a check killed at its deadline a failed check (spends an attempt) or unavailable (spends none)? And is a `verify` job killed by `timeout-minutes` treated the same way?
3. **Receipt retention.** `receipt.json` and the job summary expire with artifact and log retention: 90 days by default, and longer is configurable for private repos. Is that long enough for the pilot, or does the receipt need a small dedicated record?
4. **Dependency installation.** Should the controller install the target's locked dependencies, or use a pinned container image? This affects how "the environment" is named.
5. **Scope and the receipt state.** Should an out-of-scope change turn the receipt into `failure`, or stay a separate status (the current plan)?
6. **The registration gate.** If plan 1's open question 1 is answered (b), registration becomes a fourth job mode of this workflow, using the same guard and job split.
7. **Dispatch across repositories** (from the 2026-11-19 amendment). The relay on the work
   repository's main can't start a workflow in the controller repository with its own
   `GITHUB_TOKEN`. Options, none tested:
   - (a) A second, dispatch-only App (Actions write on the controller repository only), whose
     key is a secret of the work repository, used only by the relay on main.
   - (b) The controller polls the work repository on a schedule for new submissions. Scheduled
     runs can be delayed or dropped, so this adds latency and needs its own D10 handling.
   - (c) The operator dispatches by hand. This suits the demonstration cases, not chains.
   Under (a), anything that can edit a workflow on the work repository's main can use that
   key; the main ruleset (pull request required) is what guards it.
8. **Where registrations are read from.** Presumably still the work repository's main, at a
   commit that `admit` records in the receipt next to the verifier version.
9. **How `verify` gets the tree.** A read-only App installation token inside `verify`, or
   objects fetched by `admit` and passed as an artifact. Candidate code runs in `verify`, and
   the first option puts a read token for the work repository within its reach.
10. **Status, check run, or both.** A check run is bound to the App that created it. A status
    only names its creator's login. Posting both is proposed, with readers requiring the check
    run where they can.
11. **Where `receipt.json` lives, and who reads it.** Runs and artifacts are now in the
    controller repository. The worker can't read them, which breaks plan 3's three-part check
    for worker-side readers (`prefrontal submit --wait`, `status`). Options: copy the signed or
    hashed receipt into the status or check-run output on the work repository, or give the
    worker read access to the controller repository's runs.
