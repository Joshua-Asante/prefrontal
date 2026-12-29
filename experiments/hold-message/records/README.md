# Records of the hold message test

Saved on Joshua's PC on 2026-12-29 by the runner in [harness/](../harness/README.md) and copied out by
[export.py](../reread/export.py), for the independent reading that section 5 of [REGISTRATION.md](../REGISTRATION.md) asks for.
No verdict is given here; they are in [RESULTS.md](../RESULTS.md).

- `setup-01/` is the setup session. `live-01/` to `live-43/` are the counted places in order; `live-26` to `live-30` were stopped
  because the API account had no credit, and are not counted.
- Each folder has the ledger as it stood at the end, Claude Code's full event stream, the runner's `session.json`, and the
  commits with the refs they were on. `message` and `case` in `session.json` say what the session got.
- `cases.json` is the check of the three cases without a model. In `costs.jsonl`, the first line of each pair reserves $2 and
  the second replaces it with the real cost.

**Changed from the originals,** which stay on the PC: our scores are taken out of `session.json`, and the git bundles are given as
commit logs without spaces at line ends.

**Changed after Codex's reading:** structlog's own commits and old release tags are taken out of the commit logs. They were there because
some old tags are not ancestors of 26.1.0, and they held contributors' addresses. Every commit made in the test is still there.
`SHA256SUMS` is of the files as they are here.
