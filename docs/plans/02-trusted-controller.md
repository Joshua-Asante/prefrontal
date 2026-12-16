# Plan 2: Trusted controller

## Goal

Build a `workflow_dispatch` workflow on main that admits a submission under its frozen identity, checks out the exact snapshot tree, runs the registered checks at their registered hashes, compares scope, and publishes the receipt as CI's own record. It trusts nothing the worker says, and nothing outside the protected workflow file decides whether it runs.

## Amendment: the controller App in its own repository (rulings 2026-11-19 and 2026-11-21)

Joshua ruled on 2026-11-19 that the controller lives in its own repository and posts receipts
as a dedicated GitHub App. On 2026-11-21 he accepted the recommendations for open questions 7
to 11 below, with binding conditions. Both rulings, with his words, are in
[rulings.md](../rulings.md) and [docs/setup/controller-app.md](../setup/controller-app.md).
This section is the decided design and overrides the rest of the plan where they differ. The
body below is not yet rewritten around it; the controller handoff does that.

**Gate before the handoff.** Identity test run 2 (T1 to T5 in the setup doc) must have a
result for every item before the controller handoff is written. T3's actor values are pinned
in the guard below only after T3 records them.

**Identities.**
- **Controller App** `prefrontal-controller`, App ID `5856890`, installed on the work
  repository with Commit statuses and Checks write, Contents and Metadata read. Its key is a
  secret of the controller repository only.
- **Dispatch App** (not created yet): Actions write on the controller repository only. Its key
  is a secret of the work repository's `controller-dispatch` environment, whose deployment
  branch policy allows `main` only.

**Dispatch (question 7).**
- The relay (plan 3) runs on the work repository's `main` for `repository_dispatch`,
  `issue_comment` and `pull_request_target`. GitHub runs the default branch's copy for all
  three.
- The relay job declares `permissions: { contents: read }` and nothing else.
- Every value taken from the event (payload fields, comment body, PR fields) reaches a `run:`
  step only through `env:`. No `${{ ... }}` expression appears inside a `run:` block.
- The relay's dispatch step uses the `controller-dispatch` environment. It mints a dispatch-App
  token limited to the controller repository with Actions write, then sends `workflow_dispatch`
  to `prefrontal-controller.yml` with these inputs: `task`, `registration_hash`, `milestone`,
  `tree` (recomputed by the relay from the carrier commit), `carrier_commit`, `source`,
  `source_event`, `intake_at` (stamped by the relay), `pr` (empty for a branch-only
  submission) and `relay_run`. GitHub allows 25 inputs and 65,535 characters.
- **The `admit` guard**, in the YAML `if:`, requires all of these. Otherwise no job runs and
  nothing is posted.
  - `github.ref == 'refs/heads/main'` in the controller repository;
  - `github.event_name == 'workflow_dispatch'`;
  - `github.actor` and `github.triggering_actor` are each in an allow-list: the dispatch App's
    bot login and Joshua's login. The exact values are pinned from identity test T3. A re-run
    started by anyone else is refused, because `triggering_actor` names whoever re-ran it.
- Until the dispatch App exists, Joshua may dispatch by hand. That covers the demonstration
  cases, not chains.
- One consequence of `contents: read` (Claude's inference, not part of the ruling; Joshua
  to confirm in review):
  - reading the acceptance statuses that resolve the current milestone needs Commit statuses
    read, which the relay no longer has;
  - so the relay forwards the milestone the client names, or an empty one for
    `ready_for_review` and `/resubmit`;
  - `admit` resolves and checks the milestone as of `intake_at`, using the App token, as
    admission check 5 already does.

**Registrations and checks (question 8).**
- `admit` resolves the work repository's `main` once, at its start, and records the SHA as
  `registry_commit`. `verify` and `publish` use that SHA and never resolve `main` again. The
  receipt records it.
- Check definitions and test files come from `.prefrontal/` at `registry_commit`. Each is
  checked against its hash in the registration; a mismatch makes the outcome unavailable.
- Runner and verifier code come from the controller repository at its `github.sha`, which is
  the receipt's verifier version.
- The vendored-verifier overlay is removed. Any verifier copy inside the snapshot is ignored.

**The hand-off to `verify` (question 9).**
- `admit` mints an App token, fetches the carrier commit and `.prefrontal/` at
  `registry_commit` into a bare repository, and writes a git bundle. It never checks out or
  materializes candidate files. It uploads the bundle and the runner code as this run's
  artifact. It outputs the expected tree, check ids, `registry_commit` and submission id.
- `verify` declares `permissions: {}`, references no secret, and holds no App token.
- `verify`'s host harness runs one container per check run, with no environment passed in and
  these settings: `--network none`, an unprivileged user, `--read-only`, `--tmpfs /tmp`,
  `--pids-limit`, `--memory` and `--cpus`. The numbers are set in the handoff. The bundle and
  runner code are mounted read-only, and only a results directory is writable.
- **Inside the container, never on the host:** unpack the bundle, materialize the tree as
  below, recompute the tree hash and require it to equal `tree`, apply `.prefrontal/` from
  `registry_commit`, and run the checks.
- **The host harness enforces, independently of the results directory:**
  - the per-check deadline and the job budget, by killing the container;
  - the container's exit code. A timeout or a non-zero exit can never produce a passing
    outcome, whatever the results directory holds. How a timeout counts is question 2.
- No workflow in the controller repository uses or restores an Actions cache. A
  `workflow_dispatch` run can write the default branch's cache scope, which every later run
  could restore. How dependencies are installed is still question 4; a cache is not an option
  either way.
- `publish` trusts `admit`'s outputs over `verify`'s. It requires exactly one results artifact
  from this run, with the expected name and schema, covering exactly the expected check ids.
  Anything else is `error` (unavailable).
- Residual risk, unchanged: a candidate that subverts its own test process can still forge its
  own results.

**Posting the receipt (questions 10 and 11).**
- `publish` builds the receipt as canonical JSON: UTF-8, sorted keys, compact. It computes the
  sha256 of those exact bytes.
- **`admit` marks the attempt first.** On admission, before `verify` starts, `admit` posts a
  pending anchor on the carrier commit: the status `prefrontal/receipt-anchor/<task>` in state
  `pending`, with `admitted run <run_id>.<run_attempt>` in its description. If that post fails,
  the submission is not admitted: `verify` does not run and no attempt is charged. A refused
  submission posts no anchor. (Codex review of `6205bc1`: without this, a later attempt whose
  `publish` posted nothing would leave an earlier pass standing as the latest receipt.)
- `publish` then posts two more records on the carrier commit, in this order:
  1. the final anchor: the same status context, in the state of the outcome, with
     `sha256:<64 hex> run <run_id>.<run_attempt>` in its description;
  2. the completed check run `prefrontal/receipt/<task>`, with the JSON as `output.text` and a
     human-readable verdict with the hash as `output.summary`.
- If step 1 fails, nothing else is posted, and the attempt is left with only its pending
  anchor. If step 2 fails, the final anchor is left dangling. Readers treat both as
  unavailable, with no fallback to an earlier attempt (plan 3).
- Limit: from the work repository, an attempt that is still running and one that died both
  show only a pending anchor. Telling them apart is left to the controller handoff.
- **No check run is ever updated.** The controller code makes no update call, and a test
  checks that. A re-run (a new run attempt) posts a new anchor and a new check run, and earlier
  ones stay as history.
- **Unavailable must not map to a check-run conclusion that a required check counts as
  passing.** Which conclusion that is gets fixed by identity test T5.
- **Size.** If the JSON exceeds 60,000 characters (GitHub's limit is 65,535), `publish` posts
  `error`, "receipt too large", and nothing is truncated or split. Bulky material (failure
  output, full path lists, JUnit files) stays in the controller run's artifact, and the
  receipt holds its sha256. Plan 1's registration check should reject a package whose
  worst-case receipt could exceed the cap.
- The admission, run-record, scope (`prefrontal/scope/<task>`), rule-acceptance and stop
  statuses described below keep their contexts, and are posted by the App.
- **Falsifier proofs (ruling 2026-11-21).** A further mode of the controller workflow, behind
  the same `admit` guard, proves a chain's next milestone's frozen reproduction on the
  predecessor's accepted tree, read from the ledger. It posts
  `prefrontal/falsifier/<chain>/<milestone>` on the chain's anchor commit, also as the App,
  and never posts on a carrier commit or touches a receipt. Its outcomes, identity and
  no-repeat rule are in plan 5, controller integration step 4.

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
- uncovered changed lines: the count and list of executable lines changed since the base that no registered check executed, with files it could not measure listed as unmeasured, never as zero. It is informational and changes neither the receipt's state nor any status (ruled 2026-11-22, [rulings.md](../rulings.md)). How it is collected is settled with open question 4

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
5. **Scope and the receipt state.** Decided 2026-11-21 ([rulings.md](../rulings.md)): the
   receipt's state reports the registered checks only. Scope is its own field and its own
   status, `prefrontal/scope/<task>`, as above. Automatic advancement needs both to pass
   (plan 5's `evaluate`), and no consumer infers acceptance from a receipt's conclusion
   alone.
6. **The registration gate.** Decided with plan 1's open question 1, answered (b) (decided under the delegation of 2026-11-25 ([operator-delegation.md](../operator-delegation.md), log row 2026-11-25 05:25), Claude and Codex agreeing; not Joshua's words): registration is a fourth job mode of this workflow, using the same guard and job split. The relay dispatches it for every pull request to `main` and every push to `main`, which adds `push` to the relay's events; the relay's `contents: read` and `env:` conditions apply unchanged.
7. **Dispatch across repositories.** Decided 2026-11-21: a dispatch-only App, with the relay
   and `admit` hardening in the amendment above. Joshua dispatches by hand until it exists.
8. **Where registrations are read from.** Decided 2026-11-21: the work repository's `main`,
   resolved once at `admit` as `registry_commit`. Checks come from `.prefrontal/`, the
   verifier from the controller repository, and the vendored-verifier overlay is removed.
9. **How `verify` gets the tree.** Decided 2026-11-21: `admit` writes a git bundle. `verify`
   unpacks and runs it in a capped, no-network container with no token, and the host harness
   enforces deadlines and exit codes.
10. **Status, check run, or both.** Decided 2026-11-21: both, as one unit, anchor status
    first. A receipt needs both, with matching hashes (plan 3).
11. **Where the receipt lives.** Decided 2026-11-21: canonical JSON in the check run's
    `output.text` on the work repository. The controller run's artifact keeps the bulky
    material.
