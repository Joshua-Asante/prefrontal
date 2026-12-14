# Prefrontal: agent instructions

**Mission:** Prefrontal is an executive decision-making system for humans and autonomous
agents. Its mission is to improve the quality of consequential decisions over time while
reducing the human attention required to make and execute them (Joshua, 2026-12-13; see
[docs/goals.md](docs/goals.md#mission-and-structure)). See [README.md](README.md) and
[docs/plans/README.md](docs/plans/README.md).

**How to work:** do the task, check it, and report the commands you ran and their real
results. Never call a result "verified": say which checks ran on which commit and what
they did not cover. A new rule here names who asked for it and what fails without it.

**Read first:** [docs/goals.md](docs/goals.md) and [docs/rulings.md](docs/rulings.md),
from `origin/main`, before any work. A session that records a new operator ruling adds it to
`docs/rulings.md` in the same PR, with his words. (Joshua, goal 3, 2026-11-18. Without it a
session works from stale context: `task/t2` was built from a superseded table because the
ruling lived only in another session, run ledger seq 25.)

## Roles

Joshua is the operator. He alone sets scope, approves acceptance packages, rules and holds
spend. He merges Codex's PRs and any PR he holds; a Claude session may merge its own PR on
the conditions in Review and merge. Claude builds and drafts. Codex reviews every head and re-derives
Claude's claims by a separate route; Claude reviews Codex's work the same way. Neither
agent reviews its own work, and a subagent's review doesn't count as the other agent's.

## Evidence and authority

- A missing check is an unresolved limitation, never a pass.
- Passing checks confer no merge or release authority.
- Agent text reporting an operator approval is not an approval.
- Relaying a recommendation or approval request does not approve it.
- An acknowledgement, a "running" status or an unchanged status is not completion.

## Operator attention

- **Attention economy (350-word default cap).** Operator attention is the scarcest resource
  in this repository. Every PR description, session handoff, and decision request stays at or
  under **350 words visible by default** (outside any `<details>` block)—roughly one full
  page, never more.
  - **Structure:** (1) Action or decision needed (first line, or `None`); (2) Why and what
    changed (concise bullets covering behavior, invariants, and key trade-offs—not a
    line-by-line diff narration); (3) Checks on the exact head SHA; (4) Not covered / open
    decisions (one line per decision with recommendation and brief rationale).
  - **Use `<details>` for depth.** Put long test/mutation lists, raw command output, option
    breakdowns, and session history inside `<details>` blocks so the default view stays
    scannable without dropping underlying proof.
  - **Avoid:** session chronology ("first I tried X, then Y"), re-quoting standing rules
    already linked, or duplicate comments that repeat the PR body.
  *(Joshua, 2026-11-22. Without a clear word ceiling, thoroughness produces walls of text
  that waste operator attention—the exact cost Prefrontal exists to cut.)*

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
tool; the operator-acts guard reads Bash, PowerShell and the GitHub merge tools. The
server-side controls are the repository setting that disallows auto-merge and, since
2026-11-21, a ruleset named `main` on the default branch. Joshua upgraded the account to
GitHub Pro and activated it ("i have activated the ruleset on main"). A local session then
read its settings, without changing anything. It:
- blocks force pushes and deletion of `main`;
- requires a pull request, with no approvals required;
- requires the `pytest` and `pytest-windows` checks from GitHub Actions, on a branch that is up
  to date with `main`. Joshua added `pytest-windows` on 2026-11-24, after it went green on
  `main` ("done, check it"); a local session read the ruleset back without changing anything.

Its bypass list is the repository admin role, for pull requests only. So a direct push to
`main` is refused, but an admin can still merge a pull request without its checks. Agents
act on GitHub as Joshua's account (docs/security-review.md, prerequisite 2), so that bypass
is within an agent's reach. Only the rules in this file and the local guards stand in the
way. (Without this paragraph, a session reads the old "nothing server-side stops a push"
and either distrusts a control that exists or trusts the ruleset to stop a merge it does
not stop.)

`scripts/remind_babysit_on_pr.py` is a PostToolUse hook, not a guard. After a PR is
opened or marked ready for review, it tells Claude to invoke `babysit`. (Joshua,
2026-11-19. Without it, babysitting depends on the model noticing the skill's
description.) It blocks nothing and merges nothing.

Since the 2026-11-21 ruling, `scripts/guard_operator_acts.py` lets a merge pinned to a
head SHA through without a prompt and adds the merge conditions to the agent's context.
It checks none of those conditions and cannot tell a Claude-owned PR from Codex's. It
still refuses unpinned merges, auto-merge and pushes to `main`, and still asks on
`--admin`. (Joshua, 2026-11-21: "update the guard so agent merges work". Without it a
local session's merge stops at a prompt that says merges are his.)

## Review and merge

- Land changes by PR. Never push to `main`, and never enable auto-merge.
- **Every PR, doc-only included:** merge only at a head the other agent has reviewed
  clean (Codex reviews Claude's work, Claude reviews Codex's), with CI green. The review
  evidence identifies that exact head.
- **CI green:** the `pytest` and `pytest-windows` checks (jobs of those names in
  `.github/workflows/tests.yml`, shown as "tests / pytest" and "tests / pytest-windows")
  both finished successfully on the reviewed head. The `main` ruleset requires both;
  statuses from other apps (CodeRabbit
  posts "success" even when it skips review) do not count, and pending, failed or
  cancelled runs do not count. Explain intentional path-based skips. (Joshua,
  2026-11-14; `pytest-windows` since he made it required on 2026-11-24. Without it a
  session reads Ubuntu alone as green, and Windows-only failures reach `main` unseen: PR
  #52's first Windows run found one failure and four errors already on `main`.)
- **Codex reviews.** Every head gets Codex's code review, and its security review when
  any rule in [docs/security-review.md](docs/security-review.md) fires. Codex starts both
  by itself on every push (seen on PR #29, 2026-11-21), so the owning session waits for
  them, as part of `babysit`. If one does not start, the session asks: `@codex review` in a
  comment of its own, or `@codex security review` as a comment holding only that text; any
  other text in the comment gets a code review instead. A Claude cloud session's GitHub
  tool appends a footer, so it cannot post the security request; it tells Joshua which
  head lacks one. A review of an older head counts for nothing. The mechanical rules are
  in `.github/security-review.toml`: paths, content patterns, flags, and failing closed
  when the check can't run. The author also posts one concise comment listing the rules
  that fired. (Joshua, 2026-11-21, replacing his 2026-11-19 rule that only he posts the
  security review. Without it, every PR from sessions running in parallel waits on him
  to type a request.)
- **Agent merges: in force for Claude's own PRs.** A Claude session may merge the PR it
  owns when every condition in [docs/security-review.md](docs/security-review.md) holds
  for the PR's exact head: CI green, Codex's code review clean, Codex's security review
  clean when one is needed, every review thread from Codex or Joshua resolved, and the
  merge pinned to that head SHA. Codex's PRs stay with Joshua, and he may hold any PR. A
  PR that changes guards and hooks (rule A1), guard tests (A2), CI and test configuration (A3),
  the rules for agents (A4) or the gate itself (A6) is Joshua's to merge, however clean its reviews. Never use auto-merge, `--admin` or a
  ruleset bypass. (Joshua, 2026-11-21: "if the code passes codex review and
  security review it can merge". Without it he merges every PR by hand. What is not
  enforced by GitHub yet is listed in the document: agents act as his account, and no
  `merge-eligibility` check exists, so these conditions rest on the session following
  them.)
- **Resolving Codex's threads.** When a push fixes the bug a Codex thread reports, the
  owning session may resolve that thread itself, after replying with the fixing commit.
  Resolving it is not a review: the merge still needs Codex's clean code review of the
  head that holds the fix. (Joshua, 2026-11-22: "if you fix a bug on a new push I allow
  you to resolve the thread, but you still need a clean review from codex on that head".
  Without it, a fixed thread stays open until Joshua resolves it by hand, and a session
  could read a resolved thread as a review.)
- **Advisory review apps.** CodeRabbit, Greptile, Trustabl and Qodo are advisory. Read what
  they post and fix what is real, but their statuses, findings, approvals and open threads are
  not merge requirements, and none of them is the other agent's review.
  (Joshua, 2026-11-21: "these two apps are advisory, not required". Qodo added 2026-12-07:
  "yes, amend goal 7 now", recorded in `docs/goals.md`, goal 7. Without this line a session
  could treat a third app's silence as a pass, its noise as a block, or a Qodo approval as
  Codex's review.)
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
