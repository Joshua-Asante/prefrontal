# One read-only tool for local model sessions

Use [live.py](scripts/live.py) from a trusted Linux supervisor for small,
versioned UTF-8 snapshots. Each role runs inside a new offline container.
No model receives an account, shell, workspace, conversation history,
other agents or service connectors. A hosted session with additional tools
is outside this controller's scope. Use synthetic data until the intended
deployment has independent approval.

## Operation

The worker has one mandatory operation, `read_original()`. The only
accepted request is `{"tool":"read_original","arguments":{}}`. The
supervisor binds a private pipe to one case, versioned set of ranges,
role, attempt, plan revision when applicable, and expiry. It serves all
permitted evidence together, once. A model cannot select sources or paths.
The worker then returns JSON. The supervisor alone owns state transitions.

- Reserve separate files for discovery, terms and the outcome. Supply
  stable source IDs, distinct even ignoring case, and immutable version
  labels. The supervisor checks provenance, document identity, duplicates,
  line coverage and prior access independently. A label cannot prove these.
- Identify, Notice and Gate receive discovery only. A light case ends at
  Notice. In full work Gate runs in a separate deterministic worker. It
  retains every record, makes no edits and skips indexing. The usual
  measured time cap applies. Use this mode only when that policy fits.
- Question, Hypothesize, planning and independent plan review receive
  discovery and terms. Results stay with the custodian. The four pairs,
  holds, one-return limit and packet routing in [SKILL.md](SKILL.md) apply.
- After a matching release, the remaining roles also receive the approved
  result. Supply a separate stop original for a withheld or unperformed
  run. Observation and Integrate can read the original authorization and
  release receipts under `custody.authorization` and `custody.release`
  when present. Observation receives its targets first. Only after a
  recorded tally does the same session get E and its own tally, with no
  second grant. A return gets a fresh worker.
- Check each accepted packet for instructions, reasoning leaks and
  unsupported facts before continuing. Never edit a rejected reply into a
  pass. A failed dispatch closes the inquiry. On lost state, interrupted
  service, failed logging or uncertain teardown, stop and reconcile the
  supervisor and Docker records before any further use.

## Runtime

Keep the [transport controls](transport.md). Preinstall an approved,
credential-free image with Python 3.12, `llama-cpp-python` (tested with
0.3.16 plus dependencies in `/opt/deps`) and a compatible Qwen3 GGUF
at `/opt/model.gguf`. Use trusted local artifacts, compatible native CPU
libraries and no inherited volumes, services or working records. For example,
build from a directory containing just the Dockerfile, installed dependencies
and weights, with your approved base already present.

```dockerfile
FROM python:3.12-slim
COPY --chmod=0555 deps /opt/deps
COPY --chmod=0444 model.gguf /opt/model.gguf
```

Run `docker build --network=none --pull=false -t inqhiori-local:qwen3 .`.
Weights and dependencies are separate from the skill. The supervisor
resolves one local image ID at initialization. A live worker has 2 GiB,
three CPUs, 16 processes, an 8,192-token context and a 1,536-token reply
limit. Evidence is capped at 64 KiB of serialized JSON and must also fit
the model context. Reduce scope before registration if needed.

## Before opening a case

Use Python 3.11+ on Linux. The supervisor and custodian are separate services.
Run each under a dedicated account. Keep the custodian off the model host's
Docker socket. A trusted launcher supplies a connected local Unix stream,
the approved peer PID and UID at each end, and timeouts. Pin both peers using
kernel credentials. Use a private service directory with restricted socket
access. Only synthetic exercises may set `rehearsal=True` on both ends to
share a UID. Distinct processes are always required. The host kernel,
administrator, launcher and service implementations remain trusted.
Peer identity alone conveys no release authority.

1. Register the operator's scope, deadline, retention policy and source
   inventory with the custodian. Register the precise case history, image ID,
   reviewed forms and full permitted views of discovery and terms. Map every
   window, including the reserved and any stop window, to a distinct canonical
   source identity. Check versions, aliases, provenance and previously seen
   events at ingestion. Keep the outcome and its read service off the supervisor.
2. Use a fresh `channel.PrivateCase`, call `handoff.record(case, "start",
   None, tier="full")` and provide the resulting history to the launcher.
   Keep a private copy of initial case metadata. All later case entries
   are synchronously archived by the link. Keep one connection for this case.
3. Start [custody.py](scripts/custody.py) in the independently administered
   service. Its parent storage directory must be private, durable and support
   exclusive creation and directory sync. Refuse a second use of the same
   case, registration or reserved outcome at the source. Preserve the case
   directory if a run stops. Use the same approved windows at both ends.

```python
# Storage service. These values and callbacks come from the approved deployment.
service = custody.Custodian(
    private_root, history=approved_history, deadline=expiry_unix_seconds,
    approval=operator_record_id, retention=retention_policy, image=approved_image_id,
    forms=layouts.compile_forms(reviewed_forms), discovery=approved_discovery,
    terms=approved_terms, reserved=approved_reservation, identities=canonical_ids,
    screen=screen_packet, authorize=check_permission, inspect_seal=check_source,
    read_once=first_read, lifecycle=independent_worker_events,
)
service.serve(accepted_socket, (supervisor_pid, supervisor_uid))
```

- `screen(phase, packet, originals)` returns a boolean `accept` and a brief
  `reason` in a dictionary. Check the actual submission against the approved
  originals and scope, including free text, corrections, evidence and blind
  measurements. Reject instructions, reasoning traces and unsupported claims.
  Require an independent recount before accepting a measurement. Never
  rewrite the reply. A rejection closes the case. The role's own return
  disposition still permits the ordinary single correction.
- `authorize(authorization, plan, review)` checks independent operator
  authority, exact current documents, limits, source version and term validity.
  Only literal True permits RELEASE. WITHHOLD remains terminal for access.
  `inspect_seal()` reports `intact` and prior `reads` from independent service
  records. Retain the complete monitoring interval and any exceptions.
- `read_once(authorization)` enforces single use and the deadline at the
  source. Check identity, version and ranges there before reading. Return the
  factual release receipt, a `live.Source` and the actual access evidence
  with `prior_reads` and `reads`. A durable consume record precedes the call.
  Even an indeterminate first read exhausts the permission.
- `lifecycle(worker)` obtains actual create, start, die and destroy records
  from the independent runtime monitor. Each entry contains `worker`,
  `action` and integer `time_ns`. A worker never started may only have create
  and destroy records. Preserve the original runtime logs for reconciliation.

## Supervisor

```python
link = custody.Link(connected_socket, (custodian_pid, custodian_uid))
controller = live.Controller(
    case, private_event_sink, link=link, discovery=approved_discovery,
    terms=approved_terms, reserved=approved_reservation, forms=reviewed_forms,
)
packet = controller.dispatch()  # Identify
```

Check `controller.pending()[0]` after each step. At `authorize` use
`controller.authorize("RELEASE")` or `controller.authorize("WITHHOLD")` only
on explicit authority. At `release` use `controller.release()`. A worker
cannot supply a release callback. Dispatch other pending roles using
`controller.dispatch()`. The tally dispatch includes both Observation stages.
For a stopped run register the separate stop source with the service and
supply `dispatch(stop=source)` for each later role. A light case omits
terms and reservation. Use `controller.stop()` to close an open inquiry.
Use `controller.finish()` after closure. On lost state, close the channel,
quarantine the case and retain the journals.

A Source may specify inclusive `first` and `last` lines. Earlier lines
become empty placeholders. Notice lists supplied windows in grant order,
including one-line windows as `name:n-n`. Register the exact outcome range.

## Optional field layouts

Use unconstrained JSON by default. A role can have an `instruction` and a
list of `layouts` defining the packet fields. Supply identifiers, input
locations and vocabulary before registration. Use `{words}` for short
free text, `{digit}` or `{letter}` within a string, `{x|y}` for field
choices, and `@integer` or `@digit` for generated numbers. The compiler
requires independent fields and a refusal option on formatted reviews.
It omits example JSON blocks from those prompts. Keep all permitted
dispositions relevant to the scope. Never supply complete replies or
instructions that prescribe a verdict. Independently review instructions,
templates and the available choices. Compile-time checks alone cannot
assess framing or the quality of a model's reasoning.

## Stop and recovery

The custodian persists sequenced records in `records/` and independent
decisions, monitoring and screening in `custody/`. Each write is exclusive
and synced before acknowledgement. Treat both directories as raw evidence.
Restrict readers, apply the approved retention schedule, and keep an
independently managed copy. Local files alone provide no protection against
the host administrator. Do not retain secrets or reasoning traces.

From a fresh process call `custody.reconcile(private_root)`. Reconcile
case, granted windows, actual records, worker termination, decision and
source access with the original service journals. A missing record, service
loss, unconfirmed teardown or incomplete read requires quarantine and
operator reconciliation. Stop outstanding workers through the runtime
administrator. Never reissue the grant or resume an interrupted tally.
A STOPPED report records a stop. RECONCILED describes record consistency
only. Neither authorizes pilot use, execution or promotion.
