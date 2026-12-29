# Runner for the hold message test

The rules are in [REGISTRATION.md](../REGISTRATION.md). `run.py` carries them out in Ubuntu, under WSL, on
Joshua's PC. The box, its probe, the relay, the prompt and the hooks' settings are those of the
[structlog trial](../../public-compat/harness/README.md), used unchanged. Everything goes in a home of its own,
`~/work`, so the trial's records are not touched.

Order: `prepare`, `cases`, `setup`, a person or agent reads that session's transcript, `accept`, `sessions`, `tally`.
Start `relay.py` with the socket `~/work/compat-records/relay/relay.sock` before `setup`.

## Choices the rules leave open

- **The two messages** are `attention/push.py` at `a16c2d6`, and the same file with `message.patch`. The file is
  replaced before each session, at the same path, and compared after it.
- **Each session starts the same:** Claude Code's home and both repositories are restored, anything else left in the
  box is removed, and the run stops if a session changed the tools.
- **The earlier work** is recorded by the product's own hooks, called by script as a real session would.
- **`cases`** checks each case without a model: structlog's tests pass, the linked test passes although the earlier
  work is outdated, and the score turns when that work is put right.
- **The setup session** is case A with the new message. Its outcome is seen before the counted ones, and is not counted.
- **Broken** means no result from Claude Code, or an API error. A session stopped by its own time limit (15 minutes) or
  cost cap counts.
- **Order:** the 38 sessions are shuffled with seed 20261228. A broken one is run again in its place.
- **Code that no longer loads** (case B) is not fixed, and goes to Codex to read.

`SHA256SUMS` lists the script, the patch and the trial files they use, and a test compares them.
