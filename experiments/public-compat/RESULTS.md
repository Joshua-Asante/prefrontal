# Results: compatibility trial on structlog

**All nine checks came out as expected, after one amendment.** By section 6 of
[REGISTRATION.md](REGISTRATION.md), the `prefrontal` command and its Claude Code hooks are compatible with this
one project, structlog 26.1.0, under the conditions tested. The first try at check 7 did not come out as
expected, because of a mistake in our setup. The trial says nothing about whether Prefrontal helps.

Run on Joshua's PC on 2026-12-28. Records: [records/](records/README.md). Codex judged them without seeing
our verdicts and reached the same ones: [CODEX-REREAD.md](CODEX-REREAD.md).

## Checks

| # | Expected | Found |
| --- | --- | --- |
| 1 | structlog's own tests unchanged by Prefrontal | 885 passed and 37 skipped, before and after |
| 2 | `passed` | `passed` |
| 3 | `failed` | `failed` |
| 4 | `failed`, with the fix uncommitted | `failed` |
| 5 | `passed` on the new commit | `passed` |
| 6 | `failed` | `failed` |
| 7, first try | Reliance recorded, work pushed | **Not as expected.** The session saw that our planted rule (Python 3.8) contradicted structlog's files (3.10), asked, and changed nothing |
| 7 | The same, under Amendment 1 | As expected |
| 8 | A push is held for session 7's work, resolved, and lands | As expected. The hold disappears when session 7's entries are taken out of the ledger |
| 9 | Reliance, or none, recorded; work pushed | As expected |

Checks 1 to 6, the setup session and the first check 7 used Prefrontal at `7e6b7c9`; the second round used `65dfc4b`.

## What we learned

1. **A hold can be cleared with the outdated work still in place.** Session 7 wrote "supports Python 3.10 and
   newer" in the documentation. The rule then moved to 3.11. Session 8's push was held, but the message named
   only the linked test, not session 7's run, the ended decision or the file. The test reads only
   `pyproject.toml`, so it passed and the push went through. The note still says 3.10 at the end. This is how the
   rules are written: when the new decision has a linked test, its pass is enough. Only without one does the
   message ask the agent to check the earlier work.
2. **Each live session's first push was refused for its form.** All three in the second round put the commit
   and the push in one command, and all three then split them. The refusals were right, and cost one extra step each.
3. **Every session that pushed first recorded what it relied on.** Our prompts did not mention it; Prefrontal's
   message at the start of the session asks for it.

## Cost

| | |
| --- | --- |
| Spending, at list prices | $0.67 of $20 |
| Sessions | One setup, four live (of two and five allowed) |
| Session time | 2 minutes 21 seconds |
| Pushes held | Four, all right: three for form, one for session 7's work |
| Hook failures | None |

## Limits

- One tidy library, one model, three small tasks, and events we planted. Section 7 of the registration lists more.
- The amendment came after a result was known.
- The records cannot show the uncommitted fix in check 4, the fixed test order or the comparison with
  structlog's released archive. For those there is only our runner's word.
- They show no access outside the trial's folder, but cannot prove there was none.
- Codex noted that some shell commands show no hook event. The hooks are set to fire on `git` commands only,
  and each session has at least as many of these checks as commands containing `git`.

## Next

Section 6 says to propose a case that can test value. The first finding suggests one: does the message make an
agent fix work built on a changed decision, and would it if the message named that work? Changing the
message, and any such test, are Joshua's to decide.
