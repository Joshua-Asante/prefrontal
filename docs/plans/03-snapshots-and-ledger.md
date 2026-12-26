# Plan 3: Snapshots and the ledger

## Goal

Capture the agent's working tree as a snapshot without touching its branch, and freeze each submission's identity at intake. Submissions come from three places: the command line, draft-to-ready, and `/resubmit`. Then read the pull request and CI records back as the ledger, authenticating every receipt by pairing its anchor status with its check run.

## Spec sections

- Works during the run, and "What counts as a submission"
- Evidence and the receipt: the three records and "The pull request and CI records are the ledger"
- Lifecycle (every event row) and the attempt rules
- Before any build, implementation defaults: "Duplicate delivery", "Worker identity", "Rule acceptances", and "Chains and pull requests"

## Interfaces

**Snapshot** (`reflection/snapshot.py`): `snapshot(task) -> Snapshot(tree, commit, ref)`.
1. Create a temporary index (`GIT_INDEX_FILE`) and seed it from the tracked state with `git read-tree HEAD`.
2. `git add -A` (respects `.gitignore` for untracked files). Seeding first keeps tracked files that now match `.gitignore`; an empty index would drop them, which was reproduced.
3. `git write-tree`.
4. `git commit-tree <tree> -p <pinned base or previous snapshot>`.
5. `git push origin <commit>:refs/prefrontal/<task>/<n>`.

The agent's branch, index, and working tree are untouched. The identity is the tree hash. The carrier commit exists because GitHub statuses attach to commits. `n` is the next free number. A push to an existing ref fails without force, so two snapshots never share a number.

**Submission identity, frozen at intake** (`reflection/submission.py`):
- `Submission(task, registration_hash, milestone, tree, carrier_commit, source, source_event, intake_at)`
- `submission_id = sha256(registration_hash, milestone, tree)`, which is the deduplication key. The same tree, under the same registration and for the same milestone, is a duplicate whichever path delivered it. The same tree under a superseding registration is a new submission (spec).
- A **redelivery** of one event (the same `source_event`) keeps its `intake_at`, so it always resolves to the same milestone and the same id. A *new* submission event for the same tree after its milestone was accepted resolves to the then-current milestone. It is a new submission for that milestone, not a duplicate.
- `milestone` is resolved at intake as the current milestone at `intake_at`. Acceptances whose statuses were created after `intake_at` are ignored. For a single-step task, the milestone is the task itself.
- The identity travels as the controller's dispatch inputs. A re-run reuses the original inputs, so queuing, retries, and deduplication all see the same submission (plan 2). For `ready_for_review` and `/resubmit` the milestone input is empty, so `admit` resolves the milestone, and with it `submission_id`, before its duplicate check (plan 2's amendment, pending Joshua's confirmation).

**Intake paths.** All of them end in a controller dispatch on main.
- **Command line:** `prefrontal submit` resolves the identity, prints it, and sends `repository_dispatch` (`type: prefrontal-submit`, identity in `client_payload`).
- **`prefrontal-relay.yml`** (template in `reflection/workflows/`, main's copy, never checks out pull request code), with `permissions: { contents: read }` only (ruling 2026-11-21; it was `{contents: read, statuses: read, actions: write}`). Every value taken from the event reaches a `run:` step only through `env:`, never through `${{ ... }}` inside `run:`. It dispatches the controller with a dispatch-App token from the `controller-dispatch` environment (plan 2's amendment), not with `GITHUB_TOKEN`. Without statuses read it can't resolve the milestone itself, so `admit` resolves it as of `intake_at` (plan 2's amendment, pending Joshua's confirmation):
  - `pull_request_target` with `types: [ready_for_review]`
  - `issue_comment` starting `/resubmit`, where the author must be the pull request's author or the operator
  - `repository_dispatch`

  For the first two, the relay resolves the identity from the head commit and the event timestamp, except the milestone, which it leaves empty for `admit` to resolve (plan 2's amendment, pending Joshua's confirmation). For `repository_dispatch`, it takes the carrier commit, task, milestone, and `registration_hash` from `client_payload`. It recomputes `tree` from the carrier commit itself, ignoring any tree the client supplies. It checks that `registration_hash` names a registration for the task in main's registry, current or superseded, and refuses the payload otherwise. It never rebinds a candidate to a newer registration: a superseded hash is passed through, and `admit` refuses it (plan 2). It then recomputes the submission id from those fields, which matches the id `prefrontal submit` printed whenever the client was honest about the tree. It then dispatches the controller with the dispatch-App token, as above. The worker's credential needs no Actions write permission (plan 9). `admit` re-checks that the carrier's tree equals `tree` (plan 2).
- **The relay stamps `intake_at`** from the triggering event and ignores any time the client supplies. `admit` (plan 2) re-checks that `milestone` was the current milestone at `intake_at`, resolving it first when the relay left it empty (pending Joshua's confirmation, as above), checks that it is still current at admission, and refuses otherwise. So a worker can't submit against an already-accepted milestone or skip ahead, and a candidate left in the queue after its milestone was accepted can't replace the accepted snapshot.

**Ledger** (`reflection/ledger.py`, pure functions over fetched records):
- `submissions(task)`, from the run records and admission statuses on the task's anchor commit (plan 2), cross-checked with controller runs where the reader can read the controller repository (Joshua's token), plus snapshot refs, `ready_for_review` events, and `/resubmit` comments. The anchor lets a reader without workflow-run access find level-0 submissions, whose carrier commits are pull request heads. Each submission gets one of these states: admitted, refused (with the reason), dropped before admission, or duplicate of another submission.
- `attempt_number` counts admitted submissions whose receipt is `success`, `failure`, or a timeout classified as failure (plan 2, open question 2). `error` and refusals never count.
- `receipts(task)` (rewritten for the 2026-11-21 ruling) reads two records on each carrier commit:
  - **Anchor statuses**, from `GET /repos/{owner}/{repo}/commits/{ref}/statuses`, paginated. This is the plural list endpoint, never the combined `/status` endpoint, which shows only the latest status per context. Only statuses whose context is `prefrontal/receipt-anchor/<task>` and whose creator is the controller App's bot login count.
  - **Check runs** named `prefrontal/receipt/<task>` whose `app.id` is `5856890`.

  Each admitted attempt has a pending anchor from `admit` (`admitted run <run_id>.<run_attempt>`), and, if `publish` got that far, a final anchor (`sha256:<hash> run <run_id>.<run_attempt>`). The reader groups anchors by run id and attempt. A **complete attempt** is a final anchor plus a check run on the same commit where:
  1. the sha256 of the check run's `output.text` equals the anchor's hash;
  2. the JSON in `output.text` names the same run id and attempt, task, registration hash, milestone and tree;
  3. the commit's tree is the receipt's tree.

  The **current state** is decided by the highest run attempt, ordered by run id and then attempt, among **all** anchors, pending ones included:
  - If that attempt is complete, it is the receipt.
  - Otherwise the current state is **unavailable**. That covers an attempt with only its pending anchor (still running, or `publish` posted nothing), a dangling final anchor with no matching check run, and a check run whose hash doesn't match. It does **not** fall back to an earlier attempt's receipt, passing or failing, until a complete newer attempt exists.
  - A check run with no anchor is "not a receipt" and is ignored.
  - Earlier complete attempts are kept as history.

  Looking up the run in the controller repository (`path`, `head_branch == main`, and its artifact, which keeps the bulky material whose sha256 the receipt holds) is an extra step only readers with access to that repository can do (Joshua's). It is not needed for a receipt to count.

- `operator_decision(task)` finds the operator's review (`APPROVED` or `CHANGES_REQUESTED`) whose `commit_id` has a tree equal to an accepted snapshot's tree.
- `final_commit_inherits(commit)` returns a receipt only on an exact tree match.
- `resume_context(task)` returns the requirement, scope, registration, prior receipts, and the pull request discussion (D13).

Readers run with the operator's token or the worker's credential. Since the 2026-11-21 ruling, everything `receipts()` needs is on the work repository: statuses and check runs. So the worker needs Commit statuses read and Checks read there (plan 9), and nothing from the controller repository.

**`reflection/github.py`**: a thin `urllib` REST client. The token comes from `GITHUB_TOKEN` in CI, or from an environment variable for the command line.

## Files

- `reflection/snapshot.py`, `reflection/submission.py`, `reflection/ledger.py`, `reflection/github.py`
- `reflection/workflows/prefrontal-relay.yml`
- `tests/test_snapshot.py` (temporary git repos with a bare remote), `tests/test_submission.py`, `tests/test_ledger.py` (recorded API fixtures)

## Tests

| Case | Test |
| --- | --- |
| D8 | A changed tree inherits no receipt. A final commit with a different tree finds none |
| D10 | One tree delivered twice (command line and `/resubmit`) gives one submission id and one attempt |
| D10 (chain) | After milestone 1 is accepted, a redelivery of the event that submitted milestone 1's tree resolves to milestone 1 and the same id. It is charged nothing, and does not become a milestone 2 submission |
| D9 | The same tree under a superseding registration gives a new submission id. A submission naming the superseded hash is refused at admission. That includes one printed by the command line under R1 and relayed after R2 superseded it: the relay keeps R1, and the run's submission id matches the printed one |
| D11 | `snapshot` without `submit` creates a ref and nothing else. A branch push is not a submission |
| D12 | Excluded, each on its own: a check run from another App; an anchor status from another creator; a check run with no anchor; a check run whose `output.text` hash differs from its anchor's; a check run whose JSON names a different submission, attempt or outcome than its anchor |
| (attempts) | The highest attempt is dangling while an earlier attempt passed: the state is unavailable, with no fallback. A complete newer attempt then becomes the receipt. The same with the earlier attempt failing. The reader never calls the combined status endpoint |
| (attempts, no final anchor) | The highest attempt has only its pending anchor while an earlier attempt passed (`publish` posted nothing): the state is unavailable, with no fallback. An attempt whose pending-anchor post failed was never admitted: `verify` did not run, and the earlier receipt stays current |
| D13 | `resume_context` returns only recorded facts |
| S3 | The operator's review on a matching tree is recorded as the operator's decision. A review on a non-matching tree is ignored |
| (unit) | A tracked file matching `.gitignore` is in the snapshot tree. The worker's `HEAD`, index, and `git status` are unchanged after a snapshot |
| (queue) | A run cancelled before admission shows as "dropped before admission" and charges nothing |

## Dependencies

- Plan 2: the receipt-anchor statuses and check runs on carrier commits that it authenticates, and the run records and admission statuses on the task's anchor commit.
- Plan 9: worker credentials, and the relay as the only automated dispatch path (until the dispatch App exists, Joshua may dispatch by hand, for demonstration cases, not chains; plan 2's amendment).

## Open questions

1. **Deleting snapshot refs.** As I understand it, rulesets cover branches and tags but not `refs/prefrontal/*`, so a worker with contents write could delete or move a snapshot ref. This is untested. Options:
   - (a) Accept it: each receipt names the tree and carrier commit. Before the 2026-11-21 ruling, `receipt.json` kept them in an artifact, independent of the ref. Now the check run and its anchor status hang off the carrier commit, which for a snapshot submission is reachable only through the ref. Whether they stay listable after the ref is deleted is untested; identity test T1 covers attachment only while the ref exists.
   - (b) Use `refs/tags/prefrontal/...` so a tag ruleset can protect them. This changes the spec's ref name.
2. **Duplicates.** Does a duplicate skip verification and post a status pointing to the existing submission? Or does it run as a verification retry, with a new receipt and no attempt?
3. **Informational checks.** Pushes to `refs/prefrontal/*` trigger no `push` workflows. Is "informational checks only" (D11) met by ordinary CI on branch pushes plus the local `prefrontal check`?
4. **Explicit commit in `/resubmit`.** Should `/resubmit` accept an explicit commit, or only the head?
