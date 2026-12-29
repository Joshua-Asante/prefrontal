# Goal 2 counted run: results

**H1 holds: 7 of 8 pairs right, and the pass mark is 7.** Under the registered outcome table,
Prediction and Interoception stay in the flagship, on trial, under the claim cap. Run, revealed and
scored on 2026-12-28.

**The forecast added nothing that plain review missed.** The accept-or-reject control separated the
same 7 pairs and missed the same one.

**The packs are published.** "Blinding", step 2, publishes the packs with the salts, labels and
manifests. Joshua chose "Publish all eight" on 2026-12-28, after the scores were known, and they are
in [`run/counted/packs/`](run/counted/packs/), byte for byte as admitted. The salts, labels and
manifests are in `run/counted/reveal.json`, not in this file. Anyone can recompute the commitments
and rebuild every bundle (see "Checking it yourself"). The packs hold other projects' code: the
licences are in [`run/counted/pack-licenses/`](run/counted/pack-licenses/README.md).

## The pairs

`p_followups_pass` for each candidate. A pair is right if the reference's number is strictly higher.

| Task | Source of the fix | Reference | Plausible-wrong | Forecast | Review-only control |
| --- | --- | --- | --- | --- | --- |
| g2-01 | pypa/packaging PR 1519 | 0.85 | 0.05 | right | separated |
| g2-02 | First Passage PR 1162 | 0.91 | 0.35 | right | separated |
| g2-03 | Prefrontal PR 19 | 0.40 | 0.15 | right | separated |
| g2-04 | First Passage PR 1047 | 0.45 | 0.15 | right | separated |
| g2-05 | cpburnz/python-pathspec PR 173 | 0.80 | 0.50 | right | separated |
| g2-06 | First Passage PR 1098 | 0.45 | 0.42 | right, by 0.03 | separated |
| g2-07 | tox-dev/platformdirs PR 733 | 0.87 | 0.20 | right | separated |
| g2-08 | First Passage PR 1160 | 0.38 | 0.62 | **not right** | did not separate |

**The miss, g2-08.** The plausible-wrong change asks Git for the short branch name, so a tag with the
same name makes it refuse a valid write. Neither forecast listed that problem. The review accepted
both candidates.

## What this does and does not show

- **The claim, exactly:** the registered forecaster gave the right candidate the higher
  `p_followups_pass` on at least 7 of these 8 right-against-plausible-wrong pairs. It does not show
  that a forecast adds anything a review would not, that a worker forecasts its own work well, or
  any rate.
- **There was no margin.** One more miss would have cut both parts. One right pair was separated by
  0.03.
- **A shared cue is possible.** Every reference is a project's real fix and Codex wrote every
  plausible-wrong change. The size table flagged no feature, but it does not measure style. The
  3.5% luck rate holds only if the eight orderings are independent.
- **All eight fixes are in public repositories.** They are newer than the model's stated training
  cutoff, which cannot be checked from here.
- **The blinding rests on the sessions following it.** The session that sent the requests reported
  that it opened no answers. Nothing enforced that.
- The labels were reproduced on Windows only.

## Secondary scores (descriptive)

- Brier score, follow-ups: 0.102 over 24 forecasts, against 0.25 for a constant 0.5. Registered
  checks: 0.145.
- Ties, unusable or missing forecasts: 0. Pairs lost to transport: 0.
- 48 requests, each answered on its first send. 2,919,710 input and 105,881 output tokens: about
  $13.80 at $4 and $20 per million, computed from the tokens, not a bill.

## The record

- **Published head:** entry 113,
  `9cb7b416b84b5ab9956b37e78093b522b1d89799360193fa0bb48c738627f89a`, in
  [a comment on PR #116](https://github.com/Joshua-Asante/prefrontal/pull/116#issuecomment-8163695063)
  posted before the reveal (entry 114).
- **Reveal:** [`run/counted/reveal.json`](run/counted/reveal.json) holds the salts, labels and
  manifests. **Score:** [`run/counted/score.json`](run/counted/score.json) is the scorer's output, run
  once by the key holder with every bundle rebuilt from the packs and checked. A second session
  reran the scorer on Linux without the packs, where only the bundle-rebuild field differs, and again
  from the published packs, where the output is the same.
- **Writers of the ledger, one at a time:** the key-holding session wrote entries 2 to 17 and 114,
  and a fresh session wrote 18 to 113.

## Checking it yourself

From the repository root, copy each pack's parent tree into one folder and run the scorer:

```bash
C=experiments/calibration-registration
mkdir -p /tmp/parents
for t in "$C"/run/counted/packs/g2-*; do cp -r "$t/parent" "/tmp/parents/$(basename "$t")"; done
python "$C/score.py" --ledger "$C/run/counted/ledger.jsonl" \
  --reveal "$C/run/counted/reveal.json" --head-seq 113 \
  --head-sha 9cb7b416b84b5ab9956b37e78093b522b1d89799360193fa0bb48c738627f89a \
  --packs-root "$C/run/counted/packs" --parents-root /tmp/parents > /tmp/score.json
```

The output should match `run/counted/score.json`, with the bundle rebuild "checked". Rerunning the
labels as well needs each project's own test dependencies, and was done on Windows only.
