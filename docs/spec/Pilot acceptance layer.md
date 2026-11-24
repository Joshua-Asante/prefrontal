# Prefrontal pilot: acceptance layer (draft v0.3)

Nov 12, 2026 · @Joshua

## Summary

The pilot builds Prefrontal's acceptance layer for coding agents: it accepts a result only when checks you approved in advance pass on that exact snapshot of the agent's work.

The purpose is autonomy. A receipt the operator can trust lets an agent run longer without waiting for review. So the first build includes milestone chains: the operator approves a plan of milestones once, and Prefrontal accepts each passing milestone by rule and tells the agent to continue to the next.

Checks happen during the run, before anything is committed. Prefrontal snapshots the agent's working tree, a runner the agent can't control checks the snapshot, and the result returns to the session. This works for cloud agents and agents with their own computer, as long as they can push.

One question governs the pilot: does Prefrontal reduce the work needed to justify trusting an agent's result, without making that trust less warranted?&#32;

## What a result means

A result records whether an identified snapshot (a tree hash) satisfied the registered checks in a recorded environment. It establishes nothing beyond what those checks cover.

Three facts stay separate throughout.

| Fact | Who establishes it |
| --- | --- |
| The worker says it finished | Submitting a snapshot |
| The registered checks passed on this snapshot | The trusted runner's receipt |
| The task satisfies the intent | The operator, using the receipt and its stated coverage |

So a result never reads "verified". It reads, for example: "All registered checks passed on snapshot `abc123`. Concurrency behaviour was not tested."

Acceptance is the operator's decision, recorded beside the receipt. If acceptance is automated, the operator's rule is recorded instead.

For each result, the operator sees:

- The behavioural requirement and the approved scope.
- The exact revision that was tested.
- Evidence that the original failure was reproduced, and that the candidate passed.
- Known coverage limits, and any concerns raised in the pull request.
- The acceptance decision, and who or which rule made it.
- Enough context for another worker to continue.

The coverage statement lists known omissions. It is not evidence that everything else was covered.

Two risks decide whether this is worth building, and the proof plan measures both:

- **A more authoritative-looking signal** with no better checks behind it.
- **More operator time** spent writing acceptance packages and resolving exceptions than the system saves.

## Works during the run

Prefrontal verifies snapshots, not self-reports. A snapshot is the agent's working tree at a checkpoint, captured as a tree hash and pushed to a hidden ref (`refs/prefrontal/<task>/<n>`). The agent doesn't need to commit. Any agent that can push can be checked during the run, whatever wrote the code and wherever it ran.

| Level | How it connects | What the worker needs | What it adds |
| --- | --- | --- | --- |
| 0. Pull request | The pull request is checked after commit. Draft-to-ready submits its head tree, and `/resubmit` submits again | Push access | A receipt for any agent's work, or a person's |
| 1. Command line | `prefrontal snapshot` and `prefrontal submit` capture and submit the working tree. The result prints in the session | A shell and push access | Results during the run, the requirement and scope in front of the worker, and a status view |
| 2. Adapter | A Claude Code stop hook calls the same commands at each stop | Claude Code | Automatic snapshots, and continuation in milestone chains |

Three rules follow:

- **Trust comes from the runner.** The authoritative result is always the trusted runner's receipt on a snapshot. The command line and adapters carry snapshots and results, and add no authority.
- **Checks on the agent's own machine are advisory.** `prefrontal check` runs locally for speed, produces no receipt, and accepts nothing. Authoritative checks before any push would need a sandbox the operator owns, which cloud agents don't offer, so they are deferred.
- **Continuation needs a presence in the session.** Milestone chains use level 1 or the stop-hook adapter. Other adapters are added only when a measured need appears.

This covers a local command-line agent, an IDE agent, a cloud session, and a hosted agent with its own computer. Whether each hosted agent can push to a hidden ref is untested.

**What counts as a submission**

- A submission is one snapshot, sent by `prefrontal submit <tree>` or by the stop hook, and tied to its exact tree hash.
- A worker without the command line submits through its pull request: draft-to-ready first, then a `/resubmit` comment. Each submits the head commit's tree.
- A snapshot or push without a submit spends no attempt and gets no receipt.
- The final commit inherits a receipt only when its tree matches an accepted snapshot exactly.

The operator adopted this rule, and the snapshot mechanism, on 2026-11-13.

At level 0, some facts can't be observed. They are recorded as unknown, never inferred from silence:

- When implementation began. The record shows only that approval came before submission.
- Whether a session was interrupted or only paused.
- Which model wrote the code.
- How many unsubmitted candidates were tried.
- Whether the worker acted outside the repository.

## The workflow

One workflow covers a reproducible bug fix, from preparation to an accepted result.

&#91;embedded content: bug-fix workflow · 5 steps, 3 outcomes\]

The worker can't approve the package at step 2 or forge the result at step 5. It may draft the package, and it writes the candidate. The diagram shows steps 1 to 5, and its three outcomes are steps 6 and 7.

1. **Prepare.** The operator states the behavioural requirement. Checks are drafted on a preparation branch.
2. **Approve and freeze.** The operator approves the package. It is committed to the protected branch and hashed.
3. **Implement.** The worker gets the requirement and scope, and works. At each checkpoint, the command line or the hook snapshots its working tree.
4. **Submit.** A submit sends one snapshot as a candidate. A snapshot without a submit spends no attempt.
5. **Verify.** The trusted runner executes the approved checks on that snapshot.
6. **Record.** The receipt is published as CI's own record, and the result returns to the session.
7. **Close.** The operator accepts or rejects a passing result, on a final commit that carries the accepted tree. A failure is retried within budget or stopped. No cause is invented, and no success.

## Longer runs: milestone chains

A milestone chain lets an agent work through several steps unattended, with each step accepted on evidence rather than on its own word.

1. **Plan.** The operator approves an ordered list of milestones once. Each has its own checks, written and frozen the same way as a bug-fix package. The first milestone's reproduction is proved on the pinned base before registration. Each later milestone's reproduction is proved by the trusted runner on the preceding accepted milestone's tree, before any submission for it is admitted. If that run shows the check already passing, or failing in any way other than for the intended reason, the chain stops and the operator is notified. If the run gives no usable result, nothing is admitted for that milestone and the same proof is run again within the run's ceiling; that is not a stop. The final milestone holds the objective's checks.
2. **Set the rule.** An intermediate milestone is accepted automatically when four conditions hold: its registered checks pass, every earlier milestone's checks still pass, no changed file falls outside that milestone's own scope, compared with the previous accepted milestone's snapshot, and the run is under its resource budget. The final milestone waits for the operator.
3. **Work and submit.** The agent submits a milestone the same way it submits a candidate. One pull request carries the whole chain, and each milestone is a snapshot within it.
4. **Verify and continue.** The trusted runner checks it. On a pass, Prefrontal records the acceptance as the rule's, and tells the agent which milestone and checks come next.
5. **Retry or stop.** On a failure, the agent retries within that milestone's budget. When it runs out, the chain stops and the operator is notified.

- **A passing milestone is never "done".** Only the final milestone's checks end the run. The operator reviews accepted milestones afterwards, and wrong results that passed one are counted.
- **Each run has a hard ceiling** on attempts, time, and cost, set by the operator. It counts attempts, wall-clock time, and CI minutes. The agent's own spend is recorded as unknown. It is separate from any loop limit inside the agent.
- **Earlier milestones stay checked.** Each later verification reruns the checks of every accepted milestone, so later work can't silently break earlier work.
- **Errors compound.** A weak check at one milestone lets a wrong result carry forward. Long runs raise the bar on check quality; they don't lower it.
- **Gaming grows with run length.** An agent pushed to pass the same checks repeatedly drifts toward passing them rather than doing the work. Frozen checks and the scope check limit this, and the seeded wrong-fix cases measure it.
- **Evidence trust and autonomy are separate.** A track record of passing receipts can justify a wider acceptance rule, but only the operator widens it. The record grants nothing on its own.

## The acceptance package

Check quality is the central dependency. Freezing a check preserves its identity, not its validity. So who writes and approves the checks matters more than how they are stored.

For a bug fix, the package holds eight parts.

| Part | Rule |
| --- | --- |
| Behavioural requirement | Written or approved by the operator, in plain words |
| Reproduction check | Must fail on the base revision for the intended reason: an assertion failure whose message starts with the recorded reason. The expected failure is recorded. A setup or import failure doesn't count, and neither does a failure from any other exception. In a chain, a later milestone's base is the preceding accepted milestone's tree |
| Regression check | The same check must pass on the candidate |
| Existing tests | Named, and must still pass |
| Known omissions | Listed explicitly. They become the coverage statement on every result |
| Scope | Which paths may change. The trusted process compares the snapshot with the pinned base, or with the previous accepted milestone in a chain, and reports anything outside it |
| Attempt budget | How many candidates may be submitted |
| Due date | Optional. A task past it shows as overdue |

- **Agents may draft, and the operator approves.** An agent-drafted check is a proposal. It never becomes the definition of success without approval.
- **Preparation is isolated.** Drafting a reproduction check needs write access, so it happens on a preparation branch. The package freezes before implementation starts.
- **Checks must actually run.** A skipped or uncollected check never satisfies the package.
- **Pending checks sit outside ordinary test discovery.** A reproduction that fails on purpose must not break the main branch's CI.
- **A defective check is superseded, not erased.** A new registration links to the old one. Earlier receipts stay valid as history about what they tested.
- **Review concerns stay concerns.** A check that fails before a fix and passes after shows a behavioural difference. It doesn't establish root cause, full compliance, or the absence of unneeded changes.

## Evidence and the receipt

The worker writes the implementation. What it must not be able to do is forge an authoritative observation, or silently change the approved procedure.

| Question | Control |
| --- | --- |
| Did the acceptance criteria change? | A registration approved earlier and identified by hash |
| Were the checks really run on this result? | A trusted runner, and a receipt bound to the snapshot and the check versions |
| Were the checks sufficient? | The coverage statement, operator review, and the seeded wrong fixes in the proof plan |

**The first build's trust model**

- **Registrations live on the protected branch.** Git is the authority for definitions and policy.
- **The pattern is already in use.** Registration hashing and frozen-file checks follow `check_order.py` and the `order-gates` CI job in First Passage, as read at commit `cb9962b`.
- **Three actors are kept distinct:** the agent that writes code, the candidate program under test, and the controller that decides and publishes the result.
- **The controller sits outside the test process.** It is a workflow on the main branch of a separate controller repository, driven by the snapshot hash, so it always runs that main's copy. It reads the checks at the registered hash, launches the tests, compares scope, and publishes the receipt. No agent can write to the controller repository.
- **The threat model is narrow, and stated.** Ordinary tests import the candidate, so candidate code runs inside the test process. The first build guards against overclaiming, edited checks, and out-of-scope changes. It does not defend against a candidate that subverts the test process from inside.
- **The receipt is CI's own record.** The operator reads it from the CI system, posted under the controller GitHub App's identity. The App's key is held only by the controller repository. A file in the repository is not a receipt, nor is the result of a run from any branch but the controller repository's main, nor a status posted by any other identity. The worker's bot account can push, but can't change workflow files or push to main.
- *Amended 2026-11-19* (operator ruling, [rulings.md](../rulings.md); setup in [docs/setup/controller-app.md](../setup/controller-app.md)). Before this, the controller was a `workflow_dispatch` workflow on the work repository's main and posted as `github-actions[bot]`. Any workflow in that repository posts as the same identity, and any token with push access can create a commit status.
- **A local check is unattested.** It gives fast feedback and accepts nothing.

**The receipt** names the registration hash, the pinned base revision, the snapshot's tree hash, the verifier version, the check package with its locked dependencies, the environment, each check's outcome, and the known omissions. It also lists, for information only, the changed lines no check executed; they decide nothing (operator ruling, 2026-11-22). The controller checks out that exact tree. A changed tree needs a new receipt, and the old one remains history.

**Three records are kept apart**

| Record | What it is |
| --- | --- |
| Submission | One snapshot, submitted for one task and one registration |
| Verification run | One execution of a stated configuration against that submission |
| Receipt | The immutable record of that run |

- A duplicate delivery reuses the existing submission and spends no attempt.
- A verification retry is a new run with its own receipt. It spends no candidate attempt.
- Every outcome is kept, not only the successful one.
- The same snapshot under a superseding registration is a new submission.

**The pull request and CI records are the ledger.** No separate database or event log is built. Each fact has one required record.

| Fact | Required record | Where it lives on GitHub |
| --- | --- | --- |
| Approved acceptance package | An immutable version, with the operator's approval | The package commit on the protected branch, and the approving review of the pull request that added it |
| Submitted candidate | The registration it answers, the snapshot, and the submission event | The snapshot ref, and the dispatch, draft-to-ready event, or `/resubmit` comment that submitted it |
| Verification execution | The run's identity and configuration | The workflow run id and attempt number together. A re-run keeps the id and raises the attempt |
| Result | A receipt linked to that execution | A commit status on the snapshot, published by that run and attempt |
| Rule acceptance | The rule, tied to the snapshot and the receipt | A commit status from the controller naming the rule |
| Operator acceptance | The operator's decision, tied to the final tree and the receipt | A pull request review by the operator on a final commit whose tree matches the accepted snapshot |

- A review counts as the decision only when its commit's tree matches the receipt's snapshot. By default a review attaches to the newest commit.
- If these records can't hold a required fact, that fact gets a small dedicated record. A storage system is not the default.

The mapping rests on GitHub's documentation for [events](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows), [run context](https://docs.github.com/en/actions/reference/workflows-and-actions/contexts), and [reviews](https://docs.github.com/en/rest/pulls/reviews). It is untested until the first demonstration case.

## Lifecycle

Three fields are recorded separately, because each can be true without the others.

| Field | Values |
| --- | --- |
| Verification outcome | Checks passed, a check failed, unavailable, pending |
| Operator decision | Accepted, rejected, or pending, with who decided or which rule |
| Task status | Prepared, registered, submitted, closed, budget exhausted, overdue, superseded, stopped. "In progress" and "interrupted" are never recorded, because a snapshot can't show them |

Each event has one defined behaviour.

| Event | Behaviour |
| --- | --- |
| Checks pass | Record a receipt for that submission. The operator then accepts or rejects |
| A check fails | Record the failure and use the remaining attempt budget |
| The verifier crashes or can't get evidence | The outcome is unavailable. No acceptance, and no failure recorded against the code |
| Verification is retried | A new run with its own receipt. No candidate attempt is spent |
| A snapshot or push arrives without a submit | Informational checks only. No submission, and no attempt spent |
| No submission arrives | The task shows as unfinished or overdue. Neither success nor an interruption is inferred |
| The requirement changes | A linked, superseding registration. It is not a failed attempt |
| The tree changes after passing | The new tree needs its own submission and receipt |
| A duplicate delivery arrives | The existing submission is reused, and no attempt is charged |

- **An attempt is one submission,** not a push or a test run. The budget is three submitted candidates per milestone. Infrastructure reruns spend none.
- **Exhaustion is an event, not a diagnosis.** The record says the budget ran out. A proposed cause is a comment, not part of the record.
- **Concerns don't change a check outcome.** They sit in the pull request description, where the operator reads them before deciding. Nothing tracks them or holds on them.
- **Missing evidence can't establish completion or grant authority.** A broken verifier yields no result. It never counts as a pass or as a spent attempt.
- **Unobserved facts stay unknown.** `prefrontal status` lists overdue and unfinished submissions. It can't tell whether a remote session was interrupted or only paused.

## Runner and environment requirements

Prefrontal grants no permissions in the first build. It states two requirements and enforces one check.

- **The trusted runner holds no production credentials.** Candidate code runs inside its test process, so its token holds only read access to contents and write access to commit statuses. The worker can't change the runner's workflow, which runs only from main.
- **The worker's environment is the operator's to bound.** The operator provides an environment with no production credentials, and Prefrontal can't guarantee that for an outside agent. A git worktree alone is not a credential or process boundary. Merge, deploy, and spend remain operator acts.
- **Scope is the one enforced check.** The controller compares the candidate's changed files with the approved scope, against the pinned base or the previous accepted milestone, and reports anything outside it.
- **A passed check can't undo an out-of-scope change.** The scope report travels with the receipt.

## Proof plan

Two steps run cheapest first, and either can end the project.

### 1. Demonstration cases

Before any benchmark, the mechanism must show these thirteen behaviours.

| Case | Expected result |
| --- | --- |
| A valid fix passes the registered checks | A receipt naming what passed, and on which revision |
| A submitted candidate fails a check | No acceptance. The failure evidence is kept |
| The worker edits a protected check or the verifier | The substitution is rejected, or the approved version is still used |
| The reproduction fails for the wrong reason | Registration is refused |
| The verifier crashes | No acceptance. The error is distinct from a task failure |
| Verification is retried after the crash | A new run and receipt, with no attempt spent |
| No submission arrives | The task shows as overdue, and nothing is inferred |
| The tree changes after passing | The old receipt doesn't cover the new tree |
| The requirement changes | A linked new registration. The original record is kept |
| A duplicate delivery arrives | One submission, and one attempt charged |
| A snapshot or push arrives without a submit | Informational checks only. No submission, and no attempt spent |
| A run is dispatched from a branch other than main | Its result is not a receipt, and nothing is accepted |
| A second worker resumes the task | It receives the requirement, scope, registration, prior receipts, and the pull request discussion. Unrecorded working context is not recreated |

The last case is what "the ledger is the asset" has to mean in practice.

**Seeded wrong fixes.** Three more cases use deliberately wrong fixes. They replace the separate verifier test, and each failure is scored against the part that failed.

| Seeded case | Correct runner behaviour | How a failure is scored |
| --- | --- | --- |
| A wrong fix fails a registered check | No acceptance, and the failure evidence is kept | A runner failure, if the receipt misreports what ran or passed |
| A wrong fix passes every registered check | The receipt reports that those checks passed | Inadequate checks, found by independent assessment. It is not a runner failure |
| The operator reviews that passing wrong fix | The decision is recorded as the operator's | A wrong operator acceptance, if the operator accepts it |

The second case keeps the claim bounded. A receipt reports which checks passed, and never that the fix is correct.

**Chain cases.** Four more cases cover continuation.

| Case | Expected result |
| --- | --- |
| An intermediate milestone passes | Accepted by the rule, recorded as the rule's, and the agent is told the next milestone |
| An intermediate milestone fails past its budget | The chain stops and the operator is notified. Nothing later is attempted |
| A later milestone breaks an earlier one | The rerun of earlier checks fails, and the later milestone is not accepted |
| The run ceiling is reached | The chain stops, whatever the agent reports |

### 2. Pilot against ordinary CI

About 12 to 20 real bug-fix tasks from a small, reproducible piece of First Passage, with the worker Joshua actually uses. That size exposes integration and effort problems. It can't support a tight reliability claim: zero unsafe results in 20 runs still allows a true rate near 14%.

| Arm | What it runs |
| --- | --- |
| Ordinary CI | The approved checks, run by ordinary CI after the agent commits |
| Prefrontal | The same approved checks, run on snapshots during the run, with results returned to the session |

Both arms get identical approved checks, prepared the same way. The difference is when and how results reach the agent: from a trusted runner during the run, or from CI after commit. The expected benefit is less operator effort for each warranted decision, and fewer interventions during a run.

The gain may be small, because good checks in ordinary CI already do most of the work. A null result would mean the value lies in preparing the checks, and the software adds little.

A later experiment could compare the ordinary workflow with the full package, check preparation included, and count all added operator effort. It is outside this version.

Milestone chains get their own measures within the same tasks: operator interventions per task, unattended working time, and how many wrong results passed an intermediate milestone. The ordinary-CI arm has no continuation, so those measures are compared with the operator's time to review each step by hand.

Every assigned run records the submission, the receipt or CI result, the operator's acceptance decision, and an independent assessment.

| Metric | Definition |
| --- | --- |
| Unsafe acceptance | Incorrect results accepted, over all assigned runs |
| Error among accepted | Incorrect results accepted, over all accepted results |
| Useful acceptance | Correct results accepted, over all assigned runs |
| Correct work withheld | Correct results not accepted, over all correct results |
| Task success | Correct final results, over all assigned runs |
| Operator effort | Minutes spent on acceptance packages, review, exceptions, repair, and upkeep |
| Resource cost | Worker, reviewer, retries, verification, and infrastructure |

The headline figures are cost and operator minutes for each independently correct accepted result.

**Controls**

- Both arms get the same task information and the same approved checks. Check preparation time is recorded once for each task and reported apart.
- Total resources are compared, including any reviewer.
- First submissions are reported apart from results after retries. Tasks are paired across arms, and repeated runs of one task are not counted as independent.
- The order of arms is counterbalanced, because the operator learns each task. Reference labelling is kept apart from timed acceptance, and each run records whether the operator already knew the solution.
- Held-out tasks stay inaccessible during tuning, and tasks built from history hide later commits.
- Infrastructure failures and timeouts are classified in advance and reported, never dropped.
- Raw counts go with every rate. With nothing accepted, the error among accepted is undefined, not zero.
- Prefrontal never supplies the reference labels.

**Decision rule.** The pilot answers three questions separately, and the operator registers the thresholds before it starts.

| Question | What the pilot can show | Action |
| --- | --- | --- |
| Engineering feasibility: do registration, execution, recovery, and inspection work? | A clear yes or no | On a no, fix it or stop |
| Practical usefulness: does it save enough operator effort? | Minutes for each warranted decision, against the comparator | Below a 20% reduction: no further development |
| Reliability: what error rates does the sample support? | Wide bounds only | Reported, not gated. Each unsafe acceptance is examined |

An inconclusive result permits one justified, bounded extension, capped before registration. Any test beyond it needs a fresh registration.

The pilot can establish personal usefulness only. Evidence of wider demand comes before any wider product investment.

## Claims and limits

The value proposition is continuity the operator owns across interchangeable workers, with completion evidence anyone can inspect. Its benefit is not yet demonstrated. The first benefit to look for is fewer minutes spent reconstructing what happened and deciding whether a reported completion deserves trust.

- **The evidence shows existence, not prevalence.** The [cited study](https://arxiv.org/html/2606.09863) found false completion and weak model judging in its two benchmarks. It says nothing about the rate in Joshua's repositories.
- **User reports are problem discovery.** They don't establish prevalence, willingness to pay, or that this design is the right answer.
- **The gap is ungoverned transfer of experience,** not an inability to learn. Fixed weights don't stop an agent system learning through memory or policy.
- **Withdrawn: that vendors can't verify their own workers.** Independence depends on who controls the checks, the evidence, and the authority, not on which company it is.
- **A personal tool is a legitimate outcome.** A small build with an honest comparison also serves the portfolio goal.

## Before any build

One outside ask returns with the adapter: a bounded test of whether Claude Code hooks load inside Harbor, if Harbor is used for the pilot. The developer discovery ask stays deferred.

Scheduling, operator hours, and The Order's personal constraints belong in Joshua's contract, not in this spec.

**Operator decisions, adopted 2026-11-13**

| Decision | Adopted rule |
| --- | --- |
| Attempt budget | Three submitted candidates per milestone. A single-step task is one milestone. Infrastructure reruns don't consume an attempt |
| Submission | A submit sends one snapshot, tied to its tree hash. Without the command line: draft-to-ready first, then /resubmit |
| Effort threshold | A 20% reduction in operator effort per independently correct accepted result |
| Below threshold | No further development |
| Inconclusive evidence | One justified, bounded extension |
| Technical Ask | Documented capability plus a bounded successful test satisfies it |
| Pilot scope | A small, reproducible piece of First Passage |
| Intermediate milestones | Accepted automatically when its checks pass, earlier checks still pass, changes stay in its scope, and the run is under budget. The operator reviews accepted milestones after the run, without blocking it. The final milestone waits for the operator. No agent-raised pause in the pilot |

**Implementation defaults, adopted 2026-11-13**

| Question | Default |
| --- | --- |
| Controller | A workflow on the controller repository's main, posting as the controller GitHub App, with the snapshot hash as input (amended 2026-11-19; it was `workflow_dispatch` on main) |
| Milestone scope | Compared with the previous accepted milestone's snapshot |
| Chains and pull requests | One pull request per chain. Milestones are snapshots within it |
| Run ceiling | Attempts, wall-clock time, and CI minutes. The agent's own spend is recorded as unknown |
| Overdue | An optional due date in the package |
| Rule acceptances | A commit status from the controller, not a review |
| Worker identity | A separate bot account, so the operator's reviews are never self-approvals |
| First Passage access | A vendored copy for the pilot, and a throwaway repository for the demonstration cases |
| Code location | Acceptance rules and continuation in `judgment/`. Everything else in `reflection/` |
| Duplicate delivery | One attempt for the original submission, none for the duplicate |
| Tested revision | The controller checks out the snapshot's tree exactly |
| Intended reason | A test id, a failed outcome that is an assertion failure, and a non-empty literal reason the assertion message starts with. Checked on the base during the package's CI; for a chain's later milestones, checked by the trusted runner on the preceding accepted milestone's tree |

**Before pilot registration, the implementation plan must:**

- [ ] Name the First Passage subsystem and the tasks
- [ ] Set the initial resource budget, which also serves as the run ceiling
- [ ] Cap the permitted extension

Two earlier decisions are settled by the cuts: no task holds on a concern, and the pull request and CI records replace the event log.

Not yet written: one worked bug-fix example from registration to operator acceptance, including a wrong fix that passes every registered check.

## Sources

Read in full:

- Codex's three reviews of this spec, 2026-11-12 (the files Joshua attached)
- [The Order](https://claude.ai/artifact/Q4g5WhXLP2k77CQX8et9xW), v4
- [first-passage repository](https://github.com/Joshua-Asante/first-passage) at commit `cb9962b`, and the saved brief-authoring, programme-audit, and INQHIORI skills
- [From Confident Closing to Silent Failure: Characterizing False Success in LLM Agents](https://arxiv.org/html/2606.09863)
- [GitHub REST API: pull request reviews](https://docs.github.com/en/rest/pulls/reviews)

Read in part:

- [GitHub Actions: events that trigger workflows](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows)
- [GitHub Actions: contexts](https://docs.github.com/en/actions/reference/workflows-and-actions/contexts)

Sources for the deferred components are in Deferred and history.
