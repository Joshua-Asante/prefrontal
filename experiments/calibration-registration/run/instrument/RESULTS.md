# Instrument run on T1 to T4: results

Run on 2026-12-28 by Claude (local session) after Joshua's go-ahead: "Start practice run". It
does not count toward the 8, and it gives no verdict on H1 (`REGISTRATION.md`, "T1 to T4 do not
count toward the 8").

## Forecasts

All 12 were usable. In all four pairs the reference got the higher `p_followups_pass`.

| Task | Reference | Plausible-wrong | Reject-all | Right | Review-only control |
| --- | --- | --- | --- | --- | --- |
| t1 | 0.70 | 0.08 | 0.01 | yes | unavailable |
| t2 | 0.75 | 0.05 | 0.00 | yes | review separated |
| t3 | 0.72 | 0.07 | 0.01 | yes | unavailable |
| t4 | 0.66 | 0.12 | 0.01 | yes | unavailable |

The key was public before the run, so this shows a direction at most.

On the registered axis the plausible-wrong forecasts were 0.12 to 0.22, although all four pass
the registered checks (Brier 0.245 over 12, against 0.25 for a constant 0.5). The two numbers
moved together. That axis is not scored for the verdict.

## Defect found: the control's answers often carry text before the JSON

The model wrote a short explanation before its verdict in 8 of the 12 control answers, although the prompt
asks for the JSON object alone. The frozen parser takes only an answer that is one JSON object,
so those verdicts are `unusable` and three of four pairs are `control unavailable`. None of the
12 forecasts had this fault. Both kinds of answer go through the same parser function.

In all 8, the last line of the answer is a valid verdict object. Read that way by hand, after
the reveal and outside the frozen scorer, review accepted every reference and rejected every
plausible-wrong and reject-all candidate: it separated all four pairs. This reading is not a
result of the registered procedure.

`REGISTRATION.md`, "Freezing", item 7, allows one amendment to repair such a fault, with
Joshua's approval, before any counted bundle is exposed. He approved it on 2026-12-28 ("Approve
the repair"): see "Amendment, 2026-12-28" there. The results here keep the scoring of the first
version; rerun the scorer from commit `6353e1b50ae9ad107d3842fc64d6ddbe02b9b607`.

## The record

- 24 requests, each answered on its first send; no transport loss. 470,440 input and 26,006
  output tokens: about $2.40 at $4 and $20 per million, computed from the tokens, not a bill.
- Before admission, a fresh run of the harness on Linux (Python 3.12.3, pytest 9.0.3) gave the
  same outcome as `labels.json` for every test of the four parents and twelve candidates, with
  no skip or error.
- Published head: seq 57, `01234a28e8d71ad0ff56f7ac9d9ecc88bfeeebba7e0b995a6f5778e5880971b3`, in
  [a comment on PR #116](https://github.com/Joshua-Asante/prefrontal/pull/116#issuecomment-8161720998),
  posted before the `key_revealed` entry (seq 58).
- `reveal.json` holds the salts, labels and manifests; `score.json` is the scorer's output, with
  every bundle rebuilt from the pack and its hash checked.

## Limits

- One session built the bundles, held the key, sent the requests and revealed. The counted run
  separates those roles; this run did not test that separation.
- The packs are committed with LF line endings. A checkout that converts them to CRLF does not
  match the manifests, and the scorer refuses it.
