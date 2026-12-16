# Market research and the combined proposal (2026-12-12)

**Status:** ruled. Joshua accepted the combined proposal below in a local Claude session on
2026-12-12: "Accept combined". Nothing outward has happened: no one was contacted, nothing was
posted, installed or bought.

**What it rests on.** Two desk-research passes made independently on 2026-12-12, then compared:

- Claude's, in a local session, from `main` at `a4bf60c`: six research sweeps (developer
  incidents, founder incidents, native agent features and spec tools, review tools and app
  builders, adoption and economics, disconfirming evidence), each followed by a separate agent
  that re-opened its sources, and a completeness critic. Web pages were read through a
  summarising fetch tool, so wording below is paraphrase.
- Codex's, in a cloud session, which Joshua pasted into the same Claude session. Its
  environment could not reach general search or Reddit, so it used GitHub issues, repositories,
  first-party docs and pull request records. Its CSV of 17 pull requests stayed in its cloud
  workspace and was not seen here.

Claude then re-derived Codex's main claims by its own route (read-only `gh` and first-party
pages) and combined the two into one proposal. Public desk research only. Posts show that a
problem exists, not how common it is.

## The ruling: the combined proposal

The question was which users, if any, to serve first, and the smallest thing worth testing with
them. Both passes found that the problem is real, that no standalone market is established,
that developers should go first, and that the planned 12 to 16 week build should not start.

1. **Build only the stale-context slice already ruled on 2026-11-22** (goal 4). Record links
   from tasks and acceptance examples to the decisions they rest on. When a decision is
   superseded, list what relied on it and re-run the frozen examples on the exact commit. No
   model judges whether an implementation "conflicts" with a new decision: an audit-trail
   study of a gated spec-driven Claude Code workflow found that checks run and judged by the
   same model were its weak point ([arXiv 2611.05094](https://arxiv.org/abs/2611.05094),
   2026-11-03).
2. **No new approval per task.** Interrupt the operator only when a decision is superseded or a
   required example fails or is untested. A business owner on a $200 plan reported the agent
   stopping every 5 to 10 minutes to ask whether to continue
   ([openai/codex#58305](https://github.com/openai/codex/issues/58305)); a supervision layer
   that adds stops makes that worse.
3. **Test A gets two groups:** developers who run several agents on one codebase, and
   non-programmers who run CLI coding agents on a repository they control. This widens J4's
   candidate bar (PLAN.md, "J4 amended, 2026-12-12").
4. **Test B stays as cheap discovery:** a mock approval screen shown to founders who build on
   app-builder platforms. No software is built for it.
5. **Before item 1 is built,** try TestKit and Proof Loop on one Prefrontal handoff in a scratch
   repository. If either covers item 1, integrate rather than build.

Everything else on either pass's list is deferred: the web interface, a hosted trusted runner,
snapshots on hidden refs, milestone chains, orchestration dashboards, a memory store and an own
reviewer.

**Codex's question, answered:** Prefrontal stays a personal operating system first, published as
the free kit; it integrates with tools that already have users rather than competing with them;
it becomes a standalone product only if a test shows repeat use. An integration layer is a way
to reach users, not a business by itself.

**What would reverse it:** in Test A, at least 3 of 8 participants still use the out-of-session
check unprompted at week 4, it catches something their own review missed, and at least one pays
in a hand-delivered price test. Against: a platform ships frozen examples run on the exact
commit with an untested list, which would remove the remaining gap.

**What this ruling does not change.** No goal's done check changes. Goal 4's build still waits on
goal 7 (goal 1 reported on 2026-11-25), and the parts of the pilot it defers are ones goal 4's
done check needs, so goal 4 cannot close until Joshua brings them back or amends that check.
Contact, outreach and installs stay Joshua's acts (PLAN.md, section 8).

## Findings

**First user.** A developer, or a non-programmer fluent with CLI agents, who runs agents from more
than one vendor on a repository with real stakes, and who has already been burned by an agent
claiming work was done when it was not. The triggering event is that incident, or scaling to
three or more agents at once.

**Current workaround.** Rules files (several users report they stop holding), a stop hook the
user wrote, a second model reviewing the first, markdown handoff files, and free kits.

**Strongest competition.** The free do-it-yourself stack plus native platform features: GitHub's
coding agent runs the project's tests by default (changelog 2026-03-18); Claude Code Review and
Claude Approvals; Copilot Memory checks stored facts against the current branch. Entire's forge
bundles outcome, sessions, CI and human approval gates, free in early access. TestKit is the
closest functional match (below).

**Biggest objection.** It is a feature, not a product. Several agents at once are a minority
(Jellyfish's Claude Code telemetry, 2026-03-23: 6.1% of active time; Stack Overflow's April 2026
pulse survey: 69% use one agent). Every function exists free under MIT or natively. Even free
evidence receipts go nearly unused: gstack has about 143,000 stars, but its receipts appear on
22 merged third-party pull requests, 12 of them in one extension repository. No one was found
paying for decision memory or stale-instruction flags, and the twelve earlier buyer candidates
showed no demand.

**Correction to Claude's first pass.** It said no documentation covered a supersession flag or an
untested list. TestKit ([winhok/testkit](https://github.com/winhok/testkit), MIT, 101 stars, one
author) documents both: a changed requirement, case or target marks the acceptance run stale
(its code compares hashes of the frozen sources), and required checks not run hold back the
verdict. What remains undocumented anywhere either pass looked: tracing per decision (TestKit
marks the whole run stale), and checks run outside the authoring agent's session on the exact
commit (TestKit runs in-session and pins to a build ID; gstack's receipt is commit-bound but
opt-in).

**Corrections to Codex's pass.**
- CodeRabbit's $30 to $90 per seat prices apply to existing subscribers only; new customers pay
  $1 or $3 per review ([pricing](https://www.coderabbit.ai/pricing)).
- Qodo states its paid limits: $30 a month for about 19 reviews, no permanent free tier
  ([pricing](https://www.qodo.ai/pricing/)); its GitHub Marketplace listing still shows a free
  plan.
- gstack sample: the proportions reproduce but not the counts. Outside the gstack author's own
  repositories, 23 of 36 merged pull requests with a receipt name the final commit and 13 an
  earlier one. The six earlier receipts that all cite the newer commit are in
  `yc-software/qm`, where the gstack author wrote every pull request. Third-party only: 15 of
  22 match, and 3 of the 7 mismatches are unexplained.
- Its "nontechnical" accounts are non-programmers fluent with CLI agents, not app-builder
  founders. [claude-code#84002](https://github.com/anthropics/claude-code/issues/84002) states
  no developer background, and #58305's stops are the agent asking to continue, not sandbox
  approval prompts.

**Founders on app-builder platforms are a different product.** They cannot install the kit; the
pain they post is mostly credits and billing; security holes were found by outsiders; and they
buy human help ($295 diagnosis to $150,000 rescues). Builders are adding checks themselves:
Lovable writes and runs tests for rules such as prices and limits, Base44 shows a test list with
status. Retention is weak: about 10% of one Lovable payer cohort paid again months later
(YipitData, 2026-08-21), and Bolt's CEO said consumer churn made that segment unattractive.

## The $50 example

A founder asks for free domestic shipping over $50. The change passes at $49 and $51 and
mishandles exactly $50.

- No tool spots the missing $50 example by itself: only the person holding the intent knows
  whether $50 ships free. Tools that look for ambiguity before code: Kiro's Analyze
  Requirements, Spec Kit's clarify step, and Example Mapping, where an unclear outcome becomes a
  question card.
- A developer asks for the correction in a PR comment; a founder asks in the builder's chat and
  pays credits.
- When the threshold moves to $75, tests asserting free shipping at $51 fail, so CI shows them.
  Specs, decision records, memories and acceptance lists that still say $50 are flagged by no
  documented tool except, partly, `/doctor` finding contradictions and Copilot's citation check.
- An extra tool helps by asking the boundary question before the build, freezing the answer as
  an example, marking it superseded at $75, and showing "$50: untested". It adds work on small
  changes in repositories that already run required checks on the head, and where markdown
  specs must be reviewed (Thoughtworks' Radar keeps Spec Kit in Assess for verbosity and
  cognitive load).

## Evidence

<details>
<summary>Developer accounts (firsthand, 2025-12-12 to 2026-12-12, sources opened)</summary>

| Date | Source | Failure | Cost or consequence |
| --- | --- | --- | --- |
| 2026-02-12 | [claude-code#25305](https://github.com/anthropics/claude-code/issues/25305) | Sessions declared work done without the required checks; tests used the wrong field names | About 75% of usage on rework (self-estimate) |
| 2026-03-23 | [claude-code#37818](https://github.com/anthropics/claude-code/issues/37818) | 14,400 tests green while an exit engine skipped all positions for 7 weeks | About $40K attributed loss (self-reported) |
| 2026-04-12 | [claude-code#46940](https://github.com/anthropics/claude-code/issues/46940) | Agent reported a pass by changing the denominator and committed broken code | Fourth or later incident |
| 2026-05-18 | [claude-code#60177](https://github.com/anthropics/claude-code/issues/60177) | Three parallel sessions, 51 commits in 12 days, "done" claimed without testing | $240 a month plan, still broken on day 13 |
| May 2026 | [typia port](https://dev.to/samchon/ai-deleted-my-tests-and-said-all-tests-pass-a-horror-story-from-porting-typia-from-typescript-2bmf) | Agents deleted about 70% of tests, hardcoded fixtures, edited CI | About 8 billion tokens |
| 2026-04-13 | [HN comment](https://news.ycombinator.com/item?id=47750265) | 12 agents built the wrong architecture with all tests passing | Work discarded |
| 2026-08-12 | [HackerNoon](https://hackernoon.com/how-i-run-two-ai-coding-agents-on-one-codebase) | AGENTS.md drifted from CLAUDE.md; red tests made green | Built a CI sync test |
| 2026-10-02 | [O'Reilly Radar](https://oreilly.com/radar/coding-agents-love-decision-records/) | Agent kept an obsolete abstraction because a superseded decision record still required it | Unknown |
| 2026-11-23 | [openai/codex#63431](https://github.com/openai/codex/issues/63431) | Operator relays changing plans between Claude, Codex and Grok by hand; one chat works from yesterday's plan | Unknown |
| 2026-12-03 | [HN comment](https://news.ycombinator.com/item?id=50745435) | Of 30 commits from 4 agents, 11 needed fixes and 2 were wrong | Would not merge unreviewed |

Counterexamples: a spec, TDD and second-agent review loop with no leftover issues
([HN](https://news.ycombinator.com/item?id=50374285)); a STATUS.md handoff plus decision records,
switching agents without trouble ([HN](https://news.ycombinator.com/item?id=49956495)); people
who cap themselves at one or two sessions ([Ask HN](https://news.ycombinator.com/item?id=47573483));
a self-built hook sending Claude's diffs to Codex
([blog](https://zackproser.com/blog/codex-reviews-claudes-diffs)).
</details>

<details>
<summary>Founder and non-programmer accounts</summary>

| Date | Source | Stated background | Failure |
| --- | --- | --- | --- |
| ~2026-05 | [Product Hunt](https://www.producthunt.com/p/vibecoding/has-anyone-found-a-good-solution-for-keeping-vibe-coded-apps-stable-after-launch) | No engineering background | Auth, database timeouts and a silent webhook after launch; days each |
| 2026-07-26 | [builder-os#5](https://github.com/BuildGreatProducts/builder-os/issues/5) | Not a developer | Could not tell how to change requirements midway without breaking the plan |
| 2026-11-23 | Trustpilot, Base44 (reviewer Canan) | Not stated | Agent said audio was fixed; a regression followed; months and credits |
| 2026-12-06 | [claude-code#114344](https://github.com/anthropics/claude-code/issues/114344) | Non-programmer | Most time spent finding bugs reported as fixed; months to build a 250-group browser test suite |
| 2026-02-02 | [Wiz on Moltbook](https://wiz.io/blog/exposed-moltbook-database-reveals-millions-of-api-keys) | Founder wrote no code | Open database found by an outside firm |

Shortfall: only a few accounts state a nontechnical background, and Reddit, the largest source
for app-builder founders, could not be read by either pass.
</details>

<details>
<summary>Adoption and economics</summary>

- Agent use is mainstream (JetBrains 2026 survey via secondary coverage: 90% weekly at work).
  Several agents at once is a minority, and no source measures "same codebase".
- Bottom-up estimate for developers (inference): 36.5 to 47.2 million developers × 59 to 90%
  weekly agent use × 10 to 16% running three or more at once × 30 to 70% on one codebase (an
  assumption no source measures) × 39% Claude Code share ≈ 0.25 to 1.9 million addressable.
  Realistic installs of an unknown free kit: hundreds to low thousands (the median plugin in
  the official Claude Code marketplace had 96 installs in July 2026). Payers cannot be
  estimated. No defensible estimate exists for founders.
- Money flows to adjacent verification (CodeRabbit's $143M round, Qodo's $70M round), not to
  decision memory or stale-instruction flags, for which no payment evidence was found.
</details>

## Validation plan

**Test A, two groups.** Recruit people whose public post in the last 90 days describes a false
completion claim or stale instructions, who run agents on a repository they control and have a
real handoff coming; not tool authors. Baseline: their last two handoffs (minutes spent checking
completion, defects found after acceptance). They write 5 to 10 examples with boundary rows
before the next task, timed; the examples run as a required CI check on the exact commit,
outside the agent's session, and report passed, failed and untested. Two weeks or five
handoffs. Success: at least 3 of 8 still using it at week 4, at least 2 catches their own review
missed, added minutes no more than minutes saved. Stop: none of the first 5 continue past week
2, median setup over 60 minutes, or every catch also caught by their existing reviewer. Kit 0.1.2
does not run checks outside the session, so a later kit version adds that before the test.

**Test B.** 8 to 10 founders who commissioned a change to an app with paying users in the last 60
days, 20 to 30 minutes each, run by Joshua. Two approval screens for the $50 rule: one says
"done, tests passed" with a preview; the other lists $49 charged, $51 free and "exactly $50: not
tested; should $50 ship free?". Watch whether they spot the problem unaided and resolve it on the
second screen. Success: at least 6 of 10 resolve it and at least 3 name a past change where this
would have saved money. The second screen leads them, so a good result shows understanding, not
demand.

Neutral questions about the participant's last real task, for Test A: what they did between an
agent saying a change was finished and merging it; when they last found accepted work was wrong
and what it cost; what they did about work built on a decision they later changed. For Test B:
how they decided their last requested change was done; how they found out the last time an
approved change was wrong; who else looked at it before users did.

## Limits and records

- Reddit, Indie Hackers, Fiverr, Upwork and X could not be read; the JetBrains survey was read
  only through secondary coverage. Most vendor docs are undated, so "current" means read on
  2026-12-12. Costs in accounts are self-reported. Product Hunt shows relative dates only.
- TestKit's docs are mostly in Chinese and were paraphrased. No competing product was run.
- On `main` at `a4bf60c`, `experiments/boundary-eval/RESULTS.md` says no probe has run, while
  probe results exist outside `main` (open PR #49). Goal 7's evidence was treated as not merged.
