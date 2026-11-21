# Controller App and controller repository

**Status, 2026-11-21: the controller App and repository exist; no controller logic is built.**
- Joshua created the App `prefrontal-controller` (App ID `5856890`) and the private repository
  `Joshua-Asante/prefrontal-controller`, and installed the App on `prefrontal`.
- The identity test passed (see "Identity test" below).
- The dispatch App (step 8) does not exist yet.

The steps below are operator acts. No agent creates an App, holds its key or has access to the
controller repository.

## The ruling

On 2026-11-19 Claude listed fifteen plumbing decisions from a research report. Items 2 and 3
were "Controller App and controller repo" and "receipt identity moves from
`github-actions[bot]` to the App". Joshua replied in that Claude session: "let's do 2 and 3,
Controller App in its own repo, and receipts posted as that App: yes."

It is recorded in [rulings.md](../rulings.md). It amends the spec's trust model
([Pilot acceptance layer.md](../spec/Pilot%20acceptance%20layer.md), "The first build's trust
model" and the "Controller" default) and plans [2](../plans/02-trusted-controller.md),
[3](../plans/03-snapshots-and-ledger.md) and [9](../plans/09-bot-account-and-permissions.md).

## Why

These points are from the research report and were not tested here.

- On a private repository, any token with push access can create a commit status under any
  context name. A worker that can push could post `prefrontal/receipt/<task>: success` itself.
- Every workflow in a repository posts as the same `github-actions[bot]`. So pinning that
  creator, as plan 3's `receipts()` step 1 does, accepts any workflow in the work repository,
  including one an agent added on a branch.
- A dedicated App posts under its own identity. Its key sits in a separate repository that no
  agent can write to. A receipt then comes from an identity that agents can neither use nor
  edit.

What it does not close:
- An agent running as Joshua, on his account or his Windows user, can still do anything he
  can.
- A candidate that subverts its own test process can still falsify the raw results that
  `publish` reads. This is the spec's stated residual risk, unchanged.

## Operator steps

1. **Create the App.** Go to GitHub → Settings → Developer settings → GitHub Apps → New GitHub
   App (https://github.com/settings/apps/new).
   - Name: anything unique, for example `prefrontal-controller-<suffix>`. App names are global.
   - Homepage URL: the controller repository's URL.
   - Webhook: untick "Active". The controller is driven by workflows, not webhooks.
   - Where can this App be installed: "Only on this account".
2. **Repository permissions** (everything else stays "No access"):

   | Permission | Level | Why |
   | --- | --- | --- |
   | Commit statuses | Read and write | Post receipt, scope, admission and run-record statuses |
   | Checks | Read and write | Post the receipt as a check run as well, which carries the App's id |
   | Contents | Read-only | Fetch the carrier commit and materialize its tree |
   | Metadata | Read-only | Mandatory |
   | Actions | Read-only | Only if plan 2's open question 1 is answered (A). Leave it off until then |

   Not Contents write, not Workflows, not Administration, not Pull requests.
3. **Generate a private key** on the App's page. The browser downloads a `.pem` file.
4. **Create the controller repository**, private, for example `prefrontal-controller`.
   - Add a repository secret `CONTROLLER_APP_PRIVATE_KEY` holding the `.pem` contents.
   - Add a repository variable `CONTROLLER_APP_ID` holding the App's id.
   - Then delete the downloaded `.pem`. All agents run as the same Windows user, so a key left
     in Downloads is readable by them.
5. **Install the App** on the work repository only (`prefrontal` now; the throwaway
   demonstration repository and First Passage later). It does not need to be installed on the
   controller repository.
6. **Keep agents out of the controller repository.**
   - Do not add it to the Claude GitHub App's or Codex's repository access.
   - Do not add it to any cloud environment or session.
   - Add no collaborators.
7. **Tell a session** the App's name and numeric id, and the controller repository's name.
   These are not secrets. The App's bot login is `<app-slug>[bot]`; plan 3 pins it.

The key is a secret under AGENTS.md: it never enters agent context, and one seen in a
transcript is rotated (generate a new key, replace the secret, delete the old key on the App's
page).

## The dispatch App (decided 2026-11-21, not created yet)

Plan 2's question 7 was decided as (a): a second App whose only job is to start the controller.
Starting the controller is low-value power, because `admit` re-checks everything. A stolen
dispatch key can cause wasted runs, never a receipt.

8. **Create the dispatch App** the same way as step 1, for example
   `prefrontal-controller-dispatch`.
   - Repository permissions: **Actions: Read and write** and Metadata: Read-only. Nothing else.
   - Install it on the **controller repository only**.
9. **Generate its key, and store it in a `prefrontal` environment.**
   - In `prefrontal`: Settings → Environments → New environment `controller-dispatch`.
   - Deployment branches and tags: **Selected branches and tags**, with `main` only. GitHub
     matches this against the run's `GITHUB_REF`. The relay's events all run with the default
     branch as `GITHUB_REF`, so the relay passes. A workflow an agent adds on a branch does not.
     Environments with branch policies and environment secrets need GitHub Pro or above on a
     private repository.
   - Add environment secret `CONTROLLER_DISPATCH_PRIVATE_KEY` (the `.pem` contents) and
     environment variable `CONTROLLER_DISPATCH_APP_ID`. Then delete the `.pem`.
10. **Tell a session** the dispatch App's name and id. They are not secrets.

## Ruling 2026-11-21: plan 2's questions 7 to 11

Claude drafted a decision list for plan 2's open questions 7 to 11, then answered Joshua's
questions about the mechanics, with updated recommendations. Joshua replied in that Claude
session on 2026-11-21:

```text
I accept your updated recommendations for Q7–Q11, subject to these binding conditions:

1. Q7 (Relay hardening & actor check): Lock the relay job to `permissions: { contents: read }` and pass all untrusted event inputs strictly via `env:` (no `${{ ... }}` interpolation in `run:` blocks). In `admit`, check both `github.actor` and `github.triggering_actor` so unauthorized re-runs are also rejected.
2. Q8: Approved as proposed (`registry_commit` resolved once at `admit`, checks verified against registered hashes from `.prefrontal/`, verifier from controller repo, vendored-verifier overlay removed).
3. Q9 (Container & unpacking boundary): Unpack the candidate git bundle inside the `--network none` unprivileged container (not on the host runner), enforce container resource caps (`--read-only`, `--tmpfs /tmp`, `--pids-limit`, `--memory`, `--cpus`), and have the host harness independently enforce timeout and non-zero exit codes regardless of what is written to the results folder.
4. Q10 (Dangling-anchor precedence & API): Readers must query `/commits/{ref}/statuses` (plural) rather than the combined status endpoint. If the highest run attempt has a dangling anchor with no matching check run, do not silently fall back to an earlier passing attempt—treat the current state as `unavailable` until a complete newer attempt exists.
5. Q11 & Identity test expansion: Approved as proposed. Add three assertions to the identity test alongside `refs/prefrontal/*` attachment and `output.text` hash round-tripping:
   * log the exact `github.actor` and `github.triggering_actor` values for an App-token `workflow_dispatch`;
   * verify that a second GitHub App cannot `PATCH` a check run created by App 5856890;
   * verify how a Ruleset required check evaluates two check runs with the same name (`prefrontal/receipt/<task>`) on one commit when Attempt 1 fails and Attempt 2 passes (and vice versa).
```

The decided design is written into [plan 2](../plans/02-trusted-controller.md) (amendment and
questions 7 to 11), [plan 3](../plans/03-snapshots-and-ledger.md) (relay and `receipts()`) and
[plan 9](../plans/09-bot-account-and-permissions.md) (the dispatch App).

## Identity test

**Run 1, 2026-11-21: passed.** A workflow in the controller repository
(`.github/workflows/app-identity-test.yml`, token action
`actions/create-github-app-token` pinned to `f418cff399f7aef4c2f0ad47e25ca7a6abbdd6fc`, v3.4.0)
minted a token limited to `prefrontal` with statuses and checks write. It posted a status and a
neutral check run, both named `app-identity-test`, on `ad3dab7c39f27f225ba2bc68b1ca20d40284c827`.
- The workflow's log, pasted by Joshua: `Token minted for app slug: prefrontal-controller`,
  `status posted by: prefrontal-controller[bot]`, `check run app id: 5856890, slug:
  prefrontal-controller`.
- Read from the `prefrontal` side by Claude: the status (`success`, created 02:34:07 UTC) and
  the check run (`neutral`, completed 02:34:08 UTC) exist on that commit, and the check run's
  details URL is the App's homepage (the controller repository). Claude's tools could not read
  the creator login or App id, so those two values rest on the workflow's own log.

**Run 2 (required by the 2026-11-21 ruling, not run yet).** Each item is a pass or fail with
its evidence. The controller handoff does not start until all five have a result.

| # | Assertion | Operator setup it needs |
| --- | --- | --- |
| T1 | A check run posted on a commit reachable only from a `refs/prefrontal/*` ref attaches and can be listed by SHA | A snapshot ref in `prefrontal` |
| T2 | `output.text` holding canonical receipt JSON reads back byte-for-byte: the sha256 of what is read equals the sha256 of what was posted | None |
| T3 | The exact `github.actor` and `github.triggering_actor` for a `workflow_dispatch` sent with the dispatch App's token, and for a re-run of that run started by Joshua | The dispatch App (steps 8 to 10) |
| T4 | A second GitHub App, installed on `prefrontal` with Checks write, cannot update (`PATCH`) a check run created by App `5856890` | A throwaway test App, deleted after the test |
| T5 | How a ruleset's required check evaluates two check runs with the same name (`prefrontal/receipt/<task>`) on one commit: attempt 1 fails and attempt 2 passes, and the reverse on a fresh commit | A test branch, a ruleset that requires the check from App `5856890` on it, and a PR into it |
