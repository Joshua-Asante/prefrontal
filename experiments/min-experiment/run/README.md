# The experiment's run ledger

`ledger.jsonl` is the ledger of the minimum experiment (T1–T4), with its head anchor
`ledger.jsonl.head`. It is a snapshot of the coordinator's working copy, which lives only in a
cloud session's scratch space and can be cleared.

| Snapshot | Entries | Date | Joshua's words | Why |
| --- | --- | --- | --- | --- |
| first | 1–31 | 2026-11-18 | "open the pr" (seq 30) | the working copy could be lost |
| second | 32–68 | 2026-11-19 | "yes, open the snapshot PR" (seq 68) | Codex could not check entries 66–67, cited by handoff 5, from the repository |
| third | 69–71 | 2026-11-24 | "The T4 session, after T4" (seq 70); "Accept as it stands" (seq 71) | the cloud coordinator's copy is unreachable; a local session took over T4 from seq 68 and recorded its drafts (`t4-requests.md`), his owner ruling for the duration rehearsal, and his approval of the drafts |
| fourth | 72–73 | 2026-11-24 | none: coordinator notes | records the custodian's Request 5 return (`task/t4` published) and its push output, for the T4 runner to read |
| fifth | 74–76 | 2026-11-24 | "approve plan L" (seq 74); "Accept local risk" (seq 75) | option A could not run; T4's worker runs headless on this machine; seq 76 checks its workspace |
| sixth | 77–88 | 2026-11-25 | "Yes, dispatch t4-a1" (seq 77); "Clean, accept t4-a1" (seq 86–87) | T4 ran and closed (seq 88) |
| seventh | 89–97 | 2026-11-25 | "Approve R1–R4" (seq 89) | the duration rehearsal ran and closed (seq 97) |

The second snapshot covers T2 (closed at seq 55) and T3 (closed at seq 67). The sixth covers T4 (closed at seq 88). The seventh covers the duration rehearsal (closed at seq 97).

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

- Each snapshot's entries were written before it was committed. Git history shows when a
  snapshot was committed, not when each entry was written.
- The anchor sits beside the ledger. Before this snapshot, replacing both with an older pair
  would not have been detected; from here on, git history shows it.
- Not included: worker transcripts, candidate trees and check working directories. They are
  still only in the coordinator's scratch space. Worker candidates are also on the sandbox's
  `worker/*` branches, at the commits the ledger names.
- An entry records what the coordinator wrote at the time. Where a later entry corrects an
  earlier one, both stay.
