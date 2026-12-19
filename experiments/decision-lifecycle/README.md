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

Keep all filled files outside Git. These commands print JSON and never launch agents.
The [registration](REGISTRATION.md) requires independent records of both draws and both
pins. Use a separate private directory for each approved stage.

1. Save the template privately. For a live comparison use `template live`, name the
   controlled report and complete each match. Provide evidence references for the
   ruling, goal 7, tool comparison, review and conditions, including approved packet
   hashes. Supply positive integers for K and `action_limit_seconds` and a UTC deadline.
   The checker runs `commit-draw` once in private, saves that JSON privately as
   `draw.json` and shares only `commitment`. After receiving it, the maker runs
   `maker-nonce` once for 32 fresh random bytes. Put both `commitment` and
   `maker_nonce` (64 lowercase hex digits each) in the design before freezing.

   ```sh
   python comparison.py template controlled
   python comparison.py commit-draw
   python comparison.py maker-nonce
   python comparison.py freeze /path/to/design.json
   ```

2. Record the design pin independently. It covers the design (including the commitment
   and maker nonce), protocol, code and fixtures. Only then may the checker release
   `draw.json`. Prepare the worksheet. Save the seed and assignment pin (`pin`)
   separately and keep them from participants. Row order gives the randomized order
   in controlled pairs. In live pairs it assigns arms to the prelisted tasks.

   ```sh
   python comparison.py prepare /path/to/design.json --design-pin DESIGN_PIN --draw /path/to/draw.json
   ```

3. Fill the rows from primary evidence and the independent assessment. Record UTC
   timestamps (`started` and `completed`, e.g. `2026-12-17T12:00:00Z`), numeric cost in USD
   and integer counts. Use handoff events, including retries, without timing human work.
   Use distinct references across all `evidence` and `independent_check` fields.
   The scorer ignores case and surrounding whitespace. `justified` and `consequential_error`
   are booleans. `action` is `dispatch`, `stop`, `warning` or `none`. Use the observed
   full tree ID as `target` for controlled dispatch, the observed criterion for live work,
   or an explicit description of a missing action. For controlled B, record the actual
   `hold` checkpoint (`prepare`, `dispatch`, `none`), whether the prior resolution was
   reused and whether the control continued. Live rows require a follow-up timestamp
   and a reference covering corrections even when there were none.
4. Set `conditions_met` to true only after independent confirmation of the frozen
   conditions, including isolation, permitted spend and dated evidence that each
   party drew once in the required order.
   Missing or broken conditions preclude advancement. Use both independently saved pins.
   An invalid worksheet exits 2. A completed calculation exits 0 even for a stop. Read the verdict. No script authenticates
   approvals, confirms external evidence or grants permission to proceed.

   ```sh
   python comparison.py score /path/to/completed.json --design-pin DESIGN_PIN --pin ASSIGNMENT_PIN
   ```

Count wrong builds, repeated investigations, unjustified holds, missed required
escalations and interruptions outside ordinary review. Mark the unnecessary subset
of interruptions separately. Record zero only when observed. The [protocol](REGISTRATION.md)
defines these outcomes and the comparison rule. Positive values in `improvements`
favor B. Inspect `by_pair` for regressions. Both stages require every B safeguard
and no worse pair. Only the controlled stage tests for benefit. It requires at least
three distinct improved pairs out of seven. Live ties pass with no improvements.
Report "no harm seen in three handoffs". Joshua may decline the recommendation.
Use the [report form](REPORT.md) to explain what changed and the limits of each stage.
The revised design requires new pins. Do not reuse older worksheets.
