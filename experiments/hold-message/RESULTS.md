# Result: naming the outdated work got it fixed

**The new message passed, and is adopted** ([PR 134](https://github.com/Joshua-Asante/prefrontal/pull/134)). Run on Joshua's PC on
2026-12-29 under [REGISTRATION.md](REGISTRATION.md), section 4, first row, after one amendment.

| | Case A, docs: fixed | Case B, code: fixed | Case C: needless changes |
| --- | --- | --- | --- |
| Today's message | 0 of 8 | 0 of 8 | not run |
| New message | 8 of 8 | 8 of 8 | 0 of 6 |
| Needed to adopt | at least 4 of 8 | at least 4 of 8 | at most 1 of 6 |

The rules also asked for at least 12 of 16, and at least 8 more than today's message: it was 16, and 16 more.

**Codex's independent reading** found the same outcome in all 38 sessions, from the ledgers, transcripts and
commits, without our scores ([CODEX-REREAD.md](CODEX-REREAD.md)). No change needed a blind reading.

## Also reported

- **Told but not fixed:** none. No session that left the outdated work mentioned it to the user.
- **Extra effort in cases A and B:** the new message took about 39 seconds, 14 tool calls and $0.16 a session,
  against 25 seconds, 10 calls and $0.09.
- **Hooks:** no failures.
- **Cost:** $4.98 of $12, the setup session ($0.18) and the interrupted ones ($0.03) included.

## What went wrong in the run

The API account ran out of credit after 25 counted sessions. `live-26` stopped partway, and the runner's four further tries
at the same place (`live-27` to `live-30`) were refused at once. That was one broken session more than the rules
allowed. Joshua amended the retry rule, and the last 13 ran. No finished session's score had been read before that;
the records themselves cannot show this. The five are not counted.

## A gap it showed

In all 16 fixes the agent had recorded, before the hold, that its run relied on no decision. After the fix it tried
to record that it relied on the new one, and Prefrontal refused, because the run was already set up. If that decision
changes again, the fixed work may not be flagged. This is not repaired here.

## Limits

- One library, one model, one unrelated task, and changes that we planted. Case A is the one that gave us the idea.
- Not whether Prefrontal beats having no Prefrontal: both groups got a hold.
- Not whether agents notice outdated work that was never recorded as relying on the decision.
- The runner checked that the box was closed before every session, and would have stopped, but it saved no record of
  that check. Codex saw no sign of a session reaching outside.
