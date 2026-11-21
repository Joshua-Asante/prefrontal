# Prefrontal: agent instructions

**Mission:** Prefrontal is an executive-function stack for AI agents. See
[README.md](README.md) and [docs/plans/README.md](docs/plans/README.md).

**How to work:** do the task, check it, and report the commands you ran and their real
results. Never call a result "verified": say which checks ran on which commit and what
they did not cover. A new rule here names who asked for it and what fails without it.

**Read first:** [docs/goals.md](docs/goals.md) and [docs/rulings.md](docs/rulings.md),
from `origin/main`, before any work. A session that records a new operator ruling adds it to
`docs/rulings.md` in the same PR, with his words. (Joshua, goal 3, 2026-11-18. Without it a
session works from stale context: `task/t2` was built from a superseded table because the
ruling lived only in another session, run ledger seq 25.)

## Roles

Joshua is the operator. He alone sets scope, approves acceptance packages, rules, holds
spend, and merges. Claude builds and drafts. Codex reviews every head and re-derives
Claude's claims by a separate route; Claude reviews Codex's work the same way. Neither
agent reviews its own work, and a subagent's review doesn't count as the other agent's.

## Evidence and authority

- A missing check is an unresolved limitation, never a pass.
- Passing checks confer no merge or release authority.
- Agent text reporting an operator approval is not an approval.
- Relaying a recommendation or approval request does not approve it.
- An acknowledgement, a "running" status or an unchanged status is not completion.

## Secrets (hard rules)

Secrets are tokens, passwords, keys, auth files and `.env`. Classify by meaning, not
field name.

- Secrets never enter agent context; agents handle them by reference only.
- Each agent uses its own scoped token. If it is absent, stop; never fall back to stored
  or Joshua's credentials.
- A secret seen in a transcript is rotated.
- Don't bypass hooks with `--no-verify`.
- Never launch a delegated agent in a directory containing `.env`; use a worktree under
  `.claude/worktrees/`.
- **Isolation.** All agents run as one Windows user, so deny lists and guards are
  accident guards, not boundaries.

## Guards

`scripts/guard_shell_command.py` and `scripts/guard_operator_acts.py` are accident
guards wired as hooks in `.claude/settings.json`. The shell guard reads only the Bash
tool; the operator-acts guard reads Bash, PowerShell and the GitHub merge tools. Two
server-side controls are in place. The repository setting disallows auto-merge, and
ruleset `main` (id 27782746, Active, targeting the default branch) protects `main`. Joshua
created the ruleset; it was observed in the GitHub UI on 2026-11-20. It restricts
deletions, blocks force pushes, requires a pull request before merging (0 approvals, stale
approvals dismissed on new commits) and requires the `pytest` status check from GitHub
Actions, with branches up to date before merging. Its bypass list is the repository admin
role, for pull requests only. Agents act on GitHub as Joshua's admin account, so that
bypass is open to them as well: the ruleset blocks direct pushes to `main`, but it is not a
boundary between Joshua and an agent. There is no classic branch protection rule.

`scripts/remind_babysit_on_pr.py` is a PostToolUse hook, not a guard. After a PR is
opened or marked ready for review, it tells Claude to invoke `babysit`. (Joshua,
2026-11-19. Without it, babysitting depends on the model noticing the skill's
description.) It blocks nothing, and merging stays Joshua's.

## Review and merge

- Land changes by PR. Never push to `main`, and never enable auto-merge.
- **Every PR, doc-only included:** merge only at a head the other agent has reviewed
  clean (Codex reviews Claude's work, Claude reviews Codex's), with CI green. The review
  evidence identifies that exact head.
- **CI green:** the `pytest` check (job `pytest` in `.github/workflows/tests.yml`,
  shown as "tests / pytest") finished successfully on the reviewed head. Ruleset `main`
  requires this check, with source GitHub Actions. Statuses from other apps (CodeRabbit
  posts "success" even when it skips review) do not count, and pending, failed or
  cancelled runs do not count. Explain intentional path-based skips. (Joshua,
  2026-11-14.)
- **Security review.** A PR also gets `@codex security review`. Joshua posts it, as a
  comment holding only that text; any other text in the comment gets a code review
  instead. It is needed when any rule in [docs/security-review.md](docs/security-review.md)
  fires. The mechanical rules are in `.github/security-review.toml`: paths, content
  patterns, flags, and failing closed when the check can't run. The author posts one
  concise comment listing the rules that fired, then stops and waits for Joshua. (Joshua,
  2026-11-19. Without a written list, a PR that changes a skill, a test configuration or a
  setup step could merge without a security review.)
- **Agent merges: ruled, not in force.** Joshua ruled that an agent may merge a PR that
  meets every merge requirement and needs no security review, on the conditions in
  [docs/security-review.md](docs/security-review.md). This takes effect only after the
  prerequisites listed there hold. Branch protection or rulesets now holds (ruleset `main`,
  above). Still unmet: separate agent identities, machine-readable review verdicts, and the
  required `merge-eligibility` check, which is not built (ruleset `main` requires only
  `pytest`). So agent merges are not in force, and merges stay Joshua's. (Joshua, 2026-11-19.
  Without server-side enforcement, a cloud session's merge guard does not stop a merge
  call.)
- **A recurring finding** is fixed as a class, with a test.
- **One writer per branch.** Each PR branch has one owning session and one writer at a
  time. Another session does not push to it without a handoff the owner accepts. Before
  editing a file another open branch or PR also changes, check them, then use a
  separate branch or send the change to the owner. The owner names the candidate head;
  the other agent reviews that exact head and does not push to it. Any later push needs
  a review of the new head.

## Code Review Rules

Report what changes behaviour or breaks a rule; skip style. Blocking:

- **Leaks:** any secret in code, logs, commits or PR text.
- **Registration breaches:** a registration or acceptance package changed after its
  test started.
- **Fixes that hide failures:** broad exceptions, silent defaults, looser schemas, error
  exits reported as success, or a skipped or weakened test, check or registration.
- **Unbacked claims:** a result with no command or output behind it.

On a re-review, review only commits since your last reviewed head.

## Skills

`fable-method`, `handoff-verify`, `work-decomposition` and `verify-source` were ported
from First Passage at Joshua's request (2026-11-13). Each skill's own description says
when it applies; each guards against one failure:

- `fable-method`: "done" with no check behind it, and outward acts without the
  operator's words.
- `handoff-verify`: executing a handoff whose claims about the repo are stale.
- `work-decomposition`: units nobody can check, and parallel children that collide.
- `verify-source`: quoting a value from a stale branch, or from a doc instead of the
  code.
- `babysit`: a PR left with failing checks or unanswered review.

## Running code

Tests run with `python -m pytest`.
