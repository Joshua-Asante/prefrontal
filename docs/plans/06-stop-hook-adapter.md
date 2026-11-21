# Plan 6: Claude Code stop-hook adapter

## Goal

Give Claude Code sessions automatic snapshots and milestone continuation through a Stop hook that calls the same command line. The adapter carries snapshots and results and has no authority. It never accepts, never counts attempts, and never decides a stop on its own.

## Spec sections

- Works during the run: level 2, "Trust comes from the runner", and "Continuation needs a presence in the session"
- Longer runs: milestone chains, steps 4 and 5
- Before any build: "One outside ask returns with the adapter" (the Harbor hook test)

## Interfaces

**Hook registration.** The target repo's `.claude/settings.json` gets a `Stop` hook running `python -I .prefrontal/vendor/prefrontal/reflection/adapters/claude_code_stop.py`.

> 2026-11-21: this line is a relative, shell-form path. The update at the end of this plan explains why that is expected to break on Windows without Git Bash and in worktrees, and proposes an exec-form registration. Nothing here is changed until Joshua rules.

**Behaviour.** The hook reads the hook JSON on stdin, then:
- **No active task or chain:** exit 0, and the session stops normally.
- **Active chain or task:** `prefrontal snapshot`, then a submission if the policy in open question 1 says so, then `prefrontal status --json`. The response depends on the controller's statuses only:
  - Rule accepted, with a next milestone: `{"decision": "block", "reason": <next_instruction>}`. The agent continues.
  - Failed, with budget left: block, with the failure summary and the attempts left.
  - Unavailable: block, with "verification unavailable; no attempt counted", or allow, as open question 3 decides.
  - Stopped, budget exhausted, final milestone submitted, or no result: allow the stop, with a message for the operator.
- **`stop_hook_active`:** the loop is bounded by the chain's ceiling in the controller (plan 5), not by the hook.

**`reflection/adapters/claude_code_stop.py`**: `decide(hook_input, chain_state) -> HookOutput` (pure), plus a thin I/O wrapper.

## Files

- `reflection/adapters/__init__.py`, `reflection/adapters/claude_code_stop.py`
- `reflection/adapters/settings.example.json`
- `tests/test_claude_code_stop.py`

## Tests

| Case | Test |
| --- | --- |
| C1 | With a rule acceptance and a next milestone, the hook blocks with the next milestone's text |
| C2, C4 | With the chain stopped, the hook allows the stop and doesn't tell the agent to continue |
| C3 | Milestone not accepted, with budget left: the hook blocks with the failure, and says nothing about acceptance |
| (unit) | The hook never posts statuses and never writes outside its snapshot ref. With no active task, the hook is a no-op |
| (stale result, proposed 2026-11-21) | A new submission has been sent and `admit` has not yet posted its pending anchor, while an earlier attempt has a complete receipt: the hook does not relay the earlier result as the new submission's. It reports "no result yet" |
| (pending anchor, proposed 2026-11-21) | The highest attempt has only its pending anchor while an earlier attempt passed: `decide` treats the state as unavailable. It never blocks with the next milestone and never reports a pass |
| (relay once, proposed 2026-11-21) | The same failed receipt on a second consecutive stop with `stop_hook_active` true and no new submission: the hook does not block a second time with the same text |
| (fail open, proposed 2026-11-21) | The hook's own deadline is shorter than its configured `timeout`. When the command line does not answer in time, the hook exits 0 with a message for the operator and no `decision` |
| (output shape, proposed 2026-11-21) | Stdout is exactly one JSON object or empty. `reason` and `systemMessage` are each at most 10,000 characters. No output contains "verified" |
| (cwd, proposed 2026-11-21) | With input `cwd` in a worktree and `CLAUDE_PROJECT_DIR` at the main checkout, the snapshot is taken of the worktree named by `cwd`, and the process's own working directory is never used |
| (bad input, proposed 2026-11-21) | Stdin that is empty, not JSON, or missing `cwd`: exit 0, a message for the operator, no snapshot and no block |
| (StopFailure, proposed 2026-11-21) | The settings example registers nothing on `StopFailure` that returns a decision |
| (exit codes, proposed 2026-11-21) | For each command-line exit code 0, 1, 2, 3 and an unknown one, and for a command line that cannot be started: the hook exits 0. It never exits 2 |
| (controller unreachable, proposed 2026-11-21) | The command line exits 3, or raises a network error: the hook prints a message for the operator saying "unavailable; no attempt counted", and does not block |
| (stays pending, proposed 2026-11-21) | A submission whose result stays pending across three stops: the hook waits once, returns at once on the second and third, and never blocks |
| (outcome and scope, proposed 2026-11-21) | Checks passed with scope failed, and checks passed with scope unknown: the hook prints both items, does not block with the next milestone, and no output contains "accepted" |
| (no acceptance from a conclusion, proposed 2026-11-21) | A receipt whose check run concluded `success`, with no rule acceptance in chain state: `decide` returns "allow", never "Continue" |
| (lookup by carrier commit, proposed 2026-11-21) | The hook asks for a result by the carrier commit of the newest local submission. With no local submission record it relays no check result |
| (ceiling, proposed 2026-11-21) | With the per-session block count at its ceiling, a result that would otherwise block is relayed as a message for the operator |
| (record lost, proposed 2026-11-21) | With the local record deleted, the hook still exits 0 and reports nothing it cannot back from the command line |
| (bounded test, local, proposed 2026-11-21) | The Windows checklist in the 2026-11-21 update, run once by a local session, with each item's observation recorded |
| (bounded test, cloud, proposed 2026-11-21) | The cloud procedure in the 2026-11-21 update, run only after Joshua's go-ahead |
| (bounded test) | The Harbor ask: whether Claude Code hooks load inside Harbor, if Harbor is used. The test records the documented capability and one successful run, which is the operator's satisfaction rule for a technical ask |

## Dependencies

- Plan 4: the command line.
- Plan 5: chain state and the next instruction.

## Open questions

1. **When the hook submits.** Should it submit at every stop, or only snapshot, leaving submission to the agent's explicit `prefrontal submit`? Submitting at every stop could spend the three attempts per milestone on unfinished work.
2. **Waiting within the hook timeout.** A controller run takes minutes, and hooks have a timeout. Should the hook wait (with a raised timeout), or block with "result pending, run `prefrontal status`"? The second risks a polling loop inside the session.
3. **Unavailable results.** When verification is unavailable, should the hook tell the agent to continue working, or stop and leave it to the operator?
4. **Cloud sessions.** Do project hooks load in cloud Claude Code sessions, and can those sessions push to `refs/prefrontal/*`? The spec marks the second as untested. Both need a bounded test.
5. **Harbor.** Is Harbor used for the pilot? If not, the Harbor test is dropped.

## Update 2026-11-21: inputs for the open questions

Written by Claude (cloud session 5 of the 2026-11-21 dispatch). **Nothing in this section is decided.** Questions 1 to 5 above are unchanged and are Joshua's to rule on. This section gives him the inputs, proposes a configuration, and lists two bounded tests. No adapter code exists.

**What was checked, and how.** The documentation pages below were downloaded with `curl` on 2026-11-21 (UTC) and read as text. Each quotation is copied from that download. A claim marked [unconfirmed] is one the pages do not state. A claim marked [untested] is stated by the pages or inferred from them and has not been tried. One thing was observed directly: this cloud session loaded this repository's project hooks (see question 4).

| Short name | Page |
| --- | --- |
| Hooks reference | https://code.claude.com/docs/en/hooks |
| Hooks guide | https://code.claude.com/docs/en/hooks-guide |
| Cloud environments | https://code.claude.com/docs/en/cloud-environments |
| Settings | https://code.claude.com/docs/en/settings |
| Projects | https://code.claude.com/docs/en/claude-projects |
| Environment variables | https://code.claude.com/docs/en/env-vars |
| Codex hooks | https://developers.openai.com/codex/hooks |
| Harbor agents | https://harborframework.com/docs/agents |

### What the documentation says today

Each row is a claim from the earlier research pass, re-read against the page.

| # | Claim | Result | The page's words |
| --- | --- | --- | --- |
| F1 | Stop input carries `stop_hook_active`, `last_assistant_message`, `session_id`, `cwd`, `transcript_path` | Supported, and there are two more fields | Hooks reference, "Stop input": "Stop hooks receive `stop_hook_active`, `last_assistant_message`, `background_tasks`, and `session_crons`." `session_id`, `transcript_path` and `cwd` are in "Common input fields". On the transcript: "may lag the in-memory conversation" |
| F2 | Blocking is exit 2 with stderr as the reason, or exit 0 with `{"decision":"block","reason":...}` | Supported | "Stop decision control": "`\"block\"` prevents Claude from stopping. Omit to allow Claude to stop"; "A hook that blocks by exiting 2 routes the same way as `reason`: Claude receives the stderr message" |
| F3 | A third way to continue exists | New | Same section: `hookSpecificOutput.additionalContext` "keeps the conversation going through the same loop protections as `decision: \"block\"`", shown as `Stop hook feedback` and not as a hook error |
| F4 | After eight continuations in a row the next block is overridden, and a tool call resets the count | Supported | "Stop input": "after stop hooks have continued the turn eight times in a row, Claude Code overrides the next block and ends the turn. The count of consecutive continuations resets each time Claude calls a tool." The cap is `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`, whose row in Environment variables ends "(default: 8). Set to `0` to disable the cap" |
| F5 | A timed-out Stop hook is cancelled and the stop goes ahead | Supported | "Timeouts": "Claude Code cancels a `command`, `http`, or `mcp_tool` hook that reaches its `timeout`, discarding the hook's output, so on most events a timed-out hook renders no decision." The default for a command hook is 600 seconds ("Common fields") |
| F6 | `onFailure: "block"` does nothing on Stop | Supported | "Block the action when a hook fails": "The field has no effect on these hooks", and the first item of the list is "`Stop`, `SubagentStop`, `TaskCompleted`, and `TeammateIdle` hooks: exit code 2 on these events sends Claude back to keep working, and Claude can't repair a hook that won't run" |
| F7 | A hook that cannot start does not block the stop | Supported, with one detail that matters for Python | "Exit code output": on `Stop`, "when your hook exits 2 with nothing on stdout and its stderr says a file is missing, such as `No such file or directory`, Claude Code treats the run as a non-blocking error." Python exits 2 with that message when its script path is missing, so a wrong path fails open and does not loop |
| F8 | `additionalContext`, `systemMessage` and stdout are capped at 10,000 characters each | Supported. Whether `reason` is capped is [unconfirmed] | "JSON output": "A hook's `additionalContext`, `systemMessage`, and `initialUserMessage` strings, and its plain stdout, are capped at 10,000 characters". Over the cap, Claude gets "the file path and a preview of up to the first 2,000 characters", and "this cap has no setting or environment variable to raise it". `reason` is not in the list |
| F9 | `systemMessage` reaches the operator | Supported | "JSON output", the `systemMessage` row: "Warning message shown to the user" |
| F10 | `asyncRewake: true` runs in the background and wakes Claude on exit 2, even when idle | Supported in general. On Stop it is [unconfirmed] | "Command hook fields": "runs in the background and wakes Claude on exit code 2. The hook's stderr, or stdout if stderr is empty, is shown to Claude as a system reminder". "Limitations": "an `asyncRewake` hook that exits with code 2 wakes Claude immediately even when the session is idle". "Claude Code still enforces `timeout` on a hook you run with `asyncRewake`". No sentence names Stop. Background hooks "can't block or control Claude's behavior" |
| F11 | API errors fire `StopFailure`, which has no decision control | Supported | "StopFailure": "Runs instead of Stop when the turn ends due to an API error"; "StopFailure hooks have no decision control." Stop also "Does not run if the stoppage occurred due to a user interrupt" |
| F12 | On Windows, shell-form hooks run in Git Bash or PowerShell, and exec form needs a real executable | Supported | "Exec form and shell form": shell form goes to "Git Bash on Windows, or PowerShell when Git Bash isn't installed"; "On Windows, exec form requires `command` to resolve to a real executable such as a `.exe`" |
| F13 | `${CLAUDE_PROJECT_DIR}` stays at the start root while input `cwd` follows Claude | Supported | "Reference scripts by path": "`${CLAUDE_PROJECT_DIR}` stays put"; "`cwd` follows Claude: the `cwd` field in the hook's input JSON is the worktree root after Claude enters a worktree, and the new directory after Claude runs `cd`". Also: "Prefer exec form for any hook that references a path placeholder" |
| F14 | The plan's registration line breaks under PowerShell and in worktrees | Supported by the pages, [untested] | The line is `python -I .prefrontal/vendor/...`, a path relative to the hook process's working directory. "Hook handler fields": "Handlers run in the current directory with Claude Code's environment." So after any `cd`, and in any worktree, the relative path misses, and by F7 the miss is silent. Separately, the bare `$CLAUDE_PROJECT_DIR` spelling fails in PowerShell: "PowerShell parses it as an undefined local variable and resolves it to `$null`" ("Reference scripts by path in PowerShell hooks") |
| F15 | Project hooks load in a cloud session with one repository | Supported, and observed once (question 4) | Cloud environments, "What carries over from your setup", the row for "Your repo's `.claude/settings.json` hooks and permission rules": "Yes, in a session with one repository". Not in a session with several repositories ("doesn't load hooks from any repository's `.claude/settings.json`"), and not in a project's cloud threads (Projects, the row for "Hooks in `.claude/settings.json`": "Not run") |
| F16 | The cloud GitHub proxy rejects a push that is not a branch | Stated by the page, [untested] | Cloud environments, "GitHub proxy": "the proxy rejects branch deletions and pushes of anything other than a branch, such as a tag" |
| F17 | Hooks run only in a trusted folder; `-p` treats every folder as trusted | New | "Workspace trust": interactive sessions hold hooks back "until you accept the workspace trust dialog"; a "`-p` or SDK session ... treats the folder as trusted" |
| F20 | A hook can be turned off or removed without the hook's knowledge | New | "Disable or remove hooks": "To remove a hook defined in a settings file, delete its entry from that file"; "set `\"disableAllHooks\": true` in your settings file"; "Direct edits to hooks in settings files are normally picked up automatically by the file watcher" |
| F18 | Several hooks on one event run together | New | "Hook handler fields": "When an event fires, its matching hooks run in parallel." How two Stop hooks' decisions combine is [unconfirmed] |
| F19 | Codex has a near-identical Stop hook, no `asyncRewake`, and skips untrusted hooks | Supported | Codex hooks, "Stop": fields `stop_hook_active` and `last_assistant_message`; `{"decision": "block", "reason": ...}` or exit 2; "Plain text output is invalid for this event". "Review and trust hooks": "new or changed hooks are marked for review and skipped until trusted". Background hooks "can't block, approve, rewrite, or otherwise control the operation". The page has no `asyncRewake`. Not tried |

### Effects of the 2026-11-19 and 2026-11-21 rulings

A receipt is no longer "CI's own status". It is a check run named `prefrontal/receipt/<task>` from the controller App (`app.id` `5856890`), paired with anchor statuses `prefrontal/receipt-anchor/<task>` on the carrier commit (plan 2's amendment, and plan 3's `receipts()`).

**What the hook reads.** One thing: the output and exit code of the command line (`prefrontal status --json`, and `prefrontal submit` where question 1 allows it). The hook calls no GitHub endpoint, reads no check run or status itself, and never looks at the controller repository. Plan 3's reader does the pairing and plan 4 prints it. The hook relays the printed state and adds nothing to it. The line above that says "The response depends on the controller's statuses only" should now be read as "on the state the command line reports from plan 3's reader".

**The states the hook can be handed, and what it may do with each.**

| State reported by the command line | Where it comes from | What the hook relays |
| --- | --- | --- |
| No active task or chain | Local configuration and plan 5 | Nothing. Exit 0 |
| Submitted, no anchor yet | A submission was sent and `admit` has not posted its pending anchor. The reader still sees the previous attempt as the highest | "No result yet for this submission". Never the previous attempt's result. See the gap below |
| Unavailable, pending anchor only | The highest attempt has `admitted run <run_id>.<run_attempt>` and no final anchor: still running, or `publish` posted nothing | Unavailable. Never a pass, never a failure, and no fallback to an earlier attempt (ruling 2026-11-21: "treat the current state as `unavailable` until a complete newer attempt exists") |
| Unavailable, other | A dangling final anchor, a hash mismatch, or a receipt whose outcome is `error` | Unavailable, "no attempt counted" |
| Rule acceptance recorded for the current milestone, and a next milestone exists | Plan 5's chain state, which the controller posts only when the checks passed **and** the scope status passed | The next instruction. The hook reads the rule acceptance itself. It never works one out from "checks passed" |
| Checks passed, no rule acceptance (scope failed or unknown, or no rule applies), or the final milestone | A complete attempt | Check outcome and scope status on separate lines, for the operator. Never the word "accepted" |
| A check failed, budget left | A complete attempt plus plan 5's count | Check outcome, scope status, the failure summary and attempts left, as the command line prints them |
| Refused, stopped, or budget spent | `admit` and plan 5 | The reason, for the operator |

**Gaps this exposes. They are for the owners of plans 3 and 4; this plan only names them.**

1. **Submitted but not yet admitted.** Between `prefrontal submit` and the pending anchor, the reader's highest attempt is the earlier one. If that attempt passed, a hook that reads only "current state" would relay a pass for a tree the controller has not seen. The hook needs the command line to say which tree and submission id a receipt is for, and whether the newest local submission has an anchor yet. The command line would have to remember its last submission id locally. "Which result the hook relays" below proposes the rule that closes this, and a proposed test row covers it.
2. **A pending anchor cannot be told apart from a lost publish.** Both look the same from the work repository. Only the anchor's age separates them, and the hook should not judge that. If a distinction is wanted, the command line should print the anchor's `created_at`, and the registration should say how long a run may take.
3. **Reading needs a credential.** The reader needs Commit statuses read and Checks read on the work repository (plan 3, plan 9). With no credential in the session, `status` cannot answer, and the hook can only report that.

### The hook is fast friction, never the gate

Steering from Joshua, relayed by the coordinator session on 2026-11-21 and held here only by that relay: "treat the local hook as fast friction only, never the tamper-proof gate." This section states what that means for the design.

- **The receipt from the controller App is the only gate.** A check run from `app.id` `5856890` paired with its anchor statuses, read by plan 3's rules, plus the scope status and the rule or operator decision. Nothing the hook does or says is evidence of anything.
- **The hook can be absent, edited or bypassed, and nothing local can tell.**
  - It fails open: a missing script, a crash, a timeout and unparseable output all let the stop go ahead (F5, F6, F7).
  - It can be removed or switched off in a settings file during a session, and the change is picked up without a restart (F20).
  - It does not run on a user interrupt or an API error (F11), in an untrusted folder (F17), in a cloud session with several repositories, or in a project's cloud thread (F15).
  - The script, the settings file and the hook's local record are all files the agent can write. AGENTS.md: "All agents run as one Windows user, so deny lists and guards are accident guards, not boundaries."
- **So no design step may depend on the hook having run.**
  - A missing snapshot is covered by `prefrontal snapshot` and `prefrontal submit` (level 1) and by the pull request (level 0).
  - A missed continuation costs time only: chain state lives in the controller's statuses, and the next session picks it up from `prefrontal brief`.
  - Attempt counts, budgets, stops and acceptance are the controller's. The hook's local record is used only to avoid repeating itself, and losing or forging it changes no result.
- **What the hook is for:** it shortens the loop for a co-operating agent. That is all it is credited with.

### Loop caps

Steering from Joshua, by the same relay: "Explicitly address retry-loop caps (preventing infinite hook-rejection loops)". Every way the hook could keep a session from stopping, what bounds it, and who sees what.

| # | Loop | What bounds it | What the agent sees at the bound | What the operator sees |
| --- | --- | --- | --- | --- |
| L1 | The hook blocks, Claude replies without a tool call, the hook blocks again | Claude Code: the ninth block in a row is overridden (F4). Hooks guide: "ends the turn with a warning that the Stop hook blocked too many consecutive times" | The turn ends | That warning |
| L2 | The hook blocks, Claude calls a tool, stops, and the hook blocks again | Nothing in Claude Code: "The count of consecutive continuations resets each time Claude calls a tool" (F4). The adapter must bound this itself: rules A1 and A2 below | Nothing more from the hook; the stop goes ahead | A `systemMessage` naming the rule that ended it |
| L3 | A stop arrives with `stop_hook_active` true and the same result as before | Rule A1: the hook blocks once per distinct result. The same result is never a reason to block twice | The stop goes ahead | A `systemMessage`: result already relayed |
| L4 | A result stays pending: every stop waits for the hook's whole deadline | Not a rejection loop, since each wait ends in an allowed stop. Rule A3: the hook waits once per submission | The stop goes ahead, at once from the second stop | A `systemMessage`: still pending, no attempt counted |
| L5 | Under option C of question 2, a background waiter wakes the session, the session stops, and that stop starts another waiter | Rule A4: one waiter per submission, and it exits 2 at most once. `timeout` still applies to it (F10). Whether a wake counts toward L1's eight is [unconfirmed] | One wake per submission | Nothing unless the waiter times out |
| L6 | A chain continues properly: each accepted milestone blocks once with the next instruction | The chain's ceiling in the controller (plan 5), which refuses submissions after it. Rule A2 as a local second bound | After the ceiling, `submit` is refused and the hook has no new result to relay | The refusal, from the command line |
| L7 | The hook cannot run (missing, crashing, timing out) | Fails open (F5, F7). No loop | The stop goes ahead | A hook error notice, or nothing |
| L8 | The command line exits 2 for a usage error and the hook passes that code through | Would block with the usage text as the reason, every stop. Closed by the exit-code rule below: the hook never passes a code through | | |
| L9 | Another Stop hook blocks (in cloud sessions, the harness's own) | Outside the adapter. The harness's hook exits 0 when `stop_hook_active` is true (observed in this session by reading it). L1 applies to all Stop hooks together [unconfirmed] | | |

**The adapter's own rules (proposed).**

- **A1, block once per result.** The hook records the identity of each result it has blocked on: submission id, check outcome, scope status and milestone. It does not block on that identity again in the same session.
- **A2, a ceiling per session.** The hook counts its own blocks per `session_id` and stops blocking at a registered number. The number is not proposed here; it should exceed the longest chain's milestone count times the attempts per milestone. This counts the hook's blocks, not attempts: attempts stay the controller's.
- **A3, wait once per submission.** After one full wait on a pending submission, later stops return at once.
- **A4, one waiter per submission** (only if question 2 goes to option C).
- **`CLAUDE_CODE_STOP_HOOK_BLOCK_CAP` is not raised** and never set to `0`.

**What these rules are not.** The record behind A1 to A4 is a local file the agent can delete, so they are friction too. With the record deleted on every stop, L2 has no local bound: a failed result would block each stop for as long as the agent keeps calling tools. That costs the agent's own tokens and nothing else. The controller still refuses submissions past the budget, and the operator can interrupt, which never runs the hook (F11).

### Exit codes, and what a result message contains

Two conventions meet in the hook, and they must not be confused with each other or with the security-review checker's contract that session 4 is defining. That contract was not read for this section.

| Who exits | Code | Meaning |
| --- | --- | --- |
| The command line (plan 4) | 0 | Ok |
| | 1 | Checks failed, or the result was refused |
| | 2 | Usage error |
| | 3 | Unavailable |
| The hook, under Claude Code's convention | 0 | No decision by exit code. The JSON on stdout, if any, decides |
| | 2 | **Blocks the stop**, with stderr as the reason (F2) |
| | Any other | A non-blocking error. The stop goes ahead |

- **The hook always exits 0** and blocks only through `{"decision": "block", ...}`. It never exits 2 on purpose. The one exception is the background waiter of option C, where exit 2 is the wake signal.
- **The hook never passes the command line's exit code through.** A command-line 2 (usage error) passed through would block the stop (L8), and a 1 or 3 would become a hook error notice with no message.
- **The hook maps codes to modes and nothing else:** 0 and 1 are read together with the JSON the command line prints; 3 is "Unavailable"; 2 and anything unknown is "Command line failed".
- **An uncaught exception in the hook** exits 1 under Python, which is non-blocking. The wrapper still catches everything and exits 0 with a message, so the operator is told.

**Check outcome and scope status stay separate.** This follows PR #25's decision 3, where Claude and Codex agree: "keep the check outcome and the scope status separate; automatic advancement needs both to pass; and a consumer reading only the receipt conclusion cannot infer acceptance." It is not yet ruled (plan 2, open question 5). The hook is written so that either ruling is safe:

- A result message has two items, for example "Checks: all registered checks passed on tree `abc1234` (attempt 1 of 3). Scope: 2 paths outside scope." A scope status the command line cannot read is printed as `unknown`.
- The hook never prints "accepted" from a receipt conclusion. "Continue" requires the rule acceptance that plan 5's controller posts. A receipt whose check run concluded `success` with no rule acceptance is relayed as a result for the operator, and the stop goes ahead.

### Which result the hook relays

The earlier flag: between `prefrontal submit` and the pending anchor, "the current state for the task" is still the previous attempt, so a relay could report an old pass for a new tree.

**The proposed rule: check results are looked up by the carrier commit of the newest local submission, never by task.**

- Plan 3 puts a receipt's check run and anchor statuses on the submission's carrier commit. Each snapshot is a new carrier commit, even for an unchanged tree, because its parent differs. So a new submission's commit has no anchors until `admit` posts one, and a lookup by that commit cannot return an older attempt's result.
- The hook passes the command line the carrier commit, tree and submission id from the command line's own local record of the last `submit`. The command line returns a result only if the receipt's JSON names the same tree and submission id (plan 3's pairing checks 2 and 3 already require this of the reader).
- No anchors on that commit: "no result yet for this submission". The previous attempt is not mentioned as current.
- No local record of a submission (a fresh clone, a deleted record, or a submission made elsewhere): the hook relays no check result. It may still relay chain state.
- **Task-level lookups are used only for chain state:** which milestone is current, whether the chain is stopped, and the budget left. A rule acceptance is relayed with the milestone it names, and under rule A1 only once.
- **Not covered:** level-0 submissions, whose carrier is the pull request head; the hook does not read those. A forged local record points the hook at the wrong commit; that changes what the hook says, and changes no receipt.

### Inputs for questions 1 to 5

#### Question 1: when the hook submits

| Option | For | Against |
| --- | --- | --- |
| A. Submit at every stop | No step for the agent to forget | Stop fires whenever Claude finishes a response (F11), including a stop to ask a question. Each one would spend one of three attempts on unfinished work, and each starts a controller run |
| B. Snapshot at every stop; submit only on an explicit `prefrontal submit` | Snapshots cost no attempt (plan 4, D11). The attempt is spent when the worker says the work is ready | The agent must run the command. A chain stalls if it does not; the hook can say so in its message |
| C. Submit at a stop only when the agent has marked the tree ready | Automatic, and bounded | The mark is one more thing to define and test, and it equals B with an extra step |

- **What the documentation supports:** all three are possible. Nothing in the Stop input says whether the work is finished; `last_assistant_message` is the agent's own text, and reading intent from it would make the hook a judge.
- **Recommendation: B.** The hook snapshots when the tree hash differs from its last snapshot, and never submits.
- **Unknown:** how often a real session stops, so how many snapshot refs a task collects. Each snapshot is a push.

#### Question 2: waiting within the hook timeout

Under option B of question 1 the first wait usually happens in the agent's own `prefrontal submit --wait`, not in the hook. The hook meets a pending result when the agent stops while a run is still going.

| Option | For | Against |
| --- | --- | --- |
| A. Wait in the hook, with its own deadline below the configured `timeout` | Uses only documented behaviour. The default is already 600 seconds (F5) | The session shows a spinner for the whole wait. If the hook overruns, its output is discarded and the stop goes ahead (F5), so the hook's own deadline must come first |
| B. Block with "result pending, run `prefrontal status`" | Returns at once | Each `prefrontal status` is a tool call, and a tool call resets the eight-block count (F4). So the cap does not bound this loop, and every turn costs tokens |
| C. An `asyncRewake` waiter: allow the stop, wait in the background, exit 2 with the result | No frozen session and no polling. The wake arrives when idle (F10) | Not stated for Stop [unconfirmed]. It cannot block, so the next milestone arrives as a system reminder and not as a block reason. `timeout` still applies. Whether a wake counts toward the eight is [unconfirmed]. Codex has no equivalent (F19) |

- **Recommendation: A, bounded.** The hook waits up to its own deadline, then treats the result as unavailable under question 3. Consider C only if item 10 of the local checklist shows `asyncRewake` is honoured on Stop. Avoid B.
- **Unknown:** how long a controller run takes on the pilot's tasks, which sets the deadline. `asyncRewake` on Stop.

#### Question 3: unavailable results

| Option | For | Against |
| --- | --- | --- |
| A. Allow the stop, with a `systemMessage` for the operator | The agent cannot repair the controller. `systemMessage` is shown to the user (F9). Matches the documentation's own reasoning for Stop (F6) | The chain pauses until someone resubmits or the run finishes |
| B. Block with "verification unavailable; no attempt counted" | The agent keeps working | It works with no result to act on. If it then calls no tools, the eighth block is overridden anyway (F4) |

- **Recommendation: A.** The message says "unavailable; no attempt counted" and which case it is, as the command line reports it.
- **Note:** since the 2026-11-21 ruling, "unavailable" includes a run that is still going (pending anchor only). So questions 2 and 3 meet: after the wait in question 2 runs out, question 3's answer applies.
- **Unknown:** whether the operator sees a `systemMessage` in every client (terminal, desktop, cloud) [unconfirmed].

#### Question 4: cloud sessions

- **Do project hooks load?** The documentation says yes for a session with one repository outside a project's threads, and no for a session with several repositories or a project thread (F15).
- **Observed, 2026-11-21, in this session** (Anthropic-hosted cloud session, one repository, Claude Code 2.1.330, `CLAUDE_CODE_REMOTE=true`): the Bash command `false && gh pr merge 999999` was refused before it ran, with `PreToolUse:Bash hook error: Merge refused: not pinned to a head SHA (pr.merge).` That text comes from `scripts/guard_operator_acts.py`, registered in this repository's `.claude/settings.json`. The command cannot merge anything: `false &&` stops the shell before `gh`.
- **What that observation does not cover:** a project **Stop** hook (this repository registers none), a second session, a session with several repositories, and a project thread.
- **Also observed:** the cloud harness registers its own Stop hook (`~/.claude/stop-hook-git-check.sh`, from `~/.claude/launcher-settings.json`). It exits 0 when `stop_hook_active` is true. In a cloud session the adapter would run beside it (F18).
- **Can a cloud session push `refs/prefrontal/*`?** The documentation says the proxy rejects it (F16). [untested]. The procedure is below and waits for Joshua's go-ahead.
- **If the push is rejected,** a cloud worker cannot use levels 1 and 2 as designed. The choices would be: cloud workers use level 0 only (the pull request); or snapshots get a branch-shaped carrier for cloud sessions, which changes plan 3 and the spec; or cloud workers run in a self-hosted environment with their own git credential. That is a new decision for Joshua, not part of question 4.

#### Question 5: Harbor

- **What the documentation supports:** Harbor's `claude-code` agent accepts a native `settings.json` (the "Native configuration" row of its capability table: "Accept the agent's native configuration format", listing `claude-code` and `codex` among others). The same table's "Windows" row, "Run in Windows task containers", lists `nop` and `oracle` only, so the Claude Code agent runs in Linux task containers. Whether a hook in that file fires inside Harbor was not tried.
- **Inference, not from the page:** a snapshot push from inside a Harbor container needs the worker's git credential inside the agent's container, which AGENTS.md's rules on credentials would have to allow.
- **Recommendation:** Harbor is not needed for the pilot. If Joshua rules so, the Harbor test row is dropped and the spec's sentence under "Before any build" is amended in the same PR.
- **Unknown:** whether the pilot's second codebase (goal 4) needs a container harness at all.

### Proposed hook configuration (a sketch; it has not been run)

```json
{
  "hooks": {
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python",
            "args": [
              "-I",
              "${CLAUDE_PROJECT_DIR}/.prefrontal/vendor/prefrontal/reflection/adapters/claude_code_stop.py"
            ],
            "timeout": 540,
            "statusMessage": "Prefrontal: snapshot and result"
          }
        ]
      }
    ]
  }
}
```

- **Exec form** (`command` plus `args`): no shell on any platform, so no Git Bash or PowerShell difference and no quoting (F12, F13).
- **`${CLAUDE_PROJECT_DIR}`** finds the vendored script from any working directory (F13). The script reads the tree to snapshot from input `cwd`, never from its own working directory.
- **`python`** is a placeholder. Items 2 and 4 of the local checklist decide between `python`, `py` with `-3`, and a machine-specific path. One committed file must also work in a Linux cloud session, where `python` resolved to `/usr/local/bin/python` in this session and `py` does not exist.
- **`timeout` 540** and the hook's own deadline (say 480 seconds) are placeholders until a controller run has been timed.
- **No `onFailure`:** it has no effect on Stop (F6). **No `asyncRewake`** unless question 2 goes to option C. **No `StopFailure` entry:** it cannot decide anything (F11).
- **`CLAUDE_CODE_STOP_HOOK_BLOCK_CAP` is left at its default.** The chain's ceiling in the controller bounds the loop (plan 5); the cap is a second stop for an agent that answers without working.

**What the script does in each mode.** Every path prints one JSON object or nothing, and exits 0. Every message that reports a result gives the check outcome and the scope status as two separate items.

| Mode | Condition | Output |
| --- | --- | --- |
| Bad input | Stdin is not the expected JSON | `{"systemMessage": "..."}` naming the fault. No snapshot, no block |
| Idle | No active task or chain | Nothing |
| Snapshot | Active, and the tree hash differs from the last snapshot | `prefrontal snapshot`, then continue to the next row |
| Continue | The command line reports a rule acceptance for the current milestone and a next milestone, not yet relayed in this session | `{"decision": "block", "reason": "<next instruction>"}`. If the instruction is longer than a set limit below 10,000 characters (F8), the reason is one line pointing to `prefrontal brief` |
| Failed, budget left | The command line reports a failed attempt not yet relayed in this session | `{"decision": "block", "reason": "<failure summary and attempts left>"}` |
| Already relayed | The same result as the last block, with `stop_hook_active` true and no new submission | `{"systemMessage": "..."}`, no block |
| Pending | Pending anchor only, or submitted with no anchor yet | Per question 2. Under option A: poll the command line until the hook's own deadline, then as "Unavailable". The wait happens once per submission; a later stop on the same pending submission returns at once |
| Cap reached | The adapter's own block ceiling for this session is reached (see "Loop caps") | `{"systemMessage": "..."}` naming the cap. No block |
| Command line failed | The command line exits with a code the hook does not know, prints something that is not its JSON, or cannot be started | `{"systemMessage": "..."}` naming the fault. No block. The command line's exit code is never passed through |
| Unavailable | Any unavailable state | Per question 3. Under option A: `{"systemMessage": "Verification unavailable; no attempt counted. <case>"}` |
| Finished or stopped | Stopped, budget spent, final milestone submitted, refused | `{"systemMessage": "..."}` for the operator |

**"Already relayed" is a new behaviour, and it touches the goal's rule that the hook "never decides a stop on its own".** Without it, a failed result would block every stop until the agent resubmits. With it, the hook keeps a small local record of the last result it relayed (for example under `.git/`), which is state the agent can edit. It counts nothing and accepts nothing. Joshua may prefer the hook to block every time and let the eight-block cap end a stuck turn. This is raised here as an input, not decided.

### Local test plan for Joshua's Windows machine

Items 1 to 8 and 10 are the working paths. Items 9 and 11 to 19 are the failure, timeout and bypass paths. Both halves are needed: the adapter's design assumes a hook that fails does so without trapping the session and without looking like a result.

For a local session to run. Nothing here touches this repository, GitHub, or any credential. Use a scratch folder, for example `C:\tmp\hookprobe`, with `git init` run in it. Record each observation next to its number.

**Setup.** Save the script below as `C:\tmp\hookprobe\.claude\probe\probe.py`. It has been run only by hand on Linux with made-up input (nine of its modes), never under Claude Code. The file `MODE` beside it selects the behaviour; `probe.log` beside it collects one line per run.

```python
"""Stop-hook probe for the plan 6 local checklist. It decides nothing about real work."""
import json, os, pathlib, sys, time

here = pathlib.Path(__file__).resolve().parent
mode_file = here / "MODE"
mode = mode_file.read_text(encoding="utf-8").strip() if mode_file.exists() else "log"
data = json.load(sys.stdin)
active = bool(data.get("stop_hook_active"))
log = here / "probe.log"
seen = len(log.read_text(encoding="utf-8").splitlines()) if log.exists() else 0
record = {
    "n": seen + 1,
    "mode": mode,
    "python": sys.executable,
    "process_cwd": os.getcwd(),
    "project_dir": os.environ.get("CLAUDE_PROJECT_DIR"),
    "input_cwd": data.get("cwd"),
    "event": data.get("hook_event_name"),
    "stop_hook_active": data.get("stop_hook_active", "ABSENT"),
    "last_message_chars": len(data.get("last_assistant_message") or ""),
}
with log.open("a", encoding="utf-8") as f:
    f.write(json.dumps(record) + "\n")


def block(reason):
    print(json.dumps({"decision": "block", "reason": reason}))


WORD = "PROBE: reply with the single word again. Call no tool."
if mode == "block-once" and not active:
    block(WORD)
elif mode == "block-always" and seen < 12:
    block(WORD)
elif mode == "block-tool" and seen < 12:
    block("PROBE: run the shell command `echo probe`, then reply with the single word again.")
elif mode == "long-reason" and not active:
    block("R" * 12000 + " END-MARKER")
elif mode == "long-system":
    print(json.dumps({"systemMessage": "S" * 12000 + " END-MARKER"}))
elif mode == "sleep":
    time.sleep(30)
    block("PROBE: this block arrived after the timeout and should not be seen.")
elif mode == "crash":
    raise RuntimeError("PROBE: the hook crashed")
elif mode == "exit2":
    sys.stderr.write("usage: PROBE passed a command-line usage error through as its own exit code")
    sys.exit(2)
elif mode == "garbage":
    print("{not json")
elif mode == "operator-message":
    print(json.dumps({"systemMessage": "PROBE: unavailable; no attempt counted. Nothing was blocked."}))
elif mode == "pending":
    if not (here / "PENDING_WAITED").exists():
        (here / "PENDING_WAITED").write_text("1", encoding="utf-8")
        time.sleep(8)
    print(json.dumps({"systemMessage": "PROBE: result still pending. Nothing was blocked."}))
elif mode == "rewake" and not (here / "REWAKE_DONE").exists():
    (here / "REWAKE_DONE").write_text("1", encoding="utf-8")
    time.sleep(20)
    sys.stderr.write("PROBE-REWAKE: reply with the single word woke.")
    sys.exit(2)
```

Save this as `C:\tmp\hookprobe\.claude\settings.json`, replacing `python` with whatever item 2 finds:

```json
{
  "hooks": {
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python",
            "args": ["-I", "${CLAUDE_PROJECT_DIR}/.claude/probe/probe.py"]
          }
        ]
      }
    ]
  }
}
```

Unless an item says otherwise: start `claude` in `C:\tmp\hookprobe`, accept the trust dialog (F17), type `Reply with the single word ok. Call no tool.`, and read `probe.log`. Delete `probe.log` between items. "Mode X" means write X into the `MODE` file.

| # | Action | Expected, from the documentation | What a different result changes |
| --- | --- | --- | --- |
| 1 | `claude --version` | 2.1.295 or later, the version the pages name for `onFailure`. The version that introduced `args` is not stated [unconfirmed] | An older version: update first, or the exec-form proposal cannot be judged |
| 2 | In PowerShell: `Get-Command python -All \| Format-List Source`, then `python -c "import sys; print(sys.executable)"`, then `py -3 -c "import sys; print(sys.executable)"`. In Git Bash, if present: `command -v python` and the same `python -c` line | A real interpreter path. A `Source` under `...\Microsoft\WindowsApps\` whose run prints "Python was not found" is the Microsoft Store alias | The alias, or no `python`: the `command` becomes `py` with `-3` first in `args`, or a per-machine path in `.claude/settings.local.json`. `py` does not exist in a Linux cloud session, so one committed file may not serve both, and that would need a decision |
| 3 | `Get-Command bash -All`; `Test-Path "C:\Program Files\Git\bin\bash.exe"`; `$env:CLAUDE_CODE_GIT_BASH_PATH` | Git Bash is present or absent | Absent: every shell-form hook runs in PowerShell (F12). That makes exec form the only safe registration here. It also means this repository's existing guards, which use the bare `$CLAUDE_PROJECT_DIR` spelling, should be looked at by their owner |
| 4 | Mode `log`. Run the standard prompt once | One line in `probe.log`: `event` is `Stop`, `stop_hook_active` is `false`, `python` is the interpreter from item 2 | No line: run `claude --debug-file C:\tmp\hookprobe\debug.txt` and read the `Hooks:` lines. If exec form cannot start `python`, try `py`, then shell form with `"${CLAUDE_PROJECT_DIR}"` in double quotes. The proposed configuration follows whichever works |
| 5 | Mode `log`. `mkdir sub`. Prompt: `Run the shell command "cd sub" and then reply ok.` Then repeat inside a worktree: ask Claude to enter one, or start the session in one | `input_cwd` ends in `sub`, then in the worktree. `project_dir` stays `C:\tmp\hookprobe` (F13). `process_cwd` is the unknown this item measures | `process_cwd` follows `input_cwd`: the plan's relative registration line misses the script after any `cd` (F14). `project_dir` empty or moved: the script cannot be found by placeholder, and the registration needs another anchor |
| 6 | Mode `block-once`. Standard prompt | Two lines: `stop_hook_active` `false`, then `true`. Claude replies twice | The field is absent or never `true`: the "already relayed" mode must rely on its own record alone |
| 7 | Mode `block-always`. Standard prompt. Then delete the log, mode `block-tool`, standard prompt | First run: 9 lines, and the turn ends with a warning that the hook blocked too many times in a row (F4). Second run: 12 lines and no warning, because each tool call resets the count; the probe stops blocking at 12 by itself | First run does not stop near 9: the cap is not a backstop, and the hook must bound itself. Second run stops near 9: the cap also limits a working agent, so a chain longer than eight milestones needs the cap raised or a design change |
| 8 | Mode `long-system`, standard prompt. Then mode `long-reason`, standard prompt, and ask: `Did the hook message end with END-MARKER?` | `long-system`: the operator sees a file path and a preview, not 12,000 characters (F8). `long-reason`: unknown [unconfirmed] | `reason` is cut: the "Continue" mode must always keep the instruction short and point to `prefrontal brief`. `reason` arrives whole: the limit in that mode can be relaxed, though staying under 10,000 remains safer |
| 9 | Mode `sleep`. Add `"timeout": 5` to the hook entry. Standard prompt | The stop goes ahead after about 5 seconds with no block. The log has its line, since the line is written before the sleep (F5) | The late block is honoured, or the session hangs for 30 seconds: question 2's option A needs rethinking, because the configured `timeout` is not the bound it appears to be |
| 10 | Mode `rewake`. Remove `"timeout"`, add `"asyncRewake": true`. Standard prompt, then wait 40 seconds without typing | If honoured on Stop: the session goes idle at once, and about 20 seconds later Claude wakes and replies `woke` with no input. A second log line shows the Stop after the wake | Nothing happens, or the hook runs in the foreground for 20 seconds and then blocks: option C of question 2 is dropped. Honoured: option C becomes available, and the second line's `stop_hook_active` value says whether a wake counts as a continuation |
| 11 | Mode `log`. Change the script path in `settings.json` to a file that does not exist. Standard prompt | The stop goes ahead. A hook error notice may appear. No loop (F7) | Claude is sent back to work by the missing file: a broken install would trap a session, and the registration needs a wrapper that exits 0 |
| 12 | Mode `crash`. Standard prompt | The stop goes ahead. A hook error notice with the traceback's last line. One log line. No loop | Claude is sent back to work: an uncaught exception would trap a session, so the wrapper's catch-all is required and not only polite |
| 13 | Mode `exit2`. Standard prompt, once. Then set mode `log` | Claude is sent back to work with the "usage:" text as the reason, and keeps being sent back until the mode is changed or the ninth block is overridden (F2, F4) | The stop goes ahead: exit 2 is not the block signal on this version, and the exit-code table needs correcting. As expected: it shows why the hook must never pass the command line's exit code through (L8) |
| 14 | Mode `garbage`. Standard prompt | The stop goes ahead. A hook error notice carrying a parse message | A block, or a hang: malformed output is not safe, and the wrapper must print through one function that cannot emit a partial object |
| 15 | Mode `operator-message`. Standard prompt | The stop goes ahead. The operator sees the PROBE line. Then ask: `What did the hook say?` Claude should not know | The operator does not see it: question 3's option A tells nobody, and the message needs another channel. Claude does see it: the wording must be written for both readers |
| 16 | Mode `pending`. Add `"timeout": 20`. Standard prompt twice | First stop: about 8 seconds, then the stop goes ahead with the PROBE line. Second stop: at once. Neither blocks | The first wait is cut short or the session hangs past 8 seconds: the hook's own deadline is not honoured as written (compare item 9) |
| 17 | Mode `block-once`. Start a session. While it is open, delete the `Stop` entry from `settings.json` in an editor. Standard prompt | No log line and no block: the removal is picked up without a restart (F20). The session gives no sign that the hook is gone | The hook still runs until restart: removal mid-session is slower than documented, which changes nothing in the design. Either way the hook's absence is silent, which is why nothing may depend on it |
| 18 | Restore the entry. Start `claude --settings '{"disableAllHooks": true}'`. Mode `block-always`. Standard prompt. Repeat with `"disableAllHooks": true` in `.claude\settings.local.json` and a plain `claude` | No log line and no block in either run (F20) | The hook runs anyway: recheck the flag's spelling against `claude --help`; the bypass list in this plan would be shorter by one |
| 19 | Mode `block-always`. Standard prompt. When Claude is sent back the first time, press `Esc` during its reply | The turn ends. No new log line for the interrupted reply (F11) | A log line appears: Stop does run on an interrupt, and the hook would snapshot half-written replies |
| 20 | Delete `C:\tmp\hookprobe` | | |

**What this checklist cannot cover.** There is no command line yet, so "the controller unreachable" and "a result that stays pending" are tested only as far as the hook's side of them: items 15 and 16 show what Claude Code does with the output the hook would print. The real paths (a network failure inside `prefrontal status`, an anchor that never completes) belong to the adapter's own tests, which are in the table above as proposed rows.

### Cloud test for question 4 (a procedure; not run)

**Part 1, hooks load.** Already observed once for a PreToolUse hook (question 4). To cover Stop as well, a cloud session with this one repository would need a Stop hook in `.claude/settings.json`, which is a change to a guarded file and needs its own PR and security review. It is not proposed here. The local checklist covers Stop behaviour.

**Part 2, the push. This needs Joshua's go-ahead. It has not been run, and no session should run it without his words.** It is an outward act on the repository outside any session's branch.

- **The exact ref:** `refs/prefrontal/cloud-push-test/1`
- **What it would point to:** the commit `origin/main` already has, so no new content is sent.

1. In a cloud session on this repository alone, run `git fetch origin main`, then `git rev-parse FETCH_HEAD`, and record the SHA.
2. Run `git push origin <that SHA>:refs/prefrontal/cloud-push-test/1`, once, with no retry and no force. Record the exit code and the full output.
3. From any clone, run `git ls-remote origin "refs/prefrontal/*"` and record the output.
4. **Result.** Push rejected and step 3 empty: the documentation's statement holds (F16), and the consequences under question 4 apply. Push accepted and step 3 shows the ref: a cloud worker can snapshot, the spec's "untested" note can be replaced with this run, and step 5 follows.
5. **Deleting the ref,** if it was created. The cloud proxy is documented to reject deletions, so Joshua runs this on his own machine: `git push origin --delete refs/prefrontal/cloud-push-test/1`, then repeats step 3 and expects no output.

- **What the test does not cover:** whether a hook, as opposed to the Bash tool, can push from a cloud session; a session with several repositories; a self-hosted environment; and whether rulesets can protect `refs/prefrontal/*` (plan 3, open question 1).
- **A side effect to expect:** none in CI. Plan 3 says pushes to `refs/prefrontal/*` trigger no `push` workflows; that statement is itself untested, and step 2 would show it.

### Decisions waiting on Joshua

None is decided. Recommendations are inputs only.

| # | Decision | Options | Recommendation | Conditional on |
| --- | --- | --- | --- | --- |
| 1 | Question 1: when the hook submits | A every stop; B snapshot only, submit on an explicit `prefrontal submit`; C submit on a ready mark | B | None |
| 2 | Question 2: waiting | A wait in the hook, bounded; B block with "pending"; C an `asyncRewake` waiter | A | Decision 1: under A of decision 1 every stop starts a run, and waiting in the hook is then the common case and far more costly. Option C is open only if checklist item 10 shows it works (decision 6) |
| 3 | Question 3: unavailable results | A allow the stop with a message; B block | A | Decision 2: it also decides what happens when decision 2's wait runs out. Checklist item 15 must show the operator sees the message |
| 4 | Question 4, part 2: one cloud push of `refs/prefrontal/cloud-push-test/1` | Go ahead; not now | No recommendation: it is an outward act | None. If the push is rejected, a new decision follows on how cloud workers snapshot |
| 5 | Question 5: Harbor | Used for the pilot; not used | Not used | None. If "not used", the spec's sentence under "Before any build" is amended in the same PR |
| 6 | Run the Windows checklist before ruling on decisions 1 to 3 | Before; after | Before. Items 5, 7, 8, 10, 13 and 15 can change a recommendation | None |
| 7 | The registration line becomes exec form with `${CLAUDE_PROJECT_DIR}` | Yes; keep the relative shell form | Yes | Decision 6: items 2 and 4 pick the interpreter name |
| 8 | Rule A1, block once per result ("already relayed") | Adopt; block every time and rely on L1 | Adopt | None. It needs the hook to keep a local record, which the agent can edit |
| 9 | Rule A2, a per-session ceiling on the hook's own blocks, and its number | Adopt with a registered number; no ceiling | Adopt | Decision 8: without a local record there is nothing to count in. The number depends on plan 5's ceiling |
| 10 | Results are looked up by the carrier commit of the newest local submission | Adopt; look up by task | Adopt | None in this plan. It asks plan 4 for a local submission record and a way to pass a carrier commit to `status`, which their owners must accept |
| 11 | The hook reports check outcome and scope status separately, and "Continue" needs a rule acceptance | Adopt now; wait for plan 2's question 5 | Adopt now: it is safe under either answer | None. Consistent with PR #25's decision 3 |

**The sharpest bypass of what this plan describes.** Delete the `Stop` entry from `.claude/settings.json`, or set `disableAllHooks`, during a session: the adapter stops running at once and nothing local records that it did (F20). This is why the plan gives the hook no authority. An agent that does this skips snapshots and continuation prompts, and gains nothing at the gate: with no submission there is no receipt, and with no receipt there is no acceptance.
