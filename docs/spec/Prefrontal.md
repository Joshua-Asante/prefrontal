# Prefrontal

Nov 13, 2026 · @Joshua

Prefrontal is an executive decision-making system for humans and autonomous agents (Joshua's words, 2026-12-13). Its mission, in his words: "The mission of Prefrontal is to improve the quality of consequential decisions over time while reducing the human attention required to make and execute them." Its objective covers both decisiveness and decision quality. The rulings are in [docs/goals.md](../goals.md#mission-and-structure).

Its Control faculty keeps the operator's plan in front of the agent, checks the agent's work against evidence approved in advance, and governs how much the agent may do on its own. It works during the run, for cloud agents and agents with their own computer.

The pilot builds one part of Control, the acceptance layer: Pilot: acceptance layer.

## The umbrella: four faculties

*Added 2026-11-18 for goal 3 ([docs/goals.md](../goals.md)) as three parts (Control, Worldview, Calibration); restructured into four faculties by the operator's ruling of 2026-12-13. The Control and Worldview construction is the one the minimum experiment runs, as described in [the first Codex handoff](../pilot/min-experiment-codex-handoff.md).*

Prefrontal is the umbrella for one unified system. Its four faculties, in Joshua's table:

| Faculty | Function | Framework | Status |
| --- | --- | --- | --- |
| **Inquiry** | What should we investigate? | INQHIORI | General Edition (2026-12-18), pinned in [../methods/](../methods/README.md) |
| **Knowledge** | What can we reasonably believe? | Worldview: a store of beliefs, each with its evidence, scope and reopening criteria. Control reads standing beliefs into the brief | Two prototypes: one in use in the minimum experiment (`minexp/beliefs.py`), and a standalone store with supersession and point-in-time retrieval, implemented but not wired in ([worldview/](../../worldview/README.md)). Worldview merged into Prefrontal on 2026-12-13; its v0.1 product specification is in [../spec/worldview/](../spec/worldview/README.md) (proposed, implementation not authorized). Its wiring no longer waits for the pilot (operator ruling, 2026-11-22): it enters through Attention's stale-context slice, which is part of goal 4's build |
| **Discipline** | What should we commit to doing? | The Order | v8 (2026-12-18), pinned in [../methods/](../methods/README.md). Existing contracts keep their governing versions, including the pilot’s v4 and any v7 commitments |
| **Control** | Did we execute within our commitments? | Attention, Reflection, Judgment: the three functions below. Attention builds the worker's brief, Reflection snapshots the work, runs checks approved in advance and issues a receipt, and Judgment applies the accept, retry or stop rule | As in the table below |

**Calibration** is not a faculty: it is a cross-cutting, experimental mechanism for measuring and improving judgment across all four (operator ruling, 2026-12-13). **Prediction:** a forecast recorded before the work, settled twice, against the receipt and against what happened later. **Interoception:** whether a forecast moves when the work changes and the task does not. **Consolidation:** episodes become a candidate belief only after three firings, and only the operator promotes it into Worldview. Status: on trial. Goal 2 decides whether Prediction and Interoception stay: a sized test registered before it runs, at least 8 tasks, passing at 7 of 8 informative pairs. If it fails, Prediction and Interoception are cut from the flagship and kept as internal checks (operator ruling, run ledger seq 30). Consolidation stays experimental either way and is judged on the candidate beliefs it produces (operator ruling, 2026-11-21).

Each part follows the principle below that a function earns its place: Worldview and Calibration are in the experiment to find out whether they do.

### Retired

- **Mirror:** retired into Prefrontal.
- **Exp0:** abandoned.
- **Gate Canary as a product:** closed by its registered outcome, and kept as an internal check.
- **First Passage trading work as the objective:** superseded.
- **First Passage:** on hold since 2026-12-13. New development, trading research, deployments and live integrations are suspended, and pilot tasks and configuration that depend on it are parked. Its historical evidence and experimental fixtures are kept; goal 7's probes on its snapshots continue, and T1–T4 stay for goal 2's instrument check. Future validation prefers independent codebases.
- **Worldview as a separate product:** merged into Prefrontal as the Knowledge faculty, 2026-12-13.

## Three functions

| Function | What it does | Cognitive parallel | Status |
| --- | --- | --- | --- |
| Attention | Keeps the operator's goals, decisions, and constraints in front of the agent, within a fixed budget | Goal maintenance in working memory | No longer deferred (operator ruling, 2026-11-22). Its first slice, the stale-context slice, is part of the pilot build and waits with it |
| Reflection | Checks a claimed result against checks approved in advance, and issues a receipt bound to one commit | Performance monitoring and error detection | Built in the pilot, as the acceptance layer |
| Judgment | Decides whether the agent continues, retries, or stops, and turns repeated episodes into rules only the operator promotes | The supervisory system that overrides routine behaviour | Partly in the pilot: acceptance rules and milestone continuation. Learned rules and wider autonomy are deferred |

Attention's entry condition was met once on 2026-11-18: a session built the T2 task tree from a superseded table because the operator's ruling lived only in another session (run ledger seq 25). The response so far is a record, not Attention: the goals and rulings are kept in [docs/goals.md](../goals.md) and [docs/rulings.md](../rulings.md), which every session reads first. On 2026-11-22 the operator lifted Attention's deferral ("Lift Attention's deferral", recorded in [docs/goals.md](../goals.md), goal 4). Attention's first slice works from a record of which Worldview beliefs each run was shown: at run setup it flags any premise the operator has superseded, and when he supersedes one it lists the runs that relied on it. It counts as goal 4's build, so it waits on goal 1's report and on goal 7, including P4, the stale-premise probe.

The parallel follows Norman and Shallice's supervisory attentional system. It is a design metaphor, not a claim about how brains or models work.

## Principles across the stack

- **Judged by outcomes.** Prefrontal is judged by whether it helps its operator make better decisions, execute them more consistently, and require progressively less supervision to do so. Every proposed capability should eventually show which of these it improves and at what cost. (Operator ruling, 2026-12-13.)
- **Three measures, kept apart.** Quality: independently justified decisions, consequential errors and later outcomes. Decisiveness: executed, precommitted decisions per operator hour; a timely, warranted stop counts. Attention: total operator minutes per independently justified decision carried out, including preparation, review, correction and upkeep. Higher throughput must never hide worse decision quality. Each is compared against the existing workflow, with no composite score for now, and concrete thresholds are registered before any test. (Operator ruling, 2026-12-13.)
- **Evidence, belief and action are separate decisions.** Failed and inconclusive evidence is kept. Recording evidence, promoting a belief and authorizing action are each decided on their own. (Operator ruling, 2026-12-13, on Worldview.)
- **Bounded claims.** A result says which approved checks passed on which commit, and what they didn't cover. Nothing is called verified.
- **The operator holds authority.** A track record can justify wider autonomy, but only the operator grants it.
- **Snapshots, not self-reports.** Every function acts on snapshots of the agent's work, checked by a runner the agent can't control, so any agent that can push can be governed during its run.
- **Each function earns its place.** A function is built only when a measured need appears, and it needs its own evidence.
- **An attempt keeps the rules it was judged under.** Each attempt is judged under its registered rules and the premises it was shown. Later rulings leave its receipt and audit history intact. (Operator ruling, 2026-12-07, on decision 1 of [the Control and Worldview proposal](../plans/proposal-control-worldview-seam.md); the two sentences are Codex's wording.)

## Why the acceptance layer comes first

Attention and Judgment both depend on knowing which results to trust. Wider autonomy rests on receipts the operator can rely on, and lessons learned from episodes are only as good as the records behind them. So the pilot proves the receipt first, then uses it to let agents run longer.

## Where everything is

- Pilot: acceptance layer: the pilot spec, the acceptance layer with milestone chains.
- Deferred and history: deferred functions, the cuts, and the review history.
- v0.1 (superseded): the first draft of the full stack, kept for reference.
- [Pinned methods](../methods/README.md): INQHIORI General Edition (2026-12-18) and The Order v8, with their hashes.
- [Worldview](worldview/README.md): the v0.1 product specification, unchanged, and what of it exists or is authorized.
