# Resume one scope

Run the CLI from the Prefrontal root. Use a disposable Git target with at least one
commit. Store one JSON object per input file, or pipe it as UTF-8 using `--input -`.
The following PowerShell example uses a new temporary directory.

```powershell
$project = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
git init -q $project
git -C $project -c user.name=fixture -c user.email=demo@example.invalid commit --allow-empty -qm initial
$rev = git -C $project rev-parse HEAD
$latest = @{ scope='matrix'; version=1; direction='work'; source='fixture/message-1' }
$plan = @{
    type='plan'; scope='matrix'; run=$null
    instruction=@{ version=1; direction='work'; source='fixture/message-1' }
    budget=@{ id='release'; limit=2 }
    facts=@{ revision=$rev; goal='Deliver all rows'; step='Save report'
             authorized=$true; owed=@('matrix.csv'); decision='settled' }
}
$plan | ConvertTo-Json -Depth 8 | python -m judgment record --repo $project --input -
'{"type":"request","scope":"matrix","id":"save","deliverable":"matrix.csv"}' |
    python -m judgment record --repo $project --input -
python -m judgment brief --repo $project --scope matrix
$latest | ConvertTo-Json | python -m judgment resume --repo $project --input - --json
```

The request is pending. Inspect the file before retrying. Do not manufacture a
delivery from this example. A new process needs only this project and your latest
instruction, with the same executable package on its path.

### What to record

Each event has `type` and `scope`. Supply stable identities. Give portable references
to evidence, never its sensitive contents. Times are ISO 8601 with an offset. Use full
commit IDs. Each example is a disclosed fixture.

| Type | Further fields | Producer and meaning |
| --- | --- | --- |
| `plan` | `instruction`, `budget`, `run`, `facts` | Coordinator quotes a versioned instruction by reference and identifies a proposed step. Use the same budget ID and attempt limit across all variants of a question. Name an Attention run or supply explicit `null`. |
| `attempt` | `id`, `variant`, `outcome`, `ref` | Coordinator records each attempt once across the budget. `started` may be followed by `failed`, `abandoned` or `completed` with the same ID. All consume one attempt. A terminal record can also stand alone. The brief shows the last ID in order of first report, with its retained outcome and reference. Later updates keep that order. |
| `observation` | `id`, `origin`, `revision`, `observed_at`, `received_at`, `ref`, `outcome` | A tool reports a stable source event and upstream identity. A new transport or file location changes the reference only. `usable` and `unusable` count as observations. `error` means a failed measurement. |
| `request` | `id`, `deliverable` | The acting agent names the current step by a unique ID and identifies the owed item it will deliver, or `null` for other work. IDs starting with `stop/` are reserved. |
| `taken` | `id`, `at`, `ref` | Evidence that the agent attempted the requested action, linked by its ID. |
| `not_taken` | `id`, `at`, `ref` | Direct evidence that an ordinary request never ran. Keep the obligation and spent attempts. A retry needs its own request ID. This cannot confirm shutdown. |
| `effect` | `id`, `at`, `ref`, `outcome` | Observation after the action. Report `partial` or `failed`, or give the appropriate terminal effect. Only `delivered` clears the named obligation for that instruction. `completed` applies to a step with no deliverable. `stopped` requires an observed shutdown. |
| `stop` | `instruction` | A direct stop, normally saved by `resume`. It creates a pending request named `stop/VERSION`. |

Use [snapshot fields](README.md) in `facts`, omitting `schema`, `scope`, `receipt`,
`stop` and `budget`. These are supplied from the ledger and current HEAD. For a
recorded batch give `{"rule":"count","needed":5,"total":8}`. The adapter counts
distinct observations at the proposed revision. A changed batch after observations
is refused. For a statistical study use the governing registered rule separately.
Once the valid counts settle a discretionary batch, a later measurement error
remains visible without reopening it. Any promised coverage remains outstanding.

- To require an independent source or cohort, set `candidate` to
  `{"kind":"source","origin":"upstream-snapshot-2"}` or use kind `cohort`.
  Origin means the underlying snapshot or cohort. The program cannot discover
  undisclosed copies. Prior independent observations keep their distinct event IDs.
  A candidate and step identify one proposal across revisions and instruction
  refreshes. If a previously unseen candidate arrives alongside another origin
  in the history, assess its provenance and relevance before another retrieval.
  Previous revisions inform provenance only. Their observations cannot satisfy
  a current batch or check. Reusing a known origin for a new step or trying the
  only known origin again calls for a different source.
  To resolve the assessment, refresh the plan with your interpretation, remove
  or replace `candidate` and record the resulting decision or next step.
  An `assessment` note alone leaves the proposal open and grants no credit.
- Supply `quiet` as `{"until":"2027-01-02T12:00:00Z","poll_owed":false}` only
  for a guaranteed quiet interval. A required polling cadence takes precedence.
  A `deadline` is an absolute ISO timestamp. The next trigger is the earlier of
  the deadline and release. Project commands consult the local clock.
- Refresh the step, checks or revision with a new plan using the same instruction.
  A changed goal, obligations, permission or deadline requires a higher version.
  Existing attempts stay charged. Do not detach a linked run to clear a hold.

### At interruption or stop

Use `brief` for a read-only snapshot. Supply the current `scope`, `version`,
`direction` and `source` to `resume`. If they differ, reconcile the saved plan.
Stop affected work immediately on a direct stop even if writing the ledger fails.
Pass `direction: "stop"` using the current or a newer version. Record the stop
action and exit evidence separately. A later `work` instruction cannot silently
restart the job. After shutdown, record a newer plan with `direction: "reopen"`
and the source of the operator's explicit authority. Reconcile other scopes separately.
Repeated stops for the same work require confirmation of the latest request.
Earlier reports stay in the history.

If `brief` or `resume` finds a saved stop but cannot refresh the view, its error
still reports that stop. A failed `record` of another event may show only the
validation error. A damaged ledger can prevent recovery of the saved instruction.

In a stop error response, `recorded: true` means the stop was saved before the
refresh failed. `false` means this command failed before appending. `null`
means the write outcome is unknown. The failure could occur before writing a
line or after writing it but before updating the anchor. A hard interruption
may yield no response. Inspect the ledger and anchor before retrying.
In every case, confirm shutdown independently.

The ledger is the record. A saved Markdown brief is a disposable snapshot.
Use `--json` for the full list of evidence, actions and cautions. The CLI
checks committed HEAD, any linked dispatch receipt and the ledger chain and anchor.
It cannot inspect an uncommitted change, authenticate a speaker, validate real-world
provenance, detect a rollback of both ledger and anchor, or observe a process directly.
Use one writer at a time. Missing plans, malformed records and interrupted writes need
inspection. Conflicting reports stay visible and hold that scope for source reconciliation.
There is no automatic repair. Never start a new budget to bypass a stop.
