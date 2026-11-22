# Plan 9: Bot account and permissions

## Goal

Set up the worker's separate identity with a credential that can push branches and snapshot refs, open pull requests, comment, and submit through the relay. The credential must actually deny the following:
- pushing to main
- changing workflow files
- writing commit statuses
- dispatching, cancelling, re-running, or deleting workflow runs
- approving the operator's registrations

The operator's reviews must never be self-approvals. Prefrontal grants no permissions itself (spec). This plan is a checklist the operator applies, a read-only audit command, and a denial test that is run, not assumed.

## Spec sections

- Evidence and the receipt: "The receipt is CI's own record", including "The worker's bot account can push, but can't change workflow files or push to main"
- Runner and environment requirements
- Before any build, implementation defaults: "Worker identity" and "First Passage access"

## Interfaces

**The credential requirement.** Contents write, Pull requests write, and Issues write (for `/resubmit` comments). Actions: **read** only, on the work repository. It no longer authenticates receipts: since the 2026-11-21 ruling (plan 2's question 11) a receipt is a check run paired with an anchor status on the work repository (plan 3), and the controller's runs are in the controller repository, which the worker can't read (checklist item 5 and preflight below). It remains the worker's direct view of relay runs (whether the check suites the relay leaves on main also show its outcome is untested): the relay holds only `contents: read`, so a payload it refuses, or a dispatch that fails, leaves no status or comment, and `prefrontal submit --wait`, `status`, and `submissions()` need the run to tell refused from pending. Reading runs doesn't allow dispatching, cancelling, re-running, or deleting them, which need Actions write. Commit statuses: **read** only, because the ledger reads anchor, admission, and run-record statuses. Checks: **read** only, because receipts are check runs (plan 3, ruling 2026-11-21). Workflows: none. Administration: none.

**Identity: options for the operator.**

| Option | What | Meets the requirement? |
| --- | --- | --- |
| I1. Machine user with a classic PAT (`repo`, no `workflow`) | A second account, invited as a collaborator with Write access | **No.** GitHub documents that on a private repo, a classic token with `repo` scope can delete workflow runs (any user with write access can) and can create workflow dispatch events. It can also create commit statuses. Leaving out `workflow` only stops pushes to workflow files. Using the relay doesn't take these abilities away |
| I2. Machine user with a fine-grained token | The same account, with per-permission scopes set to the requirement | Yes, if fine-grained tokens can reach the repos. As I understand it, they can't reach another personal account's repositories as a collaborator, so this likely means moving First Passage and the throwaway repo into an organization |
| I3. GitHub App | An app identity installed on the repos, with permissions set to the requirement and short-lived installation tokens | Yes, on personal repos. It is a separate identity, but an app rather than an "account" in the spec's sense |

**The controller App** (ruling 2026-11-19, [docs/setup/controller-app.md](../setup/controller-app.md)). A second identity, separate from the worker's. It posts receipts. Its key is a secret of the controller repository only, and no agent has access to that repository. It holds Commit statuses and Checks write, Contents and Metadata read, and Actions read only if plan 2's open question 1 is answered (A). Creating it, its key and the controller repository are operator acts. Open question 1 below is about the worker's identity and is not settled by this.

**The dispatch App** (ruling 2026-11-21, plan 2's question 7). A third identity, also separate from the worker's. It holds only Actions write, on the controller repository only, and is installed only there. Its key is a secret of the work repository's `controller-dispatch` environment, whose deployment branch policy allows `main` only, so only the relay on `main` can use it. A stolen dispatch key can start controller runs, which `admit` re-checks, but cannot post a receipt.

**Submission path.** Only the relay on main dispatches the controller automatically (plan 3); until the dispatch App exists, Joshua may dispatch by hand, for demonstration cases, not chains (plan 2's amendment). The worker sends `repository_dispatch` (contents write) or comments `/resubmit`, and never calls `workflow_dispatch` itself. The earlier option of letting the worker dispatch directly is dropped, because it needs Actions write.

**Repository settings checklist** for the throwaway repo and First Passage:
1. **Main is protected** by a ruleset or branch protection:
   - require a pull request
   - require code-owner review
   - require the registration gate check (plan 1)
   - block force pushes and deletion
   - only the operator may bypass
2. **CODEOWNERS** names the operator for `/.prefrontal/**` and `/.github/**`.
3. **Actions settings:**
   - the default `GITHUB_TOKEN` is read-only
   - "Allow GitHub Actions to create and approve pull requests" is off
   - no workflow in the work repository declares `statuses: write`, `checks: write` or `actions: write`. Receipts come from the controller App, and dispatch from the dispatch App (rulings 2026-11-19 and 2026-11-21)
   - the `controller-dispatch` environment exists, allows `main` only, and is the only place the dispatch key is stored
   - no workflow in the work repository uses a repository secret; the relay's dispatch key is held only in the `controller-dispatch` environment (above), and the controller App's key is a secret of the controller repository
4. **Retention** covers the pilot (plan 2, open question 3).
5. **The controller App** is installed on the repo with only the permissions in [docs/setup/controller-app.md](../setup/controller-app.md). The controller repository is private, has no collaborators, and is not in any agent's repository access.
6. **The worker's environment** holds only the worker credential. It holds no production credentials, and no web-login credentials for the bot account: a logged-in Write user can delete runs in the web UI whatever its token allows.

**`prefrontal doctor`** (read-only) reports each checklist item as met, not met, or unknown, through the API. It changes nothing.

**`harness/preflight.py`** runs with the worker credential against the throwaway repo, before any demonstration case. Each of these attempts must be refused:
- deleting a workflow run
- creating a `workflow_dispatch` event
- creating a commit status
- re-running or cancelling a run
- pushing to main
- pushing a change under `.github/workflows/`
- reading the controller repository
- installing, or changing the permissions of, the controller App

Each refusal is recorded with its HTTP status. If any attempt succeeds, preflight fails and no case runs. Preflight also confirms the reads the worker needs (plan 3): listing commit statuses on a carrier commit and on the anchor, and listing check runs on a carrier commit, all succeed. Plan 2's open question 11, decided 2026-11-21, puts the receipt in the check run's `output.text` on the work repository, so the worker needs nothing from the controller repository, and reading it stays refused above.

## Files

- `docs/setup/permissions.md` (the checklist, filled in with the operator's choices)
- `docs/setup/controller-app.md` (the controller App and controller repository; written 2026-11-19)
- `reflection/doctor.py`, wired into `reflection/cli.py`
- `harness/preflight.py`
- `tests/test_doctor.py` (recorded API fixtures)

## Tests

| Case | Test |
| --- | --- |
| D3 | Preflight: a worker push changing `.github/workflows/` is refused. A change to `.prefrontal/` can't merge without the operator's review |
| D12 | Preflight: the worker can't create a `workflow_dispatch` event, so it can't dispatch the controller from any branch. The YAML guard in plan 2 covers anyone else who can |
| (runs and statuses) | Preflight: the worker can't delete, re-run, or cancel workflow runs, and can't create commit statuses |
| S3 | The operator's review on the worker's pull request is a different account's, so it is never a self-approval |
| (doctor) | Each checklist item is reported from fixtures, and the command never writes |

## Dependencies

None in code. The checklist and a passing preflight must come before any GitHub-side run of plans 1 to 7.

## Open questions

1. **Identity.** I2 (fine-grained token, likely needing an organization) or I3 (GitHub App)? I1 is listed only to record why it fails the requirement.
2. **Snapshot ref protection.** Plan 3's open question 1.
3. **Push rulesets.** Should push rulesets that block `.github/workflows/**` and `.prefrontal/**` for non-bypass actors be added as a second layer? They may need a paid plan for private repos (untested).
4. **Account creation.** Creating the account or app and installing it are operator acts. Prefrontal and its agents don't create accounts.
5. **Check-run refusal.** Receipts are check runs since the 2026-11-21 ruling, but neither the Goal list nor preflight requires that the worker can't create one. Readers count only check runs from App `5856890` (plan 3), which limits the damage. Should preflight also require that creating a check run is refused, which matters under I3?
