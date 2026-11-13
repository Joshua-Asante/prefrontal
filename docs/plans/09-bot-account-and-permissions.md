# Plan 9: Bot account and permissions

## Goal

Set up the worker's separate identity and the repository permissions that the trust model assumes:
- The worker can push branches and snapshot refs, open pull requests, comment, and submit.
- It cannot push to main, change workflow files, approve the operator's packages, or forge or delete receipts.
- The operator's reviews are never self-approvals.

Prefrontal grants no permissions itself (spec). This plan is a checklist the operator applies, plus a read-only audit command.

## Spec sections

- Evidence and the receipt: "The receipt is CI's own record", including "The worker's bot account can push, but can't change workflow files or push to main"
- Runner and environment requirements
- Before any build, implementation defaults: "Worker identity" and "First Passage access"

## Interfaces

**Identity: options for the operator.** The descriptions of GitHub's limits below are my reading of its documentation, untested here.

| Option | What | Notes |
| --- | --- | --- |
| I1. Machine user with a classic PAT | A second GitHub account, invited as a collaborator with Write access, using a classic token with `repo` and without `workflow` | This is the spec's default. Without `workflow` the token can't push changes to `.github/workflows/`. But `repo` includes `repo:status`, so the bot can create commit statuses. Plan 3's ledger excludes those, because it accepts only statuses created by `github-actions[bot]` from a run on main |
| I2. Machine user with a fine-grained token | The same account, with per-permission scopes | As I understand it, fine-grained tokens can't reach another personal account's repositories, so this needs the repos moved into an organization |
| I3. GitHub App | An app identity installed on the repos, using installation tokens | Fine-grained permissions on personal repos. It is a separate identity, but not an "account" in the spec's sense |

**Submission mechanism: options.** These connect to plan 3.

| Option | Bot needs | Risk |
| --- | --- | --- |
| M1. The bot sends `workflow_dispatch` | Actions write | Actions write also allows cancelling, re-running, and deleting workflow runs, which are the receipts |
| M2. The bot sends `repository_dispatch` to the relay on main, and the relay dispatches the controller with `GITHUB_TOKEN` | Contents write only (it already has this) | One more workflow hop. The relay's job alone gets `actions: write` |

**Repository settings checklist** for the throwaway repo and First Passage:

1. **Main is protected** by a ruleset or branch protection:
   - require a pull request
   - require code-owner review
   - require the registration gate check (plan 1)
   - block force pushes and deletion
   - only the operator may bypass
2. **CODEOWNERS** names the operator for `/.prefrontal/**` and `/.github/**`. The bot can then never satisfy the approval for a package or chain registration, even by approving the operator's own pull request.
3. **Actions settings:**
   - the default `GITHUB_TOKEN` is read-only
   - "Allow GitHub Actions to create and approve pull requests" is off
   - the controller job declares `contents: read` and `statuses: write`, and the relay job `actions: write`
   - no secrets are available to either workflow
4. **Retention:** set log and artifact retention to cover the pilot (plan 2, open question 1).
5. **The worker's environment:** the operator supplies an environment holding only the bot token and no production credentials. The spec makes this the operator's to bound.

**`prefrontal doctor`**, a read-only command: it reads the repo's rulesets, CODEOWNERS, Actions settings, and the bot's permission level through the API, and reports each checklist item as met, not met, or unknown. It changes nothing.

## Files

- `docs/setup/permissions.md` (the checklist, filled in with the operator's choices)
- `reflection/doctor.py`, wired into `reflection/cli.py`
- `tests/test_doctor.py` (recorded API fixtures)

## Tests

| Case | Test |
| --- | --- |
| D3 | The bot's push of a change to `.github/workflows/` is refused by GitHub. A change to `.prefrontal/` can't merge without the operator's review |
| D12 | With M2, the bot has no direct way to dispatch the controller. Either way, a dispatch from a branch posts nothing (plan 2) |
| S3 | The operator's review on the bot's pull request is a review by a different account, so it is never a self-approval |
| (doctor) | Each checklist item is reported met, not met, or unknown from fixtures. It never writes |

## Dependencies

None in code. The checklist must be applied before any GitHub-side run of plans 1 to 7.

## Open questions

1. **Identity.** I1, I2, or I3? I2 means moving First Passage and the throwaway repo into an organization.
2. **Submission mechanism.** M1 or M2?
3. **Snapshot ref protection.** Plan 3 open question 2: accept that refs under `refs/prefrontal/*` can be deleted, or move snapshots under `refs/tags/prefrontal/` so a tag ruleset can protect them?
4. **Push rulesets.** Should push rulesets that block `.github/workflows/**` and `.prefrontal/**` for non-bypass actors also be used? They may need a paid plan for private repos (untested).
5. **The bot's own login.** Does the operator want the bot's GitHub web login credentials kept out of the worker's environment entirely? With Write access, a web session could delete workflow runs even if the token can't.
6. **Account creation.** Creating the bot account and inviting it are operator acts. Prefrontal and its agents don't create accounts.
