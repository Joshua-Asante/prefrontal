# Supervised role workers

The trusted supervisor owns the case and role dispatch. A separate custodian
controls first access. Live work also requires a separate approval service
and an independent copy of the audit records. For automated roles, use the Linux launcher in
[`scripts/channel.py`](scripts/channel.py) or a comparably isolated runner.
Stop if independent isolation or read access to originals is unavailable.

## Installation and trust

Use Linux with Python 3.11+, a trusted local Docker service at
`/var/run/docker.sock` and a preinstalled, operator-approved
`python:3.12-slim` runtime. Install the skill and reviewed role programs
read-only. The supervisor or a trusted worker broker manages Docker. Never give a role that
access. The launcher resolves the installed runtime without pulling it,
checks the created container configuration before sending data and removes
the container after completion, failure or timeout.

Each invocation, including Gate, a return or plan revision, gets a fresh
container with an unprivileged identity, private PID and IPC namespaces, a
read-only root, no host mounts, no network, dropped capabilities, no privilege
gain, resource limits and no Docker logging. Anonymous standard streams
carry JSON. An individual reply is limited to 64 KiB. There are no persistent
named pipes. Code and its children run in the same container.

The kernel, Docker service, supervisor, reviewed programs and source selection
remain trusted. For local models, [the live controller](live.md) uses this launcher with a dedicated inference image.
The live path requires a separate authenticated custody service. It archives
the dispatch, screens each response and reconciles independent runtime
events. Keep the worker, supervisory and storage permissions separate. It cannot
isolate an external chat or a remote tool. Never attach a general-purpose
agent with host access to this channel. For other model roles, a separate controller
must enforce the same per-dispatch input and tool restrictions outside the
model, including disabling unassigned connectors, shell, memory and delegation.
Use a separate VM if the host kernel is outside the trust boundary.

## Supervisor API

Import from the skill's scripts directory. Set up an archive outside role
access. Supply a private directory or a memory-only case. Archive each entry
once, keep the clocks on one host and stop on loss of state.

```python
import channel, handoff

case = channel.PrivateCase("census", archive)  # archive(name, bytes)
handoff.record(case, "start", None, tier="full")
# For each pending role supply only that phase's approved source texts.
packet = channel.dispatch(case, programs, originals, grants, log, recount=private_count)
```

- `programs` maps phase names to preapproved standalone Python source.
  Supply a separate domain implementation for each role. Never take code,
  grants or paths from packets. The kit supplies the runner and role
  specifications. It cannot choose an appropriate domain measurement.
- `grants` maps each phase to an independently approved list of canonical
  source IDs for that dispatch. `originals` maps those exact IDs to original
  UTF-8 text. The supervisor must provide only approved records, preserve
  line coordinates and keep all deciding ranges sealed through clearance
  and permission. Supply a separate stop record when appropriate. Do not
  share a whole file if only a range is granted. For a partial file preserve
  line coordinates with empty lines outside the approved range.
- `log(event)` stores private dispatch, effective configuration, timing,
  transfer, submission and teardown events. Protect this archive as raw data.
  Screen free text at every handoff before launching the next worker.
  Any worker error or missing receipt stops the dispatch. Close the case
  with a reason and preserve the archive. Never silently start over.

Each program defines `run(data)` returning the role's JSON object. No stdin,
stdout, live calls or module-level work. The runner passes `role`, `originals`
and `packets` keyed exactly as in `channel.INPUTS`. Additional fields are
`allowance_seconds` for Gate, `correction` for the returning Maker, or
`constraint` for a linked Question correction. Only the assigned role gets
those fields. The supervisor starts each active A, B and Gate clock at
the start signal after input readiness and ends it on reply. Provisioning,
input transfer and teardown have separate event times.

Observation also defines `tally(data)`. Its first input contains only the
role, originals and the fields from `handoff.tally_request(E)`. This supplies
ordered `targets` and, for a named rule, its `metric`. Give the same fields
to the independent reader of the authorized originals before dispatch.
Keep the plan private and obtain `private_count` from that reader.
Use the four-field object only for Observation. Keep it outside worker
inputs. The supervisor checks equality and commits the tally
through the helper before sending `packets.investigation` and `tally` to
the same worker. Acknowledgement precedes comparison. See
[Observation](observation.md) for the schema. An interrupted tally cannot
authorize a new trial.

The supervisor alone records `authorize`, `release`, `start` and `close`
through the helper. Never pass supervisor privileges or review discussions
to a worker. The helper validates receipts. Only the custodian can attest
to actual first access.
