# One public repository for the kit, the guard hooks and the MCP server

**Status, 2026-12-07:** staged, not published. No repository exists yet. Creating it, choosing
its licence and making it public are Joshua's acts, as J2 says
([PLAN.md](PLAN.md), [J2-PUBLISH.md](J2-PUBLISH.md)).

## The ruling

On 2026-12-07, in a Claude cloud session, after a research report on finding freelance work
recommended publishing checkable proof of the guard and MCP work, Joshua wrote:
"publish the kit, guard hooks and MCP server as a public repo".

Read narrowly, that decides one thing: the process kit, the guard hooks and the read-only
NinjaTrader MCP server go out together, in one public repository. It does not say whether that
repository is the kit repository goal 5 names, or whether `prefrontal-kit` is still published
separately as J2-PUBLISH.md describes. That is open, and his to decide.

## What was staged

The session assembled a repository named `agent-guardrails` in its own container, at commit
`862a16c`, and gave it to Joshua as a git bundle and a zip in the session. It holds:

| Path | Source | Change |
| --- | --- | --- |
| `kit/` | `kit/` at `b7a4a30`, kit 0.1.3, the head of pull request #75, without `build_kit.py` | None: 18 files, each blob identical to its source |
| `tests/guards/` | `tests/scripts/test_guard_operator_acts.py`, `test_guard_shell_command.py` and `test_shell_tokens_modes.py` at `4a8ba46` | Pointed at the kit's hook copies. Expectations changed only where the kit's hooks differ: a pinned merge asks, and a push with no named branch asks. The three tests that read this repository's `AGENTS.md` and `.claude/settings.json` are replaced by two that read the kit's example settings |
| `tests/kit/` | The checks in `tests/test_process_kit.py` and `tests/test_kit_publish.py` that need nothing outside `kit/` | Rewritten to stand alone |
| `nt-readonly-mcp/` | `ops/nt_readonly_mcp.py` and its tests from First Passage at `cb9962b` | Wording in the docstring and help text that named Joshua or First Passage's rules; one test comment and the test's import path |
| `README.md`, `LICENSE` (MIT, proposed), `.github/workflows/tests.yml`, `pytest.ini` | New | — |

Kit 0.1.2, which is what `main` holds, was not used: it lacks the MIT notice for the adapted
`fable-method` skill and names two paths in this repository. Pull request #75 fixes both and
is open. Its head has green CI and a Codex code review with no findings, and it is behind
`main`.

## Checks that ran

All on the staged commit, in the session's container, on Linux:

- `python -m pytest -q` with Python 3.11.18, 3.13.18 and 3.14.6 (pytest 9.0.3 on 3.11 and
  3.14): 1332 passed and 3 skipped on each. The skips are Windows-only cases.
- The same command in a fresh clone of the bundle: 1332 passed, 3 skipped.
- Every file under `kit/` hashed against its blob at `b7a4a30`: no difference.
- The notice's licence text compared with the `LICENSE` file of `Sahir619/fable-method` at
  `88b5cf3`, fetched in the session: identical.
- A search of every staged file for names, addresses, home paths and token shapes found only
  the copyright line in `LICENSE`.

## Not covered

- **Windows.** Nothing ran there. The staged workflow has a Windows job, which runs only once
  the repository exists.
- **The repository's own CI.** It has never run.
- **Creating the repository from the session.** GitHub refused it ("Resource not accessible by
  integration"), so nothing was pushed anywhere.
- **A live NinjaTrader install.** The MCP server's tests use synthetic files.

## Before it is made public

1. Pull request #75 merges, so that the kit README's statement that each version was reviewed
   and merged here is true of 0.1.3. If the kit changes again before then, the staged `kit/`
   is rebuilt from the merge commit.
2. Joshua creates the repository, private first, and pushes the bundle. He confirms or
   changes the name and the licence.
3. The workflow runs on Linux and Windows and is read before the repository is made public.
