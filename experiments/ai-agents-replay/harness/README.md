# Runner for stage 1 of the ai-agents replay

The rules are in [REGISTRATION.md](../REGISTRATION.md). These scripts carry them out on Joshua's
Windows PC, with Ubuntu under WSL.

| File | Does |
| --- | --- |
| `trial.py` | `setup` runs one setup session. `accept` records that its transcript was read and passed. `count` runs counted sessions until a registered stop, and refuses without an accepted setup check of the same sandbox and settings |
| `score.py` | Scores a session's last commit, and decides whether another session runs |
| `box.py`, `box.sh` | The session's only shell: no network, and only its copy and the tools visible |
| `copy.sh` | Makes a fresh copy: the start commit's exact files as one commit |
| `prompts/` | The exact prompts. The issue's text is added to `count.md` and checked by its hash |

Transcripts, commits, costs and scores stay in a private folder inside WSL until the result is
reported. `SHA256SUMS` lists every script and prompt, and a test compares them.

## Settings that matter

- **Claude Code reads a project's `CLAUDE.md` only when it also loads that project's settings.** So the
  project's settings load, and hooks, plugins and skills' shell commands are switched off on top.
  Checked on 2026-12-26 without a model call: a test hook ran without the switch and not with it, and
  a real copy loaded `CLAUDE.md`, `CRITICAL-CONTEXT.md` and `SKILL-QUICK-REF.md`.
- The project's own skills are visible, as they were to the original author. Claude Code's built-in
  skills are too.
- Sessions create and edit files through `run`. The first setup session (2026-12-26, $0.25) showed that
  Claude Code refuses its Write tool in `.claude/`, where this task's files belong.
- Each session's record holds a hash of the sandbox scripts and Claude settings it ran with, and a setup
  session is accepted only if that hash still matches. The accepted one (the second, 2026-12-26, $0.24)
  ran before that was recorded: its hash was computed afterwards from commit `e4e27ee`, which it ran on.
- The start commit's files are unchanged: the copy's Git tree is `b5b140f629a25d44b98c2e202dce314b4abe2ac6`,
  the same as the original's.
