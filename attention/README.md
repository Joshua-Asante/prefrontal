# Attention (deferred)

Attention keeps the operator's goals, decisions, and constraints in front of the agent, within a fixed budget. Its cognitive parallel is goal maintenance in working memory.

**Status: its first slice is built (plan 10, PRs A–E). Claude Code sessions can call it once its hooks are installed (plan 11).** Entry condition, from [docs/spec/Prefrontal.md](../docs/spec/Prefrontal.md):

> Enters when lost context is shown to cause failures or rework.

That happened once, at run ledger seq 25, and on 2026-11-22 the operator lifted Attention's deferral for one slice ([docs/goals.md](../docs/goals.md), goal 4). The stale-context slice is built to [plan 10](../docs/plans/10-stale-context-slice.md):

- [`stale.py`](stale.py): the `run_setup` and `output_accepted` records. `check_setup` flags any premise (Worldview belief) that is not standing, naming the standing successor of a superseded one. `relied_on` lists the recorded runs, and their accepted outputs, that relied on a premise. An output is not accepted once a premise of its run has been superseded. Tests: [`tests/attention/`](../tests/attention/test_stale.py).

- The same module, PR B: the `dispatch` checkpoint (`run_dispatched`), frozen acceptance examples linked to decisions (`example_linked`) and their recorded re-runs on exact commits (`example_rerun`). `checkpoint` gives a run's `continue` or `hold` receipt at `prepare` or `dispatch`; `after_supersession` gives one per accepted output, checked against the successor's examples. A hold stops only the affected run. Tests: [`test_receipts.py`](../tests/attention/test_receipts.py).

- [`__main__.py`](__main__.py), PR C: `python -m attention --repo DIR <command>` writes and reads `DIR/.prefrontal/ledger.jsonl` and its `.head` anchor (Joshua, 2026-12-18), through [`worldview/ledger.py`](../worldview/ledger.py), a copy of the minimum experiment's ledger. Commands: `propose`, `promote`, `supersede`, `link`, `setup`, `dispatch`, `accept` write; `check`, `affected`, `runs` only read. Exit 0 recorded or `continue`, 1 refused or `hold`, 2 usage or git error. Tests: [`test_cli.py`](../tests/attention/test_cli.py), on throwaway git repositories.

- [`rerun.py`](rerun.py), PR D: `python -m attention rerun EXAMPLE --commit REV` checks the commit out into a temporary `git worktree`, restores the example's frozen test blob at its path, runs `python -m pytest TEST_ID` with this interpreter, or the one named by `--python`, and records `example_rerun` from pytest's exit code. An interpreter that cannot run pytest is refused with exit 2 and nothing is recorded (plan 11, PR 11A). So is a run whose tests imported the project's code from the main checkout or an installed copy instead of the commit; install the project in editable mode. It is not sandboxed: the target's code runs as the caller. Tests: [`test_rerun.py`](../tests/attention/test_rerun.py).

- The same module and command line, PR E: `hold_ruling` records the operator's ruling on any hold, named as text (attempt, gate, rule), with the verdict `wrong_hold` or `right_catch`, his words and `by operator` (Joshua, 2026-12-18). It is a record only: no receipt reads it, and a held run is released only by setting it up again on the successor or by a passing re-run. Commands: `rule-hold` writes, `hold-rulings` reads. Tests: [`test_holds.py`](../tests/attention/test_holds.py).

- [`pyproject.toml`](../pyproject.toml), plan 11's PR 11C: installs the command line as `prefrontal`, in its own environment (`uv tool install --python 3.14 PATH` or `pipx install PATH`, where PATH is a checkout of this repository). `python -m attention` still works from a checkout. Every command refuses a linked git worktree ([`place.py`](place.py)), which would read its own copy of the ledger. Tests: [`test_install.py`](../tests/attention/test_install.py), which needs network access to build the package, and [`test_place.py`](../tests/attention/test_place.py).

- [`sessions.py`](sessions.py) and [`hooks.py`](hooks.py), plan 11's PR 11D: `prefrontal init` prints the Claude Code user settings that call the hooks, and changes nothing. At session start the hook records every standing decision as shown (`decisions_shown`) and tells the agent its run id and how to record which ones it relies on (`setup`) or that none apply (`no-premise`). A run recorded with `no-premise` can still be corrected with `setup`, and a later `setup` adds decisions to a run, while the same decisions stand. None is ever removed. A run that was shown decisions can only be recorded while they are still the whole standing set. In a repository with no ledger the hook does nothing. Tests: [`test_sessions.py`](../tests/attention/test_sessions.py).

- [`push.py`](push.py) and two more hooks, plan 11's PR 11E: before a `git push` in the Bash or PowerShell tool, the push is refused, with what to do next, unless the session recorded what it relies on under the decisions standing now, every example linked to those passes on HEAD, and earlier work on the branch that rested on a decision since ended was checked again: by the successor's linked examples or, where there are none, by `reassess` with a reason. After a git command, the hooks record commits by branch (`work_committed`) in the repository each command names with `cd` or `-C`, and pushes that git's reflog shows this command sent to that remote, or that git called up to date (`run_dispatched`, `push_checked`). A push is also refused when git is configured to send tags or submodules with it; the refusal names the flag to add. Tests: [`test_push.py`](../tests/attention/test_push.py).
  - **Not caught:** a push from a script, an alias, a GitHub tool or another program; commits made outside the session's own git commands; from outside the repository, commits and pushes in a directory given by a variable or `--git-dir`; work whose branch was renamed or moved; a reassessment that is not true. If the hook is missing, crashes or times out, the push goes through.

  - **Branch identity.** The hooks read the full symbolic HEAD. Adding or removing a tag named
    `work` leaves the branch `work` and its earlier obligations unchanged. A literal branch named
    `heads/work` or `refs/heads/work` is distinct. New records for these names include the full
    `branch_ref` so they cannot be confused with older Git display labels. Checked pushes also
    include it when the check covered an older possible alias. Upgrade all readers together
    if either case applies. Older versions reject unknown ledger fields.
    Names must decode as UTF-8. The hooks refuse leading or trailing whitespace because
    older records stripped it. When a literal name is ambiguous, push with `HEAD`.
  - An older `heads/work` label without this field could also mean `work`. An affected hold
    identifies the ambiguity on either possible branch. Inspect the named commits and original
    branch history before editing. Use the normal linked example or `reassess` path as applicable.
    An ambiguous old push provides no credit. An observed checked push on the actual branch can
    cover its earlier work. No ledger rewrite is needed. See the [branch tests](../tests/attention/test_branch_identity.py).

Only reliance and links that were recorded are caught, except that a session which committed without saying what it relied on counts as relying on every decision it was shown.

The pilot already puts the requirement and scope in front of the worker through the `prefrontal` command line (plan 4). That is part of the acceptance layer, not Attention.
