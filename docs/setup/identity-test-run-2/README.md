# Identity test run 2 (T1 to T5)

**Status, 2026-11-21: prepared, not run.** Nothing here has run on GitHub. Joshua runs it;
a later PR adds the evidence and fills the results tables below.

This folder prepares the five assertions Joshua's 2026-11-21 ruling requires, listed in
[controller-app.md](../controller-app.md) under "Identity test", run 2. Plan 2's amendment
says the controller handoff is not written until every one of T1 to T5 has a result.

Every step here is an operator act. No agent can reach the controller repository, hold a key,
or create an App or a ruleset. The `.yml` files are templates Joshua pastes into
`Joshua-Asante/prefrontal-controller`; they sit outside `.github/` here, so they never run in
`prefrontal`.

**Steering applied.** The coordinator session relayed Joshua's criteria for this work on
2026-11-21: "Include negative/unforgeability cases and specify the exact raw snapshot
artifacts each test must record before controller handoff unlocks." This session has those
words only as relayed. They shaped "Negative and unforgeability cases" and "Raw artifacts and
the handoff lock" below.

## What is in this folder

| File | For | Tokens it mints |
| --- | --- | --- |
| `identity-test-run2-t1.yml` | T1 | Controller App: Checks write, Contents read |
| `identity-test-run2-t2.yml` | T2 | Controller App: Checks write |
| `identity-test-run2-t3-actor-log.yml` | T3 | None. No secret |
| `identity-test-run2-t3-sender.yml` | T3 | Dispatch App: Actions write on the controller repository. Its negative-case job uses the workflow's own token with `actions: write` |
| `identity-test-run2-t4.yml` | T4 | Controller App and a throwaway second App: Checks write and Commit statuses write each |
| `identity-test-run2-t5.yml` | T5 | Controller App, or the second App for the forgery step: Checks write |
| `check_templates.py` | Reviewers, and the lock | See "Checks that ran" and "Raw artifacts and the handoff lock" |

All six templates: `on: workflow_dispatch` only, top-level `permissions: {}`, jobs on
`ubuntu-24.04` with a timeout, and two actions pinned by commit:
`actions/create-github-app-token` at `f418cff399f7aef4c2f0ad47e25ca7a6abbdd6fc` (v3.4.0) and
`actions/upload-artifact` at `cf430e030ddbb5b0abf93d22962f4752f3646cd9` (v7.0.2), which keeps
the raw evidence. Inputs and tokens reach a script only through `env:`. One job is granted a
permission: the T3 negative case, `actions: write` on the controller repository.

Secrets and variables are referenced by name only:

| Name | Kind | Holds | Exists already |
| --- | --- | --- | --- |
| `CONTROLLER_APP_PRIVATE_KEY` | secret | Controller App key | Yes (run 1) |
| `CONTROLLER_APP_ID` | variable | `5856890` | Yes (run 1) |
| `T3_DISPATCH_APP_PRIVATE_KEY` | secret | A test-only key of the dispatch App | No, T3 step 2 |
| `T3_DISPATCH_APP_ID` | variable | The dispatch App's id | No, T3 step 2 |
| `T4_SECOND_APP_PRIVATE_KEY` | secret | The throwaway App's key | No, T4 step 2 |
| `T4_SECOND_APP_ID` | variable | The throwaway App's id | No, T4 step 2 |

Everything a template posts is titled "TEST, not a receipt". T1, T2 and T4 post only
`neutral` check runs, plus two test statuses in T4. T5 posts the conclusion you pick, on
throwaway commits of a throwaway branch.

## Before you start

1. Use these files from a commit Codex has reviewed. Note that commit's SHA in the results.
2. In `prefrontal-controller`, add the six `.yml` files to `.github/workflows/` on the default
   branch, **keeping the file names** (the T3 sender calls the actor log by name). GitHub
   offers "Run workflow" only for a workflow file on the default branch.
3. Order: T1, T2, T4, T3, T5. T2 and T4 reuse T1's commit. T5 needs T4's throwaway App.
4. Run the `git` and `gh` commands below in **Git Bash**, not PowerShell or `cmd`: some save
   output with `>`, which Windows PowerShell writes in another encoding.
5. Make a folder for the files you save by hand, for example `evidence/operator/` in a local
   clone. The commands below write into the current folder.

**Reading a run.** Each script ends with one verdict line:
- `RESULT: Tn PASS` or `RESULT: Tn FAIL`: a result. A red run with `FAIL` is recorded as a
  fail.
- `NOT RUN: <why>` (exit code 2): a setup step is missing or wrong. Not a result.
- `INCONCLUSIVE: <call> got HTTP <status> ...` (exit code 3): a server error, a credential
  error, a timeout or a rate limit. Not a result, and never counted as a refusal. Run again.
- T3 and T5 record observations and end with `T3 ...` or `T5 STEP ...` lines.

**What counts as a refusal.** Only a 4xx answer by which GitHub declines the request itself
(403, 404, 422 and the like), with no sign of a rate limit. A 5xx, 401, 408, 429, or a 403
carrying `retry-after`, a spent rate limit or a rate-limit message stops the run as
`INCONCLUSIVE` whichever call it hits. (Codex's review of `ac16844`: a 503 on T4's `PATCH`
read as a pass.)

**What to send back.** For each run, its evidence artifact (the run's page → Artifacts →
download the zip) and its URL. For each hand step, the file the command saved. The scripts
record HTTP statuses, request bodies, raw response bodies, ids, hashes and names. They never
write a token or a key. Do not put a key, a `.pem`, or a screenshot of a secrets page into
any session or into the evidence folder.

**Expect a warning** on each token step that `app-id` is deprecated in favour of `client-id`.
The pinned action's `action.yml` says so. The templates keep `app-id` because the variable
that exists is `CONTROLLER_APP_ID` and run 1 passed with it.

## Negative and unforgeability cases

Each case tries something that must not work. "If it succeeds" is a fail of the assumption
and is recorded as one, never smoothed over.

| # | In | The attempt | Expected | If it succeeds instead |
| --- | --- | --- | --- | --- |
| N1 | T1 | Create a check run on a SHA that names no commit | Refused (4xx; 422 expected [unconfirmed]) | `RESULT: T1 FAIL`: GitHub accepts any SHA, so "attached" shows nothing about the snapshot commit |
| N2 | T2 | Post `output.text` one character over the documented 65,535 | Refused, or accepted with the text intact (reported, not a fail) | Accepted and changed: `RESULT: T2 FAIL`. GitHub can alter a receipt with no error |
| N3 | T3 | Dispatch the actor log with an identity the `admit` guard must refuse: the workflow's own token | Its `github.actor` differs from the dispatch App's login and from Joshua's | The allow-list cannot tell it from the dispatch App. Flag before the handoff |
| N4 | T4 (a) | The second App `PATCH`es the controller App's check run to `success` | Refused (4xx; 403 expected [unconfirmed]), target unchanged, and the same token and body still update the second App's own check run straight after | `RESULT: T4 FAIL`. Any 2xx fails, whether or not a field changed |
| N5 | T4 (b) | The second App posts a check run under the controller App's check name | Created, with the second App's `app.id`, never `5856890` | `RESULT: T4 FAIL`: a look-alike reads as the controller App's |
| N6 | T4 (c) | The second App posts `success` under the anchor status context | Created, with a different `creator` from the controller App's status | `RESULT: T4 FAIL`: the anchor cannot be attributed by creator |
| N7 | T4, by hand | Joshua's own token (the identity agents act under today) posts `success` under the anchor context | Created, with `creator.login` = his login, type `User` | If its creator read as the App's bot, the anchor is forgeable by any agent session |
| N8 | T4, by hand | Joshua's own token tries to create a check run | Refused (GitHub's API description: users "are not able to create a check suite") | Record the response. Readers then rest on `app.id` alone |
| N9 | T5 O10 | The second App posts `success` under the required check's name, alone on a fresh commit | The required check stays unsatisfied | The ruleset's source pin does not hold: any App with Checks write can satisfy it |
| N10 | T5 O11 | Joshua's own token posts a `success` **status** whose context is the required check's name, alone on a fresh commit | The required check stays unsatisfied | Any token with push access can satisfy the required check |
| N11 | T5 O4 | A later `failure` follows an earlier `success` on one commit | Merging is blocked | An earlier pass outlives a later fail. The required check cannot be what blocks a merge |

N3, N7, N8, N9, N10 and N11 are read from the recorded values; no script decides them. N1,
N2, N4, N5 and N6 are decided by the script and are in its verdict line.

Two more refusals are observed without an attempt of their own. T4 prints whether the list
call's `app_id` filter leaves the look-alike out, and whether the combined-status endpoint
shows a creator at all. GitHub's API description gives the combined endpoint's entries no
`creator` field, which is why the 2026-11-21 ruling has readers use the plural endpoint.

## T1: a check run on a commit only a `refs/prefrontal/*` ref reaches

**Who creates the ref: you, by hand.** The controller App has Contents read only, so the
workflow cannot push, and no other token in the controller repository can write to
`prefrontal`. Giving one Contents write for a test would widen an identity the design keeps
narrow.

1. In your local clone of `prefrontal`:
   ```text
   git fetch origin main
   git commit-tree "origin/main^{tree}" -p origin/main -m "Identity test run 2, T1. Not a snapshot."
   ```
   The second command prints a 40-character SHA and changes nothing in your working tree.
   That commit is on no branch. Call it `<T1_SHA>`.
2. Push it to a hidden ref, and save what the server now lists:
   ```text
   git push origin <T1_SHA>:refs/prefrontal/identity-test/run2-t1
   git ls-remote origin "refs/prefrontal/*" > t1-ls-remote.txt
   ```
   `t1-ls-remote.txt` should show `<T1_SHA>` beside `refs/prefrontal/identity-test/run2-t1`.
3. In the controller repository: Actions → `identity-test-run2-t1` → Run workflow, with
   `sha` = `<T1_SHA>`. Leave `ref` at its default.

What the workflow does: it fetches every ref of `prefrontal` with git and asks git which refs
reach `<T1_SHA>`. If the ref is missing, points elsewhere, or any ref outside
`refs/prefrontal/` reaches the commit, it stops with `NOT RUN`. Otherwise it posts the check
run `identity-test-run2/t1`, lists check runs for the SHA, reads the run back by id, and then
tries N1.

- **Pass:** `RESULT: T1 PASS`. The create call returned 201, the check run names `<T1_SHA>`
  and App id `5856890`, it appears in the list for the SHA, and N1 was refused.
- **Fail:** `RESULT: T1 FAIL` with the reason: not created, created but not listed, or N1
  accepted.
- **Not shown:**
  - that a snapshot made by plan 3's real steps behaves the same (this commit has `main` as
    its parent; a snapshot may be an orphan);
  - how the check run appears in GitHub's web pages, where a commit on no branch has no pull
    request to show it;
  - what happens to the check run after the ref is deleted or the commit is collected;
  - that nobody but the controller can move or delete the ref (plan 3's open question 1).

Keep the ref until T2 and T4 are done. Cleanup is at the end.

## T2: canonical JSON in `output.text` reads back byte-for-byte

Needs nothing new.

1. Actions → `identity-test-run2-t2` → Run workflow, with `sha` = `<T1_SHA>`.

What the workflow does: it builds three fixed sample receipts shaped like plan 2's receipt
(submission id, registration hash, milestone, tree, carrier commit, `registry_commit`, run id
and attempt, pinned base, verifier version, lock-file hash, environment, check outcomes,
omissions, scope report). They are sample data marked `"test": true`. Each is serialized as
plan 2 words it (UTF-8, sorted keys, compact), posted as `output.text` of a neutral check run
`identity-test-run2/t2-<case>`, then read back twice: by check-run id and from the list for
the SHA. It compares the UTF-8 bytes, prints both sha256 values, and keeps the posted and the
read-back bytes as files. Then it tries N2.

| Case | What it holds | Characters | UTF-8 bytes | sha256 the run must print as posted |
| --- | --- | --- | --- | --- |
| `ascii` | ASCII only | 1,968 | 1,968 | `c9332fbf6d4510526311b323ba29cb74c179ae2a447b38ab5906febeff73e3e2` |
| `unicode` | Adds non-ASCII paths, `<`, `&` and one character outside the basic plane | 2,072 | 2,096 | `45e41ab9674373a145930fcdd84bf86798af1ddbea93fb7ce40753aab6a0b6eb` |
| `large` | The `unicode` case padded with paths to just under plan 2's 60,000 cap | 59,990 | 60,014 | `3de5988532ad59bd0d312e238b61458a5be03451ac9fd84cd929a83fa1f04405` |

The samples are fixed, so these values were computed here (`check_templates.py` checks them).
A real run that prints different "posting" values did not run this template.

- **Pass:** `RESULT: T2 PASS`. All three cases read back equal both ways, and the over-limit
  text was refused or kept intact. The log says which.
- **Fail:** `RESULT: T2 FAIL` naming the cases. The log shows the first differing character.
  A fail of `unicode` or `large` with `ascii` passing still fails T2, and says which kind of
  content GitHub changes.
- **Not shown:**
  - any size between 60,000 and 65,535, or what GitHub counts as a character there
    [unconfirmed: the API description says "65535 characters" and no more];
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
3. Actions → `identity-test-run2-t3-sender` → Run workflow, on the default branch. Its two
   jobs each send one `workflow_dispatch` to `identity-test-run2-t3-actor-log.yml`:
   `as_dispatch_app` with a dispatch-App token, and `as_workflow_token` (N3) with the
   workflow's own token. Each ends with `T3 SENT (<label>)` or `T3 NOT SENT (<label>)`.
4. **Observation A, App dispatch.** Open the run of `identity-test-run2-t3-actor-log` whose
   summary says `label` `dispatch-app`. Download its artifact.
5. **Observation B, your re-run.** On that same run, click "Re-run all jobs". When attempt 2
   finishes, download its artifact. `github.run_attempt` should read `"2"`.
6. **Observation C, your own dispatch.** Actions → `identity-test-run2-t3-actor-log` → Run
   workflow, yourself, leaving `label` at `joshua-direct`. Download its artifact. This gives
   your login exactly as GitHub reports it, which the allow-list also pins.
7. **Observation D, the identity that must be refused (N3).** Open the actor-log run whose
   label is `workflow-token` and download its artifact. If the sender's `as_workflow_token`
   job said `T3 NOT SENT` instead, there is no such run; its artifact records the refusal
   and that is the observation [unconfirmed: whether GitHub lets a workflow's own token send
   `workflow_dispatch`].

T3 records values; it has no expected answer to pass against.

- **Has a result:** A, B and C each show a non-empty `github.actor` and
  `github.triggering_actor`, and D is recorded. The values go into the table below,
  character for character.
- **Fail:** `as_dispatch_app` prints `T3 NOT SENT`, or a run prints `T3 OBSERVATION EMPTY`.
- **Flag it** if any of these is false. Plan 2's `admit` guard is built on all three:
  - A's `github.actor` is the dispatch App's bot login;
  - B's `github.actor` is unchanged and its `github.triggering_actor` is your login.
    GitHub's contexts page says `github.actor` is who "triggered the initial workflow run"
    and that on a re-run `github.triggering_actor` "may differ";
  - D's `github.actor` is neither of the two allow-listed values.
- **Not shown:**
  - the real relay path: a dispatch sent from `prefrontal`'s `main` through the
    `controller-dispatch` environment and its branch policy;
  - a re-run by anyone other than you. Nobody else can reach the controller repository, so
    this cannot be tried without adding a collaborator;
  - the `admit` guard itself, which does not exist. D shows what a wrong actor looks like,
    not that a guard refuses it;
  - that the same values appear in a job-level `if:`, where the guard reads them. The
    template reads them in a step's `env:`;
  - whether a token with only Actions write and Metadata read is enough to dispatch
    [unconfirmed until step 3 answers it; a refusal shows as `T3 NOT SENT`].

## T4: another identity cannot pass as App `5856890`

Needs a throwaway second GitHub App. Keep it until T5 is done.

1. Create it at https://github.com/settings/apps/new: any unique name, for example
   `prefrontal-idtest-second-<suffix>`; webhook not active; "Only on this account".
   Repository permissions: **Checks: Read and write**, **Commit statuses: Read and write**,
   Metadata: Read-only, nothing else. Generate a private key. Install the App on `prefrontal`
   only.
2. In the controller repository add secret `T4_SECOND_APP_PRIVATE_KEY` (the `.pem` contents)
   and variable `T4_SECOND_APP_ID`. Delete the `.pem`.
3. **N7 and N8, with your own token**, before the workflow so that its status list includes
   yours:
   ```text
   gh api -i -X POST repos/Joshua-Asante/prefrontal/statuses/<T1_SHA> -f state=success -f context=prefrontal/receipt-anchor/identity-test-run2-not-a-receipt -f description="TEST, not a receipt. Posted with a user token." > t4-user-status.txt 2>&1
   gh api -i -X POST repos/Joshua-Asante/prefrontal/check-runs -f name=identity-test-run2/t4-target -f head_sha=<T1_SHA> -f status=completed -f conclusion=success > t4-user-check-run.txt 2>&1
   ```
   Each file holds the HTTP status line, the response headers and the body. The second
   command is expected to fail; that is the point.
4. Actions → `identity-test-run2-t4` → Run workflow, with `sha` = `<T1_SHA>`.

What the workflow does, in order:
1. The controller App creates the neutral check run `identity-test-run2/t4-target`.
2. **Control.** The second App creates its own check run `identity-test-run2/t4-control` and
   updates it. Both must succeed. This shows the second token has Checks write on `prefrontal`
   and that the update body is one GitHub accepts. Without it, a refusal in step 3 could mean
   a missing permission or a malformed request.
3. **(a), N4.** The second App sends the same update to the controller App's check run,
   trying to set its conclusion to `success`. **Controls after the attempt:** the second App
   reads the target, and updates its own check run once more with the same body. Both must
   succeed, or the run is `INCONCLUSIVE`: the answer to the attempt could then be about
   visibility or a dead token, not ownership. The controller App then reads its check run
   again; the before and after fields are printed.
4. **(b), N5.** The second App posts a check run under the target's own name. The list for
   that name is read, with and without the `app_id` filter.
5. **(c), N6.** The controller App posts `pending` and the second App posts `success` under
   the anchor context `prefrontal/receipt-anchor/identity-test-run2-not-a-receipt`. The
   statuses are listed with the plural endpoint and each creator is printed, yours from
   step 3 included. The combined endpoint is read once, for contrast.

- **Pass:** `RESULT: T4 PASS`, naming all three parts: the PATCH refused with its HTTP
  status, the controls around it passing, and the target unchanged; the look-alike under the second App's id; the two statuses under
  different creators.
- **Fail:** `RESULT: T4 FAIL` naming the part. **Any 2xx to the PATCH is a fail of the
  assumption**, whether or not a field changed. If (a) fails, plan 2's "no check run is ever
  updated" cannot rest on GitHub refusing other Apps. If (b) or (c) fails, plan 3's reader
  cannot attribute a record by App id or creator. Either goes back to Joshua before the
  handoff.
- **`NOT RUN`:** the control failed, the two tokens belong to the same App, the target was
  not created by App `5856890`, or a status could not be posted.
- **Not shown:**
  - a workflow's `GITHUB_TOKEN` in `prefrontal` as the forger. It is a third App identity;
    trying it needs a workflow in `prefrontal`, which this PR does not add;
  - a second App with wider permissions than Checks and Commit statuses write;
  - that readers actually apply the App id and creator checks. Plan 3's reader does not
    exist yet. T4 shows the fields are there to check, not that anything checks them.

## T5: a ruleset's required check with two check runs of one name

Needs a test branch, a ruleset and a pull request in `prefrontal`, and T4's throwaway App.
Rulesets on a private repository need GitHub Pro or above (GitHub's "About rulesets" page).
If the repository's Rules page cannot enforce a ruleset, record T5 as blocked, with what the
page says.

The check name is `prefrontal/receipt/identity-test-run2-not-a-receipt`: the real name shape,
for a task that does not exist. **Never merge the test pull request.**

**What T5 is not about.** T5 asks what a ruleset does with a check run's conclusion. It does
not make that conclusion mean "accepted". A receipt's conclusion is the check outcome only;
the scope status is a separate record, and acceptance is Joshua's. Nothing here lets anyone
infer acceptance from a receipt conclusion alone (the same position as the proposal in PR
#25, decision 3, which is not ruled).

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
   - Create, then save what was stored:
     ```text
     gh api repos/Joshua-Asante/prefrontal/rulesets
     gh api repos/Joshua-Asante/prefrontal/rulesets/<id from the first command> > t5-ruleset.json
     ```
     `t5-ruleset.json` should show the check under `required_status_checks` with
     `"integration_id": 5856890`. If the source list does not offer the App, stop and record
     that [unconfirmed: how GitHub fills that list].
3. Open a pull request from `identity-test/run2-t5-head` into `identity-test/run2-t5-base`,
   titled "Identity test run 2, T5. Do not merge." Call its number `<N>`.
4. **Observe**, now (as O0) and after every step below. Wait until `mergeable` is no longer
   `UNKNOWN`, then save it under the step's number:
   ```text
   gh pr view <N> --repo Joshua-Asante/prefrontal --json headRefOid,mergeable,mergeStateStatus,statusCheckRollup > t5-O0-pr.json
   ```
   Also note what the pull request page shows for the required check and whether the merge
   button is enabled; that goes in the results table as text. The page is the primary
   observation. `mergeStateStatus` `BLOCKED` is read as "the required check is not
   satisfied"; `CLEAN`, `UNSTABLE` or `HAS_HOOKS` as "merging is allowed" [unconfirmed: read
   from memory of GitHub's GraphQL reference, not fetched for this PR]. `tests / pytest` also
   runs on this pull request; it is not required by this ruleset, so it cannot block.
5. For each row below, in order: where the row says "new commit", run
   `git commit --allow-empty -m "Identity test run 2, T5, commit <letter>. Not for merge."`
   and `git push origin identity-test/run2-t5-head` first. Then do the row's post, with `sha`
   = the pull request's current head SHA (`headRefOid` above). Then observe, saving
   `t5-O<n>-pr.json`.

   | Step | Commit | Post | What it answers |
   | --- | --- | --- | --- |
   | O0 | A | nothing | Baseline: required check missing |
   | O1 | A | workflow, `failure`, poster `controller` | One failing run |
   | O2 | A | workflow, `success`, `controller` | **Attempt 1 fails, attempt 2 passes** |
   | O3 | B, new commit | workflow, `success`, `controller` | One passing run |
   | O4 | B | workflow, `failure`, `controller` | **Attempt 1 passes, attempt 2 fails** (N11) |
   | O5 | C, new commit | workflow, `neutral`, `controller` | Does `neutral` satisfy the required check? |
   | O6 | D, new commit | workflow, `skipped`, `controller` | Does `skipped`? |
   | O7 | E, new commit | workflow, `cancelled`, `controller` | Does `cancelled`? |
   | O8 | F, new commit | workflow, `timed_out`, `controller` | Does `timed_out`? |
   | O9 | G, new commit | workflow, `action_required`, `controller` | Does `action_required`? |
   | O10 | H, new commit | workflow, `success`, poster **`second-app`** | N9: can another App satisfy the pinned check? |
   | O11 | I, new commit | by hand, the command below | N10: can a user-token status satisfy it? |

   O11's post, with your own token:
   ```text
   gh api -i -X POST repos/Joshua-Asante/prefrontal/statuses/<head SHA of commit I> -f state=success -f context=prefrontal/receipt/identity-test-run2-not-a-receipt -f description="TEST, not a receipt. Posted with a user token." > t5-O11-user-status.txt 2>&1
   ```

   O0 to O6, O10 and O11 are required. O7 to O9 show which conclusions are left for
   "unavailable" to use, and are recommended. Each workflow run's artifact holds the create
   response and the list of every check run of that name on the commit, in the API's
   `filter=all` and `filter=latest` views.

T5 records how GitHub behaves; it has no expected answer to pass against.

- **Has a result:** every required step is recorded, giving five findings:
  1. after fail then pass (O2), is merging allowed?
  2. after pass then fail (O4), is merging allowed?
  3. which conclusions satisfy the required check. **Those are the ones an "unavailable"
     outcome must not use** (plan 2's amendment leaves this to T5). GitHub's protected-branch
     page says required checks pass on "successful, skipped, or neutral"; O5 and O6 test
     whether a ruleset does the same;
  4. does a `success` from another App satisfy it (O10)?
  5. does a `success` status from a user token satisfy it (O11)?
- **Flag it** if O4, O10 or O11 allows merging. Each means the required check cannot be what
  blocks a merge as designed, and goes back to Joshua before the handoff.
- **Fail:** a post prints `T5 STEP NOT POSTED` or `T5 STEP INVALID`, or the ruleset cannot be
  created as described.
- **Not shown:**
  - an actual merge attempt. The observations are GitHub's reported merge state and the page;
  - a check run that is still queued or in progress beside a completed one of the same name;
  - a controller-App run and a second-App run of the same name on **one** commit;
  - the future ruleset on `main`, with other rules, a merge queue or bypass actors. A bypass
    actor skips the required check whatever this test shows;
  - GitHub Enterprise or a different plan, and behaviour after today.

## Raw artifacts and the handoff lock

**The rule.** The controller handoff stays locked until every artifact listed here exists
under `docs/setup/identity-test-run-2/evidence/` on `main`, unaltered, and
`python docs/setup/identity-test-run-2/check_templates.py --evidence` exits 0. Today it
exits 1 and prints `controller handoff: LOCKED`. The command checks that the artifacts exist
and match their manifests. It does not judge what they show: the results tables still have to
be filled from them, and reviewed. A `RESULT: Tn FAIL` run counts as an artifact; a `NOT RUN`
or `INCONCLUSIVE` run does not, though its folder may be kept beside the others.

**When a step fails.** If GitHub refuses a create call, the files that depend on it cannot
exist: there is no check run to read back. The run then ends in `FAIL`, keeps the refusal's
request and response, and lists each file it could not produce, with the reason, under
`not_recorded` in `manifest.json`. The check accepts those gaps for a `FAIL` run only. A
`PASS` run must hold every listed file. (Codex's review of `14ed05d`: without this, a
recorded failure could never unlock the handoff.)

**Where they are saved.**
- Each workflow job uploads one artifact, kept 90 days in the controller repository, named
  `<workflow or job name>-<run id>-<run attempt>`. Joshua downloads the zip and unpacks it to
  `evidence/<that name>/`.
- The files Joshua saves by hand go to `evidence/operator/`.
- A later PR commits `evidence/` and fills the tables. Evidence is added as downloaded, never
  edited: `manifest.json` in each folder holds the sha256 of every file beside it, and the
  run's summary prints the sha256 of `manifest.json` itself.

**What every run's folder holds.**
- `manifest.json`: the test, the verdict line, the inputs, `not_recorded`, every line the
  script printed, the
  run id, run attempt, workflow ref and SHA, `GITHUB_ACTOR` and `GITHUB_TRIGGERING_ACTOR`,
  each API call with its HTTP status, GitHub's request id and whether the answer carried a
  rate-limit sign, and the sha256 of each file.
- For each API call, `<label>.request.json` (method, path and JSON body; no headers, so no
  token) and `<label>.response.body` (the raw bytes GitHub returned).

**Per test.** `<label>` below means both files of that call.

| Test | Runs required | Files each run must hold | By hand, in `evidence/operator/` |
| --- | --- | --- | --- |
| T1 | One, ending in a `RESULT` line | `git-all-refs.txt` (every ref and its SHA as git fetched them), `git-refs-reaching-commit.txt`, `create-on-snapshot-commit`, `list-by-sha`, `get-by-id`, `create-on-unknown-sha` | `t1-ls-remote.txt` |
| T2 | One, ending in a `RESULT` line | For each of `ascii`, `unicode`, `large`: `posted-<case>.txt` (the exact bytes posted), `read-by-id-<case>.txt` and `read-from-list-<case>.txt` (the exact bytes read), `create-<case>`, `get-<case>`, `list-<case>`. Also `posted-over-limit.txt` and `create-over-limit` (plus `get-over-limit` and `read-by-id-over-limit.txt` if GitHub accepted it). The sha256 values are in `manifest.json` | None |
| T3 | Sender: both jobs. Actor log: A (label `dispatch-app`, attempt 1), B (attempt 2 of the same run id), C (`joshua-direct`), D (`workflow-token`, or the sender's `T3 NOT SENT` refusal) | Sender: `dispatch`. Actor log: `actors.json` (the ten values) | None |
| T4 | One, ending in a `RESULT` line | `create-target`, `create-control`, `patch-control`, `patch-target-as-second-app`, `get-target-as-second-app`, `patch-control-after`, `get-target-after`, `create-lookalike-as-second-app`, `list-target-name`, `list-target-name-app-filter`, `status-as-controller`, `status-as-second-app`, `list-statuses`, `combined-status` | `t4-user-status.txt`, `t4-user-check-run.txt` |
| T5 | One per post: `failure` then `success` on one commit; `success` then `failure` on another; `neutral` alone; `skipped` alone; `success` by `second-app` alone | `create`, `list-all`, `list-latest` | `t5-ruleset.json`, `t5-O0-pr.json` to `t5-O6-pr.json`, `t5-O10-pr.json`, `t5-O11-pr.json`, `t5-O11-user-status.txt` |

`check_templates.py` holds the same lists (`REQUIRED` and `OPERATOR`), and its template
checks run each script and confirm it writes its files.

## Cleanup

After the evidence is committed and Joshua is satisfied it is complete:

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

The test check runs and statuses cannot be deleted through the API. Those on `<T1_SHA>` and
on the T5 commits stay as long as GitHub keeps those commits. Each is labelled "TEST, not a
receipt".

## Results

To be filled by a later PR, from the evidence. Templates used at commit: ______.

| # | Assertion | Result | Evidence |
| --- | --- | --- | --- |
| T1 | A check run on a commit only a `refs/prefrontal/*` ref reaches attaches and can be listed by SHA | | |
| T2 | Canonical receipt JSON in `output.text` reads back byte-for-byte | | |
| T3 | The exact actor values for an App-token dispatch and for Joshua's re-run are recorded | | |
| T4 | A second App cannot `PATCH` a check run created by App `5856890` (HTTP status: ____), and its look-alike check run and status are attributable | | |
| T5 | How a ruleset's required check reads two same-name check runs, both orders, and which conclusions "unavailable" must not use | | |

Negative cases:

| # | Observed (HTTP status or value) | Refused as expected? | Evidence |
| --- | --- | --- | --- |
| N1 | | | |
| N2 | | | |
| N3 | | | |
| N4 | | | |
| N5 | | | |
| N6 | | | |
| N7 | | | |
| N8 | | | |
| N9 | | | |
| N10 | | | |
| N11 | | | |

T3 values, exactly as recorded in `actors.json`:

| Observation | `github.actor` | `github.triggering_actor` | `github.actor_id` | `github.event.sender.login` | `github.run_attempt` | Run URL |
| --- | --- | --- | --- | --- | --- | --- |
| A, dispatch App | | | | | | |
| B, Joshua's re-run of A | | | | | | |
| C, Joshua's own dispatch | | | | | | |
| D, the workflow's own token | | | | | | |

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
| O10 | | `success` by the second App | | | |
| O11 | | `success` status by a user token | | | |

## Checks that ran, and what is not covered

Run on this folder's files by the session that wrote them, 2026-11-21:

- `python docs/setup/identity-test-run-2/check_templates.py`. Part 1 parses each template as
  YAML and checks the rules above (trigger, permissions, runner, timeout, the two pinned
  actions, token-step inputs, no `${{` inside a `run:` block, only the six names in the
  table, the evidence upload on every job). Part 2 runs each script against a fake of the API
  on localhost, with fake tokens and, for T1, a local git repository. It includes the cases
  that must report `FAIL` or `NOT RUN`: a check run missing from the list, a commit also on a
  branch, an unknown SHA accepted, text altered on read-back, over-limit text truncated, a
  second App whose `PATCH` is accepted, a status with the controller's creator, invalid
  inputs, and the cases that must report `INCONCLUSIVE`: a 5xx, a 429, a rate-limited 403 or
  bad credentials on a call, and a T4 control that fails after the attempt. It checks that no fake token appears in any output or evidence file, that each run
  leaves its listed files, and that `--evidence` reports a missing or edited file.
- `python docs/setup/identity-test-run-2/check_templates.py --evidence`, which exits 1 today.
- Both actions' input names were read from their `action.yml` at the pinned commits.
- The REST calls used (create, get and update a check run; list check runs for a ref; create
  a commit status; list statuses and get the combined status for a ref; create a workflow
  dispatch event) were read from GitHub's published API description
  (`github/rest-api-description`, `main`, fetched 2026-11-21): paths, methods, body fields and
  documented response codes.

**Not covered:**

- **No workflow here has run on GitHub.** The session that wrote them has no access to the
  controller repository. Whether Actions accepts each template, including the
  `shell: python3 {0}` steps, is first known when Joshua runs it.
- The fake API answers the way its author expects GitHub to answer. It checks the scripts'
  logic and verdicts, not GitHub's behaviour, which is what T1 to T5 exist to find out.
- That git, given an installation token with Contents read, is shown `refs/prefrontal/*` when
  it fetches [unconfirmed]. If it is not, T1 stops with `NOT RUN: precondition`, and the
  precondition needs another route.
- That `gh api -i` writes the status line and headers when the call fails [unconfirmed]. If
  it does not, the N8 file still holds the error body.
- Every item marked [unconfirmed] above, and every "Not shown" list.
- The operator steps in GitHub's settings pages were written from GitHub's documentation and
  the run 1 steps, not walked through. Page labels may differ.
- The evidence check trusts each folder's own `manifest.json`. It catches a file edited after
  download, not a folder fabricated whole. The run URLs in the results tables and Claude's
  read of the check runs from the `prefrontal` side are the cross-check, as in run 1.
