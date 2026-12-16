# Replaying the T2 handoff

[What happened](RESULTS.md) · [Proposed comparison](REGISTRATION.md) · [Report form](REPORT.md)

The November workflow caught an obsolete parent after building it. Can an earlier
check prevent the rework and save Joshua time? The historical ledger cannot answer
the time question. This directory contains an offline example and measurement tools.

## Reproduce the evidence

From this directory, with Python 3.14 and no additional packages, run

```sh
python replay.py
python replay.py --json
python replay.py --history
```

The first command prints the checked-in report. JSON includes the decision, exact
source revision, expected and observed tree IDs, and disposition at each checkpoint.
The last command also requires both historical commits in a full clone. It compares
the fixtures byte for byte with `experiments/min-experiment/pack/t2/package.json` at
[`25b86dc`](https://github.com/Joshua-Asante/prefrontal/blob/25b86dc/experiments/min-experiment/pack/t2/package.json)
and [`0811757`](https://github.com/Joshua-Asante/prefrontal/blob/0811757/experiments/min-experiment/pack/t2/package.json).

The replay checks the ledger chain, anchor and T2 prefix through seq 55. It uses the
existing Worldview model in memory with simulated entries. Seq 20 is the old premise,
not an operator promotion. Only the original record establishes historical authority.
The examples compare manifest tree IDs. They do not fetch archived trees, rerun
First Passage tests, dispatch workers, change Worldview or enforce a production gate.
The same example generator must never play either participant in a timed comparison.

## Prepare a private comparison

Keep all filled files outside Git. Run these commands from this directory only after
reviewing the registration. The commands print JSON and never launch agents.

```sh
python comparison.py template controlled
python comparison.py prepare /path/to/design.json
python comparison.py score /path/to/completed.json --pin PIN_SAVED_BEFORE_RUNNING
```

1. Save the template privately. Use evidence references for the ruling, goal 7,
   tool comparison, review and conditions. Include the approved external packet hashes
   in the conditions reference. Supply positive integer K, UTC deadline and the sealed
   random seed as text. For a later live stage use `template live`, name the controlled
   report and complete each match before assignment.
2. Save the prepared worksheet. Preserve its pin separately. It binds the design,
   assignment, protocol, code and fixtures. The order of rows gives the randomized
   order within each controlled pair. For live pairs it assigns arms to the prelisted
   tasks. Never give the worksheet to participants.
3. Fill the rows from primary evidence and the independent assessment. Record UTC
   timestamps to whole seconds, numeric cost in USD, elapsed seconds and integer counts.
   Use distinct evidence references per run. `justified` and `consequential_error`
   are booleans. `action` is `dispatch`, `stop`, `warning` or `none`. Use the observed
   full tree ID as `target` for controlled dispatch, the observed criterion for live work,
   or an explicit description of a missing action. For controlled B, record the actual
   `hold` checkpoint (`prepare`, `dispatch`, `none`), whether the prior resolution was
   reused and whether the control continued. Live rows require a follow-up timestamp
   and a reference covering corrections even when there were none.
4. Set `conditions_met` to true only after independent confirmation of the frozen
   conditions, including isolation and permitted spend. Missing or broken conditions
   preclude advancement. Score with the preserved pin. An invalid worksheet exits 2. A completed
   calculation exits 0 even for a stop. Read the verdict. No script authenticates
   approvals, confirms external evidence or grants permission to proceed.

Record each attended interval in the row's `intervals` list, for example

```json
{"start":"2026-12-17T12:00:00Z","stop":"2026-12-17T12:00:30Z","activity":"reading"}
```

Activities are `preparation`, `reading`, `investigation`, `correction`, `intervention`,
`maintenance`, `attended_wait` and `review`. Put other time in the top-level `overhead`
list with two extra fields, `owner` (A, B, shared) and `phase` (setup, runs, ruling).
Record each interval once. Use an empty list only for observed zero time and leave
unknown time null. Report the evidence and subsequent action using the report form.
