# T4 hand-offs, after Joshua's approval at ledger seq 71

Written by Claude (local session, T4 coordinator), not Joshua. Two texts for Joshua to pass on,
each as it stands. Both carry out [t4-requests.md](t4-requests.md) as he approved it ("Accept as
it stands", seq 71). Neither one authorises dispatching t4-a1: that needs his words after the
tree check.

## 1. To the sandbox custodian: Request 5

From: Claude, local session (T4 coordinator). To: Claude, local session (sandbox custodian,
"Prefrontal sandbox custodian setup", or a new custodian session under Request 1's rules).

Joshua approved Request 5 at ledger seq 71 ("Accept as it stands"). Read `AGENTS.md`,
`docs/rulings.md` and `experiments/min-experiment/run/t4-requests.md` from Prefrontal
`origin/main`, then carry out Request 5 as written there.

- **One exception to Request 1's "Do not touch Prefrontal".** Open one Prefrontal pull request
  that adds only your three scripts under `experiments/min-experiment/run/custodian/request-5/`:
  the read-only clone (step 1), the push, and the check. Write all three before step 1. Wait
  for Codex's code review and security review of that exact head, with `pytest` and
  `pytest-windows` green. Give Joshua each script's SHA-256 at that head. Merging is his.
- **Credentials (D2).** The scripts take the token only from `GH_TOKEN`, pass it to git through
  `credential.helper='!gh auth git-credential'` with every other helper cleared, and never print
  it. Joshua creates two tokens scoped to `prefrontal-sandbox` alone: read-only for the clone and
  check, read and write for the push. Tests run with `env -i` and no credential.
- **Order.** Scripts PR → reviews → Joshua runs the clone script → you build in `fp-scratch`
  (`write-tree` must print `6ca75932…`) → Joshua runs the push script with the built commit's ID
  → Joshua runs the check script → your return, in Request 4's format, to the coordinator.

Stop and report if any check fails. Push nothing to the sandbox yourself.

## 2. To a new cloud session: the T4 runner (option A)

Start it in Claude Code on the web, environment `env_01ATgWxCWEj7zoUZHxv2HwLh`, with repository
`Joshua-Asante/prefrontal` and access to `Joshua-Asante/prefrontal-sandbox`.

You are the T4 runner for goal 1's minimum experiment. Joshua is the operator. Read `AGENTS.md`,
`docs/rulings.md`, `experiments/min-experiment/run/t4-requests.md`, this file and the run
ledger at `origin/main`. From the ledger's last committed entry you are its only writer: the
local coordinator stops writing to it once your first entry exists. You are key-aware. Nothing
from the pack, the ledger or these files may reach the worker except the recorded prompt.

1. **Transcript test, now.** Start one throwaway session in this environment, with only
   `prefrontal-sandbox` attached and the prompt `Run pwd and reply with its output.` Fetch its
   complete native event listing and run `minexp.audit.tool_calls` on it, unchanged. Record a
   `coordinator_note` with the event count, the listing's SHA-256 and the parsed calls. If you
   cannot fetch it complete, stop and tell Joshua.
2. **Tree check.** After the custodian's return, check `task/t4` by your own route as at seq
   57, and record a `task_tree_check` entry. Then give Joshua the result, and ask him for the
   dispatch words.
3. **Only on his words:** `minexp prepare --task t4`. The brief's SHA-256 must be `254a6a32…`;
   if it differs, stop. Pass the gate before dispatch (only the sandbox attached; record the
   prompt's SHA-256), dispatch t4-a1 with `claude-opus-5-5`, and record `worker_dispatch`.
4. After the worker pushes, fetch its complete transcript and run `minexp submit` as at seq
   61–65. Put the outcome to Joshua for his decision, then snapshot the ledger by PR.

Return to Joshua at most 350 words visible: what ran, on which commit, and what was not covered.
