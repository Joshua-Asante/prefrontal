VERDICT: AGREE

REASONS:

- Q7 gives the relay only `contents: read`. The controller App has Commit statuses access, and the task’s anchor commit holds the rule-acceptance statuses that determine the current milestone. (`docs/setup/controller-app.md:55`, `docs/setup/controller-app.md:112`, `docs/plans/02-trusted-controller.md:175` at `78937a1`)
- Admission check 5 already answers both questions. A client-named milestone must match the milestone at `intake_at` and still be current at admission. A candidate that became stale in the queue costs no attempt. (`docs/plans/02-trusted-controller.md:161` at `78937a1`)
- For `ready_for_review` and `/resubmit`, #47 derives the milestone and submission ID before duplicate detection. Preserving the original `intake_at` lets a redelivery retain its ID even after the chain advances. (`docs/plans/03-snapshots-and-ledger.md:27–30`, `:81–82` at `27cff16`)
- One timing conflict needs an explicit edit. Plan 2 expects the submission ID in both the workflow run name and `admit`’s first status. On the two empty-milestone paths, that ID becomes available only after `admit` reads the ledger. (`docs/plans/02-trusted-controller.md:144`, `:170` at `78937a1`)

CONDITIONS: Update #47 from `main`, remove the pending wording in plans 2 and 3, and record the delegated decision with Joshua’s exact words in `docs/rulings.md`. Use an identifier available at dispatch, such as `relay_run`, for early correlation and attach the submission ID once resolved. Merge only after `pytest`, `pytest-windows`, and the required reviews are clean on the new head and required threads are resolved.