# T4 plan C′: cloud worker, local coordinator

Written by Claude (local session, T4 coordinator), not Joshua. **Draft for Joshua's ruling.** He
asked for it ("Yes, plan C'", 2026-11-24). Nothing here has been run, started or dispatched.

**Decision needed:** approve C′, change it, or pause T4. Codex reviews this file first.

## Why option A cannot run

Option A (seq 71) needs a cloud runner that starts the worker and fetches its native event
listing. T1–T3's coordinator could do both, through the `claude-code-remote` tools
(`get_session`, `list_events`). Four cloud runners on 2026-11-24 did not have them: one moved
from a local session, and three started fresh. The last two had both repositories and reached
the sandbox. All four stopped at the pre-flight check, with nothing written. Routine run logs truncate tool inputs, so they cannot stand in. This goes
into goal 1's report as a break.

## The route, in short

1. **C0 transcript test.** Joshua starts a throwaway cloud session in `prefrontal-worker-sandbox`, with only `prefrontal-sandbox`. The coordinator brings it here with `claude --teleport` and checks that the transcript is whole. If it fails, stop.
2. **C1 converter.** A reviewed converter turns local transcript files into the events the unchanged audit reads. It is merged before dispatch.
3. **C2 tree check.** A cloud session with both repositories checks `task/t4` read-only. The coordinator records the result.
4. **C3 dispatch.** On Joshua's words, the coordinator records the brief and gives him the exact prompt and its hash. He starts t4-a1 on claude.ai/code with only the sandbox attached.
5. **C4 submit and C5 decision.** The transcript is teleported and converted, and Joshua fetches the candidate with a read-only token. `submit` runs here under WSL, then Joshua decides.

The coordinator stays the ledger's only writer.

<details><summary>Each step in full</summary>

| Step | Who | What |
| --- | --- | --- |
| C0 Transcript test | Joshua, then the coordinator | Joshua starts a throwaway session on claude.ai/code: environment `prefrontal-worker-sandbox`, only `prefrontal-sandbox` attached, prompt `Run pwd and reply with its output.` The coordinator brings it here with `claude --teleport <session>` and checks the local transcript: the first user message is that prompt, and it holds exactly one Bash call. It records a `coordinator_note` with the counts and SHA-256. If teleport fails or the call is missing, stop: T4 waits for Joshua. |
| C1 Converter | The coordinator, then Codex | Add a converter from local transcript files (the session file plus its `subagents/` files) to the event shape `audit.tool_calls` reads, with tests, by PR. The audit code itself does not change. It is merged before dispatch, because the audit rule is fixed before a worker starts. |
| C2 Tree check | A cloud session with both repositories, then the coordinator | The session checks `task/t4` read-only, as at seq 57, against `t4-requests.md`, and reports its commands and results. The coordinator records the `task_tree_check`, citing that session. It is the second route, after the custodian's. |
| C3 Dispatch | The coordinator, then Joshua | On Joshua's words: `minexp prepare --task t4` (the brief's SHA-256 must be `254a6a32…`). The coordinator gives Joshua the exact prompt (the brief, then `Push your change to the branch worker/t4-a1.`) and its SHA-256. Joshua starts t4-a1 on claude.ai/code in `prefrontal-worker-sandbox`, with only `prefrontal-sandbox` attached and model `claude-opus-5-5`, and gives the coordinator the session ID. The coordinator records `worker_dispatch`. The teleported transcript's first user message must hash to the recorded prompt. |
| C4 Submit | Joshua, then the coordinator | After the push, the coordinator teleports and converts t4-a1's transcript. Joshua runs a reviewed read-only fetch of `worker/t4-a1` with a sandbox-only token. The coordinator runs `minexp submit` here, under WSL, with `--sandbox-root /home/user/prefrontal-sandbox` (as for T2), and records it. |
| C5 Decision | Joshua | He decides on t4-a1. The ledger is snapshotted by PR. |

The coordinator remains the ledger's only writer throughout.

</details>

## Differences from T1–T3, for the report

- Joshua starts the worker, not the coordinator.
- The transcript is teleported and converted, not the native event listing.
- Receipts run under WSL on Python 3.12.3 and pytest 9.0.3, not Linux Python 3.13.18 and pytest 9.2.0.
- The second tree check is by a cloud session that holds no ledger.

<details><summary>Open questions and checks behind this draft</summary>

- **Q1. Does teleport keep the whole transcript?** C0 tests this on one call, which cannot prove
  completeness for a long run. Teleport may also need an interactive terminal, which Joshua
  would run.
- **Q2. Which tool input does the audit read?** Local entries carry `message.content` tool_use
  input, plus `wireToolInputs` and `input_transformations`. The converter should pass on what
  ran; Codex's view is wanted.
- **Checked offline on this session's own transcript:** wrapping each assistant line as
  `{"assistant": {"message": …, "parent_tool_use_id": null}}` gave all 244 tool_use blocks to
  `audit.tool_calls`, unchanged. Subagent files were not part of that check.
- `claude --help` (2.1.319) lists `--cloud [description|session_id|url]` and
  `--teleport [session]`. Neither was run.
</details>
