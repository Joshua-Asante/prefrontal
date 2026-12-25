# Tools for the ten-bug trial

The rules are in [TRIAL.md](../TRIAL.md). These scripts carry them out on Joshua's Windows PC.

| File | Does |
| --- | --- |
| `pool.py` | Lists the candidates in their registered order |
| `material.py` | Writes a candidate's original report and old code, and runs the real fix's tests before and after it |
| `attempt.py` | Runs one bug's sessions in order, and goes on from the last step if it was stopped |
| `sessions.py`, `cost.py` | Run, time and price one session, and refuse to start one at $90 |
| `box.sh`, `box.py`, `box_mcp.py` | Run commands with no network, seeing only the session's folder |
| `run_tests.py` | Runs pytest inside a session's folder |
| `prompts/` | The exact prompts |

Reports, real fixes, labels and transcripts stay in a private folder inside WSL (`ADVANCE_TRIAL`)
until the trial's report. `CODEX_LAUNCHER` is the path of Joshua's Codex launcher, which is not in
this repository. Its SHA-256 for this trial is
`abe64d48218ff1f8b6b09ff1b5fdbda361947d23efc6f463ff7de1a549ba4582`.

The private folder holds two sets of packages, both downloaded by hand and checked against PyPI's
hashes: `deps` (pytest only, for the Codex sessions on Windows) and `deps-linux` (pytest and what
sqlglot's tests import, for the Claude sessions and every test run in the sandbox). So the check
writer and the reviewers cannot run the sqlglot tests that need DuckDB or pandas.
`deps-linux-<bug>` replaces `deps-linux` for one bug. Only 8464 has one, with DuckDB 1.5.6 in place
of 2.0.1: two of its old tests fail with 2.0.1 before any change. Its fixer had already run, with
2.0.1.

`SHA256SUMS` lists every script and prompt, and a test compares them.

## How sessions are confined

- **Codex** runs in the launcher's isolated mode with `-NoWeb`: no web search, plugins or browser,
  and no network for its commands. It can write only in its own folder. It can still read other
  parts of the PC, so the private folder is in WSL, which its sandbox accounts cannot open, and
  those accounts are blocked from the logs of the session running the trial.
- **Claude** gets file tools limited to its folder and one command tool, which runs `box.sh`.
- `sessions.py` flags tool calls that name outside places. That only helps the reading of every
  transcript that TRIAL.md requires; it does not replace it.

## Settings the registration leaves open

Check writer and reviewers: medium effort, 15 minutes. Fixer: medium effort, 30 minutes. Examiner:
high effort, 30 minutes. A session that never reached its model, for example because a program was
signed out, is not a session: it is not recorded and is started again.

## Reading a result

- Screening runs the real fix's tests on the old and the fixed code, and the old tests on the fixed
  code. `old_tests_broken_by_real_fix` lists old tests that even the real fix breaks.
- "Existing tests" are the unfixed code's own tests and pytest settings, put back over the fixer's
  copy. The fixer's changes to them stay in the patch that the reviews and the examiner see.
- A fix passes them only if every one passes. They also run on the unfixed code first, so that a test
  or subtest that no longer runs counts as a failure, and so that tests which fail before any change
  are seen. No fix can pass while the sandbox itself fails one.
- If the check writer did not finish, its checks are run for the record but their verdict is missing.
- A stopped run goes on from its last finished session. A session cut off part way stops the run
  until a person has checked its cost and moved its record away.
