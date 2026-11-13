# Plan 2: Trusted controller

## Goal

Build a `workflow_dispatch` workflow on main that checks out an exact snapshot tree, runs the registered checks at their registered hashes, compares scope, and publishes the receipt as CI's own record. Tests and scope are the controller's only inputs: it trusts nothing the worker says.

## Spec sections

- Evidence and the receipt: the trust model, the receipt, and the three records
- Runner and environment requirements
- Lifecycle: checks pass, a check fails, the verifier crashes, verification is retried
- Before any build, implementation defaults: "Controller" and "Tested revision"

## Interfaces

**Workflow** `.github/workflows/prefrontal-controller.yml`, from the template `reflection/workflows/prefrontal-controller.yml`:
- `on: workflow_dispatch`, with inputs `task`, `snapshot_commit`, `tree`, `source` (`cli`, `ready_for_review`, `resubmit`), and `pr`
- `run-name` includes the task, tree, and source, so the run list shows the submission
- `permissions: {contents: read, statuses: write}`, and nothing else (spec: "Runner and environment requirements")
- `concurrency: prefrontal-<task>`, queued and never cancelled, so attempts are counted in order

**`reflection/controller.py`**, run as `python -I` before anything from the snapshot executes, as `order-gates` does. In order:
1. Refuse unless `GITHUB_REF == refs/heads/main` and `GITHUB_EVENT_NAME == workflow_dispatch` (D12). It posts nothing in that case.
2. Fetch the snapshot commit and require its tree to equal the `tree` input.
3. Materialize the tree into a work directory with `git archive`.
4. Overwrite `.prefrontal/` and the vendored verifier in the work directory with main's copies, after checking them against the registry hashes. Any difference in the snapshot's copies is recorded as a substitution attempt (D3).
5. Install the target's locked dependencies and run the existing tests plus the regression check with JUnit XML output.
6. Classify every check with plan 1's `classify`. A skipped or uncollected check counts as not satisfied.
7. Compare scope.
8. Ask the ledger (plan 3) for the attempt number and for duplicates.
9. Publish the results.

**`reflection/runner.py`**: `run_checks(workdir, check_ids, env) -> list[CheckResult]`.

**`reflection/scope.py`**: `changed_paths(base_tree, tree)` and `outside_scope(paths, globs) -> list[str]`. The base is the pinned base revision, or the previous accepted milestone's snapshot (plan 5).

**`reflection/receipt.py`**: `build_receipt(...) -> dict`, with the fields the spec lists:
- the registration hash, the pinned base, and the tree hash
- the verifier version (the vendored Prefrontal commit)
- the check package and the lock-file hash
- the environment (runner image and Python)
- each check's outcome, the known omissions, and the scope report
- the run id and attempt number

`render_summary(receipt) -> str` writes the full receipt to the job summary. `status_description(receipt) -> str` writes a description of at most 140 characters, such as "All registered checks passed on tree 1a2b3c4 (attempt 2 of 3). Not covered: concurrency."

**Published records**, all commit statuses on the snapshot commit, with `target_url` set to the run:
- `prefrontal/receipt/<task>`: `success` (checks passed), `failure` (a check failed), or `error` (unavailable, meaning the verifier crashed or had no evidence; no attempt is counted)
- `prefrontal/scope/<task>`: `success`, or `failure` with a count of out-of-scope files

## Files

- `reflection/controller.py`, `reflection/runner.py`, `reflection/scope.py`, `reflection/receipt.py`
- `reflection/workflows/prefrontal-controller.yml`
- `tests/test_runner.py`, `tests/test_scope.py`, `tests/test_receipt.py`, `tests/test_controller.py` (the controller runs against temporary git repos with a fake status publisher)

## Tests

| Case | Test |
| --- | --- |
| D1, S1 | A passing tree gives a `success` receipt naming the tree, the checks, and the omissions. A failing tree gives `failure`, and the failure output is kept in the summary |
| D2 | A failing check gives `failure` and counts one attempt |
| D3 | The snapshot changes a check file or the vendored verifier: the run uses main's copy and reports the substitution |
| D5 | An exception inside the controller, or missing JUnit output, gives `error` ("unavailable") and counts no attempt |
| D6 | A re-run (same run id, attempt + 1) posts a new status. The earlier status is kept in the status history |
| D8 | A receipt for tree A doesn't cover tree B: nothing is posted on B's commit until B is submitted |
| D12 | A dispatch from a non-main ref posts nothing. The ledger side is in plan 3 |
| S2 | A wrong fix that passes every check gets a `success` receipt that names those checks and the omissions, and claims nothing more |

## Dependencies

- Plan 1: registry, hashes, and `classify`.
- Plan 3: the attempt count and duplicates. The controller can be built and unit-tested first with a stub ledger.
- Plan 9: the GitHub-side tests.

## Open questions

1. **Where the full receipt is stored.** It goes in the job summary and a `receipt.json` artifact. Both expire with log and artifact retention: 90 days by default, and longer is configurable for private repos. Is that long enough for the pilot, or does the receipt need a small dedicated record (the spec allows one)?
2. **Dependency installation.** Should the controller install the target's locked dependencies itself, or use a pinned container image? This affects how "the environment" is named in the receipt.
3. **Scope and the receipt state.** Spec: "A passed check can't undo an out-of-scope change. The scope report travels with the receipt." The plan publishes scope as its own status and leaves the receipt state to the checks. Should an out-of-scope change instead turn the receipt into `failure`?
4. **Controller code location.** If plan 1's open question 1 is answered (b), the registration gate becomes a second mode of this workflow.
