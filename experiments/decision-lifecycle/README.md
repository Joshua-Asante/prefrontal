# Replaying the T2 handoff

[What happened](RESULTS.md) · [Proposed comparison](REGISTRATION.md) · [Report form](REPORT.md)

The November workflow caught an obsolete parent after building it. Can an earlier
check prevent that rework while allowing unrelated tasks to proceed? This directory contains an offline example and measurement tools.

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
The same example generator must never play either participant in the comparison.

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
   in the conditions reference. Supply positive integer K, UTC deadline, positive integer
   `action_limit_seconds` and the sealed
   random seed as text. For a later live stage use `template live`, name the controlled
   report and complete each match before assignment.
2. Save the prepared worksheet. Preserve its pin separately. It binds the design,
   assignment, protocol, code and fixtures. The order of rows gives the randomized
   order within each controlled pair. For live pairs it assigns arms to the prelisted
   tasks. Never give the worksheet to participants.
3. Fill the rows from primary evidence and the independent assessment. Record UTC
   timestamps (`started` and `completed`, e.g. `2026-12-17T12:00:00Z`), numeric cost in USD
   and integer counts. Use handoff events, including retries, without timing human work.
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

Count wrong builds, repeated investigations, unjustified holds, missed required
escalations and interruptions outside ordinary review. Mark the unnecessary subset
of interruptions separately. Record zero only when observed. The [protocol](REGISTRATION.md)
defines these outcomes and the comparison rule. Positive values in `improvements`
favor B. A tie retains A. Use the [report form](REPORT.md) to explain what changed.
The revised design requires a new pin. Do not reuse older worksheets.
