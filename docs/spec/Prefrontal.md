# Prefrontal

Nov 13, 2026 · @Joshua

Prefrontal is an executive-function stack for AI agents. It keeps the operator's plan in front of the agent, checks the agent's work against evidence approved in advance, and governs how much the agent may do on its own. It works during the run, for cloud agents and agents with their own computer.

The pilot builds one part of it, the acceptance layer: Pilot: acceptance layer.

## Three functions

| Function | What it does | Cognitive parallel | Status |
| --- | --- | --- | --- |
| Attention | Keeps the operator's goals, decisions, and constraints in front of the agent, within a fixed budget | Goal maintenance in working memory | Deferred. Enters when lost context is shown to cause failures or rework |
| Reflection | Checks a claimed result against checks approved in advance, and issues a receipt bound to one commit | Performance monitoring and error detection | Built in the pilot, as the acceptance layer |
| Judgment | Decides whether the agent continues, retries, or stops, and turns repeated episodes into rules only the operator promotes | The supervisory system that overrides routine behaviour | Partly in the pilot: acceptance rules and milestone continuation. Learned rules and wider autonomy are deferred |

The parallel follows Norman and Shallice's supervisory attentional system. It is a design metaphor, not a claim about how brains or models work.

## Principles across the stack

- **Bounded claims.** A result says which approved checks passed on which commit, and what they didn't cover. Nothing is called verified.
- **The operator holds authority.** A track record can justify wider autonomy, but only the operator grants it.
- **Snapshots, not self-reports.** Every function acts on snapshots of the agent's work, checked by a runner the agent can't control, so any agent that can push can be governed during its run.
- **Each function earns its place.** A function is built only when a measured need appears, and it needs its own evidence.

## Why the acceptance layer comes first

Attention and Judgment both depend on knowing which results to trust. Wider autonomy rests on receipts the operator can rely on, and lessons learned from episodes are only as good as the records behind them. So the pilot proves the receipt first, then uses it to let agents run longer.

## Where everything is

- Pilot: acceptance layer: the pilot spec, the acceptance layer with milestone chains.
- Deferred and history: deferred functions, the cuts, and the review history.
- v0.1 (superseded): the first draft of the full stack, kept for reference.
