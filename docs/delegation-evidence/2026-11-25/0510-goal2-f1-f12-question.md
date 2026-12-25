You are Codex, asked for an independent opinion under Joshua's overnight delegation (2026-11-25): "for anything that you think needs my attention, get codex's opinion through the cli. If you both agree on something, I give my approval upfront. If you two disagree after an exchange or it absolutely needs me, save it for the morning." Limits he keeps regardless (docs/operator-delegation.md on origin/claude/delegation-ruling): secrets and credentials, account settings, spending caps, A1-A6 merges, outside contact. Check claims yourself, read-only, at commit ded4d8e (branch origin/claude/g2-freeze-package, PR #60), file experiments/calibration-registration/FREEZE-PACKAGE.md (cited FP:<line>), plus REGISTRATION-DRAFT.md at origin/claude/laughing-snyder-7eb456 (PR #64, head a5f2c35). Use `git show <sha>:<path>`; do not trust the summary below.

Goal 2 session's recommendations follow (Claude agrees with all of them). Decide each: F1-F11 would be approved now as delegated decisions (recorded as delegated, never as Joshua's words); F12 and the freeze itself are proposed to WAIT for Joshua.

# Goal 2: Claude's recommended answers to F1–F12 and the freeze

Written by the session that drafted the package (Claude), 2026-11-25, for the coordinator to put
to Codex under the overnight delegation (PR #74, open at `89e5837`, not merged). These are
recommendations, not approvals; none is Joshua's words. Nothing is frozen.

**Evidence is pinned to PR #60's head `ded4d8e`** (main merged in, no conflicts; the security
check found no rule), file `experiments/calibration-registration/FREEZE-PACKAGE.md`, cited as
`FP:<line>`. F13 is already approved ("Approve F13") and implemented in PR #64 (head `a5f2c35`,
not merged yet).

| # | Recommendation | Why (one line) | Evidence |
|---|---|---|---|
| F1 | `claude-opus-5-5`, with the draft's "dated snapshot" wording changed to "the model's pinned API identifier" | It is the pilot's model in all six dispatches, and Anthropic's models page says a dateless ID is its own pinned snapshot | FP:19, FP:54-60 |
| F2 | Effort `high` | The API default is `medium`, so the effort must be named, and `high` is Anthropic's floor for intelligence-sensitive work | FP:20, FP:63-64 |
| F3 | A 32,000-token cap, streamed, with the raw bytes kept | Thinking counts toward `max_tokens`, and long unstreamed requests risk idle disconnects. Already built as P1 in PR #64 | FP:21, FP:45, FP:190; PR #64 `elicit.py`, `score.py` |
| F4 | Admission cutoff = freeze date + 14 days, at 23:59:59Z | The T1–T4 packs took 4 days for 4 packs; this set needs 8 packs plus spares, private checks, Joshua's review of each plausible-wrong candidate and an instrument run. Both reviewers agree | FP:22, FP:66-72 |
| F5 | Run deadline = admission cutoff + 10 days | It leaves room for 72 requests with up to 3 attempts each, plus the control. Both reviewers agree. The dates fall in late December, so Joshua's availability is the one input we can't check | FP:23, FP:66-72 |
| F6 | Review-only control on | It measures what a review alone catches, at a small extra cost already in the spend estimate | FP:24, FP:176-178 |
| F7 | `g2-01` to `g2-08` in the listed order | Each fix is private or opened after the 2026-07-01 cutoff. 4 come from outside First Passage, from 4 codebases, and the parents are independent (only First Passage repeats, and its scripts use only the standard library). Three candidates were replaced after the reviews found leaks or no room for a plausible-wrong. Admission still checks the rendered parents and labels | FP:25, FP:98-112, FP:133-141, FP:40-42 |
| F8 | Spares `g2-s1`, then `g2-s2` | Both are outside First Passage, so losing a counted task can't drop that count below 4. Fit and cost (`g2-s1`) and platform (`g2-s2`) are checked at admission | FP:26, FP:114-121 |
| F9 | Fallbacks `g2-f1`, then `g2-f2`, each marked exposure high | They are used only if fewer than 8 are admitted, and their exposure is recorded truthfully. The packaging fallbacks were dropped because they shared a parent with `g2-01` | FP:27, FP:123-131 |
| F10 | Builder targets as guidance; the joint cue table shown to Joshua before any counted send; 3.5% described only as the benchmark under independence | Balancing marginal cues can't establish independence, so the joint table names any single cue that would order 7 of 8 | FP:28, FP:158-172 |
| F11 | The counted run's coordinator is a fresh session that has not read the package, the reviews or the source mapping; key recoverability goes under "Limits" | A parent names its files, so whoever holds a bundle can find the merged fix. Codex's remedy. **The prioritization session and this session have both read the package, so neither qualifies** | FP:29, FP:143-156, FP:50 |
| F12 | A dedicated scoped key with a $300 limit set at the provider. **Recommend this waits for Joshua** | The planned spend is $60.48, or $181.44 with three attempts each, so $300 isn't reached on any planned path. But PR #74's own list keeps credentials, settings on his accounts and setting a spending cap for him, and only he can create the key and set its limit | FP:30, FP:174-181; PR #74 `docs/operator-delegation.md`, "What still waits for him" |
| Freeze | **Recommend it waits for Joshua.** Agreement now can settle F1–F11, but not the freeze | (1) The package and the draft both require "the approval of the whole, in his words" in `docs/rulings.md`, so a delegated approval doesn't meet the registration's own rule. (2) Freezing step 2 needs `transport-check` run with the coordinator's scoped key, which waits on F12. (3) PR #64 (P1–P8) must merge first, because it changes frozen files | FP:33; `REGISTRATION-DRAFT.md` lines 3-4 ("only when Joshua approves it in his own words") and 744-748 (Freezing steps 1-2), at PR #64 head `a5f2c35`; FP:185-186 |

Not checked here: any live request, harness run, rendered parent or label (FP:225-227).

Answer in this exact format:
F1..F11: one line each, AGREE | DISAGREE | NEEDS_JOSHUA, with a reason citing file:line you checked
F12: AGREE-WAIT | DISAGREE (reason)
FREEZE: AGREE-WAIT | DISAGREE (reason)
CONDITIONS: anything that must change in #60 or #64 before these are recorded (or "none")
