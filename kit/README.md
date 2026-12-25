# Prefrontal process kit

Version: see [VERSION](VERSION). Each version is a copy of files reviewed and merged in
Prefrontal's repository, which is private; the kit repository's commit for that version names
the Prefrontal commit it was copied from. A trial report names the kit version and the kit
repository's commit.

A small set of written practices, two agent skills and two optional Claude Code hooks for
people who run several coding agents on one codebase. It comes from
Prefrontal, an executive-function stack for AI agents that is still being built. This kit is not that stack. It has no receipts, no trusted runner and no forecasts.

## What it is for

Prefrontal's own work runs Claude and Codex side by side, with one human operator. Three
failures were caught there in November 2026:

| Failure | What caught it |
| --- | --- |
| An acceptance rule was changed after its test had started | The other agent's review, applying a written rule that a frozen registration may not change |
| A reference solution passed every registered check and was still wrong | A review that read the requirement, not just the tests |
| A task was built from a superseded decision that lived in another session | A second session that checked the tree against the approved one by its own route |

All three catches came from the practice: decisions written down and read first, tests frozen
before they run, and review by a different agent that re-derives claims. None came from a
hook. The kit packages that practice so it can be tried on other people's work. The question
a trial answers is whether it catches anything your own review would have missed, and at what
cost in your attention.

## What is in it

| Path | What it is | Needed |
| --- | --- | --- |
| [PRACTICE.md](PRACTICE.md) | The practice, written to paste into your agents' instruction file | Yes |
| [templates/goals.md](templates/goals.md), [templates/rulings.md](templates/rulings.md) | The two files every session reads first | Yes |
| `skills/handoff-verify`, `skills/verify-source`, `skills/fable-method` | Agent skills: check a handoff's claims before acting on it; check a value's source before quoting it; a checked loop for a repo task | Recommended |
| `hooks/` | `guard_shell_command.py` asks before hook bypasses and destructive git or file commands. `guard_operator_acts.py` asks before merges and before a push whose branch it cannot see (no refspec, or `HEAD`), and refuses auto-merge, unpinned merges and pushes to `main`. Both use `_shell_tokens.py` | Optional |
| [settings.example.json](settings.example.json) | For your user settings: the hook wiring, credential paths agents may not read, and edit denials for the hooks and those settings | Optional |
| [REPORT.md](REPORT.md) | What to send back after a trial | For a trial |
| [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) | The MIT licence of `fable-method`, which the kit's copy of that skill is adapted from | Keep with the skill |

The hooks and skills are copies of Prefrontal's reviewed files, made by a
build script in Prefrontal's repository. Prefrontal-specific names and rules are replaced, and two
behaviours are changed. Prefrontal lets an agent's pinned merge through under its operator's
standing ruling, while this kit asks you each time. Prefrontal leaves a push with no named
branch to a server rule on `main`, while this kit asks, since you may have no such rule.

## Install

Prefrontal's CI runs the kit's tests with Python 3.14 on Linux and Windows; older versions are
untested. Standard library only.

1. Copy `PRACTICE.md` into your agents' instruction file (`AGENTS.md`, `CLAUDE.md` or
   equivalent) and edit it to fit. Put your name where it says "the operator".
2. Copy `templates/goals.md` and `templates/rulings.md` to `docs/` (or wherever your agents will
   read them first), and fill in your current goals.
3. Optional: copy `skills/*` to `.claude/skills/`.
4. Optional, Claude Code only: read both hook files first, because hooks run local code with
   your permissions. Then copy `hooks/*` to `~/.claude/hooks/prefrontal-kit/` in your home
   folder and merge `settings.example.json` into your user settings, `~/.claude/settings.json`.
   Restart the session: hooks load at start. The hooks then apply in every project.

   Keep them out of the repository. Claude Code runs a hook before it decides whether to allow
   the tool call, so a hook file inside the project is code your agent can rewrite and then
   have run with your permissions. The example's `Edit(...)` denials stop Claude Code's edit
   tools from changing the hook folder or your user settings.

The operator-acts hook assumes your default branch is `main`.

## What leaves your machine

- **To Prefrontal or its operator:** nothing. The kit has no telemetry and makes no network
  calls of its own. A trial report is written by you, by hand.
- **What still happens, as before:** your agents send your files, including the goals and
  rulings files, to your agent providers. Your Git host receives what you push. Two skills tell
  the agent to run `git fetch` against your own remote.
- **Inside your session:** the hooks return a short message to the agent when they ask or
  refuse.

## Limits

- **The hooks are accident guards, not boundaries.** They read command text, so an unusual form
  gets past them. Both return nothing on input they cannot parse, which defers to Claude Code's
  normal permission rules. The shell guard reads Bash commands only; the operator-acts guard
  also reads PowerShell and GitHub's MCP merge tools.
- **The edit denials cover Claude Code's edit tools only.** A shell command runs as you and can
  still change the hooks or your settings, and a project's own `.claude/settings.json` can add
  hooks of its own.
- **Only Claude Code is hooked.** Other agents get the practice and the skills, not the hooks.
- **The practice works only if both agents follow it.** Nothing here forces a review to happen.

## Turning it off

Remove the kit's entries from `~/.claude/settings.json`, delete `~/.claude/hooks/prefrontal-kit/`
and restart the session. Do this by hand: the kit denies your agent's edit tools both paths. Remove the skills from `.claude/skills/`, and the practice from your
instruction file, if you no longer want them.
