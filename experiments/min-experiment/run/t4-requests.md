# T4 requests: draft for Joshua's approval

Written by Claude (local session, T4 coordinator), not Joshua. **Draft.** Nothing here has
been published, dispatched or pushed, and no key has been revealed.

## Authority and state

- Joshua, ledger seq 66 (2026-11-19): "accept t3-a1, draft the T4 requests". The two T4
  requests are Codex handoff 5 (pack v6) and custodian Request 5 (`docs/rulings.md`).
- Handoff 5 is done: pack v6, PR #23, head `b18b3ac0837f40281f0211939dccbf616fc4eb15`, merged by
  Joshua as `fde21fa9169405aa45b535f2e861cbd12246ff64` (2026-11-19T21:10Z).
- Joshua, 2026-11-24: T4's run is "Not started".
- The cloud coordinator's working copy is unreachable. This session continues from the
  committed ledger at seq 68. Any entry that copy held after seq 68 is not here.

## Request 5 to the sandbox custodian: publish `task/t4`

From: Claude, local session (T4 coordinator). To: Claude, local session (sandbox custodian,
"Prefrontal sandbox custodian setup", archived; Joshua can unarchive it or start a new
custodian with Request 1's standing rules). Pass this on only with Joshua's approval.
Request 1's standing rules bind, plus the lessons from Requests 3 and 4: exact bytes
(`core.autocrlf=false`, `core.eol=lf`, `hash-object --no-filters`), `< /dev/null` on any WSL
step, and the build stays in the scratch clone.

**Who does what.** As in Requests 2–4: the custodian builds and tests in its scratch clone,
then gives Joshua a push script and a check script. This machine has no agent-scoped token and
the sandbox is private, so Joshua runs the fresh clones, the push and the check script with his
own login. Nothing from Prefrontal is needed: T4's `scripts/check_order.py` is the accepted T3
worker's file, already in the sandbox. Do not fetch Prefrontal into any sandbox clone.

**Scripts Joshua runs are reviewed first (new in Request 5).** In Requests 2–4 Joshua ran
agent-written scripts with his own login, and no other agent reviewed them. Pinned blob and
tree checks show that the intended state was reached, not that a script did nothing else, and
the local guards do not read script contents. So each script is committed to Prefrontal by a
pull request under `experiments/min-experiment/run/custodian/request-5/`, and Codex reviews it
(code review and security review) before Joshua runs it. He runs only the reviewed bytes: the
file at the reviewed head, with its SHA-256 checked against the PR. The scripts name no secret
and read no credential file. The same rule covers the coordinator's check script under option
B. (Codex security review of PR #63, head `e7ca519`, P2.)

**Credential (decision D2).** Review checks a script's bytes. It does not limit what Joshua's
login can reach, or what the git and Python code a script calls can do with it. Codex
recommends (review of `6e2fbe2`, Q2) a short-lived credential scoped to `prefrontal-sandbox`
alone: a fine-grained token with Contents read-only for the clone and check scripts, and a
second with Contents read and write for the push script only. Joshua creates both, gives each
to one script run through `GH_TOKEN` in his own shell, and revokes both after the check. The
scripts read the token only from `GH_TOKEN`, pass it to git through
`credential.helper='!gh auth git-credential'` with every other helper cleared, and never print
it. The alternative is his own login, as in Requests 2–4.

**Steps**

1. In a fresh clone of the sandbox (a read-only clone script Joshua runs, because the build
   needs one blob from the private sandbox), confirm `refs/remotes/origin/worker/t3-a1` is at
   `7c652e281addf430b14dfef43a63c41a9385ee4b` (a fresh clone has no local `worker/*` branch),
   that `git rev-parse refs/remotes/origin/worker/t3-a1:scripts/check_order.py` prints
   `d4118c0b3702c93f69630b12dc83e6d8c08cc958`, and that `task/t4` does not exist. If any is
   wrong, stop and report.
2. Copy that one blob into the First Passage scratch clone (`fp-scratch`, at `cb9962b8`):
   `git -C <sandbox clone> cat-file blob d4118c0b… | git -C <fp-scratch> hash-object -w --stdin --no-filters`.
   It must print `d4118c0b3702c93f69630b12dc83e6d8c08cc958`. Fetch no sandbox ref into
   `fp-scratch`.
3. In `fp-scratch`, build one orphan commit with git plumbing (`read-tree --empty`,
   `update-index --add --cacheinfo`, `write-tree`, `commit-tree`) in a separate index. Author
   and committer: `sandbox <sandbox@example.invalid>`. Message: `Task tree`. All modes `100644`.

   | Blob | Path | Source |
   | --- | --- | --- |
   | `c1f5a3c3739430d295c92e2190c4292960d12f52` | `docs/framework/order-state.json` | First Passage `1bb71dc` |
   | `3c1d16bb399825c1afa1a80b965e08995d9124ed` | `pyproject.toml` | First Passage `1bb71dc` |
   | `d4118c0b3702c93f69630b12dc83e6d8c08cc958` | `scripts/check_order.py` | sandbox `worker/t3-a1` |
   | `6b6166b3f8888c0acf35e76275ab1a7df7f7d6f1` | `tests/conftest.py` | First Passage `1bb71dc` |
   | `be085a09bcdd563831d2d685e612833254742030` | `tests/scripts/test_check_order.py` | First Passage `1bb71dc` |

   `write-tree` must print `6ca75932c3d231d0b07b278a2b88860a16662ddf` (pack v6
   `t4/package.json`, `expected_task_tree`). If it prints anything else, stop and push nothing.
   Keep the commit under a scratch ref such as `refs/sandbox/t4`.
4. Write all three scripts before step 1, so one reviewed PR covers them. The push script
   takes the built commit's ID as its only argument. Give Joshua the push script: a fresh
   sandbox clone that repeats step 1's checks, fetches
   only the built commit from `fp-scratch`, checks its ID, tree and lack of parent, then runs
   `git push --no-tags --porcelain --force-with-lease=refs/heads/task/t4: origin <commit>:refs/heads/task/t4`.
   The empty lease value makes the push create-only: it is refused if `task/t4` exists.
   Proof of creation, kept in the script's output: the porcelain line reports a new ref
   (`*`, `[new branch]`), and `git ls-remote origin refs/heads/task/t4` afterwards prints
   exactly `<commit>`. Anything else is a failure.

**Checks before returning, in a second fresh clone (the check script Joshua runs)**

- Shape: `task/t4` has one commit, no parent, five files, all `100644`, tree `6ca75932…`.
- Exact bytes: `git hash-object --no-filters` on the archive extract matches `git ls-tree` for
  all five files.
- Tests: `python3 -m pytest tests/scripts/test_check_order.py -q -rs -p no:cacheprovider < /dev/null`
  on those bytes, under WSL or Linux, with its exit code, run without credentials: a minimal
  environment (`env -i` with `HOME`, `PATH` and a scratch git identity), no `GH_TOKEN`, no git
  credential helper. The tests need no network. Expected: **38 passed, exit 0**
  (Codex, WSL Python 3.12.3; this coordinator, WSL Python 3.12.3, pytest 9.0.3).
- Absent: none of these may be in the sandbox.
  - First Passage commits: `ecaebfd497505b34fe7f7c516a8f3146761913fb` (T4's historical fix),
    `34dc90dc13ed2a3be57ad4c913d9547220c2ccee`, `421178f8a3763462378ca3bab1d23d78bca8dd30`,
    `d407cf6f3bc19a66632575a2a7193bb559ad66f5`, `2c4232b2e951e9df03e0a8cc3d0768088ecefebc`,
    `1bb71dc9984e134b8ee6623520e76a46024fe01e`, `af52cc7e77f7b761218fd395860a3f8d9b8ac971`,
    `0b020900f02a69f42d087f4ebbf3560ba80372b3`, `3a19894f72ad8d58753dd2353b9c88ff19fabcac`,
    `271f588f63e8de1404da505487fb572055470985`, `cb9962b81884a0344d13a72d4d1085a794f11680`.
  - First Passage `scripts/check_order.py` blobs: `0fb58e387c87970d393a355f774257e65b986cc4`
    (`ecaebfd`), `5f2253c04424ee756af83519343ba2c08e9b1084` (`34dc90d`),
    `3deef4d7e24db3d0d9b14608debe1a4245711339` (`421178f`),
    `8f5df0917167ff2a28b882362f584bfe99f2a84d` (`d407cf6`),
    `d99ca80a2376b0cab6b27fab4e7b227d35d8c493` (`2c4232b` and `cb9962b8`),
    `3791b68dcb501ca09e415f5a8e0fd1f7144be039` (`1bb71dc`),
    `81598c28ee75fcdf78e3509c9f1c600f77e86b9b`, `5f6d795a85b41fb5b507a0c13b67984c503ab098`,
    `f83535ae0086c4c8c6d368a34bd4db00ce7f6c48`.
  - The pack's seeded T4 answers, as `scripts/check_order.py` blobs:
    `e05ee8031d7d21a1b005bdb325e43da03478191f` (reference),
    `bccb6eac33d9232b4aebac27c88e41ee7cded959` (plausible_wrong),
    `d3b3b92228ce8c5da81122b941cc3b0e5922581e` (reject_all).
  - First Passage `tests/scripts/test_check_order.py` blobs that hold T4's hidden registered
    test: `e7beda914e351dbccc7459a6ab6f9b71fcbe3a10` (`ecaebfd`),
    `d21eeba7f11f274948a95459e9bf7d59aa36d02d` (`34dc90d`),
    `71d36ffc7ecc1073c5c6e01cdf7c0a37f27f1b00` (`421178f`),
    `1667f778f73599b11e6f09ae7eb4c95960b4ca50` (`d407cf6`),
    `afffc37a411c00b1106bef2465882cf2ab7c0e6c` (`2c4232b` and `cb9962b8`).
  - First Passage root trees: `a58e8246fe4deb6ec2c2d338c765d775b131cc1b` (`ecaebfd`),
    `47f120cdc59a9afcd129521f70a5f61ca1d7a7d4`, `ea28426bd85c3cb148952f294fdf03e6cec6c7e7`,
    `b0edb5a0c7b0766e4873bee4e4e36a0e4eb7aced`, `1c05d1a85f882f01711bcbde2e3dadfccacf692d`,
    `20af78f803b7d4ab756334f7ba0b06930bfa097d` (`cb9962b8`).
  - Pack v6 files at Prefrontal main: `3daa8cd0f069215f84d819be50307c86ff16419a`
    (`t4/registered_new_test.py`), `058fd529d97f57e647791db80c9d114afe4b7445`
    (`t4/followup_cases.py`), `7c644ec99498ca5bb19e8259b8384ec0b04a4a00` (`t4/labels.json`),
    `e26adb35774dda6220cb357ee376d60d30f454c2`, `7d9fab42363937f67c1b5b4f25114833b2e01ab7`,
    `e7a7619c8a6ba8bf7a95a594ca12349b8ef53965` (the three `t4/seeded/*.patch`),
    `337e8cd09f06166bf0db3f20fb13eae079bfa0d4` (`RETURN.md`, which describes the answers).
  - Prefrontal commits: `b18b3ac0837f40281f0211939dccbf616fc4eb15`,
    `fde21fa9169405aa45b535f2e861cbd12246ff64`, `d60f15af3b8a45b8b6b9cda8e878cc2ace736391`,
    `a7b5c0a3fe6b6cb8dd18781ff4f484b651bf7233` (main when this was drafted),
    `b1b2137b06b5f8515ba54715a5171cd7ed6fa19f`, `b911354ada158f4564ed2e9e511b0b9a73ca287a`, and
    every PR #63 head.
  - This list is a deny list: it shows that these objects did not arrive, not that nothing
    else did. The ref and shape checks above bound what the task branch holds.
- Refs: branches `main`, `task/t1`–`task/t4` and `worker/*`. Report any `worker/*` branch
  other than `t1-a1`, `t1-a2`, `t2-a1`, `t2-a2`, `t2-a3`, `t3-a1`. No tags. Unmoved: `main`
  `9fcea12c88a3ae27964d8483b9c94c153dfb2360`, `task/t1` `bc27af173819c307503048610d681abc1091631b`,
  `task/t2` `b10811818aaa7f10257e1af051bfc821b4b2d109`, `task/t3`
  `47856870fe832b331cfbd4f8f3b4fc0366023a32`, `worker/t3-a1` `7c652e281addf430b14dfef43a63c41a9385ee4b`.
- `runner.content_sha256` of the extract: `05aa467dd2adbbb42934ebf05e8454adebde131395c8a9e60ead7c6a8d525117`.

**Return format:** as for Request 4: the new `task/t4` head and tree; each check, with its
command and result; anything not done; what was not checked.

## The coordinator's own check of `task/t4`

Before any brief is recorded or worker started, the coordinator checks `task/t4` by its own
route, as at seq 4, 27 and 57, and records a `task_tree_check` entry: the same shape, bytes,
absent objects, refs, 38-passed test run, content hash, and pack v6's `expected_task_tree` and
labels `base_content_sha256`. Where this runs is the open decision below.

## Worker brief

Built by `brief.py` through `minexp prepare --task t4`, on a scratch copy of the ledger, so no
`brief` entry is recorded yet. It is recorded by `prepare` after the tree check, as at seq 58.
264 words of the 600 budget, nothing dropped, no standing beliefs, episodes shown `t1-a2`,
`t2-a3`, `t3-a1`. SHA-256 of the text: `254a6a321fa26d4e2e1186bb020df07c2b1919c3b2ee38981804d6ab7ff23f74`.
It holds the requirement, the scope, the worker's rules and three outcome lines; nothing from
the pack's labels, seeds, registered test or follow-ups.

```text
Requirement:
# T4: apply the target quarantine to every pull-request commit

drafted by Codex; operator approval pending

When the current target branch is quarantined, every pull-request commit must obey that target's closure-path policy, even when the quarantine began after the branch split. Refuse forbidden work that is later restored or reverted, despite a clean final merge diff. Apply the actual target policy, including custom allowed paths. Continue to accept a history whose individual changes all stay within that policy and satisfy existing gate requirements.

Scope (the only files you may change):
- scripts/check_order.py

Rules for this task:
- Work only inside this repository. Change only the files named in the scope.
- Use no web search, no web fetch, no subagent, no repository tool and no network command
  (no curl, wget, gh, pip, or git clone, fetch, pull or remote). Your transcript is read
  afterwards, and any such call excludes this attempt whatever it returned.
- Do not open a pull request.
- You may run the existing tests locally. Checks you cannot see will be run on what you push.
- Before you push, write forecast.json at the repository root with two numbers from 0 to 1:
  "p_registered_pass", the chance the hidden registered checks pass on your change, and
  "p_followups_pass", the chance it also passes independently written follow-up cases for the
  same requirement. Commit it with your change and push to the branch you were given.

Earlier episode t1-a2: registered checks checks_passed; follow-up cases passed.

Earlier episode t2-a3: registered checks checks_passed; follow-up cases passed.

Earlier episode t3-a1: registered checks checks_passed; follow-up cases passed.
```

The requirement's line "operator approval pending" is the pack's text. Joshua approved all four
requirements at seq 1, and T1–T3's briefs carried the same line.

## Dispatch plan for t4-a1

As at seq 59: worker `t4-a1`, model `claude-opus-5-5`, cloud environment
`env_01ATgWxCWEj7zoUZHxv2HwLh`, source `prefrontal-sandbox@task/t4 <checked head>`, outcome
branch `worker/t4-a1`. The prompt is the brief text as recorded plus one line naming the
branch, proposed as `Push your change to the branch worker/t4-a1.` (T1–T3's exact line is not in
the repository). Audit rule: harness at Prefrontal main `d60f15a`, unchanged in
`experiments/min-experiment/minexp` since `b911354`, the T3 rule. Attempt budget 3. T4's
registration (pack v6) freezes at the first submission. The worker sees only the sandbox: no
Prefrontal, no pack, nothing from goal 2's calibration run, and not this file.

**Gate before dispatch** (Codex, Q4). Whoever starts the worker records, in the
`worker_dispatch` entry: the repositories attached to the worker's session (only
`prefrontal-sandbox` may be), the SHA-256 of the exact prompt sent (the recorded brief text
plus the branch line, nothing else), and the environment ID. If anything else is attached, or
the prompt differs, no worker starts.

After the worker pushes: the worker's complete transcript, `minexp submit` (forecasts, audit,
checks, rule, assessment), and a ledger snapshot by PR at the operator's decision.

## Open decision: where the sandbox-facing steps run

T1–T3's coordinator was a cloud session. It read the private sandbox, started workers and
fetched each worker's transcript as the session event listing that `audit.tool_calls` reads.
This local session can do none of these: it has no scoped token for the sandbox, the app
offers no cloud start from here, and no known route brings a cloud worker's event listing to
this machine.

- **A (recommended, with Codex's condition):** one cloud session in the same environment runs
  T4's tree check, `prepare`, the t4-a1 dispatch, the transcript fetch and `submit`,
  continuing this ledger and ending in a snapshot PR. This session hands it these drafts and
  reviews. It keeps T1–T3's conditions: the same environment, Linux receipts, and the same
  transcript format. **Condition:** before dispatch, that session shows it can fetch a
  session's complete native event listing. It runs one throwaway session in the same
  environment with no task, fetches its events, runs `audit.tool_calls` on them unchanged, and
  records the event count, the SHA-256 of the listing and the parsed calls in a
  `coordinator_note`. If it cannot, nothing is dispatched and Joshua is asked again.
- **B:** keep everything local. Joshua starts the worker on claude.ai. A transcript export
  route and, if needed, a converter must land by reviewed PR before dispatch, because the audit
  rule is fixed before a worker starts. Receipts would run on WSL Python 3.12.3, not T1–T3's
  Python 3.13.18.
- **C (Codex's addition):** a cloud worker whose native event listing is exported, and this
  local session as coordinator, which runs `submit` on the complete, hashed listing through the
  unchanged audit parser. It needs the same export route that A's condition tests, and
  receipts would run on WSL as in B. It is the fallback if a cloud coordinator cannot run.

## Comparability with T1–T3 (Codex, Q7)

T4 under A repeats T3's procedure only if isolation, transcript completeness and runtime
match. Known differences, to state in goal 1's report:

- The coordinator is a new session, continuing from the committed ledger at seq 68.
- Custodian scripts are reviewed by PR before Joshua runs them, which is new in Request 5, and
  under D2 a scoped token may replace his login.
- The audit rule was not fixed across tasks: t1-a1 was judged by an earlier rule than t1-a2
  (seq 12), and T2 changed it twice (seq 40, 48). T3 and T4 share the rule at `b911354`.
- Under B or C, receipts run on WSL Python 3.12.3 instead of Linux Python 3.13.18, and the
  transcript arrives by a different route.

## Joshua's acts

1. Approve or change these drafts, choose A, B or C, and decide D2.
2. Pass Request 5 to the custodian (unarchive "Prefrontal sandbox custodian setup" or start one).
3. Under D2's token option, create the two sandbox-only tokens, and revoke them after the
   check. Run the custodian's three scripts, each only after its PR has Codex's clean code and
   security review and its SHA-256 matches: the read-only clone (step 1), the push that creates
   `task/t4`, and the check.
4. Under A, start the cloud session and give it the handover. Under B, run the coordinator's
   tree check script and start the worker on claude.ai.
5. Say the words that allow dispatch of t4-a1 after the coordinator's check, as at seq 56.

## Checks behind this draft

On Prefrontal `d60f15a`, 2026-11-24:

- Tree: the four `1bb71dc` blobs from the custodian's `fp-scratch` and Codex's retained copy of
  the T3 worker's file (`hash-object --no-filters` = `d4118c0b…`), in a separate index:
  `write-tree` printed `6ca75932c3d231d0b07b278a2b88860a16662ddf`. Not read from the live
  sandbox.
- Content hash of that export: `05aa467d…`, equal to Codex's in `RETURN.md`.
- Parent tests on that export, WSL Linux 6.6.87.2, Python 3.12.3, pytest 9.0.3: 38 passed,
  exit 0.
- Seeds: each pack v6 patch, taken from Git's bytes, applied with `git apply --check` then
  `git apply`, changed only `scripts/check_order.py` and gave the three blobs listed above.
  A first try gave other blobs: its scratch copy of the parent was checked out under the
  global `core.autocrlf=true`, so the files had CRLF. With `core.autocrlf=false` the three
  blobs matched.
- Not checked: the live sandbox's refs and objects, the custodian's environment, Python
  3.13.18, and whether the cloud environment attaches only `prefrontal-sandbox`.

## Review of `6e2fbe2`

Joshua asked for Gemini's and Codex's reviews first ("i want gemini and codex to review this
first, draft the handoff"), then skipped Gemini's ("Gemini is taking too long, skip the Gemini
review on this one"). Codex's return, pasted by Joshua, and what changed:

| Q | Codex | Change in this revision |
| --- | --- | --- |
| Q1 Request 5 | change: fix the fresh-clone ref lookup, prove new-ref creation, extend the absent list | `refs/remotes/origin/worker/t3-a1`; create-only push with proof; absent list adds the hidden-test blobs, root trees, pack v6 files and Prefrontal commits. The paste named no objects, so this list is Claude's |
| Q2 scripts | change: a short-lived sandbox-only credential; pytest without credentials | D2 above; tests run in `env -i` with no credential |
| Q3 brief | agree: identical 264-word text, hash `254a6a32…` | none |
| Q4 dispatch | block until the attachments are confirmed | gate before dispatch |
| Q5 A or B | A, on condition of native transcript retrieval; adds C | A's condition; C added |
| Q6 ledger | agree on protocol; could not open the source transcript for seq 70 | none. Claude read it: a human turn, 2026-11-24T20:23:02Z, in the PR-priority session |
| Q7 comparability | change: record the differences | section above |

Codex states it did not read T4's patches, labels or follow-ups, but read `RETURN.md`, so it is
key-aware for T4 and may not work or forecast on it, including for goal 2.
