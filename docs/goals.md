# Prefrontal goals

Read this and [rulings.md](rulings.md) before starting any work in this repository.

**Source.** Drafted by Claude (cloud session) on 2026-11-18. Joshua ruled on it the same day:
"it looks good" and "I accept" (run ledger seq 30), then "rephrase the buyer search with a user
search in parallel with self use" (seq 31, superseding the third ruling in seq 30). He pasted
this version into a local Claude session and asked for it in the goals pane ("include these in
the goals pane for prefrontal"). The ledger is
[experiments/min-experiment/run/ledger.jsonl](../experiments/min-experiment/run/ledger.jsonl).
On 2026-11-19, after the pypa/packaging performance run, Joshua added goal 6 in a cloud
session: "we can add it to the goals, it will come after the others, so it will stay in plan phase for now". His words are recorded here, and goal 6's section quotes them.
On 2026-11-22 Joshua added goal 7, the boundary evaluation of Nool and Qodo, in a local Claude
session. Goal 7's section quotes his ruling in full. His ruling of the same date on the plan's
open decisions also made goal 4's build wait on goal 7; goals 4 and 7 quote it. Later that day
he put the stale-context slice into goal 4's build; goal 4 quotes that ruling too.
On 2026-11-24, in a local Claude session, he ruled on the plan for goal 5's search for outside
users, which amended that search's done check; goal 5 quotes the ruling.
On 2026-12-07, in a Claude cloud session, he ruled on the three decisions of the Control and
Worldview proposal; goal 4 quotes the ruling. The same day he let the Qodo App review
`prefrontal`'s pull requests, then declined to install it; goal 7 quotes both rulings.
On 2026-12-08, in a Claude cloud session, he gave five points on Prefrontal and Worldview as one
product, then answered three questions on pull request #86, which closed unmerged. They are
recorded after the fact at the end of the mission section. Parts of them were replaced on
2026-12-13, and on 2026-12-16 he confirmed which.
On 2026-12-12, in a local Claude session, he accepted the combined proposal from two independent
market-research passes (Claude's and Codex's); goals 4 and 5 quote the ruling.
On 2026-12-13, in a Claude chat session, he set a new mission and a four-faculty structure, put
First Passage on hold and merged Worldview into Prefrontal; a local Claude session confirmed his
words with him. The mission section below quotes the ruling, and goal 7 quotes how the hold
applies to it. Later that day he answered the six questions it left open (Calibration,
measurement, First Passage, the methods, Worldview); the mission section quotes that ruling too,
and goals 2 and 4 apply it.
On 2026-12-16, in a local Claude session, he added goal 8, a ten-bug trial, and put the DataDecide
plan on hold; goal 8 quotes the ruling.

**How it is kept.** This file holds the goals, their done checks and their fail rules. Changing
any of them needs an operator ruling, recorded in [rulings.md](rulings.md) in the same pull
request. Live status (which step is moving, what blocks it) is kept in the shared goals tracker,
not here. The status column below is as of 2026-11-21, read from `main` at `c93cd48`; row 7
was added with goal 7's ruling of 2026-11-22.

## Mission and structure

**Current mission (2026-12-17).** The mission of Prefrontal is to improve the quality of consequential decisions over time and ensure their consistent execution by humans and autonomous agents.

Joshua wrote in the Codex conversation on #96, "For these reasons, we can drop reduced
human supervision time as a priority". After Codex proposed the wording above and the
priorities below, he directed, "Go ahead and update the mission and priorities in the repo
and revise PR #96 accordingly." On the [review of #96](https://github.com/Joshua-Asante/prefrontal/pull/96#issuecomment-7805666475),
including the request to remove remaining operator time requirements, he replied in the
same conversation, "Agreed. Address them". In a local Claude session on 2026-12-17
he also wrote "we are no longer logging operator time".

| Priority | What to compare against the existing workflow |
| --- | --- |
| Primary — decision quality | Independently justified decisions, consequential errors and later outcomes |
| Primary — execution reliability | Commitments met, obsolete instructions acted on, incorrect acceptances and avoidable rework |
| Primary — decisiveness | Timely execution or warranted stops, missed deadlines and unnecessary delays |
| Secondary — earned autonomy | Correct completions without intervention, required escalations and the scope the operator explicitly permits |
| Deferred — supervision savings | Do not log operator time or use savings to decide whether to proceed. |

Avoid unnecessary interruptions and preserve required review. Report the primary outcomes
separately, register thresholds before testing and show what each capability costs.
Faster execution cannot excuse worse decisions. Evidence for wider autonomy never grants it.

This replaces the mission sentence and the supervision and per-operator-hour requirements
of December 13. The four faculties, holds, build scope and existing registrations, limits
and safety rules stand. Goal 4 tests whether changed decisions reach dependent work.
Keep goal 7's recorded figures and frozen rules as historical evidence. Record missing
values as unknown, without reconstructing them. Where a frozen protocol requires a
missing observation, disclose the gap. Never count it as a pass. Goal 8 is closed.
The ten-bug trial ran and there is no main run.
No run, spend or expansion of agent authority follows from this change.

**Pilot and T2 ruling (2026-12-17).** Claude asked whether to drop both time measures
and offered more live pairs or a harm check. [Joshua answered on PR #96](https://github.com/Joshua-Asante/prefrontal/pull/96#issuecomment-7820443118),
"Yes, drop both, and use the harm check". This retires the 20% effort-reduction stop
rule adopted on 2026-11-13 in the [pilot spec](spec/Pilot%20acceptance%20layer.md).
Goal 5's self-use test drops "the minutes of Joshua's attention it costs". The rest of
its done check stands. The proposed [T2 comparison](../experiments/decision-lifecycle/REGISTRATION.md)
checks only for harm in the live stage. It requires no improved live pairs.
This ruling registers nothing and starts no experiment, spending or build.

### Earlier rulings and their continuing scope

The four faculties, Worldview integration, First Passage hold and measurement safeguards
below remain in force. These rulings grant no permission to implement, spend or start
experiments. The former mission wording and supervision measures explain the change.

**Mission (Joshua's, 2026-12-13):** "The mission of Prefrontal is to improve the quality of
consequential decisions over time while reducing the human attention required to make and
execute them." It replaces the mission he gave before: generalise the best of First Passage
beyond trading and combine it with Worldview into Prefrontal, the flagship.

- **Ruling (2026-12-13):** in a Claude chat session, Joshua wrote: "I want Prefrontal as the
  umbrella for this unified system."; "An executive decision-making system for humans and
  autonomous agents."; "The mission of Prefrontal is to improve the quality of consequential
  decisions over time while reducing the human attention required to make and execute them.";
  "Prefrontal's broader objective should account for both decisiveness and decision quality.";
  and "this is the new goal. First Passage is on hold and Worldview is merging with Prefrontal".
  That session relayed them to a local Claude session, which asked him whether they were his
  words, with the table below; he answered "Yes, record them". His table of four faculties:

  | Faculty | Function | Framework |
  | --- | --- | --- |
  | Inquiry | What should we investigate? | INQHIORI |
  | Knowledge | What can we reasonably believe? | Worldview |
  | Discipline | What should we commit to doing? | The Order |
  | Control | Did we execute within our commitments? | Attention, Reflection, Judgment |

- **What it changes:** the mission above replaces the old one; Prefrontal has four faculties
  in place of the three parts Control, Worldview and Calibration; Worldview is the Knowledge
  faculty of Prefrontal, not a separate product; First Passage is on hold.
- **What it does not change:** no build is authorized. Goal 4's build is still only the
  stale-context slice and still waits on goal 7. No goal's done check or fail rule changes, and
  existing ledgers, receipts and rulings stand as recorded.
- **Ruling (2026-12-13), the open questions:** the first ruling left six questions open. Joshua
  answered them later the same day in a local Claude session, in a message that also asked for
  the `AGENTS.md` change in its own pull request ("Yes, open the separate AGENTS.md PR now"). His
  words, by part:
  - **Governing principle:** "Prefrontal should be judged by whether it helps its operator make
    better decisions, execute them more consistently, and require progressively less supervision
    to do so." and "Every proposed capability should eventually demonstrate which of these
    outcomes it improves and at what cost."
  - **Calibration:** "Keep the four faculties. Calibration is a cross-cutting, experimental
    mechanism for measuring and improving judgment across them. Preserve Goal 2’s existing
    criteria. Consolidation remains experimental independently."
  - **Measurement:** "Measure three dimensions separately:" quality, "independently justified
    decisions, consequential errors and subsequent outcomes"; decisiveness, "executed,
    precommitted decisions per operator hour. A timely, warranted stop counts."; attention, "total
    operator minutes per independently justified decision carried out, including preparation,
    review, correction and upkeep." Then: "Never allow higher throughput to conceal deteriorating
    decision quality. Compare against the existing workflow. Avoid composite scores for now.
    Register concrete thresholds before testing."
  - **First Passage:** "Suspend new development, trading research, deployments and live
    integrations. Preserve historical evidence and existing experimental fixtures. Goal 7
    continues. Retain T1–T4 for Goal 2’s instrument check. Park First Passage-dependent pilot
    tasks and configuration. Prefer independent codebases for future validation."
  - **INQHIORI and The Order:** "Pin both under docs/methods/, with version, date, source and
    SHA-256." and "Use INQHIORI General Edition (2026-12-01) and The Order v7 (2026-12-13).
    Preserve v4 as historical context. Existing contracts retain their governing versions.
    Confirm the exact frozen v7 export matches its recorded hash before importing it."
    For new work, see the [December 18 update to The Order v8 and INQHIORI](methods/README.md#v8-approval).
  - **Worldview:** "Import the original v0.1 specification unchanged under docs/spec/worldview/.
    Add a README distinguishing the original vision, existing prototype, authorized scope and
    deferred capabilities." and "Preserve failed and inconclusive evidence. Recording evidence,
    promoting a belief and authorizing action are separate decisions."
  - **Scope:** "Documentation only." and "Preserve existing experimental records, completion
    criteria and fail rules." and "Goal 4 remains limited to the stale-context slice, subject to
    Goal 7 and the TestKit/Proof Loop evaluation. No additional implementation, spending or
    experiment starts are authorized by this ruling."
- **How it is applied:** the pinned methods and their hashes are in
  [methods/README.md](methods/README.md); the v7 export was checked against its recorded hash
  before it was added. The Worldview specification and its README are in
  [spec/worldview/](spec/worldview/README.md). Goal 2 keeps its criteria and gains the T1–T4
  line; goal 4 records the parked First Passage tasks; goal 7 continues. No goal's done check or
  fail rule changes. The three measures have no thresholds yet: each is registered before any
  test that uses it.

**Earlier rulings (2026-12-08), recorded after the fact.** In a Claude cloud session, after a
status report, Joshua asked for five points to be recorded. Claude put them, with three
questions, in pull request #86; he answered "accept all three recommendations", and the pull
request then closed unmerged (commit `7cbff1b` holds its text). They are recorded here so his
words are on `main`. His words, quoted by that session:

- **Framing:** "Prefrontal and Worldview are one product: Prefrontal, with Worldview as its
  belief store."
- **Naming:** "Write "Prefrontal/Worldview" for the combined product and "Worldview" with no
  article ("Worldview is...", not "the Worldview is...")."
- **Proving ground:** "Worldview is the least tested piece. It gets proven inside Prefrontal, on
  First Passage, before anything is built on it."
- **Status as of 2026-12-07:** "Being merged into one product; the merge is still a plan.
  Working today: guard hooks, skills, the process kit, and an experiment harness that ran four
  First Passage tasks. Tested but unused: the Worldview data model. Not built: the pilot
  acceptance layer, Reflection, Judgment, and any CLI or MCP entry point. First Passage does not
  call it yet, and no operator minutes are recorded, so its effect on my time is unmeasured."
  With it: "Put the status from point 5 where a new reader will see it first." and "fix the two
  stale items you flagged".
- **Three answers,** to Claude's questions on the pull request, each as recommended:
  1. In "Under The Order's rules, only verified beliefs are relied on for unsupervised action;
     unverified ones are kept and tested.", "verified" is written *standing* (a belief the
     operator promoted), because the [spec](spec/Prefrontal.md) says "Nothing is called
     verified". Only standing beliefs are relied on for unsupervised action. Claude's reading,
     not his: "unverified" means candidates; superseded and retired beliefs stay as history.
  2. In "Anything in Prefrontal/Worldview beyond a thin acceptance check stays out of my career
     flagship v1.", "career flagship v1" is his career-level term, not this repository's
     flagship, so goals 2 and 4 stand as written.
  3. Goal 4's stale-context slice, run on First Passage, is where Worldview gets proven. No pass
     threshold for "proven" is set.

How they stand after 2026-12-13: Claude's reading, revised after Codex's review, which Joshua
confirmed on 2026-12-16 in a local Claude session ("Mapping is right"). Only the displaced part
of each is marked superseded in [rulings.md](rulings.md):

- **Still in force:** answers 1 and 2; the framing, which the 2026-12-13 mission ruling restates
  and widens (Worldview is the Knowledge faculty of Prefrontal); Worldview written with no
  article; Worldview proven inside Prefrontal before anything is built on it; and goal 4's
  stale-context slice as the intended way to prove it, still with no pass threshold.
- **Replaced by the 2026-12-13 mission ruling:** the name "Prefrontal/Worldview", and the status,
  kept above as a dated snapshot.
- **Replaced by the First Passage hold of 2026-12-13:** doing that proving on First Passage, in
  the proving ground and in answer 3, since the hold parks First Passage-dependent pilot tasks
  and prefers independent codebases.

None of these changes a goal, done check or fail rule.

Each goal names the decision it feeds, a check that says it is done, and what happens if it
fails. The action is fixed before the result is in.

## The goals

| # | Goal | Status, 2026-11-21 |
| --- | --- | --- |
| 1 | Experiment: close T1–T4 (and the duration rehearsal) and report what broke | Done, 2026-11-25: T1–T4 closed (ledger seq 20, 55, 67, 88), duration rehearsal closed (seq 97), report accepted (`experiments/min-experiment/REPORT.md`) |
| 2 | Calibration: decide if forecasts earn a place: 8 tasks, pass at 7 of 8, else cut | Registration frozen 2026-12-28 (PR #116). Instrument run done the same day: 4 of 4 pairs, not counted. The one amendment is made. **Counted run scored the same day: 7 of 8, a pass.** The packs are published. Prediction and Interoception stay, on trial, under the claim cap; plain review separated the same 7 pairs ([results](../experiments/calibration-registration/RESULTS.md)) |
| 3 | Record: put the design, goals and rulings in the repo | Done check met (PR #16); kept current: each ruling goes into rulings.md in the PR that acts on it |
| 4 | Pilot: build the acceptance layer, reusing what the experiment proved | Build waits on goal 1's report and on goal 7. Planning has moved: controller App created and identity test run 1 passed; plan 2's questions 7 to 11 ruled (PR #24); identity test run 2 workflows merged (PR #28), waiting on operator steps; stop-hook spec merged (PR #27); falsifier gate ruled and applied to plans 1, 2 and 5 and the spec (PRs #25, #37), change envelope parked |
| 5 | Use: Joshua is the first user, and a search for outside users runs alongside | Not started |
| 6 | Performance pipeline: plan a second open-source performance run | Plan phase only, after goals 1–5. Run 2 scoping drafted (`experiments/perf-run-2/SCOPING.md`), not ruled |
| 7 | Boundary evaluation: Nool and Qodo | Added by the ruling of 2026-11-22. Plan and empty scorecard in `experiments/boundary-eval/PLAN.md`, decisions O1–O11 ruled on 2026-11-22; frozen at `3692a72`; Amendment 1 (post-data, before any probe) ruled 2026-11-22; snapshots built and baseline run, setup in progress; no probe run |
| 8 | Advance checks: a ten-bug trial | Closed, 2026-12-17: the ten-bug trial ran, its cost check failed and its isolation check is unresolved; no main run (`experiments/advance-checks/RESULTS.md`) |

## 1. Experiment: close T1–T4 and report what broke

- **Decides:** what the pilot spec must change before anything is built properly.
- **Includes:** the duration local rehearsal that another local session is preparing (Joshua's
  ruling: "part of goal 1", seq 30). It reports into the same ledger and the same report.
- **Done when:**
  - each task is closed in the ledger with Joshua's decision;
  - a report lists every break, sorted into "fix in the harness", "amend the spec" and "accept
    as a limit";
  - the ledger is in the repository, not only in a session's scratch space.
- **If it fails:** a task that uses its 3 attempts without a clean, correct candidate is closed
  as failed and reported. It is not retried with a changed pack.
- **Limit to state in the report:** all four tasks change one file in one repository, First
  Passage's own gate. The run can show where the construction breaks. It cannot show that it
  generalises.

## 2. Calibration: decide whether forecasts earn a place in the flagship

- **Decides:** keep Prediction and Interoception in the product, or cut them.
- **What T1–T4 can give:** one informative pair per task (right against plausible-wrong;
  reject-all is trivial to spot). Four pairs cannot reach a 5% test: even 4 of 4 has a 1 in 16
  chance by luck. So this run proves the instrument and shows a direction, no more.
- **Done when:**
  - blind seeded forecasts are recorded for T1–T4, each before its key is revealed;
  - a sized test is registered before it runs: at least 8 tasks, passing at 7 of 8 informative
    pairs the right way (about 3.5% by luck).
- **If the registered test fails:** Prediction and Interoception are cut from the flagship and
  kept as internal checks, as Gate Canary was. Consolidation stays experimental whether goal 2
  passes or fails; Joshua decides its place on evidence from the candidate beliefs it produces
  (his ruling of 2026-11-21, decision 13 of the calibration registration draft).
- **Frozen 2026-12-28:** the registration is
  [experiments/calibration-registration/REGISTRATION.md](../experiments/calibration-registration/REGISTRATION.md),
  approved on 2026-12-18 (below), with the threshold and cut rule of seq 30. Admission closes
  2027-01-11 and the run closes 2027-01-21, both at 23:59:59Z.
- **Instrument run, 2026-12-28:** done on T1 to T4; it does not count toward the 8. Forecasts
  ordered 4 of 4 pairs right. The review-only control was unavailable on 3 of 4 pairs, because
  the model often writes text before its JSON verdict and the frozen parser refuses that
  ([results](../experiments/calibration-registration/run/instrument/RESULTS.md)).
- **Amendment 1, 2026-12-28:** the control's verdict is now read from the answer's last line when
  an explanation comes first. Forecasts, prompts and the pass mark are unchanged. It is the one
  amendment the registration allows.
- **Admission, 2026-12-28:** `g2-01` to `g2-08` are admitted and ordered (counted ledger, entries 2
  to 17). The key-holding session wrote those entries; the fresh session that runs the forecasts is
  the ledger's only writer after them.
- **Counted run, 2026-12-28:** 7 of 8 pairs right, so H1 holds with no margin
  ([results](../experiments/calibration-registration/RESULTS.md)). Prediction and Interoception stay
  in the flagship, on trial. The review-only control separated the same 7 pairs and missed the same
  one, so this run shows no case where a forecast caught what review missed.
- **Packs published:** the eight task packs are in the repository, as the registration requires, so
  anyone can rebuild what the model saw. This followed the scoring, by the ruling on publication below.
- **Ruling (2026-12-13), Calibration and First Passage:** Calibration is "a cross-cutting,
  experimental mechanism for measuring and improving judgment across" the four faculties, and
  the ruling says "Preserve Goal 2’s existing criteria", so the done check, threshold and cut rule
  above stand. First Passage is suspended, but the ruling says "Retain T1–T4 for Goal 2’s
  instrument check": the T1–T4 tasks and their fixtures stay available for the blind forecasts.
  The ruling starts no run (mission section above).
- **Ruling (2026-12-18), the freeze:** asked three questions on the freeze decision package
  (pull request #60) by the coordinator session, he picked these options; "(Recommended)" marks
  the coordinator's recommendation. F7: "Keep F7 (Recommended)", so the four First Passage
  tasks stay. The freeze: "Approve the freeze", covering F1 to F11 as well as F12 and F13. The
  run: "Separate start (Recommended)", so the counted run waits for its own go-ahead after the
  frozen registration is merged. No counted or instrument request is sent until then.
  Asked how to run the draft's pre-freeze transport check, which needs goal 2's own scoped
  key: "I'll create the key (Recommended)". He creates the key with its $200 limit, names only
  its environment variable, and authorises that one non-seeded request; the freeze commit
  follows its output.
- **Ruling (2026-12-24), the forecaster:** "keep claude-opus-5-5 as the forecaster", typed to the
  session that owns pull request #60. This confirms F1 in his own words. It freezes nothing and
  starts no run.
- **Ruling (2026-12-24), the key on hold:** "put the key on hold for now", typed to the session
  handling the older open PRs. The scoped key is not created yet, so the transport check and the
  freeze wait until he brings it back. The rulings of 2026-12-18 stand; this only delays them.
- **Ruling (2026-12-27), the key off hold:** "The hold is over, the variable is PREFRONTAL_G2_KEY.",
  typed to the session that built plan 11. It ends the hold of 2026-12-24. The transport check
  first sent was refused because the account had no credit; after he answered "Credit added,
  resend", it completed on 2026-12-28. The counted run still waits for its separate go-ahead.
- **Ruling (2026-12-28), packs before the freeze:** asked "Should Codex build the 8 tasks before
  the freeze?", he answered "Build tasks first". Codex builds the packs privately, then the freeze
  is made; tasks are still admitted only after it. The approval of 2026-12-18 stands.
- **Ruling (2026-12-28), the spares:** asked "Freeze with one spare task instead of two?", he answered
  "One spare is fine". `g2-s1` is the only spare. `g2-s2` is dropped: Codex's provider stopped the
  build partway, and most of its existing tests skip or cannot run on the harness's Windows machine.
- **Ruling (2026-12-28), the instrument run:** asked "Start the practice run on the four old tasks
  (T1 to T4)?", he answered "Start practice run". This starts the instrument run only; the counted
  run still needs its own go-ahead.
- **Ruling (2026-12-28), the counted run:** after the freeze merged and before the instrument run's
  results, he wrote "Go ahead on the counted run". This is the separate go-ahead of 2026-12-18. It
  does not replace his review of the packs, which the registration requires first.
- **Ruling (2026-12-28), the amendment:** asked "Allow the one repair, so accept/reject answers with
  an explanation first are read?", he chose "Repair accept/reject answers only", not "Repair
  forecasts too" or "No repair".
- **Ruling (2026-12-28), the packs:** after the amendment merged, asked to review the eight wrong
  patches and give his go-ahead again, he wrote "I reviewed the eight wrong patches. All eight are
  fine" and "Go ahead". The size table was on the page he reviewed; his message does not mention it.
- **Ruling (2026-12-28), publication:** after the scores were known, asked "Publish the eight task
  packs in the public Prefrontal repository?", he chose "Publish all eight", not "Keep them private".
  The option said that First Passage code and a list of its private file names go public here and
  can't be fully withdrawn.

## 3. Record: put the design, the goals and the rulings in the repository

- **Decides:** nothing; it stops sessions working from stale context.
- **Why now:** on 2026-11-18 a session built `task/t2` from a superseded table, because the
  ruling lived only in one session (ledger seq 25). The spec says Attention enters "when lost
  context is shown to cause failures or rework". That has now happened once.
- **Done when, in one reviewed PR:**
  - `README.md` and the spec describe Prefrontal, Worldview and Calibration, and record Mirror's
    and exp0's retirement;
  - one goals file and one rulings log exist that every session reads first.
- **Order:** alongside T2, not after T4.

## 4. Pilot: build the acceptance layer, reusing what the experiment proved

- The [change-owner reassessment handoff](pilot/change-owner-reassessment-handoff.md)
  covers the comparisons with ordinary review and why Go reflection remains a candidate.
- **Decides:** which parts of the experiment harness graduate into `reflection/` and
  `judgment/`, and which are rewritten.
- **Done when:** the pilot is registered after plan 7's cases pass (as
  [docs/plans/](plans/README.md) says), and its task set includes at least one codebase that is
  not First Passage. That second codebase is the first real test of "beyond trading".
- **Ruling (2026-11-21):** "pilot planning runs alongside goal 1, build waits". Planning work
  (plans, specs, setup and identity tests) goes on while goal 1 runs; building the pilot waits
  on goal 1's report.
- **Ruling (2026-11-22):** "Goal 7's results feed the Prefrontal + Worldview scope before Goal
  4's build starts (Goal 4's build waits on both Goal 1's report and Goal 7)". Building the
  pilot waits on goal 7's results as well as goal 1's report.
- **Ruling (2026-11-22), the stale-context slice:** after reviewing Gemini's proposal for what
  Prefrontal should build, Joshua answered a list of what building the stale-context part first
  would need from him: "Lift "wait for the pilot" on Worldview wiring", "Lift Attention's
  deferral", "it count's as goal 4's build" and "wait for P4". The slice does two things, both
  from a record of which premises (Worldview beliefs) each run was shown: at run setup it flags
  any premise the operator has superseded, and when he supersedes one it lists the runs and
  accepted outputs that relied on it. It catches only reliance that was recorded. It counts as
  goal 4's build, so it waits on goal 1's report and on goal 7 as the rest of the build does,
  and he chose to wait for P4's results (the stale-premise probe) in particular. This ruling does
  not change goal 4's done check.
- **Ruling (2026-12-07), rulings on holds:** "accept all three recommendations", on the three
  decisions of [the Control and Worldview proposal](plans/proposal-control-worldview-seam.md),
  after Codex's answer. For this goal, decision 2: the pilot records the operator's ruling on a
  hold (a gate stopping work: an audit exclusion, a "needs review", a refused scope) as its own
  entry, naming the attempt, the gate, the rule that matched and his verdict, wrong hold or right
  catch. It is part of goal 4's build and waits with it. No Consolidation pattern is built on
  these rulings. One comes back only as a trial registered before any pilot episode it would
  read. Where the entry is kept is not decided. This ruling does not change goal 4's done check.
  Decision 1 is in the [spec](spec/Prefrontal.md) and decision 3 in
  [plan 8](plans/08-pilot-protocol.md).
- **Ruling (2026-12-12), market research:** "Accept combined", on the combined proposal in
  [experiments/user-search/MARKET-RESEARCH.md](../experiments/user-search/MARKET-RESEARCH.md).
  For this goal: the build is only the stale-context slice ruled on 2026-11-22, with recorded
  links from tasks and acceptance examples to decisions, and frozen examples re-run on the exact
  commit when a decision is superseded; no model judges conflicts. It adds no approval per task.
  Before the slice is built, TestKit and Proof Loop are tried on one handoff in a scratch
  repository, and integrated instead if either covers it. The rest of the pilot (web interface,
  hosted trusted runner, hidden-ref snapshots, milestone chains) is deferred. The build still
  waits on goal 7. This ruling does not change goal 4's done check, which needs deferred parts,
  so goal 4 cannot close until Joshua brings them back or amends the check.
- **Ruling (2026-12-13), First Passage suspended:** "Park First Passage-dependent pilot tasks
  and configuration. Prefer independent codebases for future validation." So plan 8's option
  sets A and B (a First Passage subsystem and its tasks) are parked, and no pilot task or
  configuration is set up on First Passage. "Goal 4 remains limited to the stale-context slice,
  subject to Goal 7 and the TestKit/Proof Loop evaluation." This ruling does not change goal 4's
  done check.
- **Ruling (2026-12-16), the TestKit and Proof Loop trial starts:** asked "Should I start the
  TestKit/Proof Loop trial and P4/P5, with Qodo recorded as a paid-tier limit?", Joshua answered
  "Yes, start both", and, asked to clone both tools into a scratch folder, "Yes, clone both".
  The trial ran in local scratch repositories outside `prefrontal`. Neither tool covers the
  slice, so it is not integrated instead; results in
  [experiments/stale-context-trial/RESULTS.md](../experiments/stale-context-trial/RESULTS.md).
  This ruling does not change goal 4's done check.
- **Ruling (2026-12-18), the slice build starts:** in a local Claude session that coordinates
  goal 4 with goals 2 and 3, Joshua wrote "dispatch a separate session to start goal 4's slice
  build". Asked whether the build should go ahead before goal 7's results pull request (#49)
  merges, with P4's data in, he picked "Yes, start now (Recommended)" from options that session
  offered. So the slice's build starts on P4's result, without waiting for goal 7 to close; the
  rest of goal 4's rulings stand. The same session then asked where the slice keeps its records
  (beliefs, which runs relied on which premises, links from examples to decisions, and his
  rulings on holds), and he picked ".prefrontal/ledger.jsonl (Recommended)": one append-only,
  hash-chained ledger per target repository, in the minimum experiment's format, with a `.head`
  anchor file, which Worldview reads unchanged. That answers where decision 2's hold entries are
  kept (ruling of 2026-12-07). Changes there fire security rule A5. Asked whether Proof Loop's
  model-based verifier should run as a second line of checking in the slice, he picked "No
  (Recommended)", under the ruling of 2026-12-12 that no model judges conflicts. The build plan
  is [plan 10](plans/10-stale-context-slice.md). None of this changes goal 4's done check.
- **Ruling (2026-12-18), his rulings on holds:** in the same coordinating local Claude session,
  asked what a recorded ruling on a hold should name, he picked "Any hold (Recommended)" from
  the options that session offered: the attempt, the gate and the rule as text, so it covers
  audit exclusions, needs-review, refused scope and the slice's own receipts; the verdict is
  `wrong_hold` or `right_catch`; his words are required, and it is recorded as his. Asked what
  recording it should change, he picked "Record only (Recommended)": nothing changes, a held run
  is released only mechanically (set up again on the successor premise, or a passing re-run), and
  no pattern is learned from his rulings, as decision 2 of 2026-12-07 says. Built as plan 10's
  PR E. This does not change goal 4's done check.
- **Ruling (2026-12-23), the slice in agent sessions:** in a local Claude session, after Codex's
  review of [plan 11](plans/11-slice-in-sessions.md), Joshua was asked "Do you approve building
  stage 1 with the plan's three recommendations?" and answered "Approve stage 1". So plan 11's PRs
  11A, 11C, 11D and 11E are built before the trial on an independent codebase: an installable
  `prefrontal` command and Claude Code hooks that show the standing decisions at session start and
  check a `git push`. The three recommendations he accepted: (1) the trial uses one checkout in
  sequence, so it says nothing about parallel worktrees; (2) a run is held only for the decisions
  the agent names, with everything it was shown also recorded, which narrows the 2026-11-22 wording
  ("shown"); (3) after a decision ends, a new setup alone no longer releases earlier work on the
  branch: every example linked to the successor must pass on the commit, and only where there is
  none may the agent record a reassessment with its reason. The third amends the 2026-12-18 ruling
  on holds, that a held run is released only mechanically. Stage 2 (shared ledger, Codex hooks,
  mid-session warnings), the trial and any spending are not authorized. This does not change goal
  4's done check.
- **Ruling (2026-12-26), the trial's codebase:** in a local Claude session, after
  [a shortlist of public codebases](../experiments/stale-context-trial/CANDIDATES.md), Joshua was asked
  "Use ai-agents, replayed at March 2026, as the trial codebase?" and answered "Use ai-agents". This
  settles the codebase only. The session had told him that the trial's rules and budget would still
  need his approval before anything runs. The rules are drafted in
  [experiments/ai-agents-replay/REGISTRATION.md](../experiments/ai-agents-replay/REGISTRATION.md),
  which corrects the shortlist's starting commit. This does not change goal 4's done check.
- **Ruling (2026-12-26), stage 1 of the trial:** in the same session, asked "Approve the stage 1
  registration in PR #114, with its $50 limit?", Joshua answered "Approve stage 1". So up to 10
  sessions without Prefrontal may run under that registration, and the project's code may run in
  isolated copies on his PC. The sandbox had no PowerShell, which could have pushed agents towards
  Python. Asked "Add the tools rule to stage 1 and download the project copy and tools?", he answered
  "Yes", before the registration was merged. The comparison with Prefrontal still needs its own registration and his
  approval. This does not change goal 4's done check.
- **Ruling (2026-12-27), the ai-agents case stops:** stage 1 ran and 4 of 4 sessions followed the old
  rule, the registered line for drafting the comparison. All four also said they knew the newer rule, so
  the session recommended stopping instead: the case does not test agents that miss a changed decision.
  Asked "Stop using the ai-agents case?", Joshua answered "Yes, stop it". So no comparison is drafted or
  run on this case, and nothing more is spent on it. The trial on an independent codebase needs a
  different case, which he has not chosen. The result is in
  [experiments/ai-agents-replay/RESULTS.md](../experiments/ai-agents-replay/RESULTS.md). This does not
  change goal 4's done check.
- **Ruling (2026-12-28), a compatibility trial on structlog:** in a Claude project thread, asked "Approve the
  structlog trial with its $20 limit?", Joshua chose "Approve, fix the defect first", the recommended
  option. So a false pass in `prefrontal rerun` is fixed in its own pull request, and then the nine
  checks in [experiments/public-compat/REGISTRATION.md](../experiments/public-compat/REGISTRATION.md) may
  run, with structlog's code only in isolated copies on his PC. The trial finds what breaks on a real
  public project. It does not test whether Prefrontal helps, so it is not the trial on an independent
  codebase, which still needs a case. This does not change goal 4's done check.
- **Second ruling on structlog (2026-12-28), an amendment after check 7:** in the same thread, asked "Fix the
  trial's example rule and rerun the live checks?", Joshua chose "Fix the example and rerun (7, 8, 9)", the
  recommended option. The planted old rule contradicted structlog's own files, so session 7 stopped to ask.
  The old rule becomes Python 3.10 and newer and the new one 3.11 and newer. The live checks run once more
  under the same $20 limit, and the first check 7 stays in the report.
  Results: all nine checks as expected after that amendment, for this project only, with one weakness found
  ([experiments/public-compat/RESULTS.md](../experiments/public-compat/RESULTS.md)).
- **Third ruling on structlog (2026-12-28), the hold message:** in the same thread, asked "Should Prefrontal's
  hold message also name the outdated work?", Joshua chose "Yes, draft the change and a test", the recommended
  option. The draft is [experiments/hold-message/REGISTRATION.md](../experiments/hold-message/REGISTRATION.md).
  Asked "Approve the hold message test with its $12 limit?", he then chose "Approve as drafted", also the
  recommended option. The message is adopted only if the test passes. This does not change goal 4's done check.
  On 2026-12-29 the key's API account ran out of credit after 25 of 38 sessions, and the retries were used up.
  Asked "Finish the last 13 sessions by amending the retry rule?", he chose "Amend and finish (add credit)", the
  recommended option: sessions stopped by an empty balance use no retry. Nobody had read the scores.
  Result on 2026-12-29: the new message got the outdated work fixed in 16 of 16 sessions, today's in 0 of 16, with
  no needless change in 6. Codex reread the records without our scores and agreed on every session. The message is adopted.
- **Fourth ruling on structlog (2026-12-29), the gap that test showed:** in the same thread, asked "Do you want me
  to fix the gap the test showed next?", Joshua answered "Yes, fix the gap, and get codex to review the fix". All 16
  agents that fixed outdated work had recorded that they relied on no decision and could not correct it. A run
  recorded with `no-premise` can now be corrected with `setup`. This does not change goal 4's done check.
- **Fifth ruling on structlog (2026-12-29), adding decisions:** in the same project, asked whether agents should be
  let "add decisions but never remove one", Joshua answered "make that change, codex doesn't need to review it".
  A run could be set up only once, a rule from when `setup` recorded what a run was shown before it started. A
  later `setup` now adds to the run's decisions. The review waiver covers that change only.
- **Control repairs (2026-12-29).** In the Codex assessment of acceptance and verification
  completeness, the two implementation recommendations were to keep Git branch identity stable
  across same-named tags, including safeguards for older records, and to check promised report
  content against the evidence, starting with the missing descriptive Calibration comparisons.
  Joshua answered, "I approve both IMPLEMENT recommendations. Proceed with separate PRs, regression
  tests and independent Codex review for each. Preserve the frozen experiments and leave the
  merges to me." Both goals' existing acceptance criteria stand.
- **First step, after goal 1's report:** Joshua decides the open questions that block plan 1.
- **If plan 7's cases cannot be made to pass:** stop and report before registering anything.

## 5. Use: Joshua as first user, and a search for outside users in parallel

- **What the evidence says so far.** The stack's catches this week were process catches:
  - a rule changed after a test started;
  - a reference that passed every check and was still wrong;
  - a tree built from stale context.

  Plain review by a second agent already catches wrong code (Codex: 4 of 4). So the value shown
  so far is in keeping a multi-agent process honest for its operator.
- **Self-use test:** the pilot build (goal 4) runs under Prefrontal's own receipts. Count what it
  catches that review alone missed. Record correct dispositions, rework, delayed actions,
  missed escalations and unnecessary interruptions for each handoff.
- **Ruling (2026-12-17).** "Yes, drop both, and use the harm check" (pilot and T2 ruling
  above). For self-use this removes only the comparison with Joshua's attention minutes.
- **Done when (self-use):** that count exists for at least three pilot handoffs, and Joshua
  rules on whether it is worth having.
- **In parallel, a search for users** (seq 31). It looks for people who would use Prefrontal,
  not people who would pay for it.
  - It starts from what the stack has actually caught: process failures in multi-agent work,
    such as a rule changed after a test started, a check that passed on a wrong answer, or work
    built from stale context.
  - It looks for operators who run several agents and already lose time to those failures.
  - Twelve buyer candidates failed on demand. This search asks a different question: would
    someone run it on their own work?
  - **Ruling (2026-11-24):** "Accept combined", on the combined proposal for the search's plan
    ([experiments/user-search/PLAN.md](../experiments/user-search/PLAN.md), decisions J1–J8).
    What an outside user runs is the process kit: one named, reviewed version of the practice
    that made the catches (rulings read first, frozen registrations, review by another agent by
    another route), with the guard hooks optional. The pilot comes later. Joshua does every
    outward step.
  - **Ruling (2026-12-12):** "Accept combined", on the combined market-research proposal
    ([experiments/user-search/MARKET-RESEARCH.md](../experiments/user-search/MARKET-RESEARCH.md)).
    Prefrontal stays a personal operating system first, published as the free kit, and becomes
    a standalone product only if a test shows repeat use. Test A recruits two groups: developers
    running several agents on one codebase, and non-programmers running CLI coding agents on a
    repository they control (J4 amended in the plan). Test B, a mock approval screen for
    app-builder founders, is cheap discovery with no software built. This ruling does not
    change the done check below.
  - **Done when:** at least one outside user has run a named, reviewed version of the process
    kit on their own work, through at least one real handoff, and reported what it caught (zero
    catches included) and what it cost them; or the search is closed with what it found. The
    first report meets the minimum: it shows use of that version, not demand.

## 6. Performance pipeline: plan a second open-source performance run

- **Ruling (2026-11-19):** "we can add it to the goals, it will come after the others, so it will stay in plan phase for now".
- **Background:** the first run, on pypa/packaging, was a test of the agentic performance
  pipeline. It ended "instruction-count win, wall-clock unconfirmed"
  ([experiments/packaging-perf/RESULTS.md](../experiments/packaging-perf/RESULTS.md)).
- **Order:** after goals 1–5. Until then it stays in plan phase.
- **Decides:** not set. Joshua rules on it with the plan.
- **Done when:** not set. Joshua rules on it with the plan.
- **If it fails:** not set. Joshua rules on it with the plan.

## 7. Boundary evaluation: Nool and Qodo

- **Ruling (2026-11-22):** "Add Goal 7 (Boundary evaluation: Nool and Qodo) running alongside
  Goal 1 and pilot planning. We will test Nool and Qodo on real code using two stripped private
  orphan snapshots of First Passage (`cb9962b8`), never on `first-passage` or `prefrontal`, to
  define the empirical boundaries of what Prefrontal should and should not build. Done when all
  five probes (P1–P5) are run on both tools with timed operator minutes, recorded in
  `experiments/boundary-eval/RESULTS.md`, and torn down cleanly. If a tool gates a tested feature
  behind a paid tier or blocks setup, record that limit explicitly and continue the remaining
  probes rather than guessing."
- **Decides:** what Prefrontal, with Worldview, should build and what it should adopt or leave
  to existing tools, before goal 4's build starts. Each capability the probes test goes into one
  of three buckets, by the rule fixed in the plan:
  - solved well enough: adopt or integrate, do not rebuild;
  - partly solved, or solved under the wrong trust model: Prefrontal layer 1 territory;
  - unaddressed: the space Prefrontal and Worldview hold.
- **Where it runs:** two private repositories, `Joshua-Asante/eval-nool` and
  `Joshua-Asante/eval-qodo`, each holding one orphan commit of First Passage at `cb9962b8`,
  worked on locally under `C:\tmp\boundary-eval\`. Stripped from both: `.claude/settings.json`,
  `docs/framework/order-state.json` and every workflow except `tests.yml` (`pylint.yml` stays
  only if it runs cleanly); and, by his ruling on the plan's decisions, `AGENTS.md`,
  `.claude/**`, `.agents/**`, `.github/CODEOWNERS` and `scripts/githooks/**`. No Nool or Qodo
  install, hook or app goes into `prefrontal`, `first-passage`, `prefrontal-sandbox` or
  `prefrontal-controller`, except the Qodo App on `prefrontal` (ruling of 2026-12-07, below).
- **Done when:**
  - all five probes, registered in
    [experiments/boundary-eval/PLAN.md](../experiments/boundary-eval/PLAN.md) and frozen before
    any of them runs, have run on both tools, with Joshua's minutes timed from start and end
    times on each probe. A case recorded as NOT RUN leaves the goal open; a paid-tier gate or a
    blocked setup is recorded as a limit, as below;
  - the results are in `experiments/boundary-eval/RESULTS.md`, each resting on the commands,
    output or pull request it cites;
  - teardown is clean by the plan's teardown check: no difference left by Nool or Qodo in the
    snapshotted global locations (`~/.claude`, `~/.codex`, `~/.gitconfig`, `~/AppData`), the
    CLIs uninstalled, nothing of theirs in the four repositories above (the Qodo App on
    `prefrontal` excepted), `C:\tmp\boundary-eval\` removed, the Qodo App removed from the
    evaluation repositories, and every evaluation repository deleted or archived as Joshua rules.
- **Ruling (2026-12-07), Qodo on `prefrontal`:** after asking for pull request #81 to be merged,
  Joshua wrote "I just realized we haven't had qodo running on our PRs, and it has proven to be a top notch reviewer". Asked "Amend goal 7 to allow the Qodo App on prefrontal as an advisory reviewer, now rather than after goal 7 finishes?", he answered "yes, amend goal 7 now". So the Qodo App may be installed on
  `prefrontal`, where it is an advisory reviewer like CodeRabbit, Greptile and Trustabl
  (AGENTS.md). Joshua installs it. Nothing else of Nool's or Qodo's goes into the four
  repositories. The plan records this as Amendment 3, post-data, after probes P1 to P3 had run;
  it changes no probe or scoring rule. The done check above is amended to match.
- **Ruling (2026-12-07), Qodo not installed on `prefrontal`:** a local Claude session found
  Qodo's evaluation installation gone, so the App needed a new install, with a paid plan.
  Joshua declined: "Qodo is wanting 30 a month for about 19 reviews a month. I'll pass". So the Qodo App
  stays off `prefrontal`. The App had been installed meanwhile (installation 190262209, on all
  repositories, between about 00:06Z and 00:17Z on 2026-12-08), and posted only a notice that
  its trial had ended, on pull request #85. Asked "Should I uninstall Qodo Code Review from your
  GitHub account?", Joshua answered "Yes, uninstall" and removed it; a read of GitHub's installed
  apps at 00:27:20Z no longer listed it. Amendment 3 still allows it but is not used. For the results, the
  install date that Amendment 3 asks for reads "not installed", and Qodo's later cases ran on an
  account that reviewed no `prefrontal` pull request. At teardown, Amendment 1's R4 applies as
  first written: Qodo's trial is cancelled and the account removed.
- **Ruling (2026-12-13), First Passage on hold:** goal 7's probes run on snapshots of First
  Passage. Asked what the hold means for goal 7, Joshua chose "Goal 7 continues", whose
  description read: the hold covers new work on First Passage itself; goal 7's probes on the
  existing snapshots carry on. So goal 7 goes on as planned, and goal 4's build still waits on
  it.
- **Ruling (2026-12-16), P4 and P5 start:** "Yes, start both", answering whether to start the
  TestKit/Proof Loop trial and P4/P5 "with Qodo recorded as a paid-tier limit". So P4 and P5 run
  on Nool, and Qodo's side of both is recorded as GATED: its trial ended and Joshua declined the
  paid plan on 2026-12-07 (ruling above).
- **Ruling (2026-12-16), operator minutes from P4 on:** after "start P4", Joshua wrote "this
  doesn't seem to be the best way to track minutes, my attention is only needed to approve next
  steps, not for the agent work", then "amend the minutes rule from P4 on. assume that all I need
  to do is approve commands with a click" and "so any command that needs my approval is roughly
  30 seconds for me to open, read it and approve". Operator minutes from P4 on are 0.5 minutes per
  approval or step he takes; P4 is also reported by the frozen wall-clock rule. The plan records
  this as Amendment 4. The done check's "timed operator minutes" are counted this way from P4 on.
- **If a tool is limited or blocked:** a tested feature behind a paid tier, or a setup that
  fails, is recorded as that limit, with where it showed and the output, and the remaining
  probes go on. No result is guessed for a feature that was not run.
- **Order:** alongside goal 1 and goal 4's planning. Its results feed the Prefrontal and
  Worldview scope before goal 4's build starts. Joshua confirmed this on 2026-11-22: "Goal 7's
  results feed the Prefrontal + Worldview scope before Goal 4's build starts (Goal 4's build
  waits on both Goal 1's report and Goal 7)".
- **Operator acts:** Joshua creates and disposes of the repositories, signs in to Nool and
  Qodo, installs, suspends and removes the Qodo GitHub App, and sets Qodo's auto-approval
  workflows, its rules and any repository setting, including the rulesets. Claude pushes,
  merges and runs authenticated tool commands in the scratch repositories only with an
  eval-only scoped token, if one exists; otherwise Joshua runs those steps, timed as operating
  minutes (the plan's decision O6). Claude builds the snapshots, runs the rest of the probes and
  drafts the results.

## 8. Advance checks: a ten-bug trial

- **Ruling (2026-12-16):** "Approve the 10-bug trial and put DataDecide on hold" and "It's hard to
  gauge at this point, I would say $100 budget is reasonable". The local Claude session had asked
  him to approve the trial only, with a new goal recorded for it. It told him that it reads the
  $100 as the limit for the whole experiment, trial included, unless he raises it.
- **Decides:** whether a fair test of checks written in advance against ordinary agent review can
  be run at all: enough suitable bugs, isolated sessions, usable verdicts, fair labels and a known
  cost. It does not decide whether such checks work.
- **Done when:** the trial registered in
  [experiments/advance-checks/TRIAL.md](../experiments/advance-checks/TRIAL.md) has run or
  stopped, and a report gives each of its five checks with the evidence behind it.
- **If it fails:** stop and report. A main run needs its own rules, limit and ruling whether the
  trial passes or not.
- **Order:** runs alongside goals 2 and 7. It is not goal 4's build, and changes nothing about it.
- **Where it runs (2026-12-16):** "Keep both local; add Azure to the goal 8 main-run options".
  Asked whether runs should move from the PC's WSL VM to Azure compute, he kept this trial on
  his PC, in WSL as the harness has it, and goal 7's Nool there too, under its Amendment 2. An
  Azure VM is one option for where a main run would run, weighed when its rules are drafted. It
  authorises no Azure spending or setup. Open before he picks it: who sets up the VM and its
  scoped credential (his acts), whether its cost counts against the main run's limit, how the
  blinding WSL gives this trial is kept (Codex's sandbox accounts cannot open the private
  folder), and whether the VM allows the user namespaces `box.sh` needs.
- **Ruling (2026-12-17): stopped after the trial.** "We can stop here", in answer to a choice between
  stopping, a new limit for a main run and a smaller redesigned test. There is no main run. He
  also wrote: "we are no longer logging operator time, I decided that improved decision quality and
  execution are the priorities, not operator time." So the trial's missing record of his time is
  left as it is. The results are in
  [experiments/advance-checks/RESULTS.md](../experiments/advance-checks/RESULTS.md).
- **DataDecide:** the plan for a decision experiment engine is on hold and not ruled on. Joshua
  merged the plan document (PR #91, `17fc608`) on 2026-12-16; it authorises, builds and starts
  nothing.

## Not goals

- **Exp0:** abandoned.
- **Mirror:** retired into Prefrontal.
- **Gate Canary as a product:** closed by its registered outcome
  ([experiments/gate-canary/RESULTS.md](../experiments/gate-canary/RESULTS.md)).
- **First Passage trading work as the objective:** superseded.
- **First Passage:** on hold (rulings of 2026-12-13). New development, trading research,
  deployments and live integrations are suspended; its historical evidence and experimental
  fixtures are kept, goal 7's probes on its snapshots continue, and T1–T4 stay for goal 2.
