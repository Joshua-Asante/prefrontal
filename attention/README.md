# Attention (deferred)

Attention keeps the operator's goals, decisions, and constraints in front of the agent, within a fixed budget. Its cognitive parallel is goal maintenance in working memory.

**Status: its first slice is being built; nothing calls it yet.** Entry condition, from [docs/spec/Prefrontal.md](../docs/spec/Prefrontal.md):

> Enters when lost context is shown to cause failures or rework.

That happened once, at run ledger seq 25, and on 2026-11-22 the operator lifted Attention's deferral for one slice ([docs/goals.md](../docs/goals.md), goal 4). The stale-context slice is built to [plan 10](../docs/plans/10-stale-context-slice.md):

- [`stale.py`](stale.py): the `run_setup` and `output_accepted` records. `check_setup` flags any premise (Worldview belief) that is not standing, naming the standing successor of a superseded one. `relied_on` lists the recorded runs, and their accepted outputs, that relied on a premise. An output is not accepted once a premise of its run has been superseded. Tests: [`tests/attention/`](../tests/attention/test_stale.py).

Not built yet: frozen examples re-run on the exact commit, the command line, the ledger on disk and hold rulings (plan 10, PRs B to E). Only reliance that was recorded is caught.

The pilot already puts the requirement and scope in front of the worker through the `prefrontal` command line (plan 4). That is part of the acceptance layer, not Attention.
