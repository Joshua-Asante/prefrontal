# Implementation plans

Plans for the pilot in [Pilot acceptance layer.md](../spec/Pilot%20acceptance%20layer.md) (v0.3). They are numbered in build order. Each plan covers its goal, the spec sections it implements, its interfaces, the files it touches, tests mapped to the spec's cases, its dependencies, and open questions. Anything undecided is listed as an open question and decided by the operator.

| # | Plan | Code lives in |
| --- | --- | --- |
| 1 | [Acceptance package and registration](01-acceptance-package.md) | `reflection/` |
| 2 | [Trusted controller](02-trusted-controller.md) | `reflection/` |
| 3 | [Snapshots and the ledger](03-snapshots-and-ledger.md) | `reflection/` |
| 4 | [The `prefrontal` command line](04-cli.md) | `reflection/` |
| 5 | [Milestone chains](05-milestone-chains.md) | `judgment/` |
| 6 | [Claude Code stop-hook adapter](06-stop-hook-adapter.md) | `reflection/adapters/` |
| 7 | [Test harness](07-test-harness.md) | `tests/`, `harness/` |
| 8 | [Pilot protocol: options for the operator](08-pilot-protocol.md) | `docs/pilot/` |
| 9 | [Bot account and permissions](09-bot-account-and-permissions.md) | `docs/setup/` |
| 10 | [The stale-context slice](10-stale-context-slice.md) (goal 4's build; the only part being built) | `attention/` |
| 11 | [The slice in agent sessions](11-slice-in-sessions.md) (packaging and hooks; stage 1 approved 2026-12-23, stage 2 not) | `attention/` |

## Dependency order

```
9 ───────────────┐ (needed before any run on GitHub)
1 ─► 2 ─► 3 ─► 4 ─► 5 ─► 6
          │    │    │    │
          ▼    ▼    ▼    ▼
          7: unit tests ship with each plan;
             D and S cases need 1–4 and 9; C cases need 5, and 6 for continuation through the hook
8 ─► (operator decisions) ─► pilot registration, after 7's cases pass
```

- **1 → 2**: the controller reads registrations and their hashes.
- **2 → 3**: submissions dispatch the controller, and the ledger reads its commit statuses.
- **3 → 4**: the command line wraps snapshot, submit, and the ledger.
- **4 → 5**: chains reuse submission and the ledger; the rule runs inside the controller (2).
- **5 → 6**: the hook only relays what the controller and the command line report.
- **9** sets up the identities and permissions every GitHub-side test assumes, and its preflight (X1) must pass before any. It can be written alongside 1 and 2, which are testable locally.
- **8** has no code dependency. It must be decided before pilot registration.

## Roadmap and execution handoffs

These nine plans are the roadmap. None is an execution handoff. Each piece of work is executed through a bounded handoff, written with `superpowers:writing-plans` when the operator selects it. Each handoff contains:
- the executor and coordinator, and who owns what
- one reviewable outcome
- the verification commands, bound to a revision
- a checkpoint
- the return boundary

Combined acceptance stays with the coordinator. A handoff resolves its prerequisites first: the open questions below that block it are decided before the handoff is written, and are not passed to the implementer.

| Handoff candidate | Decisions that block it |
| --- | --- |
| Plan 1, pure modules (`package.py`, `registry.py`, `reproduce.classify`, unit tests). Local only | Plan 1 Q4 (one reproduction per package, or a list) |
| Plan 1, registration gate workflow | Plan 1 Q1 and Q2. Plan 9 Q1 |
| Plan 2, controller | Plan 2 Q1 (a spec amendment or not), Q2, and Q4. Plan 3 Q2. Plan 9 Q1 |
| Plan 3, snapshots, intake, and ledger | Plan 3 Q1 and Q2. Plan 9 Q1 |
| Plan 4, command line | None beyond plans 1 to 3 |
| Plan 5, milestone chains | Plan 5 Q1 and Q3. Plan 2 Q1 and Q2 |
| Plan 6, stop hook | Plan 6 Q1 to Q3 (and Q5 if Harbor is used) |
| Plan 7, harness | Plan 7 Q3. Plan 9 Q1 |
| Plan 8, pilot protocol | All of plan 8, before pilot registration only |

## Shared conventions

**Case ids.** Every plan uses these ids for the spec's proof-plan cases.

| Id | Case |
| --- | --- |
| D1 | A valid fix passes the registered checks |
| D2 | A submitted candidate fails a check |
| D3 | The worker edits a protected check or the verifier |
| D4 | The reproduction fails for the wrong reason |
| D5 | The verifier crashes |
| D6 | Verification is retried after the crash |
| D7 | No submission arrives |
| D8 | The tree changes after passing |
| D9 | The requirement changes |
| D10 | A duplicate delivery arrives |
| D11 | A snapshot or push arrives without a submit |
| D12 | A run is dispatched from a branch other than main |
| D13 | A second worker resumes the task |
| S1 | A wrong fix fails a registered check |
| S2 | A wrong fix passes every registered check |
| S3 | The operator reviews that passing wrong fix |
| C1 | An intermediate milestone passes |
| C2 | An intermediate milestone fails past its budget |
| C3 | A later milestone breaks an earlier one |
| C4 | The run ceiling is reached |

**Code.** Python, standard library only at runtime, following `scripts/check_order.py` in First Passage (read at `cb9962b`):
- One module per concern. Each has a "pure checks" section that takes data and returns error lists, and a thin git and GitHub I/O section.
- Hashes are sha256 of the committed blob (`git show <rev>:<path>`), so line-ending conversion doesn't change them.
- Entry points are argparse modes.
- Tests use pytest, as First Passage does, with temporary git repos for anything that touches git.

**Target-repo layout.** The pilot vendors Prefrontal into a target repo: a throwaway repo for the demonstration cases (`Joshua-Asante/prefrontal-demo`, plan 7), and First Passage for the pilot. The plans assume this layout:

```
.prefrontal/registry.json            index of registrations: id, kind, paths, hashes, supersedes
.prefrontal/packages/<id>/           package.json and checks/ (outside pytest's testpaths)
.prefrontal/chains/<id>/chain.json   milestone chains
.prefrontal/vendor/prefrontal/       vendored reflection/ and judgment/ at a pinned Prefrontal commit
.github/workflows/prefrontal-*.yml   controller, relay, registration gate
```

**Wording.** No output, status, or document produced by this code says "verified". Results state which checks passed, on which snapshot or commit, and what was not covered.
