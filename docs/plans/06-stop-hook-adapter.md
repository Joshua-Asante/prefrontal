# Plan 6: Claude Code stop-hook adapter

## Goal

Give Claude Code sessions automatic snapshots and milestone continuation through a Stop hook that calls the same command line. The adapter carries snapshots and results and has no authority. It never accepts, never counts attempts, and never decides a stop on its own.

## Spec sections

- Works during the run: level 2, "Trust comes from the runner", and "Continuation needs a presence in the session"
- Longer runs: milestone chains, steps 4 and 5
- Before any build: "One outside ask returns with the adapter" (the Harbor hook test)

## Interfaces

**Hook registration.** The target repo's `.claude/settings.json` gets a `Stop` hook running `python -I .prefrontal/vendor/prefrontal/reflection/adapters/claude_code_stop.py`.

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
