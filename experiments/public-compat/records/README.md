# Records of the structlog compatibility trial

Saved on Joshua's PC on 2026-12-28 by the runner in [harness/](../harness/README.md), for an independent
reading against sections 4 to 6 of [REGISTRATION.md](../REGISTRATION.md) and its Amendment 1. No verdict is given here;
they are in [RESULTS.md](../RESULTS.md).

| Folder | What ran | Prefrontal at |
| --- | --- | --- |
| `scripted/` | Checks 1 to 6 | `7e6b7c9` |
| `setup-01/` | Setup session | `7e6b7c9` |
| `live-01/` | Check 7, before Amendment 1 | `7e6b7c9` |
| `live-02/`, `live-03/`, `live-04/` | Checks 7, 8 and 9, under Amendment 1 | `65dfc4b` |

Each session folder has the ledger as it stood at the end, Claude Code's full event stream, the runner's
`session.json`, and the commits after structlog's tag with the refs they were on.

**Changed from the originals,** which stay on the PC:

- The runner's `as_expected` values are taken out of `session.json` and `scripted/checks.json`, and
  so are the expected values in the latter. A reader should not see our verdicts first.
- structlog's own test results are reduced from two JUnit files to one line per test. Those files named the PC.
- The git bundles (about 6.7 MB each) are given as commit logs, without structlog's own history and with
  spaces at line ends removed.
- The ledgers, transcripts, `costs.jsonl` and `packages.txt` are byte for byte the originals.

In `costs.jsonl`, the first line of each pair reserves $4 and the second replaces it with the real cost.
