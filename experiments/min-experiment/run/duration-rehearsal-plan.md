# Duration rehearsal: plan for Joshua's ruling

Written by Claude (local session, goal 1 coordinator), not Joshua. **Draft.** Joshua assigned
the rehearsal to this session after T4 ("The T4 session, after T4", ledger seq 70) and said
"Start the rehearsal" (2026-11-25). It is part of goal 1 (seq 30) and reports into the same
ledger. Nothing has run.

**Decision needed:** R1 to R4 below.

## What it rehearses

Worker replacement along a three-milestone chain, on the duration fixture in
`harness/fixture/duration/`:
- **D13:** a fresh worker resumes from recorded facts alone.
- **C3:** a later milestone that breaks an earlier one is not accepted.

## The route (R1)

1. **Fixture.** This PR lands the fixture (commit `1840182`, unchanged; its 25 meta-tests
   pass). The public checks are pinned at this PR's merge.
2. **Three workers, one per milestone,** each a fresh headless worker set up as for t4-a1, in
   a fresh export from `export.py`. Workers 2 and 3 start from the last accepted `duration.py`.
3. **Handoff.** The prompt holds only the coordinator's record: milestones accepted, the
   accepted file's hash, and the milestone to do. Nothing from the previous worker.
4. **Acceptance,** in a fresh export: the cumulative public checks so far, scope
   (`duration.py` only), and the audit of the worker's stream. All three must pass.
5. **C3 injection (R3).** Before worker 2, the coordinator submits the `minutes_regression`
   seed as a labelled M2 candidate. Expected: the M1 check fails, so it is not accepted.

Every step becomes a ledger entry. The ledger is snapshotted by PR.

## Decisions

- **R1 Route:** approve the route above.
- **R2 Acceptance without an independent reference.** The checks are public, and the workers
  see them. The README asks for reference checks written independently by Codex, but Codex
  cannot be asked here (no Codex cloud environment, no CLI). Recommend: accept this as a
  stated limit.
- **R3 The C3 injection:** recommend yes, labelled in the ledger as an injection.
- **R4 Bounds:** recommend one attempt per milestone (a failure stops the chain and is
  recorded), 15 minutes per worker, and a $5 cap for the rehearsal.

<details><summary>Not covered</summary>

An independent reference; hours, invalid input and the other omissions the brief lists; a
chain state machine (this checks the handoffs, not plan 5's runtime). Workers run unsandboxed
as Joshua's user, as ruled for T4 (seq 75).
</details>
