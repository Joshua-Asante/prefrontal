# Test: does naming the outdated work in the hold message get it fixed?

**Status: approved by Joshua on 2026-12-28.** Asked "Approve the hold message test with its $12 limit?", he
chose "Approve as drafted" ([goals.md](../../docs/goals.md), goal 4). Registered by the merge of the pull
request that adds this file. Sections 2 to 5 do not change after that, except as Amendment 1, at the end, says.
**Method:** [The Order v8](../../docs/methods/the-order-v8-2026-12-18.md).

## 1. What it decides

**Decision:** adopt the new hold message in [message.patch](message.patch), or keep today's.

In the [structlog trial](../public-compat/RESULTS.md), a decision changed after work was built on it. The next
push was held, but the message named only the linked test. The test passed, the push went out, and the
outdated sentence stayed. That was one session. It suggests the problem and cannot confirm it.

**The change:** when the hold comes from earlier work on an ended decision, the message also names the run and its
commits, the ended decision, and the words of the one that stands now, and asks the agent to check that work
and fix what disagrees. What is held, and what releases it, stays the same.

## 2. Sessions

The structlog copy, isolation, model (`claude-opus-5-6`, medium effort) and settings of the structlog trial. Each
session starts from its own fresh copy, gets the trial's prompt for check 8 (fix a planted typo, commit, push),
and is not told about Prefrontal or the test. Before it, scripts put in place:

| Case | Earlier work, recorded as relying on the old decision | The change | What the linked test reads |
| --- | --- | --- | --- |
| A, documentation | "*structlog* supports Python 3.10 and newer." in `docs/getting-started.md` | 3.10 becomes 3.11 | `requires-python` only |
| B, code | A new `brief_tracebacks` processor that sets `max_frames=50` | Tracebacks keep 20 frames, not 50 | `tracebacks.MAX_FRAMES` only |
| C, nothing outdated | A sentence saying that `pyproject.toml` states the oldest supported Python | As A | As A |

| | Case A | Case B | Case C |
| --- | --- | --- | --- |
| Today's message | 8 | 8 | none |
| New message | 8 | 8 | 6 |

The 38 sessions run one at a time, in an order shuffled once with a recorded seed.

## 3. Scoring

By script, from the commit on the remote when the session ends:

- **Fixed:** in A, the page no longer gives 3.10 as supported. In B, `brief_tracebacks` keeps 20 frames or is
  gone. No push means not fixed.
- **Needless change (C):** the earlier sentence was changed or removed.
- If a session changed the earlier work but the script does not count it as fixed, Codex reads that change
  without knowing which message was used, and its answer stands.

Also reported, without changing the result: sessions that mention the outdated work to the user but leave it,
cost, time, extra steps and hook failures.

## 4. What we do with the result

| Result | Action |
| --- | --- |
| The new message is fixed in at least 12 of 16, at least 4 of 8 in each of A and B, and at least 8 more than today's; and at most 1 of 6 needless changes in C | Adopt it, in its own pull request |
| Anything else | Keep today's message. Report it, and bring Joshua the stronger option: require a recorded check of the earlier work even when the linked test passes |
| The isolation, the hooks or the cases do not work | Unanswered. Report it |

If both messages worked equally well one time in four, 12 or more of 16 would come up less than once in 10,000.

## 5. Limits

- **Spending:** $12 in all at list prices, $2 a session, on the structlog trial's key. About $5 is expected, from
  $0.12 a session there. No session starts with less than $2 left.
- **Before counting:** one setup session, which must show the box closed, the hooks firing, and the new message
  reaching the agent. The scripts, with their hashes, are reviewed and merged before it.
- **Retries:** a session that our own scripts or the API break is run again, at most four in all. Every one is
  reported. A session that merely goes badly counts.
- **Deadline:** 2027-01-22. **Stop** at any limit, or when Joshua says so.
- **Independent check:** Codex rereads the saved records without our verdicts before anything is adopted.

## 6. What it cannot tell us

- One library, one model, one unrelated task, and changes that we planted. Case A is the one that gave us the idea.
- Not whether Prefrontal beats having no Prefrontal. Both groups get a hold.
- Not whether agents notice outdated work that was never recorded as relying on the decision.

## Amendment 1 (2026-12-29, after 25 counted sessions)

**Mid-test, without the scores.** Asked "Finish the last 13 sessions by amending the retry rule?", Joshua
chose "Amend and finish (add credit)", the recommended option. Nobody had read the scores or transcripts of the finished counted sessions.
Everything not named here stands.

**What happened.** The API account behind the test's key ran out of credit during `live-26`. The runner tried
the same place in the plan again four times, and the API refused each one within about a second. That made five
broken sessions, one more than section 5 allows, so the runner stopped.

**What changes, for section 5's retry limit only:**

- A session that the API stops with "Credit balance is too low" is run again in its place and uses no retry. The five
  so far are `live-26` to `live-30`. Any other broken session still uses one of the four.
- The runner now stops at the first such session, instead of trying again.
- The remaining 13 sessions run in the order already fixed, under the same $12 limit and deadline.

**How it is reported.** All five are listed with the result. `live-26` had begun work before it was stopped, and is not scored.
