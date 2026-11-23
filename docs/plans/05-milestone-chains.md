# Plan 5: Milestone chains

## Goal

Let an agent work through an operator-approved list of milestones unattended. Each intermediate milestone is accepted by the operator's registered rule, and only on evidence from the trusted controller. The final milestone always waits for the operator. The chain stops when a milestone's budget or the run ceiling runs out.

## Amendment: proving each milestone's falsifier (ruling 2026-11-21)

Joshua ruled on 2026-11-21 on the change-envelope and plan-gate proposal
([proposal-change-envelope-and-plan-gate.md](proposal-change-envelope-and-plan-gate.md));
his words are in [rulings.md](../rulings.md). This plan now carries decisions 3, 4, 6 and 7:
- **Decision 3.** A receipt reports the registered checks only. Scope is its own field and
  status. Automatic advancement needs both to pass, as `evaluate` below already requires, and
  no consumer infers acceptance from a receipt's conclusion alone.
- **Decision 4.** No operator override of an intermediate milestone in the pilot. The worker
  fixes the tree within budget, or the chain stops. A wrong scope is a new registration.
- **Decision 6.** Each later milestone's frozen reproduction is proved on the preceding
  accepted tree, by its own controller run, before any submission for it is admitted
  (controller integration, steps 1 and 4).
- **Decision 7.** Rollback is a stated invariant, not a field (below).

The change envelope (`must_change`) is parked: `chain.json` and `evaluate` are unchanged by
this amendment.

## Spec sections

- Longer runs: milestone chains (all five steps and the bullets)
- Lifecycle: the attempt rules ("three submitted candidates per milestone")
- Before any build, operator decisions: "Attempt budget" and "Intermediate milestones"
- Before any build, implementation defaults: "Milestone scope", "Chains and pull requests", "Run ceiling", "Rule acceptances", "Code location"

## Interfaces

**`chain.json`** (in `.prefrontal/chains/<id>/`, registered and frozen like a package, per plan 1):
- `id` and `rule` (the rule's name and version, which acceptances record)
- `milestones`: an ordered list. Each holds `id`, `registration` (a package id), `scope`, and `attempt_budget` (3); the last one is marked `final: true`.
- `ceiling`: `attempts`, `wall_clock_minutes`, and `ci_minutes`. These are set by the operator from plan 8's options.

**`judgment/rules.py`** (pure):
- `evaluate(milestone, own_results, earlier_results, scope_report, usage, ceiling) -> Decision(accepted_by_rule: bool, rule: str, unmet: list[str])`
- It accepts only when all four conditions hold: its checks pass, every earlier milestone's checks pass, nothing is outside its scope (compared with the previous accepted milestone's snapshot), and usage is under the ceiling.
- The receipt's uncovered changed lines (plan 2) are shown to the operator and are not a condition (ruled 2026-11-22, [rulings.md](../rulings.md)).
- `final: true` always returns `accepted_by_rule=False`, with "waits for the operator".

**`judgment/chain.py`** (pure, over plan 3's ledger):
- `state(chain, ledger) -> ChainState`: accepted milestones and their trees, the current milestone, attempts used per milestone, and ceiling usage
- `next_instruction(state) -> str`: which milestone and checks come next, or why the chain stopped
- `usage(ledger)` counts:
  - attempts across the chain
  - wall-clock time since the chain registration was merged on main, so time queued counts
  - CI minutes over every controller run for the chain, including infrastructure re-runs, refused runs, and duplicates. Re-runs spend no attempt but do use minutes.

  The source of the CI minutes is run timing under plan 2's open question 1, option A. Under option B, it is the sum of the per-job execution intervals that every controller run records on the anchor commit (plan 2), refused runs included. Time waiting for a runner between jobs is not CI minutes. It counts only toward wall-clock time. The agent's own spend is recorded as `unknown`.
- `remaining(state) -> Budget` gives the attempts left for the milestone, and the wall-clock time and CI minutes left in the run.

**Controller integration (plan 2).** The ceiling is checked before anything is consumed, not after.
1. **`admit`** (before any check runs):
   - refuses if a stop status exists, or the milestone's attempts are spent, or `remaining()` is below the minimum run time
   - refuses a submission for a milestone after the first whose falsifier proof (step 4) is not recorded as proved. No check runs and no attempt is charged (2026-11-21)
   - otherwise sets the `verify` job's `timeout-minutes` and the per-check deadlines from `remaining()`
2. **`verify`** runs the submission's milestone checks (the milestone frozen at intake, plan 3) plus the checks of every milestone accepted before `intake_at`. A hanging check is killed at its deadline.
3. **`publish`** computes scope against the previous accepted milestone's tree, calls `evaluate` with the usage that includes this run, and posts these statuses:
   - `prefrontal/rule/<chain>/<milestone>`: `success` when accepted by the rule, with the rule named in the description
   - `prefrontal/chain/<chain>/<run_id>.<run_attempt>`: the next instruction, or `failure` with "stopped: budget exhausted" or "stopped: run ceiling reached". It is partitioned per run, like plan 2's run records, so a long chain can't reach GitHub's limit of 1,000 statuses per context. The chain's state is the latest of these by creation time, and a stop in any of them is final.
4. **Proving the next falsifier** (2026-11-21). After a non-final milestone is accepted by rule, a separate controller run proves the next milestone's frozen reproduction (plan 1) on the accepted tree.
   - It is a mode of the controller workflow, behind the same `admit` guard. Its inputs name the chain and the milestone to prove. It takes the tree from the ledger's record of the predecessor's acceptance, never from the request. Anyone who can submit may request it through the relay; the request names no tree and no result.
   - **A proof has an identity:** the sha256 of the chain's registration hash, the milestone, the check's file hash and `test_id`, and the predecessor's accepted tree. The controller computes it; the request does not supply it.
   - It posts `prefrontal/falsifier/<chain>/<milestone>` on the chain's anchor commit, with the proof identity in the description. It posts nothing on the predecessor's carrier commit and changes no receipt, so a fault in the proof cannot touch the predecessor's acceptance.
   - **Four outcomes:**
     - *Proved* (`success`): the check failed by assertion for the stated reason. The chain status names the next milestone, and its submissions are admitted.
     - *Refuted* (`failure`): JUnit records the test as passed. The chain stops: "stopped: next milestone's falsifier already passes".
     - *Unresolved* (`failure`): the check ran and the result is neither a pass nor the intended failure (an `<error>`, a failure from another exception, a message without the reason prefix). The chain stops: "stopped: next milestone's falsifier unresolved".
     - *Unavailable* (`error`): no usable result (a runner crash, a killed container, no JUnit record for the `test_id`). Admission for the next milestone stays closed, the chain is not stopped, and the identical proof may be run again within the run ceiling. There is no operator override and no change to the frozen check.
   - In both stops, no worker attempt is charged, the predecessor's acceptance stands, and a new registration is needed to continue.
   - **A proof is not repeated.** `admit` refuses a request whose proof identity already has a run in flight (a pending record) or a conclusive one (proved, refuted or unresolved). Only an unavailable proof may run again. A refused request costs only its `admit` job's time, as a refused submission does (plan 7, X10).
   - The run's job intervals count toward the chain's CI minutes. It charges no attempt. A check killed at its deadline follows plan 2's open question 2.

**Rollback is a tree-only invariant** (2026-11-21). The state a chain governs is a tree. The restart point after a stop is the last accepted milestone's tree, or the chain's pinned base before the first acceptance. A test checks that the restart point stays fetchable while the chain is open. Resuming needs a new chain registration based on that tree; there is no reopen step and no rollback field.

**Stops are persistent.** A `prefrontal/chain/<chain>/...` stop status, posted on the chain's anchor commit (plan 2), is never followed by a non-stop one. Every later submission, and every re-run of an earlier admitted run, is refused at `admit` without running anything. Restarting means a new chain registration. A stop records the event only, never a cause.

## Files

- `judgment/rules.py`, `judgment/chain.py`
- Changes to `reflection/controller.py` and `reflection/cli.py` (chain fields in `brief` and `status`)
- `tests/test_rules.py`, `tests/test_chain.py`

## Tests

| Case | Test |
| --- | --- |
| C1 | Milestone 1 passes all four conditions: a rule status names the rule, and the chain status names milestone 2 and its checks |
| C2 | Three failed submissions on milestone 1 stop the chain. A submission for milestone 2 is then refused, and nothing later is attempted |
| C3 | Milestone 2 passes its own checks but breaks milestone 1's checks: it is not accepted |
| C4 | Usage reaches the ceiling (attempts, wall-clock time, or CI minutes): the chain stops, whatever the submission says |
| C4 (hanging) | A check that never returns is killed at the deadline derived from the remaining budget. The run doesn't exceed the ceiling by more than `publish`'s own time, and the chain stops if the ceiling is then reached |
| C4 (after) | A submission arriving after the stop is refused at `admit`. No check runs, and no attempt or verification is recorded |
| C4 (retry after stop) | Re-running a run that was admitted before the stop is refused at `admit`. No check runs, and no rule acceptance can follow |
| C3 (stale) | Two trees are submitted for milestone 1 before either finishes, and the first is accepted by rule. The second is refused at `admit` as stale: no check runs, no attempt is charged, and milestone 1's accepted snapshot and the chain's progress are unchanged |
| C4 (refused usage) | Under option B, a series of refused submissions still reduces the remaining CI minutes, through their run records on the anchor |
| (unit) | The final milestone is never accepted by rule. A file outside milestone 2's scope that only milestone 1 changed doesn't count against milestone 2 |
| C1 (next falsifier proved) | Milestone 2's frozen check fails as intended on milestone 1's accepted tree: the proof status is `success`, the chain status names milestone 2, and its submissions are admitted (2026-11-21) |
| C1 (next falsifier already passes) | Milestone 2's frozen check fails on the chain's pinned base but passes on milestone 1's accepted tree. After milestone 1 is accepted, the proof run reports it as refuted, the chain stops and the operator is told, before any milestone 2 submission is admitted. Milestone 1's acceptance stands. A submission of the same tree for milestone 2 is refused at `admit`, no check runs, and no attempt is charged (2026-11-21) |
| C1 (next falsifier unresolved) | The same, with milestone 2's check erroring on import, or failing without the reason prefix, on milestone 1's accepted tree: recorded as unresolved, with a stop reason that differs from "already passes"; no submission is admitted and no attempt is charged (2026-11-21) |
| C1 (proof unavailable) | The proof run crashes with no JUnit record: the status is `error`, admission stays closed, the chain is not stopped, and a second run of the identical proof is admitted. When that run proves the falsifier, submissions are admitted (2026-11-21) |
| C1 (proof not repeated) | A second request for a proof that is in flight, or already proved, refuted or unresolved, is refused at `admit`: no check runs, and only the `admit` job's time is charged. The proof identity changes if the registration, milestone, check or predecessor tree changes (2026-11-21) |
| C1 (proof isolation) | Milestone 2's frozen check hangs, or crashes its container, during its proof run. Milestone 1's receipt, anchor and rule acceptance are unchanged, and nothing new is posted on milestone 1's carrier commit. The proof is recorded as unavailable (2026-11-21) |
| (unit, rollback) | The restart point (the last accepted tree, or the pinned base before the first acceptance) is fetchable while the chain is open (2026-11-21) |

## Dependencies

- Plan 1: chain registration.
- Plan 2: the rule runs inside the controller.
- Plan 3: the ledger.
- Plan 4: chain fields in the command line.

## Open questions

1. **Notifying the operator on a stop.** Spec: "the chain stops and the operator is notified." The controller's token holds only `statuses: write`, so its only output is a commit status. Options:
   - (a) The `failure` status plus `prefrontal status` is the notice.
   - (b) Grant `issues: write` and comment to @-mention the operator.
   - (c) Have the controller run fail so GitHub sends its own notification. That notice goes to the run's actor. When the relay dispatches, that actor is `github-actions[bot]`, so the notice reaches no one.
2. **Timeouts and the budget.** A check killed at its deadline counts toward the milestone's attempts or not, according to plan 2's open question 2. The run ceiling's CI minutes count either way.
3. **When wall-clock time starts.** The plan uses the merge of the chain registration, because implementation start is unknown at level 0. Is that the intended start?
4. **Measuring CI minutes.** This follows plan 2's open question 1: run timing under option A, or the anchor's run records under option B. The per-job records cover every run that starts, refused ones included, and exclude waiting between jobs. They undercount per-job setup by at most three job startups per run. Should the ceiling carry a small margin for that?
5. **How the operator reviews accepted milestones afterwards.** Is `prefrontal status` showing each rule acceptance enough, or is a separate post-run review record needed to count "wrong results that passed an intermediate milestone"?
