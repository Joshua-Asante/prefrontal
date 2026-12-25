# Security review and agent merges

**Status, 2026-11-21:**
- The **security-review definition is in force**. AGENTS.md points here, and every PR is
  checked against it with `scripts/security_review_check.py`.
- **Nobody has to request the Codex reviews by hand.** Ruling 5 of 2026-11-19 (only
  Joshua posts the security review) is replaced. Since 2026-11-21 Codex starts a code
  review and a security review by itself on every push ("When the gate fires" below).
- **Agent merging is in force for Claude's own PRs**, by Joshua's ruling of 2026-11-21,
  on the conditions below. Codex's PRs stay with Joshua. The server-side check is not
  built; "Not enforced by GitHub yet" below says what that leaves open.

The mechanical rules live in [`.github/security-review.toml`](../.github/security-review.toml).
`tests/test_security_review_config.py` checks that the file is well formed and that its globs
cover the paths this document names. The checker that applies the rules to a diff is
`scripts/security_review_check.py` (next step 1, PR #29). The workflow that runs it on every
pull request is `.github/workflows/security-review.yml` (next step 2), driven by
`scripts/security_review_pr.py`; its check is `security-review-classification`. It is not
a required check until Joshua adds it to the `main` ruleset (next step 3). Globs ignore case, because a Windows or macOS checkout reads `agents.md` as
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

This narrowed ruling 5 for those three PRs only: the coordinator Claude session could post
the security review request on their heads for him, and ruling 5 otherwise stood. His ruling
below, given the same day, replaces ruling 5 altogether, so this exception is superseded.

2026-11-21, in a cloud session. Joshua had asked how to have sessions post the review
requests themselves. Claude answered that ruling 5 above was what stood in the way, and
that giving it up would leave his merge as the only step that needs him. His reply:

```text
If I'm running many agents in parallel, I don't have time to manually request security reviews on each one of them. I'll give that up, if the code passes codex review and security review it can merge. I believe I also have greptile and trustable wired into my First Passage repo, and I would like it in this repo as well
```

Claude then asked three questions: (1) does this put agent merges in force now, although
two of the three prerequisites (separate agent identities, author-verified review markers)
do not hold; (2) does it cover PRs where security-review rules fire, which until then were
never merged by an agent; (3) what about Codex's own PRs, which Claude reviews and for
which no Claude security review is defined. It also asked whether Greptile and Trustabl
are advisory or required. His reply, in the same session:

```text
1. yes
2. yes it does, all reviews just need to be clean
3. codex's prs stay with me

look up Trustabl
I grant you access to Joshua-Asante/first-passage to find the greptile file
these two apps are advisory, not required, I am testing how helpful they are
```

2026-11-21, later, in the same session. An advisory review by Gemini had proposed keeping
PRs that change guards, agent rules or the gate (A1, A4, A6) with him, and Claude had asked
whether guard tests (A2) and CI and test configuration (A3) belonged with them. His ruling:

```text
Widen Condition 8 to include A2 and A3. A PR that touches guards and hooks (A1), guard tests (A2), CI/test configuration and the security-review rules (A3), rules for agents (A4), or the gate itself (A6) stays mine to merge, however clean its reviews.
```

and, on the exception recorded above for PRs #28 to #30:

```text
Keep the `#28–#30` row marked superseded in `docs/rulings.md`—leaving it unsuperseded contradicts the later 2026-11-21 ruling.
```

This narrows his answer 2 ("all reviews just need to be clean"): clean reviews are enough
for a session to merge its own PR, except where the PR changes the controls themselves.
Condition 8 below carries it.

What this changes in the 2026-11-19 rulings: ruling 5 (only Joshua posts the security
review) is replaced, and with it the same day's exception for PRs #28 to #30; ruling 3's "Claude may merge Codex's PRs" is withdrawn; the rule that
a PR needing a security review is never merged by an agent is replaced by "all reviews
just need to be clean"; and the prerequisites no longer block agent merges. Rulings 1, 2
and 4 and the three design requirements stand.

2026-11-22, in session S6's cloud session, answering the three decisions PR #39 listed for
the workflow of next step 2:

```text
Security-review workflow decisions: 1(b) exit 10 succeeds, check named security-review-classification, exit 11 or a missing/invalid/stale report fails; 2(a) job summary and annotations only, read-only token; 3(b) I'll add it to the main ruleset as required after five consecutive PRs with no false "could not run". Use pull_request_target with no head code executed.
```

So: a checker exit of 10 (rules fired) is a successful check, reported in the job summary
and annotations; exit 11, or a report that is missing, invalid or not for the PR's current
head, fails it. The check is named `security-review-classification`. The workflow posts no
PR comment and its token stays read-only. It runs on `pull_request_target` and executes no
code from the PR head. Joshua adds the check to the `main` ruleset as required once five
consecutive PRs have run it with no false "could not run" (next step 3).

**When the five-PR count starts.** On 2026-11-22 a trial PR, #41 (a draft, closed unmerged),
ran the merged workflow on purpose: a doc-only head passed (exit 0), a skipped test passed
with B10 reported (exit 10), and an empty diff failed (exit 11). Joshua ruled, in a cloud
session the same day:

```text
start counting from the next real PR
```

So #41 does not count, and the count starts with the first real PR after it. How it is
counted:
- A PR counts when its check runs and passes, whether no rule fired or rules fired.
- Any failure of the check on a real PR resets the count to zero, whether it was correct
  (the checker rightly could not classify the head, as with #41's empty diff) or a false
  "could not run". Five means five consecutive real PRs, each passing. Codex found that an
  earlier draft, which let a correct failure leave the run intact, allowed five passes
  across six PRs. Offered that draft or this strict reading, Joshua ruled the same day:
  "go with 1, strict".

The first bullet and the wording of both are Claude's, for him to correct; the strict reset
is his ruling. Nothing records the count automatically. The session that owns each PR reports the check's
result for its head in its report to Joshua.

**The count so far.** Joshua asked S3 on 2026-11-22 to record the count here ("record the
trial count in security-review.md"). S3 read the `security-review-classification` check runs
for every commit of PRs #42 to #55 through the GitHub REST API at 2026-11-22T23:45Z. In order
of opening:

| PR | State when read | Check on its heads |
| --- | --- | --- |
| #42 | merged | success on both heads |
| #43 | merged | success on all three heads |
| #44 | merged | success on all ten heads that ran it |
| #45 | merged | success on its one head |
| #46 | open | success on all four heads so far |
| #47 | open | success on its one head so far |
| #48 | merged | success on all five heads |
| #49 | open, draft | success on all seven heads so far |
| #50 | merged | success on both heads |
| #51 | closed unmerged, draft ("review only, do not merge") | success on both heads |
| #52 | open | success on its one head so far |
| #53 | open | success on its one head so far |
| #54 | open | success on its one head so far |
| #55 | merged | success on both heads |

No PR since #41 has failed the check, so nothing has reset the count. The seven merged PRs
alone (#42, #43, #44, #45, #48, #50 and #55) are seven consecutive passes. So five is reached
however the open PRs and drafts are counted. Three points in these runs are left to Joshua,
because the rules above do not settle them; none of them changes the total:

- **Cancelled runs.** Three runs were cancelled: on #42 head `75b5f1c`, #46 head `55ecfc8`
  and #48 head `52b5a11`. The workflow sets `cancel-in-progress` for each PR, so a newer
  event on the same PR stops the run in progress. Each time, a later run on the same head
  succeeded. S3 has not counted a cancelled run as a failure.
- **A commit with no run.** #44's first commit, `aa06ee8`, has no run. It was committed at
  02:27Z, before the PR opened at 02:35Z with later commits, so it was never the head of an
  open PR.
- **Real PRs.** #51 was a proposal not meant to merge, like trial PR #41, and #49 is a
  draft. Whether either is a real PR is not decided here.

Adding the check to the `main` ruleset is Joshua's act. This table is a snapshot, and
nothing updates it.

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
enough: the PR then needs a security review like any PR on which a rule fired. A flag or a
section-B hit is not cleared by argument. It is answered by a clean security review of the
exact head, or by Joshua (see "Clearing" below).

**D. Fail closed.** If the checker cannot run, cannot read the diff, or errors, the PR
needs a security review.

## When the gate fires

The PR's owning session posts **one concise comment** listing the rules that fired, with
the checker's log lines (redacted as section B requires). This
comment names the security review in words and does not contain the `@`-mention itself.
Codex treats any comment containing the mention as a trigger and, given the other text,
runs a code review instead (seen on PR #21).

**How the reviews start.** Joshua gave up posting the requests himself (ruling of
2026-11-21 above). What was then observed on PR #29, head `b8171e0`, pushed at 05:23 UTC
that day with no request from anyone: Codex's summary comment showed a code review and a
security review both running on that head, each with the trigger "New commits". So the
normal path is that a push starts both, and the session waits for them.

**If a review does not start on a head**, the session asks for it:

- `@codex review` in a comment of its own. On PR #29 such comments from a Claude cloud
  session carried the footer the GitHub tool appends, and the code review still ran.
  Codex's own notice says a security review runs alongside a code review when the account
  is opted in, which matches what was seen on `b8171e0`.
- `@codex security review` works only as a comment holding nothing else. A Claude cloud
  session cannot post one: its GitHub tool appends a footer, and Codex then runs a code
  review instead. A session whose tool posts the comment bare may post it. Otherwise the
  session tells Joshua which head lacks a security review, and does not merge.

A review counts only for the head it ran on. Every push needs both again, so fix what is
known before pushing and do not push while a review of the current head is still wanted.
On PR #29 four pushes in fifteen minutes left three of Joshua's requests on replaced heads.

Codex's own PRs are different: Joshua merges them.

## Agent merge eligibility (in force for Claude's own PRs since the 2026-11-21 ruling)

A Claude session may merge the PR it owns only when **all** of these hold for the PR's
exact current head SHA, and the merge is pinned to that SHA:

1. `tests / pytest` and `tests / pytest-windows` both finished successfully on that SHA.
   (Joshua made `pytest-windows` a required check on 2026-11-24.)
2. **Codex's code review is clean on that SHA.** The `codex-review-state:v1` marker in the
   summary comment written by the Codex app (`chatgpt-codex-connector[bot]`, not any other
   author) shows `code_review` with that `commit_sha`, `status` "completed" and
   `has_unresolved_findings` false.
3. **Codex's security review is clean on that SHA, when one is needed.** One is needed
   when any rule in sections A to D fires or the PR is flagged. All of these must hold;
   any one failing is not clean:
   - the marker shows `security_review` with that `commit_sha` and `status` "completed";
   - the marker's `has_any_findings` is not true and its `has_unresolved_findings` is not
     true. On PR #26 Codex set both to true when it posted two security findings. On
     PR #29 both stayed null for completed reviews that posted none. So true means
     findings, and null or false does not by itself mean clean;
   - the Codex app has posted no security finding for that commit. Read every comment and
     review thread it wrote after the review started. A review Joshua requested by hand
     left a receipt saying no security issues were found (PR #29, `a52be79`); the reviews
     Codex started by itself (PR #29 `b8171e0`, PR #33) left no receipt, so a missing
     receipt is normal and a receipt is not required.
4. **Nothing was pushed after the reviewed SHA.** Any push, even a small fix, makes a new
   head, and both reviews are needed again on it.
5. Every review thread opened by the Codex app or by Joshua is **resolved**, not just
   answered (ruling 4). Threads from the advisory apps are read and answered, and what
   is real in them is fixed, but an open advisory thread does not block the merge.
6. The PR is open, not a draft, has no conflicts and is up to date with `main`.
7. Joshua has not said to hold it.
8. **The PR does not change the controls themselves.** If the PR touches guards and hooks
   (rule A1), guard tests (A2), CI and test configuration (A3), the rules for agents (A4) or the gate itself (A6),
   the session does not merge it, however clean its reviews: Joshua does (his ruling of
   2026-11-21, above). A3 includes the workflow that defines the required `pytest` and
   `pytest-windows` checks and the security-review rules file. Use the checker's path hits
   to decide: any A1, A2, A3, A4 or A6 hit keeps the PR with him. Otherwise a session could merge a change that
   loosens the very rules it is merging under. A5 (trust and identity setup) is not in
   this list; such a PR still needs a clean security review. PR #32, which put agent
   merges in force, was the first PR this condition applied to.

The merge uses the pinned form (`expectedHeadSha`, or `--match-head-commit`). Never
auto-merge, never `--admin`, never a ruleset bypass. After merging, the session reports
the PR, the merged SHA and the evidence for conditions 1 to 3.

**Not covered by this rule:** Codex's PRs (Joshua merges them), PRs that change the
controls (condition 8), and any PR whose owning session cannot show all eight conditions. A missing check is an unresolved limitation,
never a pass: the session then reports the PR as ready with its head SHA and stops.

**Advisory apps.** CodeRabbit, Greptile, Trustabl and Qodo do not count toward any condition.
Joshua is testing how helpful they are. Their findings and threads are read, and what is
real is fixed, but they are not merge requirements (condition 5), and a Qodo approval is not
Codex's review. Qodo was added on 2026-12-07 by his ruling recorded in `docs/goals.md`,
goal 7.

## Enforcement design (the target; only partly built)

A local hook is not enough. In a cloud session the merge guard's "ask" came back as advice,
and a merge call reached GitHub on 2026-11-19 (PR #18, refused only for a conflict). So:

- **A required status check.** A GitHub Actions workflow evaluates eligibility conditions 1
  to 6 and the security-review rules on every PR event, and posts a status such as
  `merge-eligibility`. It logs every hit as section B requires, with secret matches
  redacted.
- **Branch protection or a ruleset on `main`.** It requires that status and
  `tests / pytest` and `tests / pytest-windows`, and turns on GitHub's "Require conversation
  resolution before merging".
  GitHub itself then refuses non-compliant merges, whoever asks.
- **The local guard** (`scripts/guard_operator_acts.py`) stays as an accident guard. It
  would allow a pinned merge only when the same check passes.

**Clearing.** A flag or a section-B hit is cleared only by an action the workflow can
attribute to Joshua's GitHub username. Two options:
- a label, where the workflow verifies that the actor on the labeling event is his login;
- his approving review on the exact head SHA.

## Not enforced by GitHub yet

Until 2026-11-21 these three items blocked agent merges. Joshua's ruling put agent merges
in force without waiting for them ("1. yes"). They are kept here because each one names
something the conditions above rest on that GitHub does not check, so a session's own
discipline is the only control.

1. **Branch protection or rulesets.** **Holds since 2026-11-21.** Joshua activated a ruleset
   named `main` on GitHub Pro. It requires a pull request and the `pytest` and
   `pytest-windows` checks (`pytest-windows` since 2026-11-24), and blocks force pushes and
   deletion; AGENTS.md's Guards section has the details. The eligibility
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

What follows from 2 and 3 today: nothing on GitHub can tell which agent, or whether
Joshua, pushed, commented or merged, and no status check evaluates the eight conditions. A
session that merges outside them is stopped by nothing but the ruleset's `pytest`
requirement.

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

   Built as `.github/workflows/security-review.yml` and `scripts/security_review_pr.py`,
   with tests in `tests/scripts/test_security_review_workflow.py`. It runs on
   `pull_request_target`, so the workflow file comes from the default branch, not the PR.
   The checker and its rules come from a checkout of the default branch too, the only
   protected one; the PR's target branch may be any branch pushed to without review, so its
   code is never run. The target commit (the event's base SHA) and the PR head are fetched
   as git objects only, and the diff is from their merge base to the head. The
   token can only read and nothing is posted to the PR; the result is in the job summary
   and annotations. The check is named `security-review-classification`. By Joshua's
   ruling of 2026-11-22 (above): exit 10 (rules fired) succeeds and is reported; exit 11, or
   a report that is missing, invalid or not for the PR's current head, fails. It reports
   which rules fired; it does not evaluate the eight merge conditions, so it is not the
   `merge-eligibility` check described above.
3. Joshua's operator steps: branch protection or a ruleset, and the agent identities from
   plan 9. He adds `security-review-classification` to the `main` ruleset as a required
   check after five consecutive PRs run it with no false "could not run" (his ruling of
   2026-11-22), counted from the first real PR after trial PR #41. Until then it is not
   required.
4. Done out of order, 2026-11-21: AGENTS.md puts agent merges in force for Claude's own
   PRs by Joshua's ruling, before 2 and 3.
5. Done, 2026-11-21: `scripts/guard_operator_acts.py` no longer prompts on a merge pinned
   to a head SHA. It adds the conditions above to the agent's context and decides nothing,
   because it cannot check them. Joshua's words: "update the guard so agent merges work".
