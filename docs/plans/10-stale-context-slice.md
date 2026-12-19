# Plan 10: the stale-context slice (goal 4's build)

**Status: build plan.** The contract is goal 4 in [goals.md](../goals.md): the rulings of
2026-11-22 (the slice), 2026-12-07 (decision 2, holds), 2026-12-12 (links, re-runs, no model, no
approval per task), 2026-12-13 (no First Passage) and 2026-12-18 (the build starts before goal 7
closes; records in `.prefrontal/ledger.jsonl`; no model verifier as a second line). This plan
adds nothing to them.

## What it does

From a record of which premises (Worldview beliefs) each run was shown:

1. **At run setup** it flags any premise that is not standing: superseded (naming the standing
   successor), retired, a candidate, or unknown. A flagged setup is not recorded; the run is
   set up again with the current premise. No approval is asked for.
2. **When the operator supersedes a premise** it lists the runs that recorded it at setup and
   their accepted outputs, then re-runs the successor's frozen examples on each output's exact
   commit. `passed` → continue; `failed` or `untested` (no example) → hold.

The checks run at two checkpoints, named as in PR #96's T2 comparison: `prepare` (run setup,
recorded as `run_setup`) and `dispatch` (just before the run's work is handed on, recorded as
`run_dispatched`). At each, the run's premises must still be standing and the frozen examples
linked to them are checked on the run's exact revision. A hold stops only the affected run;
unrelated runs continue. No threshold of effort or time is part of the slice, and no operator
time is logged.

It catches only reliance that was recorded. Nothing reads text to decide whether two decisions
conflict, and supersession stays the operator's act (`belief_superseded`, as today).

## Data shapes

Ledger entries in the hash-chained format of `minexp/ledger.py`, strict bodies as in
`worldview/model.py` (stdlib only, Worldview ruling 3). Premises and the supersession event are
Worldview's existing kinds. New kinds:

| Kind | Body | Meaning |
| --- | --- | --- |
| `run_setup` | `run, premises, commit, by` | the beliefs a run was shown, and the commit it started from |
| `run_dispatched` | `run, commit, by` | the `dispatch` checkpoint: premises still standing, at the exact commit handed on |
| `output_accepted` | `run, commit, by` | an output of that run accepted at an exact commit |
| `example_linked` | `id, premise, path, blob, test_id` | a frozen acceptance example (a test file's git blob and pytest id) for a decision |
| `example_rerun` | `example, commit, outcome, exit_code` | a re-run on an exact commit: `passed`, `failed` or `error` |
| `hold_ruling` | `attempt, gate, rule, verdict, by` | decision 2: the operator's ruling on a hold, `wrong_hold` or `right_catch` |

They line up with PR #96's `Reliance(task, decision, example, pack_commit)` and its
`passed`/`failed`/`untested` → `continue`/`hold` receipts.

## Pull requests, each test-first

| PR | Adds | Needs |
| --- | --- | --- |
| A | `attention/stale.py`: schemas for `run_setup` and `output_accepted`, `check_setup`, `relied_on` (pure) | nothing |
| B | `run_dispatched`, `example_linked`, `example_rerun`, the hold-or-continue receipt (pure) | A |
| C | ledger copied to `worldview/ledger.py` (minexp untouched), kept at `.prefrontal/ledger.jsonl`; CLI `python -m attention` | B |
| D | `attention/rerun.py`: the example on a temporary `git worktree` at the commit (fires B8) | B, C |
| E | `hold_ruling`: any hold, as text; record only (Joshua, 2026-12-18) | C |

## Done check for the slice

All pass in CI (`pytest`, `pytest-windows`) on one head:

- **T2 (ledger seq 25):** a setup naming the superseded table is flagged with its successor.
- **P4 shape:** Rule A recorded, output accepted, Rule B supersedes it: the output is listed,
  and the successor's example fails on its commit → hold.
- **Per decision, not per file:** an unrelated supersession lists nothing (TestKit's E1).
- **Editorial supersession:** the successor's example passes on the old commit → continue.
- **Limit:** a run with no `run_setup` is not listed, and the test says so.
- The CLI end to end on a throwaway git repository, not First Passage.

## Decided (Joshua, 2026-12-18; goal 4 and [rulings.md](../rulings.md))

- The build starts on P4's result, before goal 7's results pull request (#49) merges.
- The records, hold rulings included, are kept in `.prefrontal/ledger.jsonl` with its `.head`
  anchor, one per target repository. Changes there fire rule A5.
- Proof Loop's model verifier is not used as a second line.
- A ruling on a hold names any hold as text (attempt, gate, rule) with his verdict and words,
  and changes nothing: a held run is released only mechanically.
