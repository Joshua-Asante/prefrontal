# Plan 5: Milestone chains

## Goal

Let an agent work through an operator-approved list of milestones unattended. Each intermediate milestone is accepted by the operator's registered rule, and only on evidence from the trusted controller. The final milestone always waits for the operator. The chain stops when a milestone's budget or the run ceiling runs out.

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
- `final: true` always returns `accepted_by_rule=False`, with "waits for the operator".

**`judgment/chain.py`** (pure, over plan 3's ledger):
- `state(chain, ledger) -> ChainState`: accepted milestones and their trees, the current milestone, attempts used per milestone, and ceiling usage
- `next_instruction(state) -> str`: which milestone and checks come next, or why the chain stopped
- `usage(ledger)` counts attempts across the chain, wall-clock time since the chain registration was merged on main, and CI minutes summed over controller run durations. The agent's own spend is recorded as `unknown`.

**Controller integration (plan 2).** For a chain task, the controller does the following in order:
1. Runs the current milestone's checks plus the checks of every accepted milestone.
2. Computes scope against the previous accepted milestone's tree.
3. Calls `evaluate`.
4. Publishes these statuses:
   - `prefrontal/rule/<chain>/<milestone>`: `success` when accepted by the rule, with the rule named in the description
   - `prefrontal/chain/<chain>`: the next instruction, or `failure` with "stopped: budget exhausted" or "stopped: run ceiling reached"

Once stopped, the controller refuses later submissions for the chain. A stopped chain records the event only, never a cause.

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
| (unit) | The final milestone is never accepted by rule. A file outside milestone 2's scope that only milestone 1 changed doesn't count against milestone 2 |

## Dependencies

- Plan 1: chain registration.
- Plan 2: the rule runs inside the controller.
- Plan 3: the ledger.
- Plan 4: chain fields in the command line.

## Open questions

1. **Notifying the operator on a stop.** Spec: "the chain stops and the operator is notified." The controller's token holds only `statuses: write`, so its only output is a commit status. Options:
   - (a) The `failure` status plus `prefrontal status` is the notice.
   - (b) Grant `issues: write` and comment to @-mention the operator.
   - (c) Have the controller run fail so GitHub sends its own notification. That notice reaches the run's actor, who may be the bot rather than the operator.
2. **When wall-clock time starts.** The plan uses the merge of the chain registration, because implementation start is unknown at level 0. Is that the intended start?
3. **Measuring CI minutes.** Should CI minutes come from run timestamps or the run-timing API? The run-timing API may not be reliable for private repos.
4. **How the operator reviews accepted milestones afterwards.** Is `prefrontal status` showing each rule acceptance enough, or is a separate post-run review record needed to count "wrong results that passed an intermediate milestone"?
