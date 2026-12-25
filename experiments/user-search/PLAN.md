# Goal 5: the search for outside users (plan)

**Status:** decisions J1–J8 ruled on 2026-11-24 (below). Nothing outward has happened: no one
was contacted, nothing was posted and no account or repository was created. Every outward step
is Joshua's (section 8). The kit (section 2) is staged in [kit/](../../kit/README.md), version
0.1.2; creating, licensing and publishing its repository is Joshua's, with the steps in
[J2-PUBLISH.md](J2-PUBLISH.md). J5 was amended later the
same day, and J4 on 2026-12-12 (below).

**Rulings it serves:**
- "rephrase the buyer search with a user search in parallel with self use" (run ledger seq 31;
  [docs/goals.md](../../docs/goals.md), goal 5). The search asks whether someone would run
  Prefrontal on their own work, not whether they would pay. Twelve buyer candidates already
  failed on demand. Their names and reasons are not in this repository; goals.md has one line on
  them.
- J1–J8, 2026-11-24 (next section), with J5 amended the same day.

## Ruling of 2026-11-24

Claude drafted this plan (PR #59, head `8ef4fe4`). Joshua put it to Codex and Gemini for their
opinions and pasted both replies into the local Claude session that drafted it. Claude checked
their claims against the repository and combined them into one proposal,
[COMBINED-PROPOSAL.md](COMBINED-PROPOSAL.md). Joshua answered in that session: "Accept combined".

| # | Decision | Ruled |
| --- | --- | --- |
| J1 | What an outside user runs | The process kit now (section 2). Its core is the practice: rulings read first, frozen registrations, review by another agent by another route. The hooks are optional. Goal 5's done check names the kit version (section 6) |
| J2 | How the code reaches them | Claude stages the kit by pull request in this repository. Joshua creates the kit repository, picks the licence and publishes. `prefrontal` stays private |
| J3 | Who makes contact, and where | Joshua, by individual replies or introductions. Channels are those in section 3, plus GitHub issues and Discussions of agent tools |
| J4 | The candidate bar | Section 4 |
| J5 | Reports | A paraphrase is enough. The user approves in writing the exact anonymised paraphrase, its audience and how long it is kept, before it enters Git or Claude's context (amended, next section) |
| J6 | Stop rule | Section 7 |
| J7 | The twelve failed buyer candidates | Asked only if they meet the bar in section 4. Joshua holds the list |
| J8 | Outreach drafts | Claude drafts, Joshua edits and sends |

### J5 amended, 2026-11-24

After the kit merged (PR #62, merge `4d65388`), Codex answered the review handoff on the earlier
draft (`8ef4fe4`). Joshua pasted its reply into the session that drafted this plan. Claude
compared it with `main`: all but two points were already covered. One was that the user should
approve, in writing, the exact anonymised paraphrase before it is kept. Claude asked: "Adopt
written approval of the exact anonymised paraphrase in J5 and the kit's report form?" Joshua
answered: "Yes, adopt it". J5 above and section 5 now say so, and the kit's report form
(`kit/REPORT.md`) does too, as kit version 0.1.1. The other point, counting authors of
overlapping tools as candidates when they name a gap their own tool leaves, was not adopted:
J4 stands.

### J4 amended, 2026-12-12

Joshua accepted the combined proposal of two independent market-research passes, Claude's and
Codex's, in a local Claude session: "Accept combined". The proposal and its evidence are in
[MARKET-RESEARCH.md](MARKET-RESEARCH.md). For this plan, the candidate bar in section 4 widens:
besides operators who run several coding agents on one codebase, a non-programmer who runs CLI
coding agents on a repository they control is a candidate, if they meet points 2 to 4. The two
are recruited as separate groups (Test A). A mock approval screen shown to app-builder founders
(Test B) is discovery outside this bar. Authors of overlapping tools are still peers, not
candidates, and every outward step is still Joshua's.

## 1. What we are offering to test

The stack's catches so far were process catches in multi-agent work (goals.md, goal 5):

| Catch | Where it is recorded | What caught it |
| --- | --- | --- |
| A rule changed after a test started | [experiments/gate-canary/RESULTS.md](../gate-canary/RESULTS.md), "The amendment made during the run" | Codex's review, applying the `AGENTS.md` rule that a registration changed after its test started is blocking |
| A reference that passed every check and was still wrong | Same file, scenario B. The reference passes 4 of 4 registered cases and 33 of 33 with the suite, yet the review flags a case the requirement names | A review that read the requirement, not the tests |
| Work built from stale context | Run ledger seq 25: `task/t2` built from a superseded table | A second session compared the actual tree with the approved one by its own route and stopped dispatch. `docs/rulings.md` (goal 3) came afterwards |

**What this means for the search.** Independent review and written, frozen decisions made the
catches. No guard hook made any of them, and no pilot code made any either, because none exists
yet (README.md, Layout). Plain review by a second agent already catches wrong code (Codex: 4 of
4). So an outside user can test a narrow claim today: the practice keeps a multi-agent workflow
honest for its operator, at an attention cost worth paying. A run shows that someone used one
kit version. It does not show demand.

## 2. What an outside user runs (J1, J2)

**The process kit**, one pinned, reviewed version. It holds:
- **the practice, as templates and a README:** a goals file and a rulings log that every
  session reads first; registrations frozen before a test starts; every change reviewed by a
  different agent that re-derives claims by its own route;
- **the skills** `handoff-verify`, `verify-source` and `fable-method`. Two of them run
  `git fetch` against the user's own remote, and the README says so;
- **optional hooks:** `scripts/guard_shell_command.py` and `scripts/guard_operator_acts.py`,
  with the helper `scripts/_shell_tokens.py` they import, generalised for outside use:
  - no Prefrontal names, people or rules;
  - merges ask by default (here `pr.merge` passes under Joshua's rule of 2026-11-21);
  - the secret-path read deny list from this repository's `.claude/settings.json` included;
  - wiring stated plainly. The shell guard reads Bash only, and both hooks fail open on input
    they cannot read. They are accident guards, not boundaries (`AGENTS.md`, Isolation);
- **steps to turn the hooks off** and restore the user's settings.

**Later (option C):** the stale-context slice, once goal 4 builds it. It targets one of the three
catches directly.

**Install path:** copy the kit into a repository the user controls. Adding the hooks to its
`.claude/settings.json` is optional. Python standard library only. The user reads every hook
before enabling it, because hooks run local code with the user's own permissions.

**How it is staged:** Claude extracts the kit by pull request in this repository, reviewed by
Codex like any other change. Joshua creates the kit repository, chooses its licence, does the
first upload and publishes it (section 8).

## 3. Where such operators are found (desk research, 2026-11-24)

Signal wanted: someone who runs several coding agents on one codebase **and** has written about
losing time to one of the three failures. All sources were found by web search. The first five
were opened and read on 2026-11-24; the rest were seen only as search results.

| Channel | Evidence that operators there hit these failures | Source |
| --- | --- | --- |
| DEV Community posts by people running agents in parallel | An agent reported success while skipping an acceptance criterion; the author built a verifier for it (Signum, a Claude Code plugin) | [t3chn on dev.to](https://dev.to/t3chn/my-ai-agent-said-done-it-skipped-an-entire-acceptance-criterion-46f9) (read) |
| Same | An author argues agents need receipts and asks Claude Code, Codex and Cursor users for feedback (MartinLoop) | [keesan on dev.to](https://dev.to/cryptokeesan/ai-coding-agents-need-receipts-not-just-better-prompts-838) (read) |
| Same | One agent writes tests blind, the other is denied edits to them, a diff checks it; the author notes this does not stop overfitting | [gabrielanhaia on dev.to](https://dev.to/gabrielanhaia/two-agents-two-worktrees-codex-writes-the-tests-blind-claude-code-makes-them-pass-2k9m) (read) |
| GitHub issues and Discussions of parallel-agent tools (J3) | `parallel-code` runs several agent CLIs in worktrees and checks each diff before merge; it takes pull requests and has Discussions | [johannesjo/parallel-code](https://github.com/johannesjo/parallel-code) (read) |
| Research on agents passing visible tests while wrong | SpecBench (Weco AI, May 2026): agents saturate visible tests and fail held-out ones | [arXiv 2605.21384](https://arxiv.org/html/2605.21384v1) (read) |
| Same | EvilGenie measures Codex, Claude Code and Gemini CLI editing or hard-coding tests | [arXiv 2511.21654](https://arxiv.org/html/2511.21654v1) (search result) |
| Posts on stale context across sessions and tools | Handoff notes left unread; a `CLAUDE.md` copied to `AGENTS.md` going stale | [mer.vin](https://mer.vin/2026/04/managing-handoffs-in-multi-agent-coding-sessions-fresh-context-without-losing-continuity/), [Hackernoon](https://hackernoon.com/how-i-run-two-ai-coding-agents-on-one-codebase) (search results) |
| Posts on worktree limits | Worktrees isolate files, not intent; tests pass on shared state | [dev.to/naw103](https://dev.to/naw103/running-multiple-claude-code-agents-in-parallel-what-worktrees-cannot-see-4le7), [agentastic.dev](https://www.agentastic.dev/blog/parallel-claude-code-worktree-problems) (search results) |
| Orchestrator lists | Claude Squad, Open Orchestrator, Gas Town and others; their users run many agents by definition | [awesome-claude-code orchestrators](https://www.mintlify.com/hesreallyhim/awesome-claude-code/tooling/orchestrators) (search result) |

**What the research does not show:**
- These are problem reports, not prevalence. The spec says the same of user reports.
- Authors who built their own fix, such as Signum's and MartinLoop's, are peers with
  overlapping tools, not candidates (J4).
- A Cursor forum thread returned by a search gave a 404 when opened and is left out.
- Gemini's review suggested Hacker News and r/ClaudeAI. Nobody has checked them, so they are not
  channels yet.

**What Claude may do without contact:** read public posts, repositories and issues, and list
leads by the post or project they published, with its link. Nothing goes beyond what they
published, no profile is built across sources, and no one is contacted.

## 4. What counts as a candidate (J4)

A candidate:
1. runs several coding agents on one codebase;
2. has lost time to one of the three failures, or a near one: skipped criteria, edited tests,
   stale handoffs;
3. can install the kit in a repository they control;
4. has a real handoff between agents coming up.

One public post, or an introduction, is enough to start. Joshua confirms the rest privately
before a run. Authors of overlapping tools are peers, not candidates. Anyone whose only interest
is buying, or whose work cannot leave a regulated environment, is out.

## 5. An outside user's run

- **What it runs on:** the pinned kit version, in their own repository, on their own machine.
- **Data boundary:** the kit collects nothing and sends nothing to Prefrontal or to Joshua. It
  has no telemetry. Their own agents still send their files, including the goals and rulings
  files, to their agent providers. Their Git remote still receives what they push, and two
  skills fetch from it. The hooks pass short messages back to their agent. Prefrontal never
  receives their code, transcripts or credentials.
- **Length:** at least one real handoff with the kit in use. At most two weeks of their normal
  work, or five handoffs, whichever ends first.
- **What they report back,** by hand, as a paraphrase; no code, links or excerpts are needed:
  - each catch: what was caught, by which part of the kit, and whether their own review would
    have caught it anyway;
  - false alarms: blocks or prompts that were wrong;
  - cost: setup minutes, minutes per week of their attention, any extra agent spend;
  - whether they keep using it after the run, and why.
- **What is kept:** only the exact anonymised paraphrase they approve in writing, for the
  audience and the time they approve. It enters Git or Claude's context only after that
  approval (J5).

## 6. Done check (goals.md, goal 5, as amended on 2026-11-24)

At least one outside user has run a named, reviewed version of the process kit on their own
work, through at least one real handoff, and reported what it caught (zero catches included)
and what it cost them; or the search is closed with what it found.

The first report meets the minimum. It shows that one person used one kit version, not that
there is demand.

## 7. Stop rule (J6)

- **Asking stops** at 10 qualified asks or 8 weeks from Joshua's first contact, whichever comes
  first.
- **Runs already started** finish their window.
- **A yes that does not lead to a start within a week** counts as a drop.
- **The search closes** when the first report meets the minimum, or when asking has stopped and
  no run is open. Joshua decides whether to look for more after a report.
- **On closing,** a short `RESULTS.md` here gives how many were asked, started and finished (by
  channel, not by name) and what each report said.
- **A self-use ruling** that Joshua makes on his own use under goal 4 is recorded as a separate
  reason if he closes the search on it. It is not evidence about outside demand.

## 8. Who does what

| Step | Who | Outward? |
| --- | --- | --- |
| Desk research and a list of leads from public posts (section 3) | Claude | No |
| Stage the kit by pull request in this repository (section 2) | Claude, reviewed by Codex | No: `prefrontal` is private and has the same readers as now |
| Create the kit repository, choose its licence, upload and publish | Joshua | Yes |
| Any contact, reply, follow-up or wrap-up message to a candidate | Joshua | Yes |
| Support during a run, and any later push, issue reply or release | Joshua, with fixes drafted by Claude | Yes |
| Outreach drafts for him to edit (J8) | Claude | No |
| Get a user's written approval of the exact anonymised paraphrase, then pass it on (J5) | Joshua | Yes |
| Draft `RESULTS.md` from approved summaries | Claude | No |
| Close the search | Joshua | Only through the messages above |
