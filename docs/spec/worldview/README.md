# Worldview: Prefrontal's Knowledge faculty

Worldview merged into Prefrontal on 2026-12-13 as its Knowledge faculty, which answers "What can
we reasonably believe?" ([goals.md](../../goals.md#mission-and-structure)). This folder holds its
original product specification, unchanged, and says how much of it exists or is authorized.

## Original vision

[2026-10-26-worldview-v0.1-product-spec.md](2026-10-26-worldview-v0.1-product-spec.md) is the
v0.1 product specification, imported unchanged by Joshua's ruling of 2026-12-13 ("Import the
original v0.1 specification unchanged under docs/spec/worldview/"). It describes a system that
connects a repository's evidence and decisions to the work that relies on them: claims,
resolutions, declared reliance, review cases and reconsideration when a justification changes,
with a binding check at a designated checkpoint and a comparative pilot of twelve runs. It
calls itself "Proposed; product review only", and its implementation is "Not authorized by this
specification or its publication". Importing it changes neither.

- **Source:** `docs/superpowers/specs/2026-10-26-worldview-v0.1-product-spec.md` in
  `Joshua-Asante/Worldview`, commit `3c10ed1cd9866bd50693bd73ed30e4e5aab807b1` (branch
  `codex/worldview-v0.1-spec`).
- **SHA-256:** `572a848f91cd1be4f2d2f4b8b620f5116dabe12848f1405a3b20a6ab7ea757f1`, the same
  for the file at that commit and for the copy here.

## Existing prototypes

Two pieces of Worldview code exist. Neither is the v0.1 product, and they don't import each
other.

- **In the minimum experiment, in use there:**
  [experiments/min-experiment/minexp/beliefs.py](../../../experiments/min-experiment/minexp/beliefs.py).
  A belief is a claim with its scope, evidence and reopening criteria, recorded in the run ledger
  as `candidate`, `standing` or `retired`. Consolidation proposes a candidate only after a pattern
  fires three times, only the operator promotes or retires one, and retrieval returns standing
  beliefs word for word. It has two fixed patterns, enough to exercise the path. It was built to
  run T1–T4 ([experiments/min-experiment/REPORT.md](../../../experiments/min-experiment/REPORT.md)).
- **Standalone, implemented but not wired in:** [worldview/model.py](../../../worldview/model.py),
  designed in [worldview/README.md](../../../worldview/README.md) and tested by
  `tests/worldview/test_model.py`. It reads the same ledger bodies and adds operator-only
  supersession (with proposals that change no status until he rules), point-in-time retrieval
  (`replay` and `standing` with `as_of_seq`, `seq_at_commit`), per-belief history and
  provenance. It follows Graphiti's edge model, with Joshua's rulings of 2026-11-19. Nothing calls
  it yet: its wiring goes through the stale-context slice below, so it is the natural starting
  point for that slice.

## Authorized scope

Only the stale-context slice, which is part of goal 4's build and waits with it on goal 7 and
on the TestKit and Proof Loop trial ([goals.md](../../goals.md), goal 4). It keeps a record of
which beliefs (premises) each run was shown, flags at run setup any premise the operator has
superseded, and, when he supersedes one, lists the runs and accepted outputs that relied on it.
It catches only reliance that was recorded. No other Worldview implementation, spending or
experiment is authorized.

## Deferred capabilities

Everything else in the v0.1 specification, including: the seven-record data model as a product,
the eight agent operations, review cases and the review packet, reconsideration obligations and
their verification, the binding `recheck` at a host checkpoint, transitive impact through
registered relationships, team policy with roles and scoped exceptions, the user views, and the
comparative pilot with its acceptance criteria. Each comes back only by an operator ruling.

## Evidence rules

From the same ruling: "Preserve failed and inconclusive evidence. Recording evidence, promoting
a belief and authorizing action are separate decisions."

- A failed or inconclusive result is recorded and kept, not deleted or rewritten as a pass.
- Recording a piece of evidence does not promote a belief; promoting a belief does not
  authorize an action. Each is its own decision. In the prototype, only the operator promotes a
  belief.
