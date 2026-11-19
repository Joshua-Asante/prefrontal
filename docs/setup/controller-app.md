# Controller App and controller repository

**Status: ruled, not built.** Nothing here has been created or run yet. The steps below are
operator acts. No agent creates the App, holds its key or has access to the controller
repository.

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

## Open questions this creates

These are recorded in plan 2 and decided by Joshua before the controller handoff is written.

- **C1. How a submission reaches the controller.** The relay on the work repository's `main`
  can no longer dispatch the controller with its own `GITHUB_TOKEN`, because that token cannot
  start a workflow in another repository.
- **C2. Where registrations are read from.** Most likely still the work repository's `main`, at
  a commit the controller records.
- **C3. Where `receipt.json` lives,** and who can read it. Workflow runs and artifacts would be
  in the controller repository, which the worker cannot read.
- **C4. Status, check run, or both.** Posting both is proposed. The check run carries the App's
  id, which a status creator login does not.
</content>
</invoke>
