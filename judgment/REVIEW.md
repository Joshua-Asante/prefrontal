# Local review of persistent judgment

Match Claude's independent report to the exact candidate head. A change after
review requires another check. This candidate is advisory. No adoption decision
is requested.

Compare the candidate with local snapshot `42616673d67921333958a2add0d08751864be21e`.
This snapshot reproduces the source of main `2c4e38ce687154b66d36a7627f3d2065b8b6211a`
with different local history. Exclude the snapshot commit itself. See the
[scope and handoffs](../docs/superpowers/plans/2026-12-21-persistent-judgment.md).

## Reproduce

Run from the candidate root with Python 3.14, Git and pytest. Replace `HANDOFF`
with the folder containing the original `START-HERE.md`. The packet comparison
checks the three input hashes before using the supplied files.

```console
git rev-parse HEAD
git status --short
git diff --check 4261667 HEAD
python -m pytest tests/judgment tests/attention tests/worldview -q
python -I -B -X utf8 tests/judgment/compare_packet.py "HANDOFF"
python -m judgment judge --input judgment/examples/matrix.json
python -m judgment judge --input judgment/examples/matrix.json --json
```

For the full test set, run `python -m pytest tests -q -ra`. Where the Windows
environment loses an empty Git configuration value after the workflow test, use
two fresh processes covering the same collection.

```console
python -m pytest tests/scripts/test_security_review_workflow.py::test_the_checker_gets_no_fetch_credential -q -ra --tb=short
python -m pytest tests -q -ra --tb=short -k "not test_the_checker_gets_no_fetch_credential"
```

## Check by a separate route

- Hold a receipt constant. Change only what is owed. Expect the full record to
  continue and optional work to end. Check both premature stops and wasted work.
- [Interrupt a disposable project](REPLAY.md). Inspect the actual file independently
  before reporting delivery. Replay copied events, changed instructions, exhausted
  attempts and a direct stop. Check the other scope separately.
- Try the [method examples](METHODS.md). A routine repair should proceed. Missing
  evidence should leave inquiry open. The deployment fixture should hold.
- Compare each action, reason, missing fact and trigger across the command,
  the generated brief and the original evidence. Preserve disagreements and
  failures with exact commands and the head inspected.

Known cases measure implementation behavior. [Unseen comparisons](FUTURE-EVALUATION.md)
are a separate proposal.
