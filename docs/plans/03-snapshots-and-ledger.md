# Plan 3: Snapshots and the ledger

## Goal

Capture the agent's working tree as a snapshot without touching its branch, and submit it. Submissions come from three places: the command line, draft-to-ready, and `/resubmit`. Then read the pull request and CI records back as the ledger: submissions, attempts, duplicates, receipts, rule acceptances, and the operator's decision on a final commit whose tree matches.

## Spec sections

- Works during the run, and "What counts as a submission"
- Evidence and the receipt: the three records and "The pull request and CI records are the ledger"
- Lifecycle (every event row) and the attempt rules
- Before any build, implementation defaults: "Duplicate delivery", "Worker identity", and "Rule acceptances"

## Interfaces

**Snapshot** (`reflection/snapshot.py`):
- `snapshot(task) -> Snapshot(tree, commit, ref)` works in a temporary index (`GIT_INDEX_FILE`):
  1. `git add -A` (respects `.gitignore`)
  2. `git write-tree`
  3. `git commit-tree <tree> -p <pinned base or previous snapshot>`
  4. `git push origin <commit>:refs/prefrontal/<task>/<n>`

  The agent's branch, index, and working tree are untouched.
- The identity is the tree hash. The carrier commit exists only because GitHub commit statuses attach to commit SHAs, not to trees.
- `n` is the next free number from `git ls-remote`.

**Submission paths.** All three end in a controller dispatch on main.
- **Command line:** `submit(task, snapshot)` sends the dispatch. The mechanism is plan 9's choice: either the bot sends `workflow_dispatch` directly, or it sends `repository_dispatch` to a relay on main.
- **`prefrontal-relay.yml`** (template in `reflection/workflows/`) runs main's copy for every trigger and never checks out pull request code:
  - `pull_request_target` with `types: [ready_for_review]` submits the head commit's tree.
  - `issue_comment` whose body starts with `/resubmit` submits the head commit's tree. The comment author must be the pull request's author or the operator.
  - `repository_dispatch` with `type: prefrontal-submit`.

  The relay dispatches the controller with `GITHUB_TOKEN`. GitHub lets a `workflow_dispatch` sent with that token start a run.

**Ledger** (`reflection/ledger.py`, pure functions over fetched records):
- `submissions(task)`, built from the snapshot refs, controller runs, `ready_for_review` timeline events, and `/resubmit` comments
- `attempt_number(task, milestone, tree)` counts earlier submissions whose receipt is `success` or `failure`, never `error`
- `duplicate_of(task, registration, tree)` matches the same tree under the same registration. The same tree under a superseding registration is a new submission.
- `receipts(task)` returns only statuses that pass every one of these checks:
  - creator is `github-actions[bot]`
  - context is `prefrontal/...`
  - `target_url` resolves to a run whose path is the controller workflow, with `head_branch == main` and `event == workflow_dispatch`

  Anything else is "not a receipt" (D12, and statuses the bot forges itself).
- `operator_decision(task)` finds the operator's review (`APPROVED` or `CHANGES_REQUESTED`) whose `commit_id` has a tree equal to an accepted snapshot's tree. Reviews by anyone else, or on a non-matching tree, don't count.
- `final_commit_inherits(commit) -> receipt | None` returns a receipt only on an exact tree match.

**`reflection/github.py`**: a thin `urllib` REST client. The token comes from `GITHUB_TOKEN` in CI, or from an environment variable for the command line.

## Files

- `reflection/snapshot.py`, `reflection/ledger.py`, `reflection/github.py`
- `reflection/workflows/prefrontal-relay.yml`
- `tests/test_snapshot.py` (temporary git repos with a bare remote), `tests/test_ledger.py` (recorded API fixtures)

## Tests

| Case | Test |
| --- | --- |
| D8 | After a passing tree, a changed tree gets no inherited receipt. A final commit with a different tree finds no receipt |
| D10 | The same tree submitted twice gives one submission and one attempt |
| D11 | `snapshot` without `submit` creates a ref and nothing else: no status and no attempt. A push to the pull request branch is not a submission |
| D12 | A status whose run has `head_branch != main`, or whose creator is the bot, is excluded from receipts |
| D13 | `ledger.resume_context(task)` returns the requirement, scope, registration, prior receipts, and the pull request discussion, and nothing that isn't recorded |
| S3 | The operator's review on a matching tree is recorded as the operator's decision. A review on a non-matching tree is ignored |
| (unit) | Snapshotting leaves `git status`, `HEAD`, and the index of the worker's checkout unchanged |

## Dependencies

- Plan 2: the statuses it reads, and the dispatch target.
- Plan 9: bot identity, the token, and the dispatch mechanism.

## Open questions

1. **Status carrier.** The spec says a snapshot is "captured as a tree hash and pushed to a hidden ref", and the result is "a commit status on the snapshot". GitHub statuses need a commit, so this plan wraps the tree in a carrier commit. Is that an acceptable reading?
2. **Deleting snapshot refs.** I understand rulesets cover branches and tags but not custom refs like `refs/prefrontal/*`, so the bot could delete or move a snapshot ref. This is untested. Options:
   - (a) Accept it, since receipts name the tree and the carrier commit.
   - (b) Put snapshots under `refs/tags/prefrontal/...` so a tag ruleset can block deletion and updates. This changes the spec's ref name.
3. **Duplicate behaviour.** Does a duplicate delivery skip verification entirely and post a status pointing to the existing submission? Or does it run as a verification retry, with a new run, a new receipt, and no attempt?
4. **Informational checks.** Pushes to `refs/prefrontal/*` trigger no `push` workflows. Is "informational checks only" (D11) met by ordinary CI on branch pushes plus the local `prefrontal check`? Or should snapshots also get an informational controller run?
5. **Explicit commit in `/resubmit`.** Should `/resubmit` accept an explicit commit (`/resubmit <sha>`), or only the head?
