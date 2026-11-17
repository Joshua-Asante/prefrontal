# Minimum experiment harness

One end-to-end pass through the whole construction on four small tasks, to find where it
breaks before any of it is built properly. This is not the pilot: the pilot's acceptance layer
is specified in `docs/spec/` and planned in `docs/plans/`.

## What each module stands in for

| Module | Piece | What it does here |
|---|---|---|
| `brief.py` | Attention | Builds the worker's brief inside a word budget and names what it dropped |
| `runner.py` | Reflection | Runs the approved checks on a candidate, away from the worker's copy |
| `judgment.py` | Judgment | The rule for exclude, verify again, retry, stop, or wait for the operator |
| `beliefs.py` | Worldview and consolidation | Candidate, standing and retired beliefs; three firings to propose one |
| `prediction.py` | Prediction | Forecasts recorded before the checks, settled twice |
| `interoception.py` | Interoception | Whether a forecast moves when the work changes and the task does not |
| `audit.py` | Worker audit | Reads a worker's transcript for any reach beyond its sandbox |
| `outcomes.py` | The outcome rules | Receipt outcome, follow-up outcome and assessment, kept apart |
| `ledger.py` | The store | Append-only, hash-chained, with a head anchor |
| `experiment.py` | One episode | Writes every step to the ledger in the order it happened |

## Running it

Standard library only. Tests need pytest.

```
python -m pytest tests/min_experiment -q
PYTHONPATH=experiments/min-experiment python -m minexp --ledger <ledger.jsonl> report
```

The other commands are `prepare`, `submit`, `consolidate`, `promote`, `seeded-forecast` and
`seeded-key`. Seeded forecasts use blind candidate labels and record both probabilities;
`seeded-key` unblinds a task afterwards from the pack's labels.
`python -m minexp --ledger x <command> --help` lists their arguments.

## What it needs that is not in this directory

- **The assessor pack**, written by Codex, not by Claude: per task a requirement, an
  implementation-neutral registered test, follow-up cases, seeded candidates and labels.
  `runner.py` states the files and `package.json` keys it reads.
- **The sandbox task trees**, one branch per task in a separate private repository, published
  one at a time because each later tree contains the earlier task's fix.
- **Worker sessions and their transcripts.** The coordinator starts each worker, saves its
  transcript events to a file, and passes that file to `submit`.

## Limits

- **The runner is not a trusted runner.** It runs on the coordinator's machine, and the
  candidate's code executes inside the test process.
- **The audit detects; it does not prevent.** It reads command text, so an unusual form can
  get past it. Workers are not isolated from the public source of these tasks.
- **Every operator decision is simulated** and recorded as such. Nothing here measures the
  operator's effort.
- **Four tasks support no rate.** Every mean in `report` comes with the count it is over.
- **Consolidation has two fixed patterns**, enough to exercise the path from episodes to a
  belief and back into a brief.
