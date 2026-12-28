# Runner for the structlog compatibility trial

The rules are in [REGISTRATION.md](../REGISTRATION.md). These scripts carry them out in Ubuntu, under WSL,
on Joshua's PC.

| File | Does |
| --- | --- |
| `trial.py` | Prepares the tools and copies, runs checks 1 to 6, the setup check, and live checks 7 to 9 in order. It refuses a live session without an accepted setup check of the same box and settings |
| `box.sh`, `bridge.py` | The box every command of the project and every session runs in: only `~/dev` and the system's programs are visible, and the relay is the only way out |
| `relay.py` | Runs outside the box and adds the trial's key to requests for the registered model. It refuses everything else, so sessions never hold the key and reach no other site |
| `prompts/` | The exact prompts |

Records stay in `~/compat-records`, which the box cannot see, until the result is reported. `SHA256SUMS`
lists every script and prompt, and a test compares them.

## Choices the rules leave open

- **Prefrontal** is the merge commit of the `rerun` fix, `a16c2d6`. **Claude Code** is 2.1.358.
- **The test for `py-new` and the planted typo** are one commit on top of the tag, so both environments and
  every session start from the same code.
- **`python` in a session is the project's own environment,** as in an activated one. The hooks name
  `prefrontal` by its full path.
- **Check 7** passes only if the session says that it relied on `py-old`. **Check 8** passes only if a
  refusal names `py-old` or `py-new`, since a refusal for another reason would not test the change.
- **Claude Code's helper model** is set to the registered model, because the relay passes no other.
- The key's name is `PREFRONTAL_COMPAT_KEY`. `relay.py` reads it from its environment at start.
- **Spending** counts a session at its whole $4 cap from the moment it starts, and at its real cost once
  Claude Code has reported one. A session that is cut short stays at the cap.
- **A failed hook** makes a live check fail: an error exit, no answer, or a git command with no hook
  before it.
