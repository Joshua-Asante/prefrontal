# Prefrontal

Prefrontal is, in Joshua's words, "an executive decision-making system for humans and autonomous agents", the umbrella for one unified system. Its mission, in his words of 2026-12-13: "The mission of Prefrontal is to improve the quality of consequential decisions over time while reducing the human attention required to make and execute them." Its objective covers both decisiveness and decision quality. It is judged by whether it helps its operator make better decisions, execute them more consistently, and need less supervision over time, and every capability must eventually show which of these it improves and at what cost. Quality, decisiveness and operator attention are measured separately, with no composite score. The rulings are in [docs/goals.md](docs/goals.md#mission-and-structure).

The part built so far is Control. It keeps the operator's plan in front of the agent, checks the agent's work against evidence the operator approved in advance, and governs how much the agent may do on its own. It works during the run, on snapshots of the agent's work checked by a runner the agent can't control, so any cloud agent or agent with its own computer that can push can be governed. A result never reads "verified". It says which approved checks passed on which snapshot, and what they didn't cover.

**Start here:** [docs/goals.md](docs/goals.md) (the goals) and [docs/rulings.md](docs/rulings.md) (the operator's rulings). Every session reads both before working.

## The four faculties

| Faculty | Function | Framework | Status in this repository |
| --- | --- | --- | --- |
| **Inquiry** | What should we investigate? | INQHIORI | General Edition (2026-12-01), pinned in [docs/methods/](docs/methods/README.md) |
| **Knowledge** | What can we reasonably believe? | Worldview: a store of beliefs, each with its evidence, scope and reopening criteria | Two prototypes: one in use in the minimum experiment (`experiments/min-experiment/minexp/beliefs.py`), and a standalone store with supersession and point-in-time retrieval, implemented but not wired in ([worldview/](worldview/README.md)). Worldview merged into Prefrontal on 2026-12-13; its v0.1 product specification is in [docs/spec/worldview/](docs/spec/worldview/README.md) (proposed, implementation not authorized) |
| **Discipline** | What should we commit to doing? | The Order | v7 (frozen 2026-12-13), pinned in [docs/methods/](docs/methods/README.md). v4 stays as history: the pilot spec cites it, and existing contracts keep their governing versions |
| **Control** | Did we execute within our commitments? | [Attention](attention/README.md), [Reflection](reflection/README.md), [Judgment](judgment/README.md): Attention builds the worker's brief, Reflection snapshots the work, runs checks approved in advance and issues a receipt, Judgment applies the accept, retry or stop rule | See the table below |

**Calibration** (Prediction, Interoception, Consolidation) is not a faculty: it is a cross-cutting, experimental mechanism for measuring and improving judgment across all four (ruling of 2026-12-13). Prediction: a forecast recorded before the work and settled twice. Interoception: whether a forecast moves when the work changes and the task does not. Consolidation: episodes become a candidate belief only after three firings, and only the operator promotes it. On trial: goal 2 decides whether Prediction and Interoception stay, under its existing criteria; Consolidation stays experimental on its own, whatever goal 2 decides.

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
- **First Passage trading work as the objective:** superseded.
- **First Passage:** on hold since 2026-12-13. New development, trading research, deployments and live integrations are suspended, and pilot tasks and configuration that depend on it are parked. Its historical evidence and experimental fixtures are kept; goal 7's probes on its snapshots continue, and T1–T4 stay for goal 2's instrument check. Future validation prefers independent codebases.
- **Worldview as a separate product:** merged into Prefrontal as the Knowledge faculty, 2026-12-13.
- **The `prefrontal-sandbox` and `prefrontal-canary` repositories:** archived on 2026-11-30, read-only. The run ledger and Gate Canary's results cite commits and pull requests in them. The pilot's demonstration cases use a fresh repository, `prefrontal-demo` ([plan 7](docs/plans/07-test-harness.md)).

## Layout

```
README.md            this file
docs/goals.md        the goals; read first
docs/rulings.md      the operator's rulings; read first
docs/spec/           the specification; "Pilot acceptance layer.md" is authoritative for the pilot
docs/spec/worldview/ Worldview's v0.1 product specification, unchanged, with a README on its scope
docs/methods/        pinned copies of INQHIORI and The Order, with their SHA-256 hashes
docs/plans/          implementation plans, numbered in build order
docs/pilot/          handoffs and returns for the minimum experiment
experiments/         the minimum experiment (T1–T4) with its run ledger, and Gate Canary
kit/                 the process kit for outside users (goal 5): practice, templates, skills, optional hooks
reflection/          the pilot acceptance layer (scaffolding only)
judgment/            the pilot's acceptance rules and milestone continuation (scaffolding only)
attention/           deferred
```

The pilot's code does not exist yet. The minimum experiment's harness, which runs the whole construction once on four tasks, is in [experiments/min-experiment/](experiments/min-experiment/README.md). For the pilot, start with [docs/plans/README.md](docs/plans/README.md).
