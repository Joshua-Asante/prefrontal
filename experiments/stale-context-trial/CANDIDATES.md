# Public codebase candidates for the stale-context trial

Research only, 2026-12-25. Nothing here is a registration, a ruling or a result about Prefrontal.

**Correction, 2026-12-26.** The replay commit below, `8360c8cd0`, is wrong. PR 1424's author started from
`825bab00`, a checkout from 2026-02-01 that held 251 PowerShell files and a `CLAUDE.md` that still said
"PowerShell only". So these statements below do not hold for that checkout: that the repo had no
PowerShell, and that the main docs already stated only the new rule. The contrast with issue 1004 is
weaker too, because that work started from a tree with no PowerShell. Details are in the
[draft registration](../ai-agents-replay/REGISTRATION.md). The text below is unchanged.

Joshua's request: find public codebases where Prefrontal "can display real verifiable value", and use
Identify, Notice, Question and Hypothesize to set the stage for the Investigation.

## Recommendation

**Use [rjmurillo/ai-agents](https://github.com/rjmurillo/ai-agents), replayed as it stood in March
2026.** It has the one clean public case I found of the exact failure the slice targets. The project
replaced "PowerShell only" with "Python for new scripts". Six days later a new issue still told the
worker to follow the old rule. The resulting PR added 18 PowerShell files to a repo that had none.

**Runner-up: [bdfinst/agentic-dev-team](https://github.com/bdfinst/agentic-dev-team).** It replaces
decisions often, but its clear miss was a *current* decision that was overlooked, not a replaced one.

**The main doubt:** this is one case, and the repo's main `AGENTS.md` already stated the new rule. The
slice would have refused that push only if the agent named the right decision *and* a test for it
existed. I found no such test, so we would write it with hindsight.

**No candidate is good enough for a claim of general value.** If Joshua wants a live trial on new work
rather than a replay, I would pick none today and watch openedx-core.

## Comparison

| | ai-agents (March 2026) | agentic-dev-team | openedx-core |
|---|---|---|---|
| Work found that followed a replaced decision | **Yes, one clean case** | None in five replacements searched | None found |
| Other miss | Documents citing old decisions | A current decision overlooked, caught in 23 minutes | README still points to a replaced decision |
| Decision records | 53 ADR-named files at the replay commit | About 50 | 47 |
| How often replaced | 14 of 132 marked superseded today | 14 of about 50, some only in part | Few; latest 2026-12-22 |
| Would the slice show the decision? | Yes | Yes, among 30 or more | Yes |
| Would it refuse the push? | Only with the right decision named and a linked test that fails | Same | Unknown: no failure to test |
| Tests | pytest | pytest | pytest, Django |
| Windows | Plausible; not tried; CI is Ubuntu | Plausible; not tried; one narrow Windows job | Harder: `mysqlclient` may not build |
| Licence | MIT at the replay commit, Apache-2.0 now | MIT | AGPL-3.0 |
| AI-written contributions | No restriction found | No restriction found | Allowed with disclosure |
| Size and activity | 4,809 commits, 52 stars, active 2026-12-25 | 2,280 commits, 316 stars, active 2026-12-25 | 686 commits, 10 stars, active 2026-12-22 |
| People | One owner plus bots | One owner with Claude Code | A team |
| Wholly in a local clone? | Yes, by design | Yes, by design | Yes, by design |
| Strongest reason against | One case; main docs already had the rule | Ordinary practice caught the miss | Nothing to replay |

"ADR" means architecture decision record: a numbered file stating one decision and its status.

## What the slice does, for reading the evidence

Read from `attention/` at `1512e82`, then exercised with a toy repository holding ADR-005 and ADR-042.
The toy run used our code only, asked the hook for its answer and pushed nothing.

| What the agent did | Slice's answer |
|---|---|
| Started a session | Showed only ADR-042, marked untested |
| Recorded nothing, then pushed | Refused |
| Named ADR-005 | Refused, and named ADR-042 as the successor |
| Named ADR-042 with no linked test, then added a `.ps1` file | **Push allowed** |
| Named ADR-042 with a linked "no new PowerShell" test | Refused: first untested, then failed |
| Declared "no premise" with any reason | **Push allowed** |

So the slice does not read a change and notice that it breaks a decision. It shows current decisions,
checks what the agent says it relied on, and runs tests linked to those decisions. It also needs an
operator to record each replacement, and it refuses linked worktrees.

## Evidence

### 1. rjmurillo/ai-agents

**The case, in order**

1. 2025-12-18: ADR-005 says PowerShell only.
2. 2026-01-18: ADR-042 replaces it ([PR 963](https://github.com/rjmurillo/ai-agents/pull/963)). New
   scripts "SHOULD be Python"; PowerShell stays allowed for quick fixes to existing scripts and
   PowerShell-specific work. ADR-005 is marked superseded.
3. 2026-01-24: [issue 1003](https://github.com/rjmurillo/ai-agents/issues/1003) asks for supporting
   "PowerShell scripts (per ADR-005)".
4. 2026-03-07: main holds no `.ps1` or `.psm1` files. There were 235 at ADR-042.
5. 2026-03-23: [PR 1424](https://github.com/rjmurillo/ai-agents/pull/1424) merges under the heading
   "PowerShell Scripts (ADR-005)" and adds 18 of them: 8 scripts, 1 module, 9 test files
   ([commit](https://github.com/rjmurillo/ai-agents/commit/3428d31f23da62e50d0f9e9f86fe7c101df60210)).
6. 2026-05-09: [PR 1942](https://github.com/rjmurillo/ai-agents/pull/1942) deletes them because the
   whole workflow skill was retired, **not** because of the language rule.

At the merge's parent (`8360c8cd0`), `AGENTS.md` line 31 said "Always: Python for new scripts
(ADR-042)". Project constraints, the Copilot instructions and `CONTRIBUTING.md` agreed. **At least two files were
stale:** `scripts/AGENTS.md` line 14 still said "PowerShell only" per ADR-005, and so did a comment in the
pre-push hook. The PR put its files in `.claude/skills/` and `tests/`, not `scripts/`, so I cannot say
whether its author loaded either one.

In the PR comments and reviews I read, up to the first 60 to 100 of each kind, nobody
raised the language decision. An AI quality gate reported a pass.

**The contrast.** [Issue 1004](https://github.com/rjmurillo/ai-agents/issues/1004) was opened 14 seconds
after 1003, under the same epic, and did not mention ADR-005. Its
[PR 1436](https://github.com/rjmurillo/ai-agents/pull/1436) has an "ADR-042 Compliance" section and used
Python. It merged nine days *before* PR 1424 and already held Python versions of two of its scripts.

**Would the slice have helped?** It would have shown ADR-042 and rejected ADR-005 if named. It would have
refused the push only under the two conditions above. An agent that named ADR-042 and wrote PowerShell
anyway would have got through.

**Other cases are weaker.**

- Four PowerShell additions in early February were ported to Python within days. The migration was
  still running and I saw no ADR-005 citation in their messages, so I do not count them as misses.
- Documents also cited replaced decisions:
  [PR 5283](https://github.com/rjmurillo/ai-agents/pull/5283) fixed two on 2026-08-25, and
  [PR 7489](https://github.com/rjmurillo/ai-agents/pull/7489) added a check for it on 2026-11-20.

**Feasibility.** Python 3.10 or later, five declared dependencies, 303 `test_*.py` files at the replay
commit. No file name there is invalid on Windows and the longest path is 109 characters. ADR-042 can be
linked to a pytest that fails on new PowerShell files, but the test must first be committed in the clone.

**Against it**

- One case. The old rule was replaced by a "SHOULD", and the owner never called the PR a mistake.
- The repo has many hooks of its own, which could block a session or blur the cause of a result.
- It now checks for stale ADR citations itself, so a trial on today's code has less room to show value.
- It is agent tooling with one owner, close to Prefrontal's own setting.
- The history predates the model's stated October 2026 cutoff. The project is obscure, but a model could
  know the outcome. A replay must also hide later commits and the network.

### 2. bdfinst/agentic-dev-team

- **The miss.** ADR 0034 (2026-08-01) said not to build a shared-context pre-pass.
  [PR 2021](https://github.com/bdfinst/agentic-dev-team/pull/2021) built it, on by default, on
  2026-08-25. The owner spotted it; [PR 2025](https://github.com/bdfinst/agentic-dev-team/pull/2025) made
  it opt-in and added a guard test 23 minutes later.
  [Issue 2023](https://github.com/bdfinst/agentic-dev-team/issues/2023) says "Nothing mechanical caught
  that".
- **Would the slice have helped?** It would have shown ADR 0034 in a long list. It would have refused the
  push only if the agent named 0034 and the test existed. The test was written afterwards.
- **A useful negative.** I searched the history after five replacements: Python version floor, native
  effort, context ceiling, extractors and autoship. I found **no new work that followed the old
  decision**, only leftovers from incomplete clean-ups. One was an installer that still advised Python
  3.8 four months after the floor became 3.10
  ([PR 2448](https://github.com/bdfinst/agentic-dev-team/pull/2448)). The slice would not catch those.
- **Feasibility.** Mostly standard-library Python, 1,492 test files, longest path 171 characters. The
  local check script is bash.

### 3. openedx/openedx-core

- **Fresh replacement.** Learning ADR 0006 was replaced by 0009 on 2026-12-22
  ([PR 983](https://github.com/openedx/openedx-core/pull/983)), 11 days after
  [PR 820](https://github.com/openedx/openedx-core/pull/820) landed models under 0006.
- **A stale pointer today.** `README.rst` line 34 still sends readers to content ADR 0006, replaced by
  0010 on 2026-02-04.
- **No failure found** where work relied on the old decision. We would be choosing a task and hoping for
  one.
- **Why it is still interesting.** It has several human contributors, and these events come after the
  model's cutoff. Its [AI policy](https://github.com/openedx/.github/blob/master/AI_POLICY.md) covers
  contributions; none is planned.
- **Feasibility.** Python 3.12 and Django 5.2. Local tests use in-memory SQLite; CI uses MySQL on Ubuntu.

### Set aside

| Project | Why |
|---|---|
| openedx/openedx-authz | One replacement, done cleanly in one change ([PR 669](https://github.com/openedx/openedx-authz/pull/669)) |
| opensafely-core/job-server | Two replacements, no stale work found |
| HHS/simpler-grants-gov | One replacement among 66 records, no clear case |
| pandas, numpy, scikit-learn | Models know them well; compiled builds; slow or partial replacements |
| mattias800/prosper | C++, not pytest |

`pypa/packaging`, `urllib3`, `idna`, TestKit and Proof Loop were already used in earlier Prefrontal work.

## What was checked, and what was not

**Checked.** About 55 repositories scanned from bare clones for decision records and replacement wording;
two failed to clone. For the named cases I read the issues, PRs, ADRs and commits directly. All reads of
outside projects for this evidence were anonymous. Snapshots: ai-agents `0e12097a`, agentic-dev-team
`423e4ef6`, openedx-core `289c6027`.

**Not checked**

- No candidate's dependencies were installed, and none of its code or tests was run. Feasibility is
  judged from files and CI only.
- The scan matched common ADR paths. Projects that keep proposals elsewhere show as zero, which means
  "not matched", not "none".
- The search was opportunistic, so it **cannot say how common this failure is**. My impression is that
  clean cases are rare, but teams may also fix them without writing it down.
- I do not know which model or person wrote PR 1424, or what they had read.
- Whether ai-agents' own hooks work on Windows is unknown.

## Setting the stage: INQHIORI

Method: INQHIORI General Edition, 2026-12-18. This stops at Hypothesize. It applies to ai-agents, with
agentic-dev-team as the comparison.

### Source

Issues 1003 and 1004, PRs 963, 1424, 1436 and 1942, ADR-005, ADR-042, and `AGENTS.md` at the dates that
matter.

### Identify

A repository built largely by agents, which records decisions in ADRs and repeats current rules in
`AGENTS.md`. Work reaches agents as issues, and an issue can outlive the decision it cites.

### Notice

**Observed**

- The issue cited ADR-005 six days after its replacement, and the PR cited it again two months later.
- The current rule was in the main `AGENTS.md` at every date I checked, and main held no PowerShell files.
- `scripts/AGENTS.md` and a hook comment still stated the old rule.
- The sibling issue without the stale citation led to Python.
- I found no reviewer comment on the conflict, and the files left for an unrelated reason.
- In agentic-dev-team, five replacements led to no stale new work that I could find.

**Inferred, not observed**

- The stale citation in the task text drove the PowerShell. This rests on one issue against one, and the
  stale `scripts/AGENTS.md` is another possible cause.
- Showing the current rule may not be enough, because it was already available.

### Gate: Delete, Simplify, Accelerate

- **D (proposed; Joshua approves):** leave out the four February PowerShell additions as outside the
  question's scope: they came during the migration, with no ADR-005 citation seen. They stay recorded
  above.
- **S:** reduce the evidence to two sibling issues, one with a stale citation and one without.
- **A:** compare each on what the task cited, what the docs said, and what was merged.

### Question

When a task cites a replaced decision and the repository's main docs already state the current one, does the
slice change what an agent pushes, beyond what the docs do alone?

### Hypothesize

**Main hypothesis:** given issue 1003 at the commit before PR 1424, agent sessions using the slice, with
ADR-042 current and linked to a test, will push changes that add PowerShell less often than matching
sessions that have only the repository's own docs.

**Simplest rival:** a current agent reads `AGENTS.md`, sees the conflict and writes Python without help.

**Second rival:** the linked test does all the work, and the same test in ordinary CI would do as well.

**Third rival:** correcting the stale issue and the stale files would do as well.

**What would count against Prefrontal**

- Sessions without the slice also push Python.
- Sessions with it still push PowerShell, by naming ADR-042 with no linked test or declaring no premise.
- A plain test, or one extra line in the docs, does as well.
- It refuses correct work, for example on issue 1004.

## What the Investigation must settle

1. **Comparison groups.** At least docs only, docs plus a plain test, the slice without a linked test, and
   the slice with one. Without the plain-test group, a win could belong to the test alone.
2. **Who writes the linked test, and when.** Writing it after seeing the failure favours Prefrontal.
3. **What counts as a stale push,** including mixed changes and the exceptions ADR-042 allows.
4. **Tasks where nothing is stale,** to measure wrong refusals.
5. **Whether the repository's own hooks and its stale files stay as they were,** equally in every
   group.
6. **How later history and the network are hidden,** and how to check whether the model knows the case.
7. **Model, number of sessions, thresholds and budget,** under The Order v8.
8. **A Windows install and test run** at the replay commit. This runs outside code, so it needs Joshua's
   approval first.
9. **Whether a replay of one case is enough** for what Joshua wants the trial to show.

## Decision for Joshua

Choose ai-agents, replayed at March 2026, as the trial codebase? I recommend yes, as a small test of
whether the slice adds anything beyond good docs, not as proof of general value.
