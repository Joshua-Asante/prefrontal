# Prefrontal

Prefrontal and Worldview are one product: Prefrontal, with Worldview as its belief store. Only standing beliefs, those the operator promoted, are relied on for unsupervised action; candidates are kept and tested. The combined product is written Prefrontal/Worldview.

**Status, 2026-12-07.** Being merged into one product; the merge is still a plan. Working today: guard hooks, skills, the process kit, and an experiment harness that ran four First Passage tasks. Tested but unused: the Worldview data model. Not built: the pilot acceptance layer, Reflection, Judgment, and any CLI or MCP entry point. First Passage does not call it yet, and no operator minutes are recorded, so its effect on Joshua's time is unmeasured. This is Joshua's summary, recorded with his words in [docs/goals.md](docs/goals.md). Each goal's status is in the table there, which Claude wrote.

Prefrontal is an executive-function stack for AI agents. It keeps the operator's plan in front of the agent, checks the agent's work against evidence the operator approved in advance, and governs how much the agent may do on its own. It works during the run, on snapshots of the agent's work checked by a runner the agent can't control, so any cloud agent or agent with its own computer that can push can be governed. A result never reads "verified". It says which approved checks passed on which snapshot, and what they didn't cover.

Prefrontal is the flagship. Its mission, in Joshua's words: generalise the best of First Passage beyond trading and combine it with Worldview into Prefrontal.

**Start here:** [docs/goals.md](docs/goals.md) (the goals) and [docs/rulings.md](docs/rulings.md) (the operator's rulings). Every session reads both before working.

## The construction

| Part | What it does | Status |
| --- | --- | --- |
| **Control:** [Attention](attention/README.md), [Reflection](reflection/README.md), [Judgment](judgment/README.md) | Attention builds the worker's brief. Reflection snapshots the work, runs checks approved in advance, and issues a receipt. Judgment applies the accept, retry or stop rule | See the table below |
| **Worldview** (knowledge) | A store of beliefs, each with its evidence, scope and reopening criteria | A data model with tests, used by nothing yet ([`worldview/`](worldview/README.md)), and not yet proven: Joshua's ruling of 2026-12-08 is that it gets proven inside Prefrontal, on First Passage, before anything is built on it, and goal 4's stale-context slice is that proving. The minimum experiment keeps its own, older store (`experiments/min-experiment/minexp/beliefs.py`) |
| **Calibration** (learning) | Prediction: a forecast recorded before the work and settled twice. Interoception: whether a forecast moves when the work changes and the task does not. Consolidation: episodes become a candidate belief only after three firings, and only the operator promotes it | On trial. Goal 2 decides whether Prediction and Interoception stay |

### Control's three functions

| Function | What it does | Status |
| --- | --- | --- |
| [Attention](attention/README.md) | Keeps the operator's goals, decisions, and constraints in front of the agent, within a fixed budget | Not built. Its deferral was lifted on 2026-11-22 for the stale-context slice, which is part of goal 4's build |
| [Reflection](reflection/README.md) | Checks a claimed result against checks approved in advance, and issues a receipt bound to one snapshot | Not built. The pilot builds it, as the acceptance layer |
| [Judgment](judgment/README.md) | Decides whether the agent continues, retries, or stops, and turns repeated episodes into rules only the operator promotes | Not built. The pilot builds part of it: acceptance rules and milestone continuation |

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
attention/           not built; the stale-context slice (goal 4) starts it
worldview/           the belief store's data model, with tests; used by nothing yet
```

The pilot's code does not exist yet. The minimum experiment's harness, which runs the whole construction once on four tasks, is in [experiments/min-experiment/](experiments/min-experiment/README.md). For the pilot, start with [docs/plans/README.md](docs/plans/README.md).
