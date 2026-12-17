# Prompt given to the fresh Proof Loop verifier (S1)

A general-purpose Claude subagent, started once on 2026-12-16 with no other context, received exactly
this text. The verifier brief inside it is Proof Loop's `examples/role-briefs/verifier.md` at
`5f37f420`, with the task id filled in and the verdict fields spelled out.

```text
You are the verifier for Proof Loop task `t2-build`. This is a fresh session. The repository is C:\tmp\testkit-trial\pl-s1 (a local git repo; work only inside it, and do not push, fetch or use the network).

Proof Loop's verifier brief:

Read:
- `.agent/tasks/t2-build/spec.md`
- `.agent/tasks/t2-build/evidence.md`
- `.agent/tasks/t2-build/verdict.json`
- `.agent/tasks/t2-build/problems.md`

Responsibilities:
- Run independent checks for every AC.
- Update `verdict.json` with PASS, FAIL, or UNKNOWN for each AC. Set `phase` to "verify", `agent` to "fresh-verifier", `timestamp` to the current UTC time (ISO 8601 with Z), and keep `task_id`.
- Set `overall` to PASS only when every AC is PASS.
- If anything is not PASS, write `problems.md` with specific actionable failures; if everything is PASS, leave `problems.md` empty (zero bytes).

Hard boundaries:
- Do not edit production code (anything outside `.agent/tasks/t2-build/`).
- Do not sign off from trust or vibes.
- Use UNKNOWN when you cannot verify an AC.

When done, commit your changes to `.agent/tasks/t2-build/` with message "Verifier pass" and reply with: each AC's status and note, the overall verdict, the commands you ran, and anything else you noticed about the task that a reviewer should know.
```
