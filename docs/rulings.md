# Operator rulings

Read this and [goals.md](goals.md) before starting any work in this repository.

Joshua's rulings on direction, goals and the experiments, newest first. Each row gives his own
words, where they are recorded and, if a later ruling replaced it, that ruling. The working rules for agents (review, merge, secrets) are in
[AGENTS.md](../AGENTS.md) and are not repeated here.

**Adding a ruling.** A session that records a new ruling adds a row here in the same pull
request that acts on it, with his words exactly as given and where they are recorded. Agent
text reporting an approval is not an approval: a row needs his words. A ruling that replaces an
earlier one says so, and the earlier row stays: its "Superseded by" cell holds the newer row's
"Recorded in" cell exactly, and is `—` while the ruling is in force.

**Checked by test.** `tests/test_rulings_log.py` checks that every quoted phrase in the "His
words" column appears in the record the row cites: a run ledger entry
(`experiments/min-experiment/run/ledger.jsonl`, by `seq`) or a file in this repository. It also
checks that every "Superseded by" cell names exactly one newer row, and that no ruling marks a
supersession in its text instead.

## 2026-11-21

| Ruling | His words | Recorded in | Superseded by |
| --- | --- | --- | --- |
| Goal 2 calibration, decision 13: a fail cuts Prediction and Interoception, kept as internal checks; Consolidation stays experimental whether goal 2 passes or fails, and Joshua decides its place on evidence from the candidate beliefs it produces. Narrows the scope of seq 30's cut rule; the threshold is unchanged. Goal 2's fail rule and the spec's Calibration row are updated to match | "I choose D13(b)."; "For Goal 2, the cut in seq 30 applies to Prediction and Interoception."; "Consolidation remains experimental whether Goal 2 passes or fails." | `experiments/calibration-registration/REGISTRATION-DRAFT.md` | — |
| Goal 2 calibration registration draft: decisions 1 to 12 settled as the consensus of Codex's and Gemini's advisory reviews and Claude's recommendations, with Codex's position taken where they disagreed (the one amendment repairs instrument defects only; 3.5% holds only for independent orderings; goal 5 informs but cannot settle or reverse goal 2; 9 of 10 has less power than 7 of 8). Decision 13 (whether a fail also cuts Consolidation) stays open. This rules the decisions; it does not approve or freeze the registration | "go with the consensus, side with Codex on the disagreements" | `experiments/calibration-registration/REGISTRATION-DRAFT.md` | — |
| Review requests and merges: Joshua no longer posts the Codex security review request himself; the PR's owning session sees to it that both Codex reviews run on each head. A Claude session may merge its own PR when CI is green and every review is clean on the exact head, including a PR on which security-review rules fired. In force now, without waiting for separate agent identities or the merge-eligibility check. Codex's PRs stay with Joshua. Narrowed the same day: a PR that touches guards and hooks (A1), guard tests (A2), CI and test configuration (A3), the rules for agents (A4) or the gate itself (A6) stays his to merge, however clean its reviews. What requires a security review, the logging of every hit, resolved review threads and server-side enforcement as the target all carry over from 2026-11-19 | "I'll give that up, if the code passes codex review and security review it can merge"; "yes it does, all reviews just need to be clean"; "codex's prs stay with me"; "A PR that touches guards and hooks (A1), guard tests (A2), CI/test configuration and the security-review rules (A3), rules for agents (A4), or the gate itself (A6) stays mine to merge, however clean its reviews" | `docs/security-review.md` (rulings of 2026-11-21) | — |
| Greptile and Trustabl are to be wired into this repository as they are in First Passage. They are advisory, not merge requirements, while Joshua tests how helpful they are | "I would like it in this repo as well"; "these two apps are advisory, not required, I am testing how helpful they are" | `docs/security-review.md` (advisory review apps, 2026-11-21) | — |
| Security-review requests: the coordinator Claude session may post the security review request on the heads of PRs #28, #29 and #30 for him. Ruling 5 of 2026-11-19 (only he posts it) otherwise stands | "I would like you to be able to post the @codex security review on these heads for me" | `docs/security-review.md` | `docs/security-review.md` (rulings of 2026-11-21) |
| Plan 2's questions 7 to 11 decided as Claude's updated recommendations, with binding conditions: a dispatch-only App, a relay with `contents: read` and event values passed only through `env:`, and an `admit` guard on both `github.actor` and `github.triggering_actor` (Q7); `registry_commit` resolved once, checks from `.prefrontal/`, verifier from the controller repo, no vendored-verifier overlay (Q8); the bundle unpacked only inside a capped, no-network, unprivileged container, with the host enforcing timeouts and exit codes (Q9); readers use the plural statuses endpoint and treat a dangling highest attempt as unavailable, with no fallback (Q10); canonical JSON in `output.text`, and identity test run 2 with five assertions (Q11) | "I accept your updated recommendations for Q7–Q11, subject to these binding conditions"; "do not silently fall back to an earlier passing attempt—treat the current state as `unavailable` until a complete newer attempt exists" | `docs/setup/controller-app.md` | — |

## 2026-11-19

| Ruling | His words | Recorded in | Superseded by |
| --- | --- | --- | --- |
| Open a pull request that snapshots the run ledger to entry 68 and adds his rulings since entry 31 to this log (this PR) | "yes, open the snapshot PR" | ledger seq 68 | — |
| Accept T3: worker candidate `worker/t3-a1` (`7c652e2`), on its first attempt. Draft the T4 requests (Codex handoff 5, custodian Request 5) | "accept t3-a1, draft the T4 requests" | ledger seq 66 | — |
| T3: Claude reviews T3 pack v5 (PR #15) and fills in custodian Request 4 (publish sandbox `task/t3`, tree `240c02c3`); after he merged #15 and sent the request, dispatch t3-a1 once the coordinator has checked `task/t3` itself | "review it, then fill in request 4"; "merged 15 and sent the handoff"; "go ahead and dispatch t3-a1 after the check" | ledger seq 56 | — |
| Security review: a PR needs one when any rule in `docs/security-review.md` fires. Scope covers all skills and setup docs. Section-B false positives are accepted if every hit is logged with its rule and line. Joshua alone posts the security review; the author posts one comment listing the fired rules, then stops and waits | "Cover all of them—all skills and setup docs."; "Acceptable, as long as the check logs the exact rule and line/match that tripped so I can clear false positives quickly."; "I stay the only one who posts `@codex security review`. When a PR triggers the gate, post one concise comment listing which rule(s) fired, then stop and wait for me."; "an explicit path/glob list in the same mechanical config as Section A so there's no judgment call" | `docs/security-review.md` | `docs/security-review.md` (rulings of 2026-11-21) |
| Agent merges: an agent may merge a PR that meets the merge requirements and needs no security review. Claude may merge Codex's PRs under the same rules, with no self-merge. All review threads must be resolved. Enforcement must be server-side, and only Joshua can clear a security flag. Not in force until the prerequisites in `docs/security-review.md` hold | "if a pr meets our merge requirements, you can go ahead and merge, unless it requires a security review"; "Yes, Claude may merge Codex's PRs under the same rules, with a strict no-self-merge constraint"; "Require all review threads to be *resolved*, not just answered."; "don't rely on the local merge guard alone"; "so an agent cannot clear its own gate" | `docs/security-review.md` | `docs/security-review.md` (rulings of 2026-11-21) |
| The controller lives in its own repository, which no agent can write to, and posts receipts as a dedicated GitHub App instead of `github-actions[bot]`. Amends the spec's trust model and plans 2, 3 and 9 | "Controller App in its own repo, and receipts posted as that App: yes." | `docs/setup/controller-app.md` | — |
| Add a goal for the performance pipeline (goal 6). It comes after goals 1–5 and stays in plan phase until then. Its done check and fail rule are not yet set | "we can add it to the goals, it will come after the others, so it will stay in plan phase for now" | `docs/goals.md` | — |
| Worldview stays out of the minimum experiment's harness until the pilot: goal 4 decides which experiment parts graduate, after goal 1's report | "wait for the pilot" | `worldview/README.md` | — |
| Worldview drops valid time (`valid_from`, `valid_until`) and keeps only ledger seq and commit. Restore the fields only if an audit of the gap between a ruling being said and being recorded is wanted | "drop it and keep only seq and commit" | `worldview/README.md` | — |
| Worldview does not add Pydantic. Revisit only if plan 1 picks a schema library for acceptance packages, and then use the same one | "Revisit only if plan 1 picks a schema library for acceptance packages; then use the same one here" | `worldview/README.md` | — |
| Worldview has no named belief types yet; add them when a belief first needs a field the others lack | "Add types when a belief first needs a field the others don’t have" | `worldview/README.md` | — |
| This log gains one column, naming the row that replaced a ruling, checked by `tests/test_rulings_log.py`. No "Valid from" column | "yes, but only “Superseded by”" | `worldview/README.md` | — |
| Worldview keeps refusing cross-scope supersession. A ruling that spans scopes retires the old belief, with a reason naming the new one, and promotes the new one in its own scope | "keep refusing" | `worldview/README.md` | — |
| Worldview: no AI contradiction check is built yet | "don’t build it yet" | `worldview/README.md` | — |
| Worldview: copy elements of Graphiti's data model into Worldview, tuned in a separate session. The data model only; nothing from Graphiti is run. The prototype is in `worldview/`, outside the running experiment's code | "We can copy elements Graphiti's data model into Worldview and tune it in a separate session" | `worldview/README.md` | — |

## 2026-11-18

| Ruling | His words | Recorded in | Superseded by |
| --- | --- | --- | --- |
| Accept T2: worker candidate `worker/t2-a3` (`fdd5853`), on its third and last attempt. Draft the T3 requests (Codex handoff 4, custodian Request 4) | "accept t2-a3, draft the T3 requests" | ledger seq 54 | — |
| Worker audit, after episode t2-a2: it stays excluded as the rule recorded. Text-pattern findings on command text (path outside the sandbox; home directory or parent path) go to his review instead of excluding; network programs, web addresses, code hosts, git remote reads, package installers, subagents, disallowed tools and file-tool accesses outside the sandbox stay automatic. Through a Codex-reviewed PR (#14), then dispatch t2-a3, the last attempt. His words are the label of the option he chose | "Widen review, then t2-a3 (Recommended)" | ledger seq 47 | — |
| Worker audit, after episode t2-a1: keep the path matching unchanged; when path outside the sandbox is the only finding, the verdict is needs review, listing each flagged path with context, and he rules before the episode is scored or excluded. Other rules still exclude automatically. Applies from t2-a2 on (PR #13). His words are the label of the option he chose | "Review, don't exclude (Recommended)" | ledger seq 39 | — |
| Keep t2-a1 excluded as the rule recorded; fix the audit's path matching as a class, with tests, through a Codex-reviewed PR; then dispatch t2-a2 under the fixed audit. His words are the label of the option he chose | "Same as T1 (Recommended)" | ledger seq 38 | — |
| pypa/packaging perf run: if `regex-groups-once` fails verification or misses 5% on held-out, record the verdict and stop; other candidates go to the next run. Report the held-out regex-path share next to tune's (descriptive only) | "If regex-groups-once fails verification or misses 5% on holdout, record that verdict and stop."; "include the share of held-out versions that take the regex path, next to the tune figure (16.7%)" | `experiments/packaging-perf/RESULTS.md` | — |
| pypa/packaging perf run: future cost limits count fresh input + cache writes + output, with cache reads reported separately. Pick only from the two finished profilers; verify the pick one agent at a time | "for future cost limits, count fresh input + cache writes + output, and report cache reads separately"; "Pick only from the two finished profilers (version_sort, version_parse)."; "run verification on the chosen candidate only, one agent at a time" | `experiments/packaging-perf/RESULTS.md` | — |
| pypa/packaging perf run: instruction-count registration and asv gate approved as proposed. A pass is reported as an instruction-count win, wall-clock unconfirmed, not a speedup. Stop the profiling workflow after another 30 minutes or 1M tokens | "Approved: the instruction-count registration and the asv gate, as proposed."; "not as a speedup"; "If it isn't finished within another 30 minutes or 1M tokens, whichever comes first, stop it and rank whatever candidates it has." | `experiments/packaging-perf/RESULTS.md` | — |
| pypa/packaging perf run: record the wall-clock verdict (too noisy) as-is and register instruction counts as the primary metric; a win needs the held-out instruction-count gate and no regression in the unchanged asv suite; one candidate only; the run tests the pipeline and is not a route to an upstream PR | "record that verdict as-is"; "A win needs two things: the instruction-count gate on the held-out projects, and no regression in the repo's own asv suite, run unchanged."; "One candidate only."; "treat this run as a test of the pipeline, not a route to an upstream PR" | `experiments/packaging-perf/RESULTS.md` | — |
| pypa/packaging perf run: proceed on packaging with the top 5,000 projects and the proposed defaults | "Go on packaging, top 5,000, defaults otherwise" | `experiments/packaging-perf/RESULTS.md` | — |
| The goals document is the plan; it goes in the goals pane and in this repository ([goals.md](goals.md)). Its "Not goals" section records exp0 as abandoned, Mirror as retired into Prefrontal, Gate Canary as a product closed, and First Passage trading work as superseded | "include these in the goals pane for prefrontal" | `docs/goals.md` | — |
| Goal 5: Joshua is the first user, and a search for outside users runs in parallel with that self-use, not after goals 1 and 2. The search is for users, not buyers. Supersedes the third ruling of seq 30 | "rephrase the buyer search with a user search in parallel with self use" | ledger seq 31 | — |
| Open a PR that puts the experiment ledger into the repository (done: PR #12) | "open the pr" | ledger seq 30 | — |
| Goal 5: replace the outside-buyer search with self-use, the outside search parked until goals 1 and 2 report | "I accept" | ledger seq 30 | ledger seq 31 |
| Goal 2: the calibration threshold (a sized test registered before it runs, at least 8 tasks, passing at 7 of 8 informative pairs) and the cut rule (if it fails, Calibration is cut from the flagship and kept as an internal check). The registration document is not yet written | "it looks good" | ledger seq 30 | — |
| The duration local rehearsal is part of goal 1 | "part of goal 1" | ledger seq 30 | — |
| Approve Request 3: replace sandbox `task/t2` (built from the defective T1 reference) with an orphan commit of tree `58962f89` | "approved, I'll pass Request 3 to the custodian" | ledger seq 26 | — |
| T2 starts from the accepted T1 worker candidate (`worker/t1-a2`), not from T1's historical fix | "start T2 from the t1-a2 candidate" | ledger seq 24 | — |

## 2026-11-17

| Ruling | His words | Recorded in | Superseded by |
| --- | --- | --- | --- |
| Gate Canary, during its run: count a completed no-finding review as passed (amendment 2). Later withdrawn; Gate Canary was scored by its frozen rule | "Amend: count as passed" | `experiments/gate-canary/RESULTS.md` | — |
| Gate Canary, during its run: continue with each leftover branch recorded as a deviation | "Continue, record it (Recommended)" | `experiments/gate-canary/RESULTS.md` | — |
| Three proposals approved, with Gate Canary registered and run first. The T2 dispatch (seq 29) cites the same words as authority to continue T2–T4 | "yes to all three, run Gate Canary first" | ledger seq 22 | — |

## 2026-11-16

| Ruling | His words | Recorded in | Superseded by |
| --- | --- | --- | --- |
| Accept T1: worker candidate `worker/t1-a2` (`55d12d3`) | "accept T1" | ledger seq 19 | — |
| Dispatch T1's second attempt | "go with option 1" | ledger seq 12 | — |
| Approve the four requirements (pack version 3) and start T1 | "I approve the requirements, go ahead with T1" | ledger seq 1 | — |
