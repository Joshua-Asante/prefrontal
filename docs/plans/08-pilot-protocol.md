# Plan 8: Pilot protocol (options for the operator)

> **Parked in part (operator ruling, 2026-12-13).** "Park First Passage-dependent pilot tasks and configuration. Prefer independent codebases for future validation." Option sets A and B below name a First Passage subsystem and its tasks, so they are parked: no pilot task or configuration is set up on First Passage. They stay as written, as the record of the options. Goal 4's build is only the stale-context slice ([goals.md](../goals.md), goal 4).

## Goal

Present options for the four items the spec requires before pilot registration. These are the operator's decisions, so this plan lays out options and chooses none:
1. Name the First Passage subsystem and the tasks.
2. Set the initial resource budget, which also serves as the run ceiling.
3. Cap the permitted extension.
4. Register outcome thresholds, action windows and the response to each result.

## Spec sections

- Proof plan, step 2: Pilot against ordinary CI (arms, controls, metrics, decision rule)
- Before any build: operator decisions ("Pilot scope", "Practical usefulness", "Inconclusive evidence") and the pre-registration checklist

**Fixed by the spec, and not reopened here:**
- 12 to 20 tasks, paired across the two arms with counterbalanced order
- no further development if the registered usefulness threshold fails
- three attempts per milestone
- one justified, bounded extension

## Option set A: the subsystem

The facts below come from First Passage at `cb9962b`. "Fix commits" counts commits whose message mentions "fix", so it is a rough count.

| Option | Size | History | For | Against |
| --- | --- | --- | --- | --- |
| A1. `scripts/check_order.py` with `tests/scripts/` | 502 lines, stdlib only | 13 commits, 12 mention "fix" | Stdlib and fast. Its tests already use temporary git repos | It is The Order's enforcement gate, so pilot work would sit next to governance code |
| A2. Loaders: `core/tv_export_loader.py`, `core/bar_export_loader.py`, `core/tv_schema.py` | About 540 lines | 8 commits, 2 mention "fix" | Pure parsing, deterministic, easy fixtures | Too little history for 12 to 20 historical tasks, so most tasks would be constructed |
| A3. `core/firm_rules.py` | 724 lines | 19 commits, 9 mention "fix" | Real bug history, and rule logic that is checkable | Risk-control constants (Rule 0). Tasks must run on a pilot branch or fork and never touch production constants |
| A4. `core/mc/` Monte Carlo engine | Larger, with many tests | Not counted | Real complexity | Slower checks, and more environment and dependency weight in receipts |

## Option set B: the tasks

| Option | What | Trade-off |
| --- | --- | --- |
| B1. Historical | Real past bugs: check out the parent of each fix, and hide later commits (a spec control) | Most realistic, but limited by the subsystem's history |
| B2. Reverted fixes | Reintroduce a past fix's bug on a pilot branch | More tasks from the same history, but the operator may remember the solutions (each run records this, per the spec) |
| B3. Constructed | New bugs written for the pilot | Unlimited supply, but less realistic, and the operator knows every solution |
| B4. Mixed | For example, as many B1 tasks as the history allows, topped up with B2 to reach the count | Combines the trade-offs above. The proportions must be fixed before registration |

The tasks also need a held-out set kept away during tuning (a spec control). Options: hold back a third of the tasks, or a fixed number.

## Option set C: the initial resource budget (= the run ceiling)

The spec counts attempts, wall-clock time, and CI minutes. The agent's own spend is recorded as unknown.

| Option | Attempts per task | Wall-clock time per task | CI minutes per task |
| --- | --- | --- | --- |
| C1. Tight | 3 (one milestone) | 1 hour | 30 |
| C2. Moderate | 3 per milestone, up to 9 per chain | 4 hours | 90 |
| C3. Loose | 3 per milestone, up to 9 per chain | 8 hours | 180 |

A pilot-wide total is also needed: for example, the per-task ceiling × the number of tasks × 2 arms, plus a reserve for infrastructure reruns, which spend no attempts but do use CI minutes.

## Option set D: the extension cap

| Option | Cap |
| --- | --- |
| D1. Tasks | At most N more paired tasks, for example 6, or 50% of the original count |
| D2. Time | At most one more calendar week of runs |
| D3. Narrow | Only re-run the tasks whose result was inconclusive, once each |

Any test beyond the cap needs a fresh registration (spec).

## Option set E: re-running the demonstration cases when the controller changes

Added by the operator's ruling of 2026-12-07 ("accept all three recommendations", decision 3 of
[the Control and Worldview proposal](proposal-control-worldview-seam.md)). The spec does not
require this item. It is listed as an option, and this plan still chooses none.

Plan 7's cases pass once, before pilot registration. The receipt names the verifier version,
which is the controller repository's commit (plan 2, question 8), so a controller change during
the pilot is visible. Nothing re-runs the cases when it changes.

| Option | What |
| --- | --- |
| E1. None | Nothing beyond plan 7 |
| E2. On a controller change | When the controller repository's commit changes during the pilot, S1, S2 and D3 run again on `prefrontal-demo` before the next pilot submission is admitted. The controller commit tested and each case's outcome are recorded and reported to the operator. The registration names which vendored component, if any, also triggers the re-run |

A re-run at a fixed interval as well was considered and is not listed. Codex's answer on the
proposal would consider it only if failures occur at unchanged pins.

## Other decisions the protocol needs

- **The worker.** The spec says "the worker Joshua actually uses". Which agent and model is it, and is it cloud-run or local?
- **Thresholds.** Before registration, specify thresholds for justified decisions, rework and timely execution, including warranted stops. Use task events for deadlines. Under the [2026-12-17 priorities](../goals.md#mission-and-structure), do not log operator time.
- **Independent assessment.** Who labels correctness, and with what reference? The spec says Prefrontal never supplies the labels.

## Files

`docs/pilot/protocol.md`, written once the operator has decided. Nothing else.

## Tests

None in code. The protocol is ready when every checklist item in "Before pilot registration" has an operator decision, and plan 7's cases have passed on a recorded commit.

## Dependencies

No code dependency. Pilot registration waits for plan 7.

## Open questions

All of option sets A to E, plus the three decisions above.
