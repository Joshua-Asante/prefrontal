# Prefrontal

Prefrontal is an executive-function stack for AI agents. It keeps the operator's plan in front of the agent, checks the agent's work against evidence the operator approved in advance, and governs how much the agent may do on its own. It works during the run, on snapshots of the agent's work checked by a runner the agent can't control, so any cloud agent or agent with its own computer that can push can be governed. A result never reads "verified". It says which approved checks passed on which snapshot, and what they didn't cover.

Prefrontal is the flagship. Its mission, in Joshua's words: generalise the best of First Passage beyond trading and combine it with Worldview into Prefrontal.

**Start here:** [docs/goals.md](docs/goals.md) (the goals) and [docs/rulings.md](docs/rulings.md) (the operator's rulings). Every session reads both before working.

## What runs today

The pilot is not built. Two parts of this repository run now and have tests:

| Part | What it is | Check it |
| --- | --- | --- |
| [The process kit](kit/README.md) | The practice Prefrontal's own work runs under, packaged for people who run several coding agents on one codebase: written rules to paste into an agent instruction file, two files every session reads first, three agent skills and two optional hooks. It is not the stack described below | `python -m pytest tests/test_process_kit.py tests/test_kit_publish.py -q` |
| The guard hooks: [`guard_shell_command.py`](scripts/guard_shell_command.py), [`guard_operator_acts.py`](scripts/guard_operator_acts.py) | Claude Code `PreToolUse` hooks, standard library only. The first asks before a command that bypasses git hooks or destroys work (`--no-verify`, `reset --hard`, a force push, `rm -rf`). The second refuses auto-merge, a merge not pinned to a head commit and a push to `main`, asks before a merge with `--admin`, and adds the merge conditions to the agent's context when it lets a pinned merge through. Both judge the words a shell would run as commands, not text that is only data | `python -m pytest tests/scripts -q` |

The hooks are accident guards, not a security boundary: they read command text, so an unusual
spelling gets past them. Each file's docstring lists what it does not read. The kit's hooks
are copies of these two, built by `kit/build_kit.py`, and they ask in two places where these
pass: a pinned merge, and a push that names no branch.

The whole suite is `python -m pytest`, with Python 3.14 and pytest 9.0.3 in CI, on Linux and
Windows. Material adapted from other projects is listed in
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## The construction

| Part | What it does | Status |
| --- | --- | --- |
| **Control:** [Attention](attention/README.md), [Reflection](reflection/README.md), [Judgment](judgment/README.md) | Attention builds the worker's brief. Reflection snapshots the work, runs checks approved in advance, and issues a receipt. Judgment applies the accept, retry or stop rule | See the table below |
| **Worldview** (knowledge) | A store of beliefs, each with its evidence, scope and reopening criteria | In the minimum experiment only (`experiments/min-experiment/minexp/beliefs.py`) |
| **Calibration** (learning) | Prediction: a forecast recorded before the work and settled twice. Interoception: whether a forecast moves when the work changes and the task does not. Consolidation: episodes become a candidate belief only after three firings, and only the operator promotes it | On trial. Goal 2 decides whether Prediction and Interoception stay |

### Control's three functions

| Function | What it does | Status |
| --- | --- | --- |
| [Attention](attention/README.md) | Keeps the operator's goals, decisions, and constraints in front of the agent, within a fixed budget | Deferred |
| [Reflection](reflection/README.md) | Checks a claimed result against checks approved in advance, and issues a receipt bound to one snapshot | Built in the pilot, as the acceptance layer |
| [Judgment](judgment/README.md) | Decides whether the agent continues, retries, or stops, and turns repeated episodes into rules only the operator promotes | Partly in the pilot: acceptance rules and milestone continuation |

## Retired

- **Mirror:** retired into Prefrontal.
- **Exp0:** abandoned.
- **Gate Canary as a product:** closed by its registered outcome; kept as an internal check ([experiments/gate-canary/](experiments/gate-canary/RESULTS.md)).
- **First Passage trading work as the objective:** superseded by the mission above.
- **The `prefrontal-sandbox` and `prefrontal-canary` repositories:** archived on 2026-11-30, read-only. The run ledger and Gate Canary's results cite commits and pull requests in them. The pilot's demonstration cases use a fresh repository, `prefrontal-demo` ([plan 7](docs/plans/07-test-harness.md)).

## Layout

```
README.md            this file
docs/goals.md        the goals; read first
docs/rulings.md      the operator's rulings; read first
docs/spec/           the specification; "Pilot acceptance layer.md" is authoritative for the pilot
docs/plans/          implementation plans, numbered in build order
docs/pilot/          handoffs and returns for the minimum experiment
experiments/         the minimum experiment (T1–T4) with its run ledger, and Gate Canary
kit/                 the process kit for outside users (goal 5): practice, templates, skills, optional hooks
reflection/          the pilot acceptance layer (scaffolding only)
judgment/            the pilot's acceptance rules and milestone continuation (scaffolding only)
attention/           deferred
```

The pilot's code does not exist yet. The minimum experiment's harness, which runs the whole construction once on four tasks, is in [experiments/min-experiment/](experiments/min-experiment/README.md). For the pilot, start with [docs/plans/README.md](docs/plans/README.md).
