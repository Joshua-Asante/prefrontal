# Plan 1: proposed answers to the open questions that block it

Drafted by Claude (local session, goal 4) on 2026-11-25. Citations are to `main` at `8baab15`
unless another commit is named.

**Outcome.** Plan 1 Q1–Q4 were decided under the delegation of 2026-11-25
([operator-delegation.md](../operator-delegation.md), log row 2026-11-25 05:25), Claude and
Codex agreeing, with Codex's conditions applied below; not Joshua's words, so no rulings row.
Plans 1, 2 and 9 record them. **Waiting on Joshua:** plan 9 Q1 (I3 recommended; he creates the
App).

## The questions

[README.md](README.md) lines 50–51: Q4 blocks the pure modules; Q1, Q2 and plan 9 Q1 block the
registration gate. Q3 blocks neither.

| Question | Recommend | Why | Needs Joshua? |
| --- | --- | --- | --- |
| Plan 1 Q4: one reproduction or a list | **One `test_id`** | T1–T4 each registered one test; a list raises questions no task needs | No |
| Plan 1 Q1: who runs the registration gate | **(b) a controller mode** | Reuses the ruled guard, job split and container; (a) runs editable verifier code, (c) runs PR files under `pull_request_target` | No; applying it uses acts plan 9 lists |
| Plan 1 Q2: same environment for the base run | **Yes, the controller's** | Goal 1 ran receipts in two environments (L4) | No |
| Plan 9 Q1: worker identity | **I3, a GitHub App** | No org move; matches the controller App, which passed its identity test | **Yes**: he creates it; waiting |
| Plan 1 Q3: recording approval | **The review alone** | A login in the merge commit proves no more | No |

Goal 1's report adds no plan 1 question: S2 is the existing `known_omissions`. S4, operator
minutes per task (REPORT.md line 64), is not a plan 1 field; it is still to place, with the
pilot protocol (plan 8). S3, worker isolation (REPORT.md line 63), is a worker-environment requirement still to place (spec, Runner
and environment requirements; plan 9); plan 2's Q9 container isolates checks, not the worker.

<details><summary>Plan 1 Q4: one reproduction per package, or a list</summary>

**Options.** (a) One `test_id` per package, as plan 1's interface has it. (b) A list of
`test_id`s, each with its own `reason_prefix`.

**Recommend (a).** Revisit when a real pilot task needs a list. Two things stay apart: a test
that checks two refusals, as T2's does, and proof that both refusals fail on the base. The test
stops at its first failing assertion, so on the base it proves only that one. A task that needs
both proved needs two packages, or a list later.

**Why.** A list needs rules that one test does not: must every entry fail for its own reason,
or any? Does a partial proof count? Those are new open questions with no task asking for them.

**Evidence.**
- Each of T1–T4 registered exactly one test function: `pack/t1/registered_new_test.py` line 74,
  `t2` line 70, `t3` line 80, `t4` line 80 (all at `8baab15`). Each `package.json` names one
  `registered_new_test`.
- T2 checks two refusals in that one test (`pack/t2/registered_new_test.py` lines 83–85;
  `pack/t2/package.json`, `registered_new_test_changes`). On a base where the first fails, the
  second is never reached.
- Each task's three follow-ups (`pack/t*/followup_cases.py`) are held-out probes, not
  reproductions; plan 1 keeps them out of the package.
- Limit: these four tasks change one file in one repository (REPORT.md, L1), so this is
  evidence for First Passage bug fixes, not for the pilot's second codebase.
</details>

<details><summary>Plan 1 Q1: which code runs the registration gate</summary>

**Options** (plan 1, open question 1). (a) A `pull_request` workflow in the work repository,
running the PR's own copy of the verifier, relying on CODEOWNERS and the operator's review.
(b) A mode of the controller (plan 2). (c) `pull_request_target` in the work repository,
running `main`'s verifier with the package as data.

**Recommend (b)**, in the shape the 2026-11-19 and 2026-11-21 rulings give the controller:
- The relay on the work repository's `main` already runs on `pull_request_target`
  (plan 2 lines 29–30). For every pull request to `main` and every push to `main`, as plan 1
  requires of the gate (plan 1 line 68), it
  dispatches the controller's registration mode through the dispatch App, with the PR number
  and head SHA as inputs, passed through `env:` only. A required check must report on every
  PR, a code-only worker fix included, or that PR waits forever. Running on `push` adds an event
  to the relay; its `contents: read` and `env:` conditions apply unchanged.
- The registration mode runs in the controller repository under the same `admit` guard
  (`refs/heads/main`, `workflow_dispatch`, the actor allow-list). Verifier code comes from the
  controller repository at `github.sha`. `.prefrontal/` comes from the PR head as data.
- Every run checks hashes and transitions (`check_hashes`, `check_transition`). Only a PR that
  adds a registration also runs its reproduction; a PR that adds none takes that light path.
- The base-revision reproduction runs in a `verify`-style job: `permissions: {}`, no secret, in
  the capped, no-network container ruled for plan 2 Q9.
- `publish` posts the gate's result as the controller App, on the exact work-repository SHA it
  checked, and the work repository's ruleset requires that check from that App.

**Why.**
- Neither the guard nor the verifier sits anywhere the worker can write. No agent has access
  to the controller repository (ruling 2026-11-19, `docs/setup/controller-app.md`).
- (a) runs PR-editable verifier code. That is the defect plan 1 records Codex finding in the
  controller (plan 1, open question 1).
- (c) runs `main`'s workflow, but the gate's purpose is to execute the package's check files,
  which come from the PR. `pull_request_target` running PR-supplied code is the pattern this
  repository's own `pull_request_target` workflow was approved for avoiding: "with no head code
  executed" (rulings 2026-11-22, `docs/security-review.md` line 120).
- Both (a) and (c) need a verifier inside the work repository. Plan 2 Q8 removed the vendored
  verifier: "verifier from the controller repo" (rulings 2026-11-21).

**Cost.** The gate cannot run on GitHub until the controller can: after identity test run 2
and the dispatch App. Joshua dispatching by hand (plan 2 lines 48–49) covers demonstrations
only, and stands in for neither identity test run 2 nor plan 9's preflight (plan 2 lines 16–18).
The pure-module
handoff does not wait. Plan 2 Q6 becomes "decided by this", and plan 1's `Files` loses the
vendored `prefrontal-registration.yml` template.

**Needs Joshua?** Not for the choice. Requiring the gate check on `main` is already item 1 of
plan 9's settings checklist, an act of his.
</details>

<details><summary>Plan 1 Q2: environment for the base run</summary>

**Options.** (a) The base-revision reproduction runs in the same environment as candidate runs
in the controller. (b) It runs in an environment of its own.

**Recommend (a).** Whatever plan 2 Q4 names as the environment (locked dependencies or a
pinned image), the registration mode uses that same definition, and records its identity (the
lock-file hash or image digest) in the gate's result. A later candidate receipt whose
environment identity differs from the registration's says so. Whether a mismatch should also
make the outcome unavailable is left to plan 2 Q4.

**Why.** "Fails for the intended reason" and "passes on the candidate" only mean the same thing
if both ran in one environment. Under Q1 (b) this comes almost free: the gate reuses `verify`.

**Evidence.**
- Goal 1's receipts ran on cloud Linux with Python 3.13.18 for T1–T3 and on WSL with 3.12.3 for
  T4, accepted only as a limit (REPORT.md, L4).
- Plan 1's format test pins `AssertionError: ` as the JUnit message start "in the pinned pytest
  environment" (plan 1, Tests, the format row). An unpinned base run makes that pin meaningless.
- Windows checkouts changed bytes in goal 1 (REPORT.md, H12).
- The spec defines a result as one made "in a recorded environment" (spec line 17).
</details>

<details><summary>Plan 9 Q1: the worker's identity (needs Joshua)</summary>

**Options** (plan 9's identity table). I1, a machine user with a classic PAT, fails the
requirement and is listed only to say why. I2, a machine user with a fine-grained token. I3, a
GitHub App with short-lived installation tokens.

**Recommend I3.**

**Why.**
- I3 meets the requirement on Joshua's personal repositories. I2 likely needs First Passage and
  the throwaway repository moved into an organization, and the claim behind that is untested
  (plan 9, I2 row: "As I understand it").
- It is the identity kind already chosen twice: the controller App, created and passing its
  identity test run 1 on 2026-11-21 (`docs/setup/controller-app.md` lines 128–135), and the
  dispatch App ruled on 2026-11-21.
- An App cannot give Joshua's code-owner review, so S3 holds: his review is never a
  self-approval.

**Conditions to settle in `docs/setup/permissions.md`, not here.**
- The worker gets its key or minted tokens by reference only (AGENTS.md, Secrets). Installation
  tokens last an hour, so long runs need a re-mint path that keeps the key out of the worker's
  context.
- The spec's "a separate bot account" (spec line 368) becomes "account or App".
- The worker's preflight (plan 9, `harness/preflight.py`) passes before any GitHub-side use.
- Out of scope but worth naming: agents still act as Joshua's own GitHub account (AGENTS.md,
  Guards). No worker identity fixes that.

**Needs Joshua.** Creating the App, its key and its installation are his acts (plan 9 Q4;
`operator-delegation.md`: "settings of his accounts, GitHub Apps"). Claude and Codex agreeing
on I3 records a recommendation; nothing happens until he creates it.
</details>

<details><summary>Plan 1 Q3: recording approval (does not block a handoff)</summary>

**Options.** (a) The approving review of the package PR, under plan 9's CODEOWNERS rule, is
enough. (b) The gate also writes the approver's login into the merge commit.

**Recommend (a).** GitHub keeps the review with its author and commit. A login copied into a
merge commit is written by whoever merges, so it proves no more than the review. Neither option
tells Joshua apart from an agent using his login (AGENTS.md, Guards).
</details>
