# Identity test run 2 (T1 to T5)

**Status, 2026-11-21: prepared, not run.** Nothing here has run on GitHub. Joshua runs it;
a later PR fills the results tables below.

This folder prepares the five assertions Joshua's 2026-11-21 ruling requires, listed in
[controller-app.md](../controller-app.md) under "Identity test", run 2. Plan 2's amendment
says the controller handoff is not written until every one of T1 to T5 has a result.

Every step here is an operator act. No agent can reach the controller repository, hold a key,
create an App or a ruleset. The `.yml` files are templates Joshua pastes into
`Joshua-Asante/prefrontal-controller`; they sit outside `.github/` here, so they never run in
`prefrontal`.

## What is in this folder

| File | For | Needs |
| --- | --- | --- |
| `identity-test-run2-t1.yml` | T1 | Controller App token: Checks write, Contents read |
| `identity-test-run2-t2.yml` | T2 | Controller App token: Checks write |
| `identity-test-run2-t3-actor-log.yml` | T3 | No token, no secret |
| `identity-test-run2-t3-sender.yml` | T3 | Dispatch App token: Actions write on the controller repository |
| `identity-test-run2-t4.yml` | T4 | Controller App token and a throwaway App's token: Checks write each |
| `identity-test-run2-t5.yml` | T5 | Controller App token: Checks write |
| `check_templates.py` | Reviewers | Local checks of the templates; see "Checks that ran" |

All six templates: `on: workflow_dispatch` only, `permissions: {}`, one job on `ubuntu-24.04`
with a timeout, and one action, `actions/create-github-app-token` pinned to
`f418cff399f7aef4c2f0ad47e25ca7a6abbdd6fc` (v3.4.0). Inputs and tokens reach the script only
through `env:`. Secrets and variables are referenced by name only:

| Name | Kind | Holds | Exists already |
| --- | --- | --- | --- |
| `CONTROLLER_APP_PRIVATE_KEY` | secret | Controller App key | Yes (run 1) |
| `CONTROLLER_APP_ID` | variable | `5856890` | Yes (run 1) |
| `T3_DISPATCH_APP_PRIVATE_KEY` | secret | A test-only key of the dispatch App | No, T3 step 2 |
| `T3_DISPATCH_APP_ID` | variable | The dispatch App's id | No, T3 step 2 |
| `T4_SECOND_APP_PRIVATE_KEY` | secret | The throwaway App's key | No, T4 step 2 |
| `T4_SECOND_APP_ID` | variable | The throwaway App's id | No, T4 step 2 |

Everything a template posts is titled "TEST, not a receipt". T1 to T4 post only `neutral`
check runs. T5 posts the conclusion you pick, on throwaway commits of a throwaway branch.

## Before you start

1. Use these files from a commit Codex has reviewed. Note that commit's SHA in the results.
2. In `prefrontal-controller`, add the six `.yml` files to `.github/workflows/` on the default
   branch, **keeping the file names** (the T3 sender calls the actor log by name). GitHub
   offers "Run workflow" only for a workflow file on the default branch.
3. Suggested order: T1, T2, T4 (they share one commit), then T3, then T5.

**What to send back.** For each run, the run's summary (Actions → the run → Summary; every
line the script prints is also there) pasted as text, and the run's URL. The scripts print
HTTP statuses, ids, hashes and names. They never print a token or a key. Do not paste a key,
a `.pem`, or a screenshot of a secrets page into any session.

**Reading a run.** Each script ends with one line: `RESULT: Tn PASS`, `RESULT: Tn FAIL`, or
`NOT RUN: <why>`. `NOT RUN` (exit code 2) means a setup step is missing or wrong; it is not a
result. A red run with `RESULT: Tn FAIL` is a result, and is recorded as a fail.

**Expect a warning** on each token step that `app-id` is deprecated in favour of `client-id`.
The pinned action's `action.yml` says so. The templates keep `app-id` because the variable
that exists is `CONTROLLER_APP_ID` and run 1 passed with it.

## T1: a check run on a commit only a `refs/prefrontal/*` ref reaches

**Who creates the ref: you, by hand.** The controller App has Contents read only, so the
workflow cannot push, and no other token in the controller repository can write to
`prefrontal`. Giving one Contents write for a test would widen an identity the design keeps
narrow.

1. In your local clone of `prefrontal` (PowerShell or Git Bash, not `cmd`):
   ```text
   git fetch origin main
   git commit-tree "origin/main^{tree}" -p origin/main -m "Identity test run 2, T1. Not a snapshot."
   ```
   The second command prints a 40-character SHA and changes nothing in your working tree.
   That commit is on no branch. Call it `<T1_SHA>`.
2. Push it to a hidden ref:
   ```text
   git push origin <T1_SHA>:refs/prefrontal/identity-test/run2-t1
   git ls-remote origin "refs/prefrontal/*"
   ```
   The second command should show `<T1_SHA>` beside `refs/prefrontal/identity-test/run2-t1`.
3. In the controller repository: Actions → `identity-test-run2-t1` → Run workflow, with
   `sha` = `<T1_SHA>`. Leave `ref` at its default.
4. Send back the summary and `<T1_SHA>`.

What the workflow does: it fetches every ref of `prefrontal` with git and asks git which refs
reach `<T1_SHA>`. If the ref is missing, points elsewhere, or any ref outside
`refs/prefrontal/` reaches the commit, it stops with `NOT RUN`. Otherwise it posts the check
run `identity-test-run2/t1`, lists check runs for the SHA, and reads the run back by id.

- **Pass:** `RESULT: T1 PASS`. The create call returned 201, the check run names `<T1_SHA>`
  and App id `5856890`, and it appears in the list for the SHA.
- **Fail:** `RESULT: T1 FAIL` with the reason: not created, or created but not listed.
- **Not shown:**
  - that a snapshot made by plan 3's real steps behaves the same (this commit has `main` as
    its parent; a snapshot may be an orphan);
  - how the check run appears in GitHub's web pages, where a commit on no branch has no pull
    request to show it;
  - what happens to the check run after the ref is deleted or the commit is collected.

Keep the ref until T2 and T4 are done. Cleanup is at the end.

## T2: canonical JSON in `output.text` reads back byte-for-byte

Needs nothing new.

1. Actions → `identity-test-run2-t2` → Run workflow, with `sha` = `<T1_SHA>`.
2. Send back the summary.

What the workflow does: it builds three fixed sample receipts shaped like plan 2's receipt
(submission id, registration hash, milestone, tree, carrier commit, `registry_commit`, run id
and attempt, pinned base, verifier version, lock-file hash, environment, check outcomes,
omissions, scope report). They are sample data marked `"test": true`. Each is serialized as
plan 2 words it (UTF-8, sorted keys, compact), posted as `output.text` of a neutral check run
`identity-test-run2/t2-<case>`, then read back twice: by check-run id and from the list for
the SHA. It compares the UTF-8 bytes and prints both sha256 values.

| Case | What it holds | Characters | UTF-8 bytes | sha256 the run must print as posted |
| --- | --- | --- | --- | --- |
| `ascii` | ASCII only | 1,968 | 1,968 | `c9332fbf6d4510526311b323ba29cb74c179ae2a447b38ab5906febeff73e3e2` |
| `unicode` | Adds non-ASCII paths, `<`, `&` and one character outside the basic plane | 2,072 | 2,096 | `45e41ab9674373a145930fcdd84bf86798af1ddbea93fb7ce40753aab6a0b6eb` |
| `large` | The `unicode` case padded with paths to just under plan 2's 60,000 cap | 59,990 | 60,014 | `3de5988532ad59bd0d312e238b61458a5be03451ac9fd84cd929a83fa1f04405` |

The samples are fixed, so these values were computed here (`check_templates.py` checks them).
A real run that prints different "posting" values did not run this template.

- **Pass:** `RESULT: T2 PASS`. All three cases read back equal, both ways.
- **Fail:** `RESULT: T2 FAIL` naming the cases. The log shows the first differing character.
  A fail of `unicode` or `large` with `ascii` passing still fails T2, and says which kind of
  content GitHub changes.
- **Not shown:**
  - any size between 60,000 and GitHub's documented 65,535, or what GitHub counts as a
    character there [unconfirmed: the API description says "65535 characters" and no more];
  - a receipt built by the controller's own code, which does not exist yet;
  - whether the canonical form should escape non-ASCII. Plan 2 does not say. The samples keep
    non-ASCII as UTF-8, the harder case for a round trip;
  - reading through other routes (GraphQL, the web page, a webhook payload);
  - that the text stays unchanged over time.

## T3: `github.actor` and `github.triggering_actor` for an App-token dispatch

Needs the dispatch App: [controller-app.md](../controller-app.md) steps 8 to 10.

**A choice to confirm.** Step 9 puts the dispatch App's key in `prefrontal`'s
`controller-dispatch` environment, which only a workflow on `prefrontal`'s `main` can use.
This PR adds no workflow to `prefrontal`. So the sender template runs in the controller
repository and needs a copy of the dispatch App's key there for the length of the test. Use a
**second key generated for the test and deleted afterwards**, so nothing outlives it. The
actor GitHub reports comes from the token, not from where the request is sent. The
alternative, a sender on `prefrontal`'s `main` using the environment, is closer to the real
relay but needs a workflow merged to `main` first; it is not prepared here.

1. Do steps 8 to 10 of the setup doc if they are not done.
2. On the dispatch App's page, generate **another** private key. In the controller repository
   add secret `T3_DISPATCH_APP_PRIVATE_KEY` (the `.pem` contents) and variable
   `T3_DISPATCH_APP_ID` (the dispatch App's id). Delete the `.pem`.
3. Actions → `identity-test-run2-t3-sender` → Run workflow, on the default branch. It mints a
   dispatch-App token for the controller repository with Actions write and sends one
   `workflow_dispatch` to `identity-test-run2-t3-actor-log.yml`. Its summary should end with
   `HTTP 204` and "Sent".
4. **Observation A, App dispatch.** Open the newest run of `identity-test-run2-t3-actor-log`.
   Copy its summary: ten lines, each `name = "value"`.
5. **Observation B, your re-run.** On that same run, click "Re-run all jobs". When attempt 2
   finishes, copy its summary. `github.run_attempt` should read `"2"`.
6. **Observation C, your own dispatch.** Actions → `identity-test-run2-t3-actor-log` → Run
   workflow, yourself. Copy the summary. This gives your login exactly as GitHub reports it,
   which the allow-list also pins.

T3 records values; it has no expected answer to pass against.

- **Has a result:** A, B and C each show a non-empty `github.actor` and
  `github.triggering_actor`. The values go into the table below, character for character.
- **Fail:** the sender prints `T3 NOT SENT` (the status and GitHub's message say why), or a
  value is empty.
- **Flag it** if A's `github.actor` is not the dispatch App's bot login, or if B's
  `github.triggering_actor` is not your login. GitHub's contexts page says `github.actor` is
  who "triggered the initial workflow run" and that on a re-run `github.triggering_actor`
  "may differ". Plan 2's `admit` guard is built on both being true.
- **Not shown:**
  - the real relay path: a dispatch sent from `prefrontal`'s `main` through the
    `controller-dispatch` environment and its branch policy;
  - a re-run by anyone other than you. Nobody else can reach the controller repository, so
    this cannot be tried without adding a collaborator;
  - that the same values appear in a job-level `if:`, where the guard reads them. The
    template reads them in a step's `env:`;
  - whether a token with only Actions write and Metadata read is enough to dispatch
    [unconfirmed until step 3 answers it; a refusal shows as `T3 NOT SENT`].

## T4: a second App cannot update the controller App's check run

Needs a throwaway second GitHub App.

1. Create it at https://github.com/settings/apps/new: any unique name, for example
   `prefrontal-idtest-second-<suffix>`; webhook not active; "Only on this account".
   Repository permissions: **Checks: Read and write**, Metadata: Read-only, nothing else.
   Generate a private key. Install the App on `prefrontal` only.
2. In the controller repository add secret `T4_SECOND_APP_PRIVATE_KEY` (the `.pem` contents)
   and variable `T4_SECOND_APP_ID`. Delete the `.pem`.
3. Actions → `identity-test-run2-t4` → Run workflow, with `sha` = `<T1_SHA>`.
4. Send back the summary.

What the workflow does, in order:
1. The controller App creates the neutral check run `identity-test-run2/t4-target`.
2. **Control.** The second App creates its own check run `identity-test-run2/t4-control` and
   updates it. Both must succeed. This shows the second token has Checks write on `prefrontal`
   and that the update body is one GitHub accepts. Without it, a refusal in step 3 could mean
   a missing permission or a malformed request.
3. **Assertion.** The second App sends the same update to the controller App's check run,
   trying to set its conclusion to `success`. The HTTP status and GitHub's message are
   printed.
4. The controller App reads its check run again. The before and after fields are printed.

- **Pass:** `RESULT: T4 PASS`: a status outside 200 to 299, and the target unchanged. The
  status is recorded. A 403 is expected [unconfirmed: GitHub's API description lists only the
  200 response for this call].
- **Fail:** `RESULT: T4 FAIL`. **Any 2xx is a fail of the assumption** and is recorded as one,
  whether or not the fields changed. So is a refusal after which the target differs. If this
  fails, plan 2's "no check run is ever updated" cannot rest on GitHub refusing other Apps,
  and the reader's rules in plan 3 need another look before the handoff.
- **`NOT RUN`:** the control failed, the two tokens belong to the same App, or the target was
  not created by App `5856890`.
- **Not shown:**
  - other identities: a workflow's `GITHUB_TOKEN` in `prefrontal`, or a user's token. The API
    description says OAuth apps and classic personal access tokens cannot use the update
    call; that is not tested here;
  - that a second App cannot post a **new** check run under the same name. It can, and the
    control shows the second App creating check runs on the same commit. Readers must pin the
    App id, as plan 3 says;
  - a second App with wider permissions than Checks write.

## T5: a ruleset's required check with two check runs of one name

Needs a test branch, a ruleset and a pull request in `prefrontal`. Rulesets on a private
repository need GitHub Pro or above (GitHub's "About rulesets" page). If the repository's
Rules page cannot enforce a ruleset, record T5 as blocked, with what the page says.

The check name is `prefrontal/receipt/identity-test-run2-not-a-receipt`: the real name shape,
for a task that does not exist. **Never merge the test pull request.**

1. Create the branches, in your local clone of `prefrontal`:
   ```text
   git fetch origin main
   git push origin origin/main:refs/heads/identity-test/run2-t5-base
   git switch -c identity-test/run2-t5-head origin/main
   git commit --allow-empty -m "Identity test run 2, T5, commit A. Not for merge."
   git push origin identity-test/run2-t5-head
   ```
2. Create the ruleset: `prefrontal` → Settings → Rules → Rulesets → New ruleset → New branch
   ruleset.
   - Name `identity-test-run2-t5`. Enforcement status: **Active**. Bypass list: empty.
   - Target branches → Add target → Include by pattern → `identity-test/run2-t5-base`.
   - Tick **Require status checks to pass** and untick every other rule. Add checks → type
     `prefrontal/receipt/identity-test-run2-not-a-receipt` → choose the source
     **prefrontal-controller**, not "any source". Leave "Require branches to be up to date"
     off.
   - Create, then record what was saved:
     ```text
     gh api repos/Joshua-Asante/prefrontal/rulesets
     gh api repos/Joshua-Asante/prefrontal/rulesets/<id from the first command>
     ```
     The second output should show the check under `required_status_checks` with
     `"integration_id": 5856890`. If the source list does not offer the App, stop and record
     that [unconfirmed: how GitHub fills that list].
3. Open a pull request from `identity-test/run2-t5-head` into `identity-test/run2-t5-base`,
   titled "Identity test run 2, T5. Do not merge." Call its number `<N>`.
4. **Observe**, now and after every step below. Wait until `mergeable` is no longer `UNKNOWN`:
   ```text
   gh pr view <N> --repo Joshua-Asante/prefrontal --json headRefOid,mergeable,mergeStateStatus
   ```
   Also note what the pull request page shows for the required check and whether the merge
   button is enabled. The page is the primary observation. `mergeStateStatus` `BLOCKED` is
   read as "the required check is not satisfied"; `CLEAN`, `UNSTABLE` or `HAS_HOOKS` as
   "merging is allowed" [unconfirmed: read from memory of GitHub's GraphQL reference, not
   fetched for this PR]. `tests / pytest` also runs on this pull request; it is not required
   by this ruleset, so it cannot block.
5. For each row below, in order: where the row says "new commit", run
   `git commit --allow-empty -m "Identity test run 2, T5, commit <letter>. Not for merge."`
   and `git push origin identity-test/run2-t5-head` first. Then Actions →
   `identity-test-run2-t5` → Run workflow with `sha` = the pull request's current head SHA
   (`headRefOid` above) and the row's conclusion. Then observe.

   | Step | Commit | Post | What it answers |
   | --- | --- | --- | --- |
   | O0 | A | nothing | Baseline: required check missing |
   | O1 | A | `failure` | One failing run |
   | O2 | A | `success` | **Attempt 1 fails, attempt 2 passes** |
   | O3 | B, new commit | `success` | One passing run |
   | O4 | B | `failure` | **Attempt 1 passes, attempt 2 fails** |
   | O5 | C, new commit | `neutral` | Does `neutral` satisfy the required check? |
   | O6 | D, new commit | `skipped` | Does `skipped`? |
   | O7 | E, new commit | `cancelled` | Does `cancelled`? |
   | O8 | F, new commit | `timed_out` | Does `timed_out`? |
   | O9 | G, new commit | `action_required` | Does `action_required`? |

   O0 to O6 are the minimum. O7 to O9 show which conclusions are left for "unavailable" to
   use. Each run's summary also lists every check run of that name on the commit, with the
   API's `filter=all` and `filter=latest` views.

T5 records how GitHub behaves; it has no expected answer to pass against.

- **Has a result:** O0 to O6 are recorded, giving three findings:
  1. after fail then pass (O2), is merging allowed?
  2. after pass then fail (O4), is merging allowed?
  3. which conclusions satisfy the required check. **Those are the ones an "unavailable"
     outcome must not use** (plan 2's amendment leaves this to T5). GitHub's protected-branch
     page says required checks pass on "successful, skipped, or neutral"; O5 and O6 test
     whether a ruleset does the same.
- **Flag it** if O4 allows merging. The design posts a new check run per attempt and never
  updates one. If an earlier pass keeps satisfying the required check after a later fail,
  the required check cannot be what blocks a merge, and that goes back to Joshua before the
  handoff.
- **Fail:** a post prints `T5 STEP NOT POSTED` or `T5 STEP INVALID`, or the ruleset cannot be
  created as described.
- **Not shown:**
  - an actual merge attempt. The observations are GitHub's reported merge state and the page;
  - a check run that is still queued or in progress beside a completed one of the same name;
  - two runs of the same name from different Apps, or a commit status with that name;
  - the future ruleset on `main`, with other rules, a merge queue or bypass actors;
  - GitHub Enterprise or a different plan, and behaviour after today.

## Cleanup

After the results are recorded and Joshua is satisfied the evidence is kept:

1. **T5:** close pull request `<N>` without merging. Delete the ruleset
   `identity-test-run2-t5`. Then delete both branches:
   `git push origin --delete identity-test/run2-t5-head identity-test/run2-t5-base`.
2. **T4:** uninstall the throwaway App from `prefrontal` and delete it (the App's page →
   Advanced → Delete GitHub App). Delete `T4_SECOND_APP_PRIVATE_KEY` and `T4_SECOND_APP_ID`.
3. **T3:** on the dispatch App's page, delete the key generated in T3 step 2 (keep the one
   from setup step 9). Delete `T3_DISPATCH_APP_PRIVATE_KEY` and `T3_DISPATCH_APP_ID`.
4. **T1:** `git push origin --delete refs/prefrontal/identity-test/run2-t1`. Do this last:
   whether check runs stay readable on a commit no ref reaches is unknown [unconfirmed].
5. Delete the six workflow files from the controller repository.
6. Check Downloads for any `.pem` left behind.

The test check runs cannot be deleted through the API. Those on `<T1_SHA>` and on the T5
commits stay as long as GitHub keeps those commits. Each is titled "TEST, not a receipt".

## Results

To be filled by a later PR, from what Joshua sends back. Templates used at commit: ______.

| # | Assertion | Result | Evidence |
| --- | --- | --- | --- |
| T1 | A check run on a commit only a `refs/prefrontal/*` ref reaches attaches and can be listed by SHA | | |
| T2 | Canonical receipt JSON in `output.text` reads back byte-for-byte | | |
| T3 | The exact actor values for an App-token dispatch and for Joshua's re-run are recorded | | |
| T4 | A second App cannot `PATCH` a check run created by App `5856890` (HTTP status: ____) | | |
| T5 | How a ruleset's required check reads two same-name check runs, both orders, and which conclusions "unavailable" must not use | | |

T3 values, exactly as printed:

| Observation | `github.actor` | `github.triggering_actor` | `github.actor_id` | `github.event.sender.login` | `github.run_attempt` | Run URL |
| --- | --- | --- | --- | --- | --- | --- |
| A, dispatch App | | | | | | |
| B, Joshua's re-run of A | | | | | | |
| C, Joshua's own dispatch | | | | | | |

T5 observations:

| Step | Head SHA | Posted | Check runs of the name on the commit | Page: required check and merge button | `mergeStateStatus` |
| --- | --- | --- | --- | --- | --- |
| O0 | | nothing | | | |
| O1 | | `failure` | | | |
| O2 | | `success` after `failure` | | | |
| O3 | | `success` | | | |
| O4 | | `failure` after `success` | | | |
| O5 | | `neutral` | | | |
| O6 | | `skipped` | | | |
| O7 | | `cancelled` | | | |
| O8 | | `timed_out` | | | |
| O9 | | `action_required` | | | |

## Checks that ran, and what is not covered

Run on this folder's files by the session that wrote them, 2026-11-21:

- `python docs/setup/identity-test-run-2/check_templates.py`. Part 1 parses each template as
  YAML and checks the rules above (trigger, permissions, runner, timeout, the pinned action,
  token-step inputs, no `${{` inside a `run:` block, only the six names in the table). Part 2
  runs each script against a fake of the API on localhost, with fake tokens and, for T1, a
  local git repository. It includes the cases that must report `FAIL` or `NOT RUN`: a check
  run missing from the list, a commit also on a branch, text altered on read-back, a second
  App whose `PATCH` is accepted, and invalid inputs.
- The token action's input names were read from its `action.yml` at the pinned commit.
- The REST calls used (create, get and update a check run; list check runs for a ref; create
  a workflow dispatch event) were read from GitHub's published API description
  (`github/rest-api-description`, `main`, fetched 2026-11-21): paths, methods, body fields and
  documented response codes.

**Not covered:**

- **No workflow here has run on GitHub.** The session that wrote them has no access to the
  controller repository. Whether each template is accepted by Actions, including the
  `shell: python3 {0}` steps, is first known when Joshua runs it.
- The fake API answers the way its author expects GitHub to answer. It checks the scripts'
  logic and verdicts, not GitHub's behaviour, which is what T1 to T5 exist to find out.
- That git, given an installation token with Contents read, is shown `refs/prefrontal/*` when
  it fetches [unconfirmed]. If it is not, T1 stops with `NOT RUN: precondition`, and the
  precondition needs another route.
- Every item marked [unconfirmed] above, and every "Not shown" list.
- The operator steps in GitHub's settings pages were written from GitHub's documentation and
  the run 1 steps, not walked through. Page labels may differ.
