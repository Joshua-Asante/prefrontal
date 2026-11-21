# Security review and agent merges

**Status, 2026-11-19:**
- The **security-review definition is in force**. AGENTS.md points here, and every PR is
  checked against it, by hand until the checker exists.
- **Agent merging is ruled but not in force.** It needs the server-side check and the
  prerequisites below. Until they exist, merges stay Joshua's.

The mechanical rules live in [`.github/security-review.toml`](../.github/security-review.toml).
`tests/test_security_review_config.py` checks that the file is well formed and that its globs
cover the paths this document names. The checker that applies the rules to a diff is
`scripts/security_review_check.py` (next step 1, PR #29); the workflow that runs it is not
built yet. Globs ignore case, because a Windows or macOS checkout reads `agents.md` as
`AGENTS.md`.

## Joshua's rulings (verbatim)

2026-11-19 14:40 UTC, in a cloud session:

```text
we should configure it so that if a pr meets our merge requirements, you can go ahead and merge, unless it requires a security review. before changing this, we should hammer out what requires a security review so that those don't get missed
```

2026-11-19 14:46 UTC, in the same session, replying to Claude's draft of the rules below:

```text
Looks good overall—especially pinning eligibility to the exact head SHA, covering guard tests / conftest.py, and failing closed. Here are my rulings on the 5 questions plus 3 design requirements to include before you open the PR:

Rulings:
1. Scope (Rules 4 & 5): Cover all of them—all skills and setup docs. They're low volume and function as executable instructions / privilege boundaries.
2. False positives (Section B): Acceptable, as long as the check logs the exact rule and line/match that tripped so I can clear false positives quickly.
3. Codex's PRs: Yes, Claude may merge Codex's PRs under the same rules, with a strict no-self-merge constraint: the merging agent cannot have pushed any commit to the branch (even a small fix) without a fresh review on the new SHA.
4. Open review threads: Require all review threads to be *resolved*, not just answered.
5. Posting security reviews: Yes, I stay the only one who posts `@codex security review`. When a PR triggers the gate, post one concise comment listing which rule(s) fired, then stop and wait for me.

Design requirements to include:
- Server-side enforcement: Because cloud hooks don't actually block merges, don't rely on the local merge guard alone. Run the eligibility check as a required GitHub Actions status check (paired with branch protection / rulesets, including GitHub's native "Require conversation resolution before merging") so GitHub itself blocks non-compliant merges.
- Lock down clearing (Section C): Tie clearing a "needs security review" flag strictly to my GitHub username (e.g., my approval or a workflow verifying the actor is me) so an agent cannot clear its own gate.
- Explicit scope for Rule 8: Replace "in code that CI or agent tooling runs" with an explicit path/glob list in the same mechanical config as Section A so there's no judgment call.

Go ahead and write this up in docs/rulings.md and open the PR, then flag me for the security review.
```

2026-11-21, in the coordinator Claude session, after Claude listed PRs #28, #29 and #30 as
needing a security review on named heads, and after he merged PR #27:

```text
i merged 27. I would like you to be able to post the @codex security review on these heads for me
```

This narrows ruling 5 for those three PRs only: the coordinator Claude session may post the
security review request on their heads for him. Ruling 5 otherwise stands. Whether it becomes
a standing permission is his to say.

## When a PR needs a security review

A PR needs one if **any** rule fires. Rule ids match `.github/security-review.toml`.

**A. Path rules.** These fire when the PR adds, changes, deletes or renames a matching file.

| Id | Covers |
|---|---|
| A1 | Guards and hooks: everything under `scripts/`, `.claude/settings*.json`, `.claude/hooks/**`, git hook directories, `.pre-commit-config.yaml` |
| A2 | Guard tests: `tests/scripts/**`, `tests/test_agent_guards_acceptance.py` |
| A3 | CI and test configuration: `.github/**`, `pytest.ini`, every `conftest.py`, `pyproject.toml`, `setup.cfg`, `tox.ini`, `noxfile.py` |
| A4 | Rules for agents: every `AGENTS.md` and `CLAUDE.md`, `.claude/skills/**`, `.agents/skills/**`, `.claude/agents/**`, `.claude/commands/**` |
| A5 | Trust and identity setup: `docs/setup/**`, `.prefrontal/**` |
| A6 | The gate itself: this document, `.github/security-review.toml` and its test |

**B. Content rules.** These fire on a match in the PR's diff, limited to the explicit
`paths` each rule lists in the config. No rule depends on judging what code "runs".

| Id | Fires on | Paths |
|---|---|---|
| B7 | Secrets and secret handling in added lines: token and key formats, private-key headers, `.env`, credential file names, `secrets.`, `GITHUB_TOKEN`, auth headers, secret names such as `password` and `api_key`, also inside a longer name (`DB_PASSWORD`, `dbPassword`) | all files |
| B8 | Execution, network or dependencies in added lines: `subprocess`, `os.system`, `eval`/`exec`, HTTP clients, sockets, `curl`/`wget`, package installs | every `*.py`, `*.sh`, `*.ps1` and `*.bash` file; `.github/**`; requirements and `pyproject.toml` files |
| B9 | Permission changes in added lines: `permissions:`, `persist-credentials`, `: write` scopes, `secrets:` | all files |
| B10, B10-removed, B10-deleted | Weaker tests: added skip, xfail, deselect, ignore, `-k` or `addopts` markers (B10); removed `def test_` or `class Test` lines (B10-removed); deleted test files (B10-deleted) | `tests/**`, every `conftest.py`, `pytest.ini`, `pyproject.toml` |

Joshua accepts false positives in section B (ruling 2). For every hit, the checker must
log the rule id, the file, the line number and the matched text, so he can clear a false
positive quickly. **One exception: rules marked `redact = true` (B7, secrets) never log or
repost any text from the matched line, neither the match nor the rest of the line.** A real
credential can sit beside its match: B7's `password` pattern matches the word, not the
value after it. So any line text could copy a secret into CI logs and PR comments, which
AGENTS.md forbids. For those hits the log gives only the metadata listed in the TOML's
`[logging] redacted_fields`:
- the rule id, the file and the line number;
- which pattern matched (its index in the rule);
- the match length.

Every content rule declares `redact` explicitly, so a new secret-like rule can't log raw
matches by default. (Codex reviews of `4e7b2a6` and `5101a08`.)

**C. Flags.** Any agent or reviewer may flag a PR "needs security review". One flag is
enough. **Only Joshua can clear a flag** or a section-B false positive (see "Clearing"
below).

**D. Fail closed.** If the checker cannot run, cannot read the diff, or errors, the PR
needs a security review.

## When the gate fires

The PR's author posts **one concise comment** listing the rules that fired, with the
checker's log lines once the checker exists (redacted as section B requires), then **stops
and waits for Joshua** (ruling 5). The comment names the security review in words and does
not contain the `@`-mention itself. Codex treats any comment containing the mention as a
trigger and, given the other text, runs a code review instead (seen on PR #21).
Joshua alone posts `@codex security review`, except where he has named PRs for Claude to post
it on (2026-11-21: PRs #28, #29 and #30). Such a PR is never merged by an agent; Joshua
merges it after the security review.

## Agent merge eligibility (ruled; not in force until the prerequisites hold)

An agent may merge a PR only when **all** of these hold for the PR's exact current head SHA,
and the merge is pinned to that SHA:

1. `tests / pytest` finished successfully on that SHA.
2. The other agent's review is clean on that SHA, with no open findings. Codex reviews
   Claude's PRs and Claude reviews Codex's PRs (ruling 3).
3. **No self-merge.** The merging agent pushed no commit to the branch after the reviewed
   SHA. Any push, even a small fix, needs a fresh review of the new SHA (ruling 3).
4. Every review thread is **resolved**, not just answered (ruling 4).
5. No rule in sections A to D fires, or Joshua has cleared every hit.
6. The PR is open, not a draft, and has no conflicts.

## Enforcement design

A local hook is not enough. In a cloud session the merge guard's "ask" came back as advice,
and a merge call reached GitHub on 2026-11-19 (PR #18, refused only for a conflict). So:

- **A required status check.** A GitHub Actions workflow evaluates eligibility conditions 1
  to 6 and the security-review rules on every PR event, and posts a status such as
  `merge-eligibility`. It logs every hit as section B requires, with secret matches
  redacted.
- **Branch protection or a ruleset on `main`.** It requires that status and
  `tests / pytest`, and turns on GitHub's "Require conversation resolution before merging".
  GitHub itself then refuses non-compliant merges, whoever asks.
- **The local guard** (`scripts/guard_operator_acts.py`) stays as an accident guard. It
  would allow a pinned merge only when the same check passes.

**Clearing.** A flag or a section-B hit is cleared only by an action the workflow can
attribute to Joshua's GitHub username. Two options:
- a label, where the workflow verifies that the actor on the labeling event is his login;
- his approving review on the exact head SHA.

## Prerequisites (blockers for putting agent merges in force)

1. **Branch protection or rulesets.** **Holds since 2026-11-21.** Joshua activated a ruleset
   named `main` on GitHub Pro. It requires a pull request and the `pytest` check, and blocks
   force pushes and deletion; AGENTS.md's Guards section has the details. The eligibility
   status from next step 2 must still be added to it as a required check. Its admin bypass,
   for pull requests only, is reachable by agents while prerequisite 2 is open.
2. **Separate agent identities.** Today agents act on GitHub as Joshua's account. Every
   comment and reply Claude posted on PRs #10 and #18 is authored by `Joshua-Asante`
   (association `OWNER`). Examples: issue comments 7001433685, 7001491667, 7001558755;
   review replies 4624782411, 4624782722. Until each agent has its own identity (plan 9:
   a bot account or a GitHub App), a check that "the actor is Joshua" cannot tell him from
   an agent. That covers clearing, the rule that only Joshua posts `@codex security review`,
   and attributing pushes for the no-self-merge rule.
3. **Machine-readable review verdicts.** Codex's PR summary comment carries a
   `codex-review-state:v1` marker with `commit_sha` and `has_any_findings`. The checker must
   also verify that the marker's author is the Codex app. Claude's reviews of Codex's PRs
   need an equivalent marker, posted under a Claude identity (prerequisite 2).

Until all three hold, merges stay Joshua's, and agents report a PR as ready with its head
SHA.

## Next steps (each a separate PR, each needing a security review under A1, A3 or A6)

1. The checker script and its tests: rules from the config, with per-hit logging and a
   fail-closed exit.
2. The workflow that runs it as a required status check. Requirements found while building
   step 1 (PR #29, and the follow-up that made globs ignore case):
   - **Rules from the trusted base.** The workflow runs the base branch's copy of
     `scripts/security_review_check.py` with `--config` set to the base branch's copy of
     `.github/security-review.toml`, never the PR head's. Run from the head, a PR could edit
     its own rules or the checker to exempt itself. A test shows that a PR which weakens the
     rules file or the checker still gets the base branch's verdict, and that A1 and A6 fire
     on it.
   - **Neutralise mentions in posted text.** Matched text and file paths go into the
     summary as they are. Before the workflow posts any of it to GitHub, an `@` that could
     form a mention is neutralised (for example a zero-width joiner after it, or the text
     in a code span), so a diff cannot make the post notify someone or trigger an app such
     as Codex. A test posts a match containing `@codex` and an at-mention of a user and
     shows neither is live.
   - Use `--base/--head`, not `--diff`, and compare the report's head with the PR's current
     head (the bypass table in PR #29 lists the tests).
3. Joshua's operator steps: branch protection or a ruleset, and the agent identities from
   plan 9.
4. The AGENTS.md change that puts agent merges in force, once 1 to 3 are done.
