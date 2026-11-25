# T4 plan L: a headless local worker

Written by Claude (local session, T4 coordinator), not Joshua. **Approved:** "approve plan L"
(ledger seq 74) and "Accept local risk" (seq 75). Nothing has run for T4 yet.

## Why

Option A (seq 71) cannot run: four cloud runners lacked the `claude-code-remote` tools T1–T3's
coordinator used to start workers and read their events. This goes into goal 1's report as a break.

## The route

1. **Audit input.** The audit reads the CLI's stream events and Windows paths, with tests, merged
   before dispatch.
2. **Tree check.** The worker never reads the live sandbox, only the workspace in step 3, so the
   coordinator checks that workspace: one branch at `ebd83e7`, tree `6ca75932`, only the tree's
   objects, exact bytes. The custodian's check (seq 72) covered the live sandbox.
3. **Workspace.** Outside every repository: a local bare repository holding only `task/t4` at
   `ebd83e7` (from the custodian's local copy), and the worker's clone of it. No network, no token.
4. **Dispatch, on Joshua's words.** `minexp prepare`; the brief's SHA-256 must be `254a6a32…`.
   Then, in the clone, with an allow-listed environment (no credential variables; Git's system
   config off, so no credential helper): `claude -p <brief + branch line> --model claude-opus-5-5
   --output-format stream-json --verbose --setting-sources project --strict-mcp-config
   --mcp-config '{"mcpServers":{}}' --tools Bash Read Edit Write Glob Grep --allowedTools Bash Read
   Edit Write Glob Grep`. The saved stream is the transcript. The coordinator records `worker_dispatch`, with the prompt's
   SHA-256.
5. **Submit.** The candidate is `worker/t4-a1` in the bare repository. `minexp submit` runs under
   WSL, with `--transcript-complete`. Then Joshua decides, and the ledger is snapshotted by PR.

The coordinator dispatches, as in T1–T3, and stays the ledger's only writer.

## Differences from T1–T3, for the report

- The worker runs on Joshua's machine as his user, on Windows, not in an isolated Linux container.
  It could read the pack; the audit's path checks are the only guard.
- The transcript is the CLI's stream, not the cloud event listing.
- Receipts run on WSL Python 3.12.3 and pytest 9.0.3, not Python 3.13.18 and pytest 9.2.0.

<details><summary>Codex's review of <code>972a86a</code>: four findings, and what was done</summary>

- **P1, Windows paths:** `audit.outside` reads `C:\…` as relative, so a pack read could audit
  clean. Prerequisite: Windows-path handling with tests, before dispatch.
- **P1, permissions:** `--tools` only exposes tools; `--allowedTools` is added above.
  Prerequisite: a rehearsal of an edit, commit and push with these exact flags.
- **P2, transcript:** `submit` reads one JSON document. Prerequisite: reading the stream line by
  line, failing on a bad line, with a CLI test.
- **Security P2, accepted:** the worker runs as Joshua's user with Bash, so it could read the
  pack or change his files before any verdict. This machine has no Docker or Windows Sandbox.
  Joshua accepted the risk (seq 75) over first testing a cloud worker with `claude --teleport`.
- **The three prerequisites** are done in this PR: `minexp/audit.py` (Windows paths, stream
  events), `minexp/__main__.py` (`--transcript-format stream-jsonl`), with tests in
  `tests/min_experiment/test_local_worker_inputs.py`. The rehearsal follows.

</details>

<details><summary>Checks behind this draft (two headless test runs, 2026-11-25)</summary>

- **Default flags.** `claude -p` loaded all of Joshua's user setup: his connectors (Gmail, Drive,
  Slack, Notion, Calendar, Todoist), the goals tool, `RemoteTrigger`, `SendMessage` and his hooks.
  That is why step 4 has the isolation flags.
- **With step 4's flags.** The session started with tools Bash, Edit, Glob, Grep, Read and Write
  only, no MCP servers and no hooks. Built-in skills and agent types were listed, but without the
  Skill or Task tools they can't be used.
- **Audit.** Wrapping each stream event of type `assistant` as `{"assistant": {"message": …,
  "parent_tool_use_id": …}}` gave the run's one Bash call to `audit.tool_calls`.
- **Not checked:** a run as long as a real task; whether Bash can still reach outside the clone
  (it can, as for any local agent).
</details>
