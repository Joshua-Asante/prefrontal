# The experiment's run ledger

`ledger.jsonl` is the ledger of the minimum experiment (T1–T4), with its head anchor
`ledger.jsonl.head`. It is a snapshot, copied from the coordinator's working copy at entry 31
on 2026-11-18. Joshua asked for it to be put here ("open the pr") because the working copy
lived only in a cloud session's scratch space, which can be cleared.

## What it holds

One entry per step, in the order the steps happened: the operator's approvals and decisions
in his own words, briefs, worker dispatches, forecasts, receipts, assessments, task-tree
checks and coordinator notes. Entries 22 and 23 record Gate Canary's registration and its
first amendment; Gate Canary's own record is `experiments/gate-canary/`.

## How to check it

```
PYTHONPATH=experiments/min-experiment python -m minexp --ledger experiments/min-experiment/run/ledger.jsonl report
python -m pytest tests/min_experiment/test_run_ledger.py -q
```

Reading the ledger checks every entry's hash, the chain between entries, and that the anchor
names the last entry. The test does the same on the committed copy.

## Updating it

The coordinator still writes to its working copy, one writer at a time. A new snapshot is
committed here by pull request when a task closes and when the operator rules on something.
A snapshot only ever adds entries: the test fails if an entry already committed is changed,
because that breaks the chain.

## Limits

- Entries 1 to 31 were written before the ledger was in the repository. Git history shows
  when this snapshot was committed, not when each entry was written.
- The anchor sits beside the ledger. Before this snapshot, replacing both with an older pair
  would not have been detected; from here on, git history shows it.
- Not included: worker transcripts, candidate trees and check working directories. They are
  still only in the coordinator's scratch space. Worker candidates are also on the sandbox's
  `worker/*` branches, at the commits the ledger names.
- An entry records what the coordinator wrote at the time. Where a later entry corrects an
  earlier one, both stay.
