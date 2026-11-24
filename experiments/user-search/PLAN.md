# Goal 5: the search for outside users (plan)

**Status:** draft for Joshua, 2026-11-24. Nothing here is ruled. It was drafted by Claude from
desk research only: no one was contacted, nothing was posted and no account was created. Every
outward step below is Joshua's (section 8).

**Ruling it serves:** "rephrase the buyer search with a user search in parallel with self use"
(run ledger seq 31; [docs/goals.md](../../docs/goals.md), goal 5). The search asks whether
someone would run Prefrontal on their own work, not whether they would pay. Twelve buyer
candidates already failed on demand; their names and the reasons are not in this repository
(goals.md has one line on them), so this plan does not reuse them unless Joshua says so (J7).

## Decisions for Joshua

Each has a recommendation; none is taken until he rules.

| # | Decision | Recommendation |
| --- | --- | --- |
| J1 | What an outside user runs (section 2) | Option B, the process kit, now; the pilot later if it exists in time |
| J2 | How the code reaches them: the repository is private with no licence | Publish a separate kit repository with a licence of his choosing; keep `prefrontal` private |
| J3 | Who makes contact, and through which channels (section 3) | Joshua, by replying where candidates already wrote about the failure; no cold mass posts |
| J4 | The candidate bar (section 4) | As written |
| J5 | What a user reports and where reports are kept (section 5) | The report template, kept anonymised in this folder only with the user's written yes |
| J6 | The stop rule's numbers (section 7) | 10 asks or 8 weeks from his first contact, whichever comes first |
| J7 | Whether any of the twelve failed buyer candidates is asked as a user | Only those who run several coding agents themselves; he holds the list |
| J8 | Whether Claude drafts outreach text for him to edit and send | Yes, as drafts in this folder; he sends |

## 1. What we are offering to test

The stack's catches so far were process catches in multi-agent work (goals.md, goal 5):

| Catch | Where it is recorded | What caught it |
| --- | --- | --- |
| A rule changed after a test started | [experiments/gate-canary/RESULTS.md](../gate-canary/RESULTS.md), "The amendment made during the run" | Codex's review applying the `AGENTS.md` rule that a registration changed after its test started is blocking |
| A reference that passed every check and was still wrong | Same file, scenario B: the reference passes 4 of 4 registered cases and 33 of 33 with the suite, yet the review flags a case the requirement names | A review that read the requirement, not the tests |
| Work built from stale context | Run ledger seq 25: `task/t2` built from a superseded table | A second session checking by its own route; then `docs/rulings.md` as the single record (goal 3) |

**What this means for the search.** All three were caught by the process (written rulings
read first, a frozen registration, review by a different agent by a different route), not by
pilot code, which does not exist yet (README.md, Layout). Plain review by a second agent already
catches wrong code (Codex: 4 of 4). So the claim an outside user can test today is narrow: the
process keeps a multi-agent workflow honest for its operator at an attention cost worth paying.

## 2. What an outside user would run (J1)

| Option | What they install | For | Against |
| --- | --- | --- | --- |
| A. Wait for the pilot | The acceptance layer of goal 4 | Tests the product as specified | Build waits on goal 1's report and goal 7; no date. The search would idle |
| B. The process kit (recommended) | The two accident guards (`scripts/guard_shell_command.py`, `scripts/guard_operator_acts.py`) as Claude Code hooks; the skills `handoff-verify`, `verify-source`, `fable-method`; a goals file and a rulings log with the read-first rule; the cross-agent review rule | It is what made the three catches; it exists and is tested here | It is not the pilot. Extracting it from this repository is work, and its fit outside Prefrontal is untested |
| C. B, then the stale-context slice | B, plus the slice once goal 4 builds it | The slice targets one of the three catches directly | Waits on goal 4, like A |

**Install path for B,** to be built only after J1 and J2: one repository with a README, the
hooks, the skills and two templates (`goals.md`, `rulings.md`), installed by copying into the
user's repository and adding the hooks to its `.claude/settings.json`. Python standard library
only. The user reads every hook before enabling it: hooks run local code with the user's own
permissions.

## 3. Where such operators are found (desk research, 2026-11-24)

Signal wanted: someone who runs several coding agents on one codebase **and** has written about
losing time to one of the three failures. All sources were found by web search; the first four
were opened and read on 2026-11-24, the rest only seen as search results.

| Channel | Evidence that operators there hit these failures | Source |
| --- | --- | --- |
| DEV Community posts by people running agents in parallel | An agent reported success while skipping an acceptance criterion; the author built a verifier for it (Signum, a Claude Code plugin) | [t3chn on dev.to](https://dev.to/t3chn/my-ai-agent-said-done-it-skipped-an-entire-acceptance-criterion-46f9) (read) |
| Same | An author argues agents need receipts and asks Claude Code, Codex and Cursor users for feedback (MartinLoop) | [keesan on dev.to](https://dev.to/cryptokeesan/ai-coding-agents-need-receipts-not-just-better-prompts-838) (read) |
| Same | One agent writes tests blind, the other is denied edits to them, a diff checks it; the author notes this does not stop overfitting | [gabrielanhaia on dev.to](https://dev.to/gabrielanhaia/two-agents-two-worktrees-codex-writes-the-tests-blind-claude-code-makes-them-pass-2k9m) (read) |
| Open-source parallel-agent tools, their issues and Discussions | `parallel-code` runs several agent CLIs in worktrees and checks each diff before merge; it takes pull requests and has Discussions | [johannesjo/parallel-code](https://github.com/johannesjo/parallel-code) (read) |
| Research on agents passing visible tests while wrong | SpecBench (Weco AI, May 2026): agents saturate visible tests and fail held-out ones | [arXiv 2605.21384](https://arxiv.org/html/2605.21384v1) (read) |
| Same | EvilGenie measures Codex, Claude Code and Gemini CLI editing or hard-coding tests | [arXiv 2511.21654](https://arxiv.org/html/2511.21654v1) (search result) |
| Posts on stale context across sessions and tools | Handoff notes left unread; a `CLAUDE.md` copied to `AGENTS.md` going stale | [mer.vin](https://mer.vin/2026/04/managing-handoffs-in-multi-agent-coding-sessions-fresh-context-without-losing-continuity/), [Hackernoon](https://hackernoon.com/how-i-run-two-ai-coding-agents-on-one-codebase) (search results) |
| Posts on worktree limits | Worktrees isolate files, not intent; tests pass on shared state | [dev.to/naw103](https://dev.to/naw103/running-multiple-claude-code-agents-in-parallel-what-worktrees-cannot-see-4le7), [agentastic.dev](https://www.agentastic.dev/blog/parallel-claude-code-worktree-problems) (search results) |
| Orchestrator lists | Claude Squad, Open Orchestrator, Gas Town and others; their users run many agents by definition | [awesome-claude-code orchestrators](https://www.mintlify.com/hesreallyhim/awesome-claude-code/tooling/orchestrators) (search result) |

**What the research does not show.** These are problem reports, not prevalence (the spec says
the same of user reports). Several authors already built their own fix (Signum, MartinLoop), so
they may be peers to compare with rather than users. The Cursor forum thread a search returned
gave a 404 when opened and is left out.

**What Claude may do before J3:** keep reading public posts, repositories and issues, and list
candidates by the project or post they published, with its link. Nothing beyond what they
published, no profile built across sources, and no contact.

## 4. What counts as a candidate (J4)

A candidate meets all of these, each shown by something they published:
1. runs two or more coding agents on the same codebase;
2. has described one of the three failures (or a near one: skipped criteria, edited tests,
   stale handoffs) costing them time;
3. works in a repository they control and can install Claude Code hooks in;
4. is an individual operator or a small team lead, not a vendor selling a competing tool
   (peers like Signum's author are noted separately).

Not a candidate: anyone whose only link is interest in buying, or whose work cannot leave a
regulated environment.

## 5. An outside user's run

- **Install:** the kit (section 2, option B) in their own repository, on their own machine.
- **Data and secrets boundary:** nothing leaves their machine. The kit sends nothing and has no
  telemetry. Prefrontal never receives their code, transcripts, tokens or keys; they use their
  own agents and their own scoped credentials. The guards are accident guards, not boundaries
  (`AGENTS.md`, Isolation), and the README says so. A report contains no code or secret.
- **Length:** two weeks of their normal work, or five handoffs between agents, whichever ends
  first.
- **What they report back,** by hand, on a short template:
  - each catch: what was caught, by which part of the kit, and whether their review would have
    caught it anyway, with a link or excerpt they choose to share;
  - false alarms: blocks or prompts that were wrong;
  - cost: setup minutes, minutes per week of their attention, any extra agent spend;
  - whether they keep using it after the run, and why.
- **Kept where:** an anonymised summary in this folder, only with their written yes (J5).

## 6. Done check (goals.md, goal 5)

"at least one outside user has run Prefrontal on their own work and reported what it caught
and what it cost them, or the search is closed with what it found."

A report that names no catch still counts: it is a result.

## 7. Stop rule (J6)

The search closes, with a short `RESULTS.md` here listing who was asked (by channel, not name),
who ran and what they reported, at the first of:
- one completed report (the done check is met; Joshua decides whether to look for more);
- 10 direct asks by Joshua with nobody agreeing to run;
- 8 weeks from Joshua's first contact;
- Joshua's ruling on self-use that the process is not worth having for him.

## 8. Who does what

| Step | Who | Outward? |
| --- | --- | --- |
| Desk research and the candidate list from public posts (section 3) | Claude | No |
| Build the kit repository (J1, J2) | Claude, by PR, reviewed by Codex | No, until published |
| Publish the kit or share any code | Joshua | Yes |
| Any contact, reply, post or message | Joshua | Yes |
| Outreach drafts for him to edit (J8) | Claude | No |
| Read reports and draft `RESULTS.md` | Claude | No |
| Close the search | Joshua | No |
