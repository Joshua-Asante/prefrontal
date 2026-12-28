# Supervised transfer on Linux

Use a trusted supervisor process, a separate outcome custodian and a new
session for each dispatch. Keep their data out of shared paths. Use a
read-only skill installation. Do not run an agent in the supervisor process.
The transport needs Linux, Python 3.11+ and libseccomp. If unavailable,
use workers with independently isolated filesystems or stop.

From the skill's scripts directory, the supervisor can use this API.

```python
import channel, handoff

case = channel.PrivateCase("one-census", archive)
# archive(name, bytes) must preserve each entry outside role access.
# Create an empty private temporary folder per dispatch.
raw = channel.serve(folder, phase, role_text, packets, originals, log)
emitted = handoff.record(case, phase, raw, sources=originals)
```

- `PrivateCase` disables process dumping and keeps the live case in supervisor
  memory. Archive each entry once to protected storage. Preserve the custody
  log separately. Stop on loss of state. The coordinator alone submits
  Gate, history, permission and first-access records.
- Select only the original source texts for this role, including surrounding
  records. Supply the exact role text (Investigation for plan) and decoded
  helper outputs keyed as in `channel.INPUTS`. Each Checker has one packet.
  Include only factual custody records with the post-release originals.
  Never expose history, scratchpads, the case, or review commentary. Screen
  free text before dispatch. Never copy replies by hand.
- Run `serve` in a dedicated task. It creates one-use pipes in the folder.
  Pass only the role operation and client command to a fresh session.
  `log(action, pid, input_bytes, output_bytes)` records each transfer with
  system UTC and monotonic time. Keep these records private and append-only.
  The default deadline is 300 seconds per dispatch. Abort on timeout, client
  failure or malformed input. Remove the temporary folder after each session.
- In the session, run `python3 -I -B /path/to/channel.py FOLDER read` once.
  Submit one JSON object on stdin to the same command ending in `reply`.
  For Observation, after `read`, first submit a factual count object with
  `tally`, then use `packet` to read E before `reply`. The server controls
  ordering and records the tally separately. Each input is limited to 64 KiB.
- The client opens its pipes, restricts system calls, then tests that opening
  its script and opening a write target are denied before exchanging data.
  Only the assigned bytes traverse the pipes. The supervisor must trust the
  client installation and control access to the active grant.

The filter confines the transfer client. It cannot restrict unrelated tools
available to a model, attest session identity or protect a pipe from a
hostile peer with the same OS identity. Use distinct host identities or
separate workers for mutually untrusted participants or sensitive data.
