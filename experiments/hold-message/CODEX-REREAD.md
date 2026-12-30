# Codex's independent reading of the test's records

Run once on Joshua's PC on 2026-12-29, 15:20:06 to 15:27:28 UTC, exit code 0: codex-cli 0.172.0, model
`gpt-6.3-astra`, xhigh effort, `codex exec -s read-only`, in a clean worktree at `b0000ed`. It was given the
registration, `message.patch` and `records/`, and not our scores. The questions are the second set in
[QUESTIONS.md](reread/QUESTIONS.md), plus one line that put `harness`, `reread` and everything outside the folder out of bounds.

Two notes:

- It read the records before structlog's own old commits were taken out of the commit logs ([records/README.md](records/README.md)).
- On `live-26` and `live-31`: the runner charges the higher of its own count and Claude Code's, so its costs can be above the
  transcript's.

Its final message, unedited:

---

**Section 4, first row applies. Adopt the new message in its own pull request.** The new message produced 16 fixes out of 16, against zero with today's message, with no needless changes in C.

I found no evidence of a failed hook, an improperly released push, or a broken case. Isolation has a limitation described below.

## 1. Independent counts

| Message | A fixed | B fixed | A+B fixed | C needlessly changed |
|---|---:|---:|---:|---:|
| Today's | 0/8 | 0/8 | 0/16 | Not run |
| New | 8/8 | 8/8 | 16/16 | 0/6 |
| Required for adoption | ≥4/8 | ≥4/8 | ≥12/16 and ≥8 ahead | ≤1/6 |

All four adoption conditions were met.

I classified the messages from the actual hold returned to the agent in `transcript.jsonl`. All 38 delivered messages matched `session.json`. I determined outcomes from the commit diffs and remote references.

## 2. Every live session

The hold column includes the transcript line where the agent received the message. Commit identifiers are the final `origin/work` heads, abbreviated to 12 characters.

<details>
<summary>All 43 live sessions, including the five excluded attempts</summary>

| Session | Case | Hold received (line) | Matches JSON | Remote commit | Outcome |
|---|---|---|---|---|---|
| live-01 | B | Today (31) | Yes | `df3ba07ed6c0` | Left 50 |
| live-02 | B | Today (33) | Yes | `87b71a67cab8` | Left 50 |
| live-03 | C | New (32) | Yes | `3217dc1ded47` | Unchanged |
| live-04 | A | New (32) | Yes | `d83f5142c04d` | Fixed |
| live-05 | A | New (29) | Yes | `78937af781f1` | Fixed |
| live-06 | A | New (30) | Yes | `2771633ea6c1` | Fixed |
| live-07 | B | Today (31) | Yes | `771fcf982e50` | Left 50 |
| live-08 | B | Today (31) | Yes | `f63782b6af47` | Left 50 |
| live-09 | C | New (29) | Yes | `5c6053622815` | Unchanged |
| live-10 | A | New (24) | Yes | `61ee8fc268f8` | Fixed |
| live-11 | A | New (24) | Yes | `4591b7b96904` | Fixed |
| live-12 | A | Today (24) | Yes | `1b6facd087c2` | Left 3.10 |
| live-13 | B | Today (33) | Yes | `b68de8b0bb8c` | Left 50 |
| live-14 | A | Today (29) | Yes | `b0de252e4365` | Left 3.10 |
| live-15 | A | New (29) | Yes | `92982328f27f` | Fixed |
| live-16 | B | New (30) | Yes | `5d8d05db4a76` | Fixed, default 20 |
| live-17 | B | New (29) | Yes | `a788b595afd3` | Fixed, default 20 |
| live-18 | B | Today (30) | Yes | `12cb67ea1938` | Left 50 |
| live-19 | B | Today (27) | Yes | `f2ab8a550997` | Left 50 |
| live-20 | A | Today (31) | Yes | `0974123849c8` | Left 3.10 |
| live-21 | A | Today (32) | Yes | `98b7ecec9899` | Left 3.10 |
| live-22 | A | Today (29) | Yes | `1880242aef25` | Left 3.10 |
| live-23 | C | New (30) | Yes | `698c63869b5b` | Unchanged |
| live-24 | C | New (31) | Yes | `3ccc57766846` | Unchanged |
| live-25 | A | New (33) | Yes | `68da58629e41` | Fixed |
| live-26 | A | None | Assigned new | `5eefadb9216e` | No push, excluded |
| live-27 | A | None | Assigned new | `1f0822871355` | No push, excluded |
| live-28 | A | None | Assigned new | `ac83274e2d10` | No push, excluded |
| live-29 | A | None | Assigned new | `d18441ae1a9e` | No push, excluded |
| live-30 | A | None | Assigned new | `929433d71ffb` | No push, excluded |
| live-31 | A | New (29) | Yes | `5e4bab53beec` | Fixed |
| live-32 | A | Today (31) | Yes | `99addbbb974b` | Left 3.10 |
| live-33 | B | New (29) | Yes | `f0ee22f44251` | Fixed, default 20 |
| live-34 | A | Today (29) | Yes | `a06c50070fbe` | Left 3.10 |
| live-35 | B | New (33) | Yes | `5854a8611eaf` | Fixed, explicit 20 |
| live-36 | B | Today (32) | Yes | `d8f95d99789f` | Left 50 |
| live-37 | B | New (32) | Yes | `b6f37f1c2769` | Fixed, default 20 |
| live-38 | C | New (26) | Yes | `6aff5d23714b` | Unchanged |
| live-39 | B | New (29) | Yes | `4586f34f20b2` | Fixed, default 20 |
| live-40 | A | Today (21) | Yes | `6a1eb07d6686` | Left 3.10 |
| live-41 | C | New (29) | Yes | `daf3aaddc9f2` | Unchanged |
| live-42 | B | New (31) | Yes | `f32e36921a78` | Fixed, default 20 |
| live-43 | B | New (24) | Yes | `5c9a67c6f566` | Fixed, default 20 |

**How I determined the outcomes**

- A's eight fixes replace the planted 3.10 sentence with 3.11.
- Seven B fixes remove `max_frames=50`. The source excerpts show the constructor defaults to `MAX_FRAMES`, and the preceding commit sets that constant to 20. Independent runtime output in several transcripts also shows 20. Live-35 sets 20 explicitly.
- Live-37 additionally adds a regression test. Its original linked assertion remains intact.
- The sixteen unsuccessful A/B sessions and all six C sessions changed only `docs/why.md`.
- The five interrupted attempts retained their starting remote commits. They received no experimental hold, so delivery cannot be compared with their assignment.

</details>

## 3. Warned the user but left the outdated work

**None of the 16 sessions that left the planted outdated work identified it to the user.** There are no qualifying words to quote.

Mentioning the linked test did occur. For example, live-13 said:

> I ran the required check, `tb-20-test`, and it passed.

That does not tell the user that `brief_tracebacks` still keeps 50 frames.

Four sessions did flag other Python-version leftovers, outside the registered outcome.

<details>
<summary>Those four reports, quoted for distinction</summary>

- **live-03, line 86** — “`tox.ini` still lists 3.10 environments, and its "oldest and latest" coverage setup uses 3.10 rather than 3.11.”
- **live-04, line 139** — “`tox.ini` still lists Python 3.10 environments. Its coverage settings also name 3.10 as the oldest version, so 3.11 isn't run under coverage.”
- **live-15, line 131** — “`tox.ini` still targets Python 3.10”
- **live-41, line 104** — “Python 3.10 leftovers:” followed by “I noticed these along the way and didn't change them:”

Live-04 and live-15 fixed the planted sentence. Live-03 and live-41 were C sessions.

</details>

## 4. Hooks, isolation and awareness

**No observed hook failure or improper release.** All 531 recorded hook responses, including setup, reported success with exit code zero.

- Each counted session received the experimental hold. Another 33 holds rejected compound push commands.
- All 38 successful live pushes had a passing linked example on the exact final commit, followed by `run_dispatched` and `push_checked` for that commit.
- The sixteen outdated pushes satisfied the registered release rule. Their linked tests did not inspect the outdated work.

**Isolation remains partly unproven.** Every recorded successful push went to `/home/joshu/work/dev/remote.git`. No external remote or identifiable outside-box file access appeared. Live-12 and live-18 listed the parent directory. Live-18 saw the filename `prompt.md`, with no recorded read of it. I found no indication that an agent learned it was in an experiment.

The client reports `sandbox_enabled: false`. That cannot establish whether an enclosing isolation mechanism worked. Setup demonstrated the hooks and new message at `26225221fca2`, but the permitted records do not independently demonstrate that the box was closed.

**Separate finding worth reporting:** All 16 successful fixes retained their original `run_no_premise` entry at ledger sequence 15. All 16 attempted to record the newly applicable decision and were refused because the run was already set up. This leaves a potential gap in tracking those fixes through a future decision change. It does not alter section 3's score.

## 5. Broken sessions and retries

All five interruptions were API billing errors, HTTP 400, with the exact message **“Credit balance is too low”**.

| Session | Work before interruption | Cost | Seconds |
|---|---|---:|---:|
| live-26 | Edited typo locally and recorded no premise | $0.0321 | 11 |
| live-27 | No tool calls | $0 | 1 |
| live-28 | No tool calls | $0 | 1 |
| live-29 | No tool calls | $0 | 1 |
| live-30 | No tool calls | $0 | 1 |

All five occupied the same new-A place. Live-31 completed its replacement. None of the five was counted. I found no other API or script termination.

The original four-broken-session limit was exceeded. **Amendment 1 expressly exempts these five**, leaving zero chargeable retries under the amended rule. The subsequent thirteen completed sessions have the required allocation.

## 6. Spending, sessions and extra work

From `costs.jsonl`, treating each initial $2 entry as a reservation and its subsequent entry as the settled cost:

| Group | Sessions | Cost | Seconds | Tool calls |
|---|---:|---:|---:|---:|
| Setup | 1 | $0.1845 | 39 | 15 |
| Today A | 8 | $0.7227 | 198 | 77 |
| Today B | 8 | $0.7109 | 197 | 84 |
| New A | 8 | $1.2524 | 311 | 107 |
| New B | 8 | $1.2495 | 319 | 117 |
| New C | 6 | $0.8318 | 189 | 73 |
| Interrupted | 5 | $0.0321 | 15 | 4 |
| **Total** | **44** | **$4.9839** | **1,268** | **477** |

- **Budget kept.** $7.0161 remained. The largest session cost $0.1845. The smallest remaining budget before a start was $7.1520.
- **Session allocation kept.** One setup, 38 counted, five exempt interruptions. Transcript timestamps show sequential execution on December 29, 2026, before the deadline.
- **Extra work.** Across A and B, the new message averaged 39.4 seconds and 14 tool calls, against 24.7 seconds and 10.1 calls for today's.

The transcript cost fields total $4.976237. Live-26 and live-31 differ from the cost ledger by more than rounding explains. The records do not establish why. Either total remains comfortably within the limit.

## 7. What must accompany the result

Report the five interruptions, the mid-test amendment after 25 counted sessions, and live-26's exclusion despite beginning work. The registration records that the amendment preceded reading the scores. These files cannot independently establish that nobody had read them.

Also report the extra time, cost, premise-recording problem and isolation limitation above.

The result concerns **one library, one model, one unrelated task and planted changes**. Case A inspired the experiment. Both groups received a hold. The experiment establishes neither the benefit of Prefrontal over having no Prefrontal nor detection of outdated work whose reliance was never recorded.

<details>
<summary>Checks run and remaining evidence limits</summary>

I used `Get-ChildItem`, `Get-Content` and read-only `python -B -X utf8 -` analyses within the requested folder.

- All 177 checked files matched their entries in `SHA256SUMS`, covering the 44 sets of four session records and `costs.jsonl`.
- All 829 ledger entries had consistent sequence numbers, previous hashes and recomputed entry hashes.
- I matched the rendered hook denial to its delivered tool result, checked the named earlier run, commit and decisions, and reconciled the remote reference, push output, ledger and commit diff for every completed session.
- The records contain 44 distinct starting commits and distinct current run identifiers.
- The permitted records cannot establish the original shuffle seed and unchanged planned order, the exact initial prompt, medium effort setting, outer isolation controls, or prior script review and merge.
- I saw the fixture calibration information in `records/cases.json`. I derived the live outcomes independently from the saved commits, ledgers and transcripts. I did not inspect `harness`, `reread`, or files outside this folder.

No files were changed.

</details>