# Plan 3: Snapshots and the ledger

## Goal

Capture the agent's working tree as a snapshot without touching its branch, and freeze each submission's identity at intake. Submissions come from three places: the command line, draft-to-ready, and `/resubmit`. Then read the pull request and CI records back as the ledger, authenticating every receipt against the run that produced it.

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
- The identity travels as the controller's dispatch inputs. A re-run reuses the original inputs, so queuing, retries, and deduplication all see the same submission (plan 2).

**Intake paths.** All of them end in a controller dispatch on main.
- **Command line:** `prefrontal submit` resolves the identity, prints it, and sends `repository_dispatch` (`type: prefrontal-submit`, identity in `client_payload`).
- **`prefrontal-relay.yml`** (template in `reflection/workflows/`, main's copy, never checks out pull request code), with `permissions: {contents: read, statuses: read, actions: write}`:
  - `pull_request_target` with `types: [ready_for_review]`
  - `issue_comment` starting `/resubmit`, where the author must be the pull request's author or the operator
  - `repository_dispatch`

  For the first two, the relay resolves the identity from the head commit and the event timestamp. For `repository_dispatch`, it takes the carrier commit, task, milestone, and `registration_hash` from `client_payload`. It recomputes `tree` from the carrier commit itself, ignoring any tree the client supplies. It checks that `registration_hash` names a registration for the task in main's registry, current or superseded, and refuses the payload otherwise. It never rebinds a candidate to a newer registration: a superseded hash is passed through, and `admit` refuses it (plan 2). It then recomputes the submission id from those fields, which matches the id `prefrontal submit` printed whenever the client was honest about the tree. It then dispatches the controller with `GITHUB_TOKEN`; GitHub lets a `workflow_dispatch` sent with that token start a run. The worker's credential needs no Actions write permission (plan 9). `admit` re-checks that the carrier's tree equals `tree` (plan 2).
- **The relay stamps `intake_at`** from the triggering event and ignores any time the client supplies. `admit` (plan 2) re-checks that `milestone` was the current milestone at `intake_at`, and is still current at admission, and refuses otherwise. So a worker can't submit against an already-accepted milestone or skip ahead, and a candidate left in the queue after its milestone was accepted can't replace the accepted snapshot.

**Ledger** (`reflection/ledger.py`, pure functions over fetched records):
- `submissions(task)`, from the run records and admission statuses on the task's anchor commit (plan 2), cross-checked with controller runs where `actions: read` is available, plus snapshot refs, `ready_for_review` events, and `/resubmit` comments. The anchor lets a reader without workflow-run access find level-0 submissions, whose carrier commits are pull request heads. Each submission gets one of these states: admitted, refused (with the reason), dropped before admission, or duplicate of another submission.
- `attempt_number` counts admitted submissions whose receipt is `success`, `failure`, or a timeout classified as failure (plan 2, open question 2). `error` and refusals never count.
- `receipts(task)` returns a receipt only when all of these bind together. The status's `target_url` is never trusted on its own, because the publisher supplies it.
  1. The status creator is the controller App's bot login (`<app-slug>[bot]`), or the check run's `app.id` is the controller App's id, and its context is `prefrontal/...`. *(Amended 2026-11-19: it was `github-actions[bot]`, which any workflow in the work repository posts as. See plan 2's amendment.)*
  2. The run id and run attempt in the status description name a run in the controller repository whose `path` is the controller workflow, with `head_branch == main`. The event depends on plan 2's open question 7; it is no longer necessarily `workflow_dispatch`.
  3. That run's own `receipt.json` artifact names the same submission id, registration hash, milestone, tree, run attempt, and outcome as the status, and the status's commit is the receipt's carrier commit, whose tree is the receipt's tree.

  Anything else is "not a receipt". This covers D12, a status pointing at an unrelated main run, and statuses the worker forges.
- `operator_decision(task)` finds the operator's review (`APPROVED` or `CHANGES_REQUESTED`) whose `commit_id` has a tree equal to an accepted snapshot's tree.
- `final_commit_inherits(commit)` returns a receipt only on an exact tree match.
- `resume_context(task)` returns the requirement, scope, registration, prior receipts, and the pull request discussion (D13).

Readers outside the controller run with the operator's token, or the worker's credential, which has Actions read but not write (plan 9). The full three-part check needs `actions: read`. Inside the controller it is available only under plan 2's open question 1, option A. Since the 2026-11-19 amendment, steps 2 and 3 read runs and artifacts in the controller repository, which the worker's credential can't reach. How worker-side readers authenticate a receipt is plan 2's open question 11.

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
| D12 | A status naming a legitimate main run whose `receipt.json` is for a different submission or outcome is excluded. So is a status whose run is on a branch, and a status created by the bot |
| D13 | `resume_context` returns only recorded facts |
| S3 | The operator's review on a matching tree is recorded as the operator's decision. A review on a non-matching tree is ignored |
| (unit) | A tracked file matching `.gitignore` is in the snapshot tree. The worker's `HEAD`, index, and `git status` are unchanged after a snapshot |
| (queue) | A run cancelled before admission shows as "dropped before admission" and charges nothing |

## Dependencies

- Plan 2: the statuses, run names, and `receipt.json` it authenticates.
- Plan 9: worker credentials, and the relay as the only dispatch path.

## Open questions

1. **Deleting snapshot refs.** As I understand it, rulesets cover branches and tags but not `refs/prefrontal/*`, so a worker with contents write could delete or move a snapshot ref. This is untested. Options:
   - (a) Accept it: receipts name the tree and carrier commit, and `receipt.json` keeps them.
   - (b) Use `refs/tags/prefrontal/...` so a tag ruleset can protect them. This changes the spec's ref name.
2. **Duplicates.** Does a duplicate skip verification and post a status pointing to the existing submission? Or does it run as a verification retry, with a new receipt and no attempt?
3. **Informational checks.** Pushes to `refs/prefrontal/*` trigger no `push` workflows. Is "informational checks only" (D11) met by ordinary CI on branch pushes plus the local `prefrontal check`?
4. **Explicit commit in `/resubmit`.** Should `/resubmit` accept an explicit commit, or only the head?
