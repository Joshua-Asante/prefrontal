# Judgment (partly in the pilot)

Judgment decides whether the agent continues, retries, or stops, and turns repeated episodes into rules that only the operator promotes. Its cognitive parallel is the supervisory system that overrides routine behaviour.

**Status: scaffolding only.** Nothing here is built yet. The pilot builds the left column below.

## The split

| In the pilot (to be built here) | Deferred |
| --- | --- |
| **Acceptance rules.** The intermediate-milestone rule accepts a milestone automatically when four things hold: its registered checks pass, every earlier milestone's checks still pass, no changed file falls outside its scope (compared with the previous accepted milestone's snapshot), and the run is under its resource budget. The final milestone always waits for the operator. | **Learned rules.** Turning repeated episodes into rules for the operator to promote. |
| **Milestone continuation.** Telling the agent which milestone and checks come next, retrying within the budget, and stopping the chain when a budget or the run ceiling runs out. | **Wider autonomy.** Any acceptance rule wider than the one the operator registered. A track record of receipts can justify widening it, but only the operator widens it. |

Per the spec's implementation defaults, the code for acceptance rules and continuation lives in `judgment/`. Everything else in the pilot lives in `reflection/`. Plan: [docs/plans/05-milestone-chains.md](../docs/plans/05-milestone-chains.md).

Judgment in the pilot has no authority of its own. It evaluates the operator's registered rule inside the trusted controller, and records each acceptance as the rule's.
