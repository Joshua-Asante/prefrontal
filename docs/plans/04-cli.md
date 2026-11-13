# Plan 4: The `prefrontal` command line

## Goal

Give the worker and the operator one command line that carries snapshots and results and adds no authority. It provides results during the run, the requirement and scope in front of the worker, an advisory local check, and a status view for the operator.

## Spec sections

- Works during the run: level 1 and the three rules
- What counts as a submission
- The workflow: steps 3 to 6
- Lifecycle: "Unobserved facts stay unknown"
- The acceptance package: "Agents may draft, and the operator approves"

## Interfaces

Entry point: `python -m reflection` (the `reflection/__main__.py` module). It is vendored, so it runs as `python -I .prefrontal/vendor/prefrontal/...` in a target repo. Exit codes: `0` ok, `1` checks failed or the result was refused, `2` usage error, `3` unavailable.

| Command | Who | What it does |
| --- | --- | --- |
| `prefrontal register <id>` | Worker or operator | Drafts a package skeleton under `.prefrontal/packages/<id>/` on a preparation branch, and opens a pull request. It cannot approve or merge |
| `prefrontal brief [<task>]` | Worker | Prints the requirement, scope, known omissions, the attempts left, and in a chain the current milestone |
| `prefrontal snapshot [<task>]` | Worker or hook | Plan 3's `snapshot`. It prints the tree and ref. Not a submission |
| `prefrontal submit [<task>] [--tree T] [--milestone M] [--wait SECONDS]` | Worker or hook | Snapshots if needed, then resolves and prints the frozen submission identity (plan 3): the submission id, registration hash, and milestone. It sends `repository_dispatch` to the relay; it never dispatches the controller directly. It optionally waits, then prints the result in the spec's wording. It reports "refused" (with the reason) and "dropped before admission" as such. Resubmitting a dropped submission keeps the same id |
| `prefrontal check [<task>]` | Worker | Runs the registered checks locally, prints "advisory, unattested, accepts nothing", and never posts anything |
| `prefrontal status [<task>]` | Operator or worker | Shows each of the following, with unknowns printed as `unknown` (the level-0 list): <ul><li>verification outcome, operator decision, and task status, kept separate</li><li>overdue and unfinished tasks</li><li>receipts and rule acceptances</li><li>whether the final commit's tree matches an accepted snapshot</li></ul> |

**Output rule.** Results print as "All registered checks passed on tree `abc1234` (attempt 1 of 3). Not covered: …". The word "verified" never appears, and a test enforces it.

**Configuration.** `.prefrontal/config.json` in the target repo holds the operator login, the bot login, the controller workflow file name, and the relay's `repository_dispatch` type (plans 3 and 9). The token comes from an environment variable.

## Files

- `reflection/__main__.py`, `reflection/cli.py`
- `tests/test_cli.py` (argument parsing, output wording, exit codes, a fake ledger)

## Tests

| Case | Test |
| --- | --- |
| D1, D2 | `submit --wait` prints the receipt's wording and exits 0 or 1 |
| D5 | An `error` status prints "unavailable", exits 3, and says no attempt was counted |
| D10 | Submitting the same tree twice prints the same submission id both times |
| (refusals) | A refusal at `admit` (stopped, budget spent, superseded, wrong milestone) prints the reason and exits 1, with nothing reported as a failed check |
| D7 | `status` shows a task past `due` with no submission as overdue, with "interrupted" and "in progress" never inferred |
| D11 | `snapshot` and `check` post nothing and spend nothing |
| D13 | `brief` plus `status` on a fresh clone give a second worker everything in plan 3's `resume_context` |
| (unit) | No output contains "verified". `check` output always carries the advisory label |

## Dependencies

- Plan 1: the package format, for `register` and `brief`.
- Plan 3: snapshot, submit, and the ledger.
- Plan 5 adds chain fields to `brief` and `status`.

## Open questions

1. **Installation.** Is the vendored copy enough, or should the command line also be installable (a `pyproject.toml` console script) for agents that work outside the target repo?
2. **Waiting in `submit`.** What should the default `--wait` be? Cloud agents may prefer returning immediately and polling with `status`.
3. **Pull requests from `register`.** Should `register` open the preparation pull request itself, which needs the bot's pull-request permission, or only write the files?
