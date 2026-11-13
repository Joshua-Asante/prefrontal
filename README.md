# Prefrontal

Prefrontal is an executive-function stack for AI agents. It keeps the operator's plan in front of the agent, checks the agent's work against evidence the operator approved in advance, and governs how much the agent may do on its own. It works during the run, on snapshots of the agent's work checked by a runner the agent can't control, so any cloud agent or agent with its own computer that can push can be governed. A result never reads "verified". It says which approved checks passed on which snapshot, and what they didn't cover.

## Three functions

| Function | What it does | Status |
| --- | --- | --- |
| [Attention](attention/README.md) | Keeps the operator's goals, decisions, and constraints in front of the agent, within a fixed budget | Deferred |
| [Reflection](reflection/README.md) | Checks a claimed result against checks approved in advance, and issues a receipt bound to one snapshot | Built in the pilot, as the acceptance layer |
| [Judgment](judgment/README.md) | Decides whether the agent continues, retries, or stops, and turns repeated episodes into rules only the operator promotes | Partly in the pilot: acceptance rules and milestone continuation |

## Layout

```
README.md      this file
reflection/    the pilot acceptance layer (scaffolding only)
judgment/      the pilot's acceptance rules and milestone continuation (scaffolding only)
attention/     deferred
docs/spec/     the specification; "Pilot acceptance layer.md" is authoritative
docs/plans/    implementation plans, numbered in build order
```

No implementation code exists yet. Start with [docs/plans/README.md](docs/plans/README.md).
