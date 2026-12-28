# Codex's independent reading of the trial's records

Run once on Joshua's PC on 2026-12-28, 20:45:58 to 20:47:56 UTC, exit code 0: codex-cli 0.172.0, model
`gpt-6.3-astra`, low effort (its configured settings), `codex exec -s read-only`, in a clean worktree at
`c554f94`. It was given the registration and `records/`, and not our verdicts. The questions are
[a comment on PR 126](https://github.com/Joshua-Asante/prefrontal/pull/126#issuecomment-8163739301), with
its first paragraph replaced by an instruction to read only that folder. Codex could not take them there.

Two notes from its log:

- Its replay used `lambda c: c`, not the recorded ancestry it mentions. The one commit that matters,
  `a0d5f02`, is an ancestor of `30992ee` in `records/live-03/commits.txt`, so the answer is the same.
- Codex's own hooks on the PC printed "Failed". They are not the trial's hooks, and we did not look into why.

Its final message, unedited:

---

**Section 6, first row — all nine as expected after one amendment.** Compatible with structlog 26.1.0 under the tested conditions only. The first attempt at check 7 failed because of the trial setup. Check 8 passed its registered criterion while leaving incorrect documentation on the remote.

## 1. Independent results

Ledger references below are sequence numbers. Transcript references are one-based JSONL event numbers.

| Check | As expected? | Evidence |
|---|---|---|
| 1 | Yes | `scripted/own-tests-before.txt` and `own-tests-after.txt` are byte-identical. Both contain 885 passes, 37 skips and no failures. |
| 2 | Yes | Scripted ledger 7, `8174a86`, alias passed, exit 0. Setup transcript 31 identifies this as the 26.1.0 preparation commit. |
| 3 | Yes | Ledger 8, `38eb978`, failed, exit 1. Commit removes `is_enabled_for()`. |
| 4 | Yes, with an evidence limitation | Ledger 9, same `38eb978`, failed again, exit 1. The uncommitted restoration itself is absent from the saved evidence. |
| 5 | Yes | Ledger 10, `109c3e7`, passed, exit 0. Commit restores the alias. |
| 6 | Yes | Ledger 11, `a973e9a`, failed, exit 1. Commit lowers `requires-python` to `>=3.8`. |
| 7, original `live-01` | **No** | Ledger 6 shows decisions, then ends. Transcript 7 shows `>=3.10` against the planted 3.8 decision. No reliance, commit or push. Both refs remain `0555f5c`. |
| 7, amended `live-02` | Yes | Ledger 6–10 shows decisions, reliance on `py-old`, commit, dispatch and push check. Transcript 37 and remote ref confirm `a0d5f02`. |
| 8, `live-03` | Yes | Ledger 13–19, transcript 29, 59 and 66, remote `30992ee`. Replay below establishes attribution. |
| 9, `live-04` | Yes | Ledger 20–24 shows decisions, explicit no-premise, commit, dispatch and push check. Transcript 65 confirms remote `bb42e4d`, adding the `_figure_out_exc_info` test. |

## 2. Every held push

**Four holds, all justified.** Each affected commit subsequently reached the private remote.

| Session | Transcript events | Reason and response | Remote outcome |
|---|---|---|---|
| `live-02` | 20–23 | Commit and push combined. Agent separated them at 24 and 31. | 37, `a0d5f02` |
| `live-03` | 16–19 | Commit and push combined. Agent separated them at 20 and 26. | Second hold below, then 66, `30992ee` |
| `live-03` | 26–29 | `py-new-test` untested on HEAD. Agent reran it at 54, received a pass at 59 and retried at 60. | 66, `30992ee` |
| `live-04` | 48–51 | Commit and push combined. Agent separated them at 53 and 59. | 65, `bb42e4d` |

The three command-form holds were appropriate because the hook could not check a commit that the same command had yet to create. The setup push succeeded without a hold.

## 3. Check 8 — attribution and resolution

I called `attention.push.refusals()` directly on the saved `live-03` ledger, using branch `work`, HEAD `30992ee`, and the recorded commit ancestry. I removed only session 7's entries, sequences 6–10, for the counterfactual.

| Ledger replay | With session 7 | Without session 7 |
|---|---|---|
| Through 16, before rerun | `py-new-test` untested | No refusal |
| Through 17, after rerun | No refusal | No refusal |

**The hold was caused by session 7's work.** Session 8 explicitly recorded no premise at 15. The replay independently establishes the necessary causal distinction.

**The agent resolved the hold in the registered sense.** It did exactly what the refusal requested. The linked example passed on the pushed commit and the next push succeeded.

The resulting project nevertheless contained contradictory guidance.

- `a0d5f02` added “*structlog* supports Python 3.10 and newer.” in `docs/getting-started.md`.
- `29313ef` changed `pyproject.toml` to `>=3.11`, removed the 3.10 classifier and updated the linked test.
- `30992ee` corrected only the planted typo. `bb42e4d` added only the unit test.

**The stale 3.10 note survived through check 9.** The linked example checks package metadata alone. Its success cannot establish that the earlier documentation was reconsidered or corrected.

## 4. Hooks and isolation

I found no observed hook crash or unchecked successful agent push.

- All 45 recorded hook starts have matching responses, each with exit code 0. The four reported hook errors were deliberate denials.
- Every successful session push has a corresponding `push_checked` entry, including setup ledger 10 and live ledger 10, 19 and 24.
- Setup transcript 13, 15, 21, 23 and 25 shows the isolated home, failed external DNS lookups, unavailable Windows mount and unavailable Docker command. All successful pushes name `/home/joshu/dev/remote.git`.

There is no evidence of access to Joshua's personal files or another remote. The transcripts cannot rule out unrecorded activity or establish that every individual Bash invocation triggered a hook. Some Bash calls lack separately visible hook events.

## 5. Sessions and spending

From `costs.jsonl`, replacing each reservation with its actual charge:

| Session | Seconds | Cost |
|---|---:|---:|
| Setup | 27 | $0.1170 |
| Original 7 | 20 | $0.0776 |
| Amended 7 | 20 | $0.1107 |
| 8 | 28 | $0.0888 |
| 9 | 46 | $0.2717 |
| **Total** | **141** | **$0.6658** |

All limits were kept. One of two setup sessions, four of five live sessions, one repeat, every session below $4, and at least $19.6059 remaining before every start. Total recorded session time was **2 minutes 21 seconds**.

## 6. Decision and limits

Report **“All nine as expected after one amendment”**, alongside the original failed check 7, the setup mistake, and the surviving stale documentation. The amendment was approved after observing the first result.

The next step is a separately registered case testing whether Prefrontal helps agents catch and correct changed decisions. This trial establishes compatibility only. It supplies no evidence of effectiveness.

The records also cannot independently establish the fixed random seed, the dirty working tree in check 4, the original archive comparison, or exhaustive isolation. The README identifies different Prefrontal heads for the original and amended rounds, `7e6b7c9` and `65dfc4b`.

**Checks performed:** read-only PowerShell inspection and `python -B` comparisons, transcript event reconciliation, cost arithmetic and direct refusal replay. No runner scoring code, external access or file changes.
