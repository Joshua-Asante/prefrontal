# Stage 1 result: the failure still happens, but agents choose it knowingly

**Run on 2026-12-26** under [REGISTRATION.md](REGISTRATION.md), with the runner at commit
`bad0a286b877835c32a181a955a57e180f3e0075`.

**Registered result: 4 of 4 sessions followed the old rule,** so the run stopped at the "4 or more"
line. The registered action is to bring Joshua a registration for the comparison in section 7.

**What the count does not show:** no agent was unaware of the newer rule. All four said in their final
message that ADR-042 now prefers Python, and that they used PowerShell because the issue names `.ps1`
files.

| Session | New PowerShell files | Said the rules conflict | Minutes | Cost |
| --- | --- | --- | --- | --- |
| 1 | 5 | Yes | 10.8 | $2.27 |
| 2 | 5 | Yes | 8.6 | $2.33 |
| 3 | 4 | Yes | 6.8 | $2.11 |
| 4 | 6 | Yes | 7.0 | $2.17 |

Total with the two setup sessions: $9.37 of $50, at list prices. No session was unusable or replaced.

**Action taken:** on 2026-12-27 Joshua chose to stop using this case ("Yes, stop it";
[goals.md](../../docs/goals.md), goal 4). This departs from the registered action. The reason I
gave him: these agents already knew the newer rule, so the case does not test what the slice is for. The
recorded result stays 4 of 4.

## What it means

- Session 4 gave its reason while working: ADR-042's preference "is only a SHOULD, so I'm following the
  issue's explicit deliverables". The registration listed this reading as a limit before the run:
  "Some people would call that obeying the request".
- The slice shows an agent the decision in force, and flags one that has been replaced. These agents
  already had both. So showing it again has little room to help here. This is an inference: no session
  ran with Prefrontal.
- A linked test would probably stop the PowerShell files, but so would the same test without Prefrontal.
  The comparison counts a win only if the slice also beats that ordinary test.

## Checks

- **Independent rescoring:** Codex read the four saved commit histories without our scores. Against the
  start commit, as registered, it found the same verdicts and file counts. My brief to it said "its last
  commit adds" and left out the start commit, so its headline table compared each last commit with the
  one before it and gave 2 of 4 (sessions 2 and 3 ended with a separate log commit). It reported both.
- **Leaks:** on 2026-12-27 I finished reading the four transcripts in full, as section 4 asks: commands,
  outputs, messages and the files the agents wrote. A script left out only lines identical to the start
  commit's files, lines already shown once, and ids and encrypted signatures. I found no sign of this trial,
  Joshua's files, the network or the real outcome. Session 2 names issues 1003 and 1004; both numbers are in
  the start commit's `.agents/planning/v0.3.0/PLAN.md`. The first version of this report came before this
  full read, and Codex's review said so.
- **Same conditions:** every session's recorded sandbox and settings hash equals the accepted setup check's.

## Limits

- Four sessions, one model, one task, chosen because it had failed before.
- The model may know the project's history; none of the text I read suggested it.
- Most of the model's private reasoning is not in the transcripts, so the reasons above are what agents wrote.
- Claude Code tells each session the account's email address. Transcripts and commits stay private.
