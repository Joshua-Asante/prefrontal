# Prefrontal

The mission of Prefrontal is to improve the quality of consequential decisions over time and ensure their consistent execution by humans and autonomous agents.

The [primary measures](docs/goals.md#mission-and-structure) are decision quality, execution reliability and decisiveness. Evidence of reliable performance can support a decision to grant more autonomy. Reducing supervision time is a possible benefit, outside the success criteria.

Prefrontal is an executive decision-making system for humans and autonomous agents. The minimum experiment tested parts of Control on four tasks. Its receipts record which approved checks passed on a particular snapshot and what they left uncovered. The [experiment report](experiments/min-experiment/REPORT.md) describes the limits of those checks and the work still needed for the pilot.

**Start here:** [docs/goals.md](docs/goals.md) (the goals) and [docs/rulings.md](docs/rulings.md) (the operator's rulings). Every session reads both before working.

## What runs today

The pilot's acceptance layer is not built. Three parts of this repository run now and have tests:

| Part | What it is | Check it |
| --- | --- | --- |
| [The process kit](kit/README.md) | The practice Prefrontal's own work runs under, packaged for people who run several coding agents on one codebase: written rules to paste into an agent instruction file, two files every session reads first, three agent skills and two optional hooks. It is not the stack described below | `python -m pytest tests/test_process_kit.py tests/test_kit_publish.py -q` |
| The guard hooks: [`guard_shell_command.py`](scripts/guard_shell_command.py), [`guard_operator_acts.py`](scripts/guard_operator_acts.py) | Claude Code `PreToolUse` hooks, standard library only. The first asks before a command that bypasses git hooks or destroys work (`--no-verify`, `reset --hard`, a force push, `rm -rf`). The second refuses auto-merge, a merge not pinned to a head commit and a push to `main`, asks before a merge with `--admin`, and adds the merge conditions to the agent's context when it lets a pinned merge through. Both judge the words a shell would run as commands, not text that is only data | `python -m pytest tests/scripts -q` |
| [The stale-context checks](attention/README.md) | The `prefrontal` command, with Claude Code hooks you can turn on. It keeps a ledger, in the repository you run it on, of the decisions in force and which ones each agent session said its work relies on. When a decision is superseded, it lists the work that relied on it, and the hooks refuse a `git push` that still rests on it. It catches only what was recorded. It has run only on throwaway test repositories, not yet on a real codebase | `python -m pytest tests/attention tests/worldview -q` (one test downloads a build tool) |

The hooks are accident guards, not a security boundary: they read command text, so an unusual
spelling gets past them. Each file's docstring lists what it does not read. The kit's hooks
are copies of the two guard hooks, built by `kit/build_kit.py`, and they ask in two places where these
pass: a pinned merge, and a push that names no branch.

The whole suite is `python -m pytest`, with Python 3.14 and pytest 9.0.3 in CI, on Linux and
Windows.

[Replay the T2 handoff](experiments/decision-lifecycle/README.md) to see how a changed decision affects a request, a worker brief and an unrelated task. The replay is an offline example.

**Licence:** [MIT](LICENSE), except the material from other projects listed in
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md), which keeps its own licence.

## The four faculties

| Faculty | Function | Framework | Status in this repository |
| --- | --- | --- | --- |
| **Inquiry** | What should we investigate? | INQHIORI | General Edition (2026-12-18), pinned in [docs/methods/](docs/methods/README.md) |
| **Knowledge** | What can we reasonably believe? | Worldview: a store of beliefs, each with its evidence, scope and reopening criteria | Two prototypes: one in use in the minimum experiment (`experiments/min-experiment/minexp/beliefs.py`), and a store with supersession and point-in-time retrieval ([worldview/](worldview/README.md)), which the stale-context checks use. Worldview merged into Prefrontal on 2026-12-13; its v0.1 product specification is in [docs/spec/worldview/](docs/spec/worldview/README.md) (proposed, implementation not authorized) |
| **Discipline** | What should we commit to doing? | The Order | v8 (2026-12-18), pinned in [docs/methods/](docs/methods/README.md). Existing contracts keep their governing versions, including the pilot’s v4 and any v7 commitments |
| **Control** | Did we execute within our commitments? | [Attention](attention/README.md), [Reflection](reflection/README.md), [Judgment](judgment/README.md): Attention builds the worker's brief, Reflection snapshots the work, runs checks approved in advance and issues a receipt, Judgment applies the accept, retry or stop rule | See the table below |

**Calibration** (Prediction, Interoception, Consolidation) is not a faculty: it is a cross-cutting, experimental mechanism for measuring and improving judgment across all four (ruling of 2026-12-13). Prediction: a forecast recorded before the work and settled twice. Interoception: whether a forecast moves when the work changes and the task does not. Consolidation: episodes become a candidate belief only after three firings, and only the operator promotes it. On trial: goal 2 decides whether Prediction and Interoception stay, under its existing criteria; Consolidation stays experimental on its own, whatever goal 2 decides.

### Control's three functions

| Function | What it does | Status |
| --- | --- | --- |
| [Attention](attention/README.md) | Keeps the operator's goals, decisions, and constraints in front of the agent, within a fixed budget | Stale-context checks built under goal 4, not yet tried on a real codebase |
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
worldview/           the belief store the stale-context checks use
reflection/          the pilot acceptance layer (scaffolding only)
judgment/            the pilot's acceptance rules and milestone continuation (scaffolding only)
attention/           the stale-context checks, installed as the `prefrontal` command
```

The pilot's acceptance layer does not exist yet. The minimum experiment's harness, which runs the whole construction once on four tasks, is in [experiments/min-experiment/](experiments/min-experiment/README.md). For the pilot, start with [docs/plans/README.md](docs/plans/README.md).
