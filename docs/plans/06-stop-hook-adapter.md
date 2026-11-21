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
| F14 | The plan's registration line breaks under PowerShell and in worktrees | Partly an inference | The line is `python -I .prefrontal/vendor/...`, a path relative to the hook process's working directory. The pages say input `cwd` moves; they do not say what the hook **process's** working directory is [unconfirmed]. If it follows Claude, the relative path misses after any `cd` and in any worktree, and by F7 the miss is silent. Separately, the bare `$CLAUDE_PROJECT_DIR` spelling fails in PowerShell: "PowerShell parses it as an undefined local variable and resolves it to `$null`" ("Reference scripts by path in PowerShell hooks") |
| F15 | Project hooks load in a cloud session with one repository | Supported, and observed once (question 4) | Cloud environments, "What carries over from your setup", the row for "Your repo's `.claude/settings.json` hooks and permission rules": "Yes, in a session with one repository". Not in a session with several repositories ("doesn't load hooks from any repository's `.claude/settings.json`"), and not in a project's cloud threads (Projects, the row for "Hooks in `.claude/settings.json`": "Not run") |
| F16 | The cloud GitHub proxy rejects a push that is not a branch | Stated by the page, [untested] | Cloud environments, "GitHub proxy": "the proxy rejects branch deletions and pushes of anything other than a branch, such as a tag" |
| F17 | Hooks run only in a trusted folder; `-p` treats every folder as trusted | New | "Workspace trust": interactive sessions hold hooks back "until you accept the workspace trust dialog"; a "`-p` or SDK session ... treats the folder as trusted" |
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
| Checks passed, rule accepted, next milestone exists | A complete attempt plus plan 5's chain state | The next instruction |
| Checks passed, no rule acceptance or final milestone | A complete attempt | The result, for the operator |
| A check failed, budget left | A complete attempt plus plan 5's count | The failure summary and attempts left, as the command line prints them |
| Refused, stopped, or budget spent | `admit` and plan 5 | The reason, for the operator |

**Gaps this exposes. They are for the owners of plans 3 and 4; this plan only names them.**

1. **Submitted but not yet admitted.** Between `prefrontal submit` and the pending anchor, the reader's highest attempt is the earlier one. If that attempt passed, a hook that reads only "current state" would relay a pass for a tree the controller has not seen. The hook needs the command line to say which tree and submission id a receipt is for, and whether the newest local submission has an anchor yet. The command line would have to remember its last submission id locally. A proposed test row covers this.
2. **A pending anchor cannot be told apart from a lost publish.** Both look the same from the work repository. Only the anchor's age separates them, and the hook should not judge that. If a distinction is wanted, the command line should print the anchor's `created_at`, and the registration should say how long a run may take.
3. **Reading needs a credential.** The reader needs Commit statuses read and Checks read on the work repository (plan 3, plan 9). With no credential in the session, `status` cannot answer, and the hook can only report that.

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

**What the script does in each mode.** Every path prints one JSON object or nothing, and exits 0.

| Mode | Condition | Output |
| --- | --- | --- |
| Bad input | Stdin is not the expected JSON | `{"systemMessage": "..."}` naming the fault. No snapshot, no block |
| Idle | No active task or chain | Nothing |
| Snapshot | Active, and the tree hash differs from the last snapshot | `prefrontal snapshot`, then continue to the next row |
| Continue | The command line reports a rule acceptance and a next milestone | `{"decision": "block", "reason": "<next instruction>"}`. If the instruction is longer than a set limit below 10,000 characters (F8), the reason is one line pointing to `prefrontal brief` |
| Failed, budget left | The command line reports a failed attempt not yet relayed in this session | `{"decision": "block", "reason": "<failure summary and attempts left>"}` |
| Already relayed | The same result as the last block, with `stop_hook_active` true and no new submission | `{"systemMessage": "..."}`, no block |
| Pending | Pending anchor only, or submitted with no anchor yet | Per question 2. Under option A: poll the command line until the hook's own deadline, then as "Unavailable" |
| Unavailable | Any unavailable state | Per question 3. Under option A: `{"systemMessage": "Verification unavailable; no attempt counted. <case>"}` |
| Finished or stopped | Stopped, budget spent, final milestone submitted, refused | `{"systemMessage": "..."}` for the operator |

**"Already relayed" is a new behaviour, and it touches the goal's rule that the hook "never decides a stop on its own".** Without it, a failed result would block every stop until the agent resubmits. With it, the hook keeps a small local record of the last result it relayed (for example under `.git/`), which is state the agent can edit. It counts nothing and accepts nothing. Joshua may prefer the hook to block every time and let the eight-block cap end a stuck turn. This is raised here as an input, not decided.

### Local test plan for Joshua's Windows machine

For a local session to run. Nothing here touches this repository, GitHub, or any credential. Use a scratch folder, for example `C:\tmp\hookprobe`, with `git init` run in it. Record each observation next to its number.

**Setup.** Save the script below as `C:\tmp\hookprobe\.claude\probe\probe.py`. It has been run only by hand on Linux with made-up input, never under Claude Code. The file `MODE` beside it selects the behaviour; `probe.log` beside it collects one line per run.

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
| 12 | Delete `C:\tmp\hookprobe` | | |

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

1. Questions 1, 2, 3 and 5 above, with the recommendations as inputs only: B, A (bounded), A, and "not needed".
2. Question 4, part 2: a go-ahead, or not, for one push of `refs/prefrontal/cloud-push-test/1`.
3. Whether a local session runs the Windows checklist before questions 1 to 3 are ruled on. Items 5, 7, 8 and 10 can change the recommendations.
4. Whether the "already relayed" mode is acceptable under the rule that the hook never decides a stop on its own.
5. Whether the registration line in "Interfaces" is replaced by the exec-form proposal.
