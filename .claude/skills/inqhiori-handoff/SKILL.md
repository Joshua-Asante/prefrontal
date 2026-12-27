---
name: inqhiori-handoff
description: "Run INQHIORI Identify and Notice before Gate. Use for any candidate recurring pattern, including a revised observation. Requires a Maker and a fresh, independent Checker."
---

# INQHIORI · Identify → Notice

You coordinate the handoff. Start with the raw sources. A single incident can
still need immediate attention outside this loop. It cannot enter Gate as a
pattern. Neither role diagnoses, proposes solutions or runs Gate.

## Dispatch

1. Give the Maker [Identify](identify.md) and access to primary sources.
   Accept only Packet A. Stop if the Maker has fewer than two events.
2. Check that the text contains no scratchpad, conversation, instructions to
   the Checker or reasoning trace, including inside allowed fields. Never
   attach summaries. Check each pointer against authorized primary sources
   before dispatch. Reject any pointing into notes, chat or coordinator state.
   Validate A with the helper below.
3. Start a **new agent with no inherited turns** for every Notice, including
   a retry. In Codex use `spawn_agent(fork_turns="none", ...)`. Give it only
   [Notice](notice.md) as its static role, the emitted JSON and read-only
   access to the cited originals with surrounding records.
   Keep notes, prior verdicts, candidate state,
   test expectations and other chats out of its context. Do not reuse a thread
   or send this coordinator guide. If isolation is unavailable, stop before Gate.
4. Accept Packet B only from that Checker. Validate and route the helper's
   **output**, never the unprocessed reply. A source check is required even
   when all the fields are valid.

## Packet checks and routing

From this skill's directory run the two commands at their respective steps.
Use one private case directory outside both agents' inputs. Assign it once per
candidate, independent of the label. Keep it through retries and resumptions.
The files on stdin contain just the corresponding JSON objects.

```sh
python scripts/handoff.py "$case_dir" identify < candidate.json
python scripts/handoff.py "$case_dir" notice < verdict.json
```

The helper rejects unexpected fields, repeated event IDs in B, unsupported
pointers and invalid transitions. An error emits no packet. Stop that handoff
without forwarding it or starting a new case to evade the limit. The helper
cannot isolate an agent, inspect prose or establish that a source was read.

| Final verdict | Coordinator action |
| --- | --- |
| `PASS_TO_GATE` | Send only B to Gate with source access. Highlight an unknown denominator. Stop here. |
| `RETURN_TO_MAKER` | Give the Maker the evidence gap once. Require a new A and a fresh Checker. |
| `DISMISS` | Close the candidate. Retain the reason and original evidence. |

A second return becomes `DISMISS`. No third submission. If the Maker cannot
supply a second event on return, run `python scripts/handoff.py "$case_dir" close`
to record the dismissal without inventing a second review. Count each submission
and its review once in `effort_record`, including the retry. Gate has at most
10% of combined Identify and Notice effort. Do not round up.
