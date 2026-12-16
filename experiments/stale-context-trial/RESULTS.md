# TestKit and Proof Loop on one Prefrontal handoff (goal 4)

**Why it ran.** Joshua's ruling of 2026-12-12 ("Accept combined") accepted a proposal saying that before the
stale-context slice is built, "TestKit and Proof Loop are tried on one handoff in a scratch
repository, and integrated instead if either covers it" ([goals.md](../../docs/goals.md), goal 4).
He started this trial on 2026-12-16 ("Yes, start both"; downloads: "Yes, clone both").

**Result.** Neither tool covers the slice. TestKit's hash freeze covers part of one of its two
jobs. Proof Loop's mechanical gate covers none of it. Proof Loop's fresh verifier, a model,
caught the stale premise once, but the 2026-12-12 ruling excludes a model judging conflicts.

## What ran

- **Handoff replayed:** run ledger seq 25. `task/t2` was built from session B's draft of
  Request 2 after the operator's decision at seq 24 had superseded it. In the scratch repo, D24
  stands for seq 24's decision, `refs/check_order_t1_historical.py` for blob `b0c00d7` (the
  defective reference) and `refs/check_order_t1_a2.py` for blob `cd5f627`.
- **Where:** local git repositories under `C:\tmp\testkit-trial\`, with no remote. Their
  commits are saved here as `git format-patch` series:
  [testkit-repo/](testkit-repo/) (TestKit, S1 and S2, plus the trial plan),
  [proofloop-s1/](proofloop-s1/) and [proofloop-s2/](proofloop-s2/). `git init`, `git config core.autocrlf false`
  and `git am --keep-cr` on a series restore each repository's files byte for byte (checked
  for `testkit-repo/` with `diff -r` against the original; TestKit then re-evaluated both S2
  runs from the restored copy as `valid`, `stale ['req']`, matching E3). The commit ids cited
  below are the originals, which `git am` does not reproduce. [harness/](harness/) holds the scripts that wrote scope,
  observation and attempt files.
- **Tools,** run from their clones without installing either as a plugin:
  - TestKit, `winhok/testkit` at `87451363`: `skills/_test-run-shared/scripts/test_run.py`
    (`freeze`, `record`, `evaluate`, as `test-acceptance` directs), in `acceptance` mode;
  - Proof Loop, `LeoStehlik/proof-loop` at `5f37f420`: `bin/proof-loop init` and `check`, and
    its verifier brief given to a fresh Claude subagent that saw only the project copy, not the
    trial plan. Its full prompt is [harness/verifier-prompt.md](harness/verifier-prompt.md); it
    ran once.
- **Command output:** [gate-runs.txt](gate-runs.txt) holds every gate and evaluation this file
  reports: the command, the commit, its output and exit status, re-run by
  [harness/rerun_gates.sh](harness/rerun_gates.sh) on fresh clones of the original scratch
  repositories (15 runs, all matching the tables below). The Proof Loop gate also fails at
  `73367fa`, before any verifier pass, because the builder's verdict is not a `verify` phase:
  that is the gate working, not a finding.
- **Plan and predictions** were committed before any run (`f9410eb`, patch 0001 of
  `testkit-repo/`, `TRIAL.md`). Every TestKit outcome below matched its prediction. Proof Loop's S1 prediction ("mechanical
  gate passes") was wrong: the fresh verifier wrote FAIL, so the gate failed. E4 was added after
  the plan, and E1 was not run on Proof Loop.

## Outcomes

What the slice needs, and what each tool did:

| Need | TestKit | Proof Loop |
| --- | --- | --- |
| Flag at run setup a premise already superseded (S1) | No: `freeze` hashed the superseded draft, and `evaluate` gave `passed` (`eval-1.json`, written at the time against build `65e3096`) | Gate: no. Fresh verifier: yes, once (below) |
| List the runs that relied on a premise when it is superseded (S2) | Partly: a run is `stale` only if its frozen file changes. A new superseding record leaves it `passed` (E2). No index: each run is evaluated by hand | No: `check` gave `PROOF_LOOP_PASS` after E2, E3 and E4 |
| Flag per decision, not per file | No: an unrelated ruling in the same log file staled the run (E1), with the same output as a real supersession | No |
| Re-run frozen examples on the exact commit | No: the target build is a string the caller supplies, and nothing re-runs. S1 still evaluates `passed` at `7dc632d`, where the built file is already D24's: recorded evidence is trusted, the build is not looked at again | No |

S2's events (TestKit commits `9e9e553`, `bc8ef17`, `722e809`; E0 evaluated in `66e72de`, E1-E3
evaluations committed together in `462e297`; all re-run in [gate-runs.txt](gate-runs.txt)):

| Event | TestKit, decision in its own file | TestKit, decision in a rulings log | Proof Loop gate |
| --- | --- | --- | --- |
| E0, both runs accepted under D24 | passed | passed | PASS |
| E1, unrelated ruling D25 appended to the log | passed | stale `['req']` (false alarm) | not applicable |
| E2, D30 supersedes D24 as a new file and log row | passed (missed) | stale `['req']` | PASS |
| E3, D24's file edited to say it is superseded | stale `['req']` | stale `['req']` | PASS |
| E4, the frozen spec's AC1 rewritten after verify | not run | not run | PASS |

**S1 on Proof Loop.** The verifier failed AC1. It read `decisions/D24-operator.md` and
`decisions/rulings.md`, found that D24 superseded the draft the spec was frozen from, and wrote
`problems.md` (`ea6795e`, patch 0004 of `proofloop-s1/`). The gate then gave `PROOF_LOOP_FAIL` (exit 1),
checked by Claude, not taken from the report. Limits on this catch: one run; the repository had
eight project files (12 with Proof Loop's `.agent/` task files), with the decision beside the code; AC1 named REQ-T2-1, the id D24 revises. It is a
model's judgment on one run, so it is no mechanical check, and it is the route the 2026-12-12
ruling excludes ("no model judges conflicts").

## What this means for goal 4

- Neither tool is a drop-in for the slice, so the ruling's "integrate instead" does not apply.
- Worth reusing from TestKit (MIT): its frozen scope with a SHA-256 per source, and `evaluate`
  naming the stale source. The slice adds what it lacks: one record per decision, a
  `supersedes` link that stales dependants even when the old record is untouched, and an
  index from decisions to the runs that froze them.
- Proof Loop's fresh verifier is a check by a model, not one the slice can rely on. It may still
  be worth keeping as a second line, and that is Joshua's call.

## Not covered

- S1's run files were committed with S2's build (`7dc632d`), not on their own; `eval-1.json`
  records the evaluation made at the time.
- One handoff, one run per case, on small stand-ins for seq 25 (S1 on Proof Loop: eight project files), not on `prefrontal-sandbox`.
- TestKit's other skills (`testspec-update`, `defect-verification`) were not tried. Its TestSpec
  layer does compare revisions: in acceptance mode `freeze` rejects requirements or cases whose
  `source_revision` differs from the scope's, and `validate_context_chain.py` flags artifacts built
  on an older canonical revision. Both compare whole revisions of files the caller picks, so
  neither would flag S1's separate superseded draft. Its docs
  are mostly in Chinese; `test-acceptance/SKILL.md` and the execution contract were read in the
  original.
- The first TestKit clone pulled its demo videos (about 15 MB) against the plan, because Git
  Bash rewrote the sparse-checkout pattern. That clone was deleted and replaced with one whose working tree is
  2.2 MB (3.4 MB with `.git`) before anything ran.
