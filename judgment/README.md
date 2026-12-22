# Judgment

## Local advisory prototype

Start with the [portable skill](skills/persistent-judgment/SKILL.md), the
[no-terminal fallback](FALLBACK.md) or the [method examples](METHODS.md).
This is a local tool for explicit facts. The operator still sets scope and decides
consequential actions. Leave the skill beside the project files so its relative
links work. It is separate from the published kit and does not install any hooks.

From the Prefrontal root, try the same [synthetic input](examples/matrix.json) in both modes.

```console
python -m judgment judge --input judgment/examples/matrix.json
python -m judgment judge --input judgment/examples/matrix.json --json
```

The release decision is settled. The full matrix is still owed. Change `owed` to
`[]` in a **copy** when eligibility was the only request and the advice becomes
`finish`. A recommendation to finish a question cannot confirm delivery.

`judge` reads one UTF-8 JSON object from a file or `-` (standard input) and writes
nothing to the project. Exit 0 means the command returned advice, including a stop or
hold. Exit 2 indicates an input or execution error. Neither result grants authority.
Use only current evidence. Withdraw prior advice when a premise, revision, operating
condition, limit or instruction changes.

The example shows all required fields of a version 1 snapshot. `assessment` is an optional
agent interpretation. `owed` lists outstanding deliverables served by this step.
Use separate scopes for unrelated work. Set `authorized` from the actual instruction.
Use a full commit ID and the matching Attention receipt, or explicit `null` when
there is no linked run. A supplied receipt is a claim. This mode never contacts Git.

| Additional fact | Meaning |
| --- | --- |
| `decision` | `open`, `settled`, `invariant` (every outcome warrants the same action), or `uncertain`. |
| `batch` for an open question | `{"rule":"count","needed":5,"usable":3,"remaining":2}` for a fixed threshold with an affordable upper bound. Use `uncertain` for estimates or `registered` for a separate stopping rule. |
| `requirements` | A list of objects with `name`, `critical`, current `environment` and `evidence`. Use `null` for missing evidence. Otherwise give `revision`, observed `environment`, `representative`, `outcome` (`passed`, `failed`, `error`) and portable `ref`. |
| `stop` and `budget` | A direct stop takes precedence. A shared `{"limit":2,"used":2}` stops new charged attempts. Check the current order for explicit coverage and authority before treating any step as prepaid. All other controls still apply. |
| `candidate` and `seen_origins` | For independent evidence give the proposed `{"kind":"source","origin":"sample-v2"}` or a `cohort`, plus the list of earlier upstream identities. Project replay derives this list. |
| `as_of`, `deadline` and `quiet` | Supply the observation time for standalone time decisions. See the [event guide](REPLAY.md) for the deadline and release format. |

Unresolved critical requirements remain in `missing` even when the advice
is to finish, park or stop. Report those limitations with the decision.
Closing a question gives no permission to skip a prerequisite.

## Project records

Use [the replay guide](REPLAY.md) to try a restart in a disposable Git repository.
`record` appends one event. `brief` shows the saved instruction and current checks.
`resume` compares that instruction with the one you supply and saves a new direct stop.
All three use the target's existing Worldview ledger and head anchor. No command
starts, stops or approves a job.

A deadline bars new work once it arrives. An exhausted allowance bars new
charged attempts. The adviser cannot establish whether a step is prepaid.
You can still inspect the effect of the last attempt, reconcile conflicting
reports and report a settled question with nothing outstanding. A direct
stop always takes precedence.

See the [local review guide](REVIEW.md) for reproduction steps, boundaries and
the separate proposal for future evaluation.

## Pilot design (deferred)

Judgment decides whether the agent continues, retries, or stops, and turns repeated episodes into rules that only the operator promotes. Its cognitive parallel is the supervisory system that overrides routine behaviour.

## The split

| In the pilot (built here) | Deferred |
| --- | --- |
| **Acceptance rules.** The intermediate-milestone rule accepts a milestone automatically when four things hold: its registered checks pass, every earlier milestone's checks still pass, no changed file falls outside its scope (compared with the previous accepted milestone's snapshot), and the run is under its resource budget. The final milestone always waits for the operator. | **Learned rules.** Turning repeated episodes into rules for the operator to promote. |
| **Milestone continuation.** Telling the agent which milestone and checks come next, retrying within the budget, and stopping the chain when a budget or the run ceiling runs out. | **Wider autonomy.** Any acceptance rule wider than the one the operator registered. A track record of receipts can justify widening it, but only the operator widens it. |

Per the spec's implementation defaults, the code for acceptance rules and continuation lives in `judgment/`. Everything else in the pilot lives in `reflection/`. Plan: [docs/plans/05-milestone-chains.md](../docs/plans/05-milestone-chains.md).

Judgment in the pilot has no authority of its own. It evaluates the operator's registered rule inside the trusted controller, and records each acceptance as the rule's.
