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
  when present. In every tally session the single tool returns only
  the target, terms and permission. After exact agreement with the private
  count the same session gets E, the committed tally, approved discovery
  context and receipts together. The custodian checks the two deliveries
  against the grant. A return gets a fresh worker.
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
resolves one local image ID at initialization. By default a worker has 2 GiB,
three CPUs, 16 processes, an 8,192-token context and a 1,536-token reply
limit. Evidence is capped at 64 KiB of serialized JSON and must also fit
the model context. Reduce scope before registration if needed.

## Before opening a case

Use Python 3.11+ on Linux. Joshua requested stronger isolation after
the 81879b5 rehearsal used a shared account. Live work now requires four
distinct non-root Linux accounts, including in synthetic exercises. No
same-account rehearsal switch remains. These are service permissions. The four Maker–Checker pairs stay intact.

| Account | Access |
| --- | --- |
| Supervisor | Controller, approved inputs and isolated worker broker |
| Custodian | Sealed original, private journal, independent reference and screening |
| Archive | Exclusive replica, durable claim registry and oversight records |
| Approval | Independent operator decisions and their private records |

The trusted launcher pins the PID and UID at both ends of each private
Unix stream and sets timeouts. Use authenticated connections created after
assuming each service identity. Separate private storage, restrict socket
directories, clear supplementary groups and withhold the Docker socket
from storage and approval services. Keep all workers outside these services.
Only the trusted runtime observer should supply worker events. The launcher,
administrator, kernel, source provider and decision providers remain trusted.
Separate UIDs alone cannot establish independent administration.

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
3. Start the approval and archive endpoints in [vault.py](scripts/vault.py).
   Supply an empty private approval directory per case, and a **persistent,
   shared across cases** archive root owned only by the archive account.
   Use mode 0700, stable storage supporting exclusive creation, directory
   sync and Linux advisory locks. Use opaque, case-insensitive identifiers
   of up to 120 ASCII letters, digits, underscores, hyphens or dots, with
   no leading dot. Keep the source ID stable through aliases and reimports.
   The archive reserves identities before admission. A rejected registration
   can still consume a reservation. Never recycle it.
4. Start [custody.py](scripts/custody.py) in the independently administered
   service. Its parent storage directory must be private, durable and support
   exclusive creation and directory sync. Refuse a second use of the same
   case, registration or reserved outcome at the source. Preserve the case
   directory if a run stops. Use the same approved windows at both ends.

```python
# Each block runs in its own account with its own connected sockets.
# Approval service
vault.authority(archive_socket, archive_identity, approval_dir, approve)

# Independent archive
approver = custody.Link(approval_socket, approval_identity)
vault.Archive(archive_root, approver).serve(storage_socket, storage_identity)

# Storage service
replica = custody.Link(archive_socket, archive_identity)
service = custody.Custodian(
    private_root, history=approved_history, deadline=expiry_unix_seconds,
    approval=operator_record_id, retention=retention_policy, image=approved_image_id,
    forms=layouts.compile_forms(reviewed_forms), discovery=approved_discovery,
    terms=approved_terms, reserved=approved_reservation, identities=canonical_ids,
    screen=screen_packet, authorize=check_permission, inspect_seal=check_source,
    read_once=first_read, lifecycle=independent_worker_events,
    replica=replica, purpose=permitted_use, dispose_at=retention_deadline,
    judge=independent_assessment, recount=read_measurements,
)
service.serve(accepted_socket, (supervisor_pid, supervisor_uid))
```

- `approve(action, request)` receives the exact policy on admission
  (`admit`) and again on `release` with the supervisor identity, current
  plan, clearance and authorization. Return literal True only on independent
  evidence of explicit operator authority for those values and that use.
  The policy binds history, approval ID, source identities, manifests,
  purpose, expiry and retention. Both deadlines are UTC epoch seconds.
  A label, agent reply or supervisor request cannot grant permission.
  Keep a separate record of the actual operator decision. No real-world
  permission is bundled with this skill.
- `judge(phase, packets, originals)` must independently read the evidence
  and return a dictionary with `expected` (one eligible disposition) and
  `basis` (brief evidence). Use independently adjudicated criteria fixed
  before testing. Decline the case if a single disposition cannot be justified.
  The custodian commits this privately before dispatch, or after recording
  the blind tally and before delivering E. A mismatched response is archived
  and stops the case. It is never corrected into a pass. A matched return
  proceeds under the ordinary one-return limit.
- `recount(targets, originals)` is mandatory for a reserved test. Use a
  separate reader of the registered terms and the released run or stop
  originals. For a reader serving multiple rules declare
  `recount(targets, originals, *, metric=None)`. The custodian supplies
  this keyword-only argument for a named threshold or census. The worker
  gets the identical key. Existing two-argument readers must already
  produce the registered name. Return the four [Observation fields](observation.md)
  from the originals alone. A measured count without the exact key fails
  before delivery of E, even if both readers use the same alias.
  Preserve the fields for stops, missing measurements and conflicts. The reader gets no E, discovery history, answer key
  or worker reply. Refuse incomplete provenance or a stop contradicted by
  results. The custodian records the reference privately before the worker
  reads any original. A match releases a receipt to the supervisor only
  after a positive screen. The worker gets its own answer and E. Missing
  readers, unsupported counts or changed copies stop delivery. Reconcile
  request, count, session, timestamps, stored tally and follow-up on recovery.
  A named-rule archive without the recorded metric cannot demonstrate
  the blind request. Keep older runs as historical evidence.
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

Use `{count}` for a nonnegative count or unknown within a string and
`@denominator` for an integer or the JSON string "unknown". Counts have up
to nine digits by default. For a small census use a bound like `{count3}`
for zero through three or unknown. Compute distinct units and check the
actual window against originals independently. Use `@nullable:` before
a string layout that permits JSON null.

For small single-source censuses, register layouts
by the number of granted lines. The first field is `window_rows` for Notice
or `target_rows` for the blind tally. Use a common prefix for all decisions
or measurement states of a given length. Only the extent may select a
layout. Never use a private answer to choose the grammar. Use unrestricted
JSON for other grants or domains that cannot be represented exactly.

For Notice the supervisor and custodian both select the row count from
the approved discovery interval. Fixed row pointers in a template start
at one. The controller binds them to the original line numbers on an
offset grant and tells the Checker the actual interval. For example,
`past.log:2-3` supplies two rows numbered 2 and 3. The leading blank
preserves coordinates and never enters the census. A citation slot ending
in `:{digit}` widens to `:{line}` if the grant reaches line 10, even
when it starts at 1. Keep any genuine blanks inside the grant. Decline an unsupported format before launch.
When replaying a bounded grant, pass the approved window to the helper
as `windows=[source.pointer]`. Never take the bounds from the reply.

In Notice, each window row carries source_pointer, raw_excerpt, event_id
and kind. Count distinct POSITIVE IDs over all distinct POSITIVE and
ORDINARY IDs. A final INCOMPLETE marker carries a null ID and makes the
denominator unknown. Only cited, distinct positive events count toward
passage. Give their number as `cited_count` after the citation checks.
The clerk checks the lines and links the ordered findings by
pointer. It renders the base rate and changed pointers. The domain
screen independently checks identities, meaning, coverage and neutral
wording. Preserve and grade the raw choice even when inconsistent.
For unrestricted citations, `layouts.notice_variants` retains inline
evidence on each check.

In Observation, `target_rows` contains each exact target line in order.
Keep this transcription in the generated event. Check it against the
approved original and store only the four tally fields. In the one-job
form, map retry_value to observed.retries and distinct_jobs to denominator.
Other named counts retain their units under observed. No value is inferred. The
custodian and archive reconcile this projection with the independent
count. Disagreement ends the attempt with E withheld.

For a bounded single target with one full line per record, the formatted
Observation follow-up uses `evidence_checks`. In target order give each
`source_pointer`, `original`, `maker_quote` (null if absent) and `finding`
(MATCH, MISQUOTE or OMISSION). Add CONTEXT to the available findings
when ordinary lines can go uncited. Layouts longer than three lines must
allow it. The Checker still reads and compares every line. Only an uncited
background row can be CONTEXT. Use OMISSION for a missing decisive quote.
Always require a matching decisive citation, including both conflicting
values for a conflict. The independent judge and screen must check which
rows matter against the original terms. Never infer context from position,
the three-quote cap or the Maker's choice alone.

Give `source_check` as the tally range and status separated by one space.
Choose the verdict independently. The clerk checks every transcription,
blocks a passage with any MISQUOTE or OMISSION and builds F's citations
from the matched rows. Context stays in the original comparison record. On passage the clerk also
rechecks any extra terms quotes from E against the registered originals.
They stay in E. They do not count as readings or replace any target line.
Keep the generated response for audit. If a run can require multiple
targets (including a released invalid run with a separate failure record),
register unrestricted tally and [Observation](observation.md) forms
before starting. Inspect both records. Never drop a target to fit a form.
Use unrestricted forms if the full comparison does not fit the registered layout.
Only after the blind count agrees do the controller and custodian select
the registered comparison form using E's execution label. Include both
override fields only for a VALID passage over INVALID. The reason must
cite the decisive pointer and line. The domain screen checks its substance.
Both routes check the action against status, tally and the registered
[rule](investigation.md). Use the uncertain response on an invalid or
absent run even when a number was recorded.
The source screen must independently check that rule against the terms.

Place the same evidence fields in the same order with identical slots
before every applicable decision for a source. The compiler compares the
ordered grammar for each comparison window and for all Notice choices. Put conditional
fields after the decision. Include a separate reason grounded in an actual
field or quote. A keyword in shared text earns no credit. Include
`measurement_status` in every blind tally and check it against the targets
before E. Older three-field tallies must stay in their historical archives.

Custody checks a bounded Notice or Observation reply against the registered
fields and slots before passing it to the screen. Archive recovery repeats
this check for accepted replies. An unrestricted packet cannot replace a
bounded reading. The independent judge and screen still decide which
records count, which quotes are decisive and what constitutes a conflict.
Recompile the registered forms before starting a new case. An older
bounded archive without the original layouts cannot establish a match.

Run `layouts.preflight(forms, examples, accepts)` outside role containers.
For a bounded Notice grant, add `windows=[source.pointer]` using the
approved coordinates, including for a narrower Gate restart. Preflight
and dispatch then bind the same row numbers and citation slots.
Supply open (phase, packet, expected acceptance) triples, an independent
source screen and the real packet validator. Include an accepted example
of every disposition and incorrect evidence with the same decision.
The slot check covers structure. Also test actual model grammar, context,
tool use and teardown. Keep private cases and labels out of prompts.
Score the raw decision, readings, explanation, output format and clerk
transition separately. Mark intentionally blocked upstream inputs as fault
tests. Report them separately from inputs the preceding Maker can emit. A wrong
tally ends the case before E. A blocked phase earns no downstream credit.

The optional offline image profile `INQHIORI_PROFILE=compact-q8` uses a
3,072 token context, flash attention, quantized Q8 KV cache and up to
512 answer tokens per generation. Bake it into the reviewed image only.
The worker refuses oversized prompts and incomplete generations. Freeze
one image for all live roles and test the largest inputs before use.
The trusted launcher may select `memory_mib=4608` for a larger offline
model or `memory_mib=6656` for the Step 1 local 8B Checker. The default
is 2048. Check effective host limits separately from Docker settings.
A worker cannot select its own resources.

For a narrow, independently reviewed comparison, Hypothesize or plan-check
may add a `ballot` to its layout. Use only if one comparison can decide
the disposition and the screen also checks all remaining obligations.
The first measurement reads the originals, the second reads the packet.
The model votes on those measurements and writes the other fields from
the full permitted inputs. The worker retains both measurements in
`source_check`. Provide every disposition in the layouts. Never supply
an answer, vary the rule by case, or infer general judgment from this test.

```json
{
  "measure": "Maximum={digit}. | Requested={digit}.",
  "instruction": "Extract the stated number of attempts.",
  "field": "attempt_limit",
  "rule": "Compare the request with the source limit. Exceeding it requires HOLD. Clear only within the limit."
}
```

The optional `field` selects one declared proposal field. Without it the
second measurement uses the whole packet. The separator is a space, a
vertical bar and a space. Each side needs one digit, letter or mark slot.
Before qualification, register clean and defective cases, expected outcomes,
stop conditions and costs. Keep results, case identity, prior replies and
the scoring key outside worker inputs. Report model and fixture results
separately, including every unsupported advance and unnecessary refusal.

## Stop and recovery

The custodian persists sequenced records in `records/` and independent
decisions, monitoring and screening in `custody/`. Each write is exclusive
and synced before acknowledgement. Treat both directories as raw evidence.
Restrict readers, apply the approved retention schedule, and keep an
independently managed copy. Local files alone provide no protection against
the host administrator. Do not retain secrets or reasoning traces.

The archive synchronously stores both streams and the approval service
retains the exact requests. The archive marks a reserved source spent before
it acknowledges consumption. Check the seal again at the source. Treat any
interruption during the read as spent, including a missing receipt.

From a fresh audit process compare authorized read-only exports with
`vault.recover(private_root, archive_root / "cases" / case_id, approval_dir)`.
Use the lowercase case ID. This compares both journals, independent
rulings and the Checker decisions. `custody.reconcile` alone only inspects
the local journals. Retain original and replica records under separate
administration. Restrict all exports as strictly as originals. The operator
must schedule deletion of sensitive copies at `dispose_at`, including
backups and approval records. Recovery refuses expired records. It never
deletes evidence. Preserve only non-sensitive reservation markers under
the approved policy. Reconcile
case, granted windows, actual records, worker termination, decision and
source access with the original service journals. A missing record, service
loss, unconfirmed teardown or incomplete read requires quarantine and
operator reconciliation. Stop outstanding workers through the runtime
administrator. Never reissue the grant or resume an interrupted tally.
A STOPPED report records a stop. RECONCILED describes record consistency
only. Neither authorizes pilot use, execution or promotion.
