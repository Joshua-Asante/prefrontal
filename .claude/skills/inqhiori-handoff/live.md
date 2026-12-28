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

## Supervisor example

From the scripts directory, with a private archive and event sink that
persist each record once, use the following setup.

```python
import channel, handoff, live

case = channel.PrivateCase("exercise", archive)
handoff.record(case, "start", None, tier="full")
controller = live.Controller(
    case, log,
    discovery=[live.Source("prior.txt", "prior-v1", discovery_text)],
    terms=live.Source("rules.txt", "rules-v1", terms_text),
    reserved=("signal.txt:1-1", "lot-v1"),
)
packet = controller.dispatch()  # Identify
```

A light case omits terms and reservation. A Source may specify inclusive
`first` and `last` lines. Earlier lines become empty placeholders so
citations retain their coordinates. Notice lists all supplied windows in
grant order, including one-line windows as `name:n-n`. Use the exact
reserved range in the plan. Optional `forms` map phase names to static
`instruction` and llama.cpp `grammar` strings. Review them independently
before dispatch, including the separate `tally` and `observation` forms.
Never derive a form from a live result or use it to require approval.

Check `controller.pending()[0]` after each step. Dispatch only pending roles
and `tally` (which handles both Observation stages). At `authorize` the
supervisor uses the [authorization procedure](SKILL.md#supervisor-procedure).
At `release` use `controller.release(custodian)`. That callback receives the
current authorization. The custodian must independently check authority,
case, plan, clearance, deadline and prior access before reading. It returns
the first-access receipt and a matching `Source`. A withheld case never calls
that service. Supply the approved stop record with `dispatch(stop=source)`
on applicable later steps. A terminal case admits no further dispatch.

Keep the exact inputs, versions, runtime policy, generated replies, clock
events, actual service access and revocation records in a protected archive.
A successful tool call or a well-formed reply cannot establish understanding.
Recount the originals separately. Integration remains a recommendation.
