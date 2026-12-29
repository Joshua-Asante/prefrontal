# Goal 2 calibration: what the freeze still needs (decision package)

**Status: carried out.** The registration was frozen on 2026-12-28 with the values proposed here,
except the spares: `g2-s1` only, after Joshua's "One spare is fine" (`docs/rulings.md`, 2026-12-28).
The rest of this file is the package as it stood before the freeze; it calls the registration
`REGISTRATION-DRAFT.md`, its name then. No seeded forecast has been made or requested.

- **F13:** approved by Joshua, 2026-11-24: "Approve F13" (`docs/rulings.md`, 2026-11-24
  section, added by `65aa17d`); built in PR #64, merged 2026-11-25.
- **F1–F11:** decided under the delegation of 2026-11-25 (`docs/operator-delegation.md`, log row
  05:10, in PR #74), Claude and Codex agreeing; not Joshua's words. PR #74 is still open on
  2026-12-18, so neither that file nor a delegation row is on `main`. Codex's four conditions are
  applied: seven dispatches, no fixed date for his availability, F1's wording in the draft, and
  F6 subject to the draft's rule for turning the control off. Joshua confirmed F1 himself on
  2026-12-24: "keep claude-opus-5-5 as the forecaster" (`docs/rulings.md`).
- **F12:** ruled by Joshua, 2026-11-25: "$200 limit" (relayed by the coordinator session;
  `docs/rulings.md`). Creating the key and setting the limit at the provider are still his.
- **The freeze:** approved by Joshua, 2026-12-18: "Approve the freeze", covering F1–F11 too;
  F7 kept ("Keep F7 (Recommended)"); the counted run waits for a separate start ("Separate
  start (Recommended)"). Options he picked from the coordinator session's questions
  (`docs/rulings.md`, 2026-12-18). The registration is not frozen yet. The freeze is a separate,
  later pull request, after the transport check with his key (the draft's "Freezing").

**Written by:** Claude (local session), 2026-11-24, on a brief from the coordinator session.
**Revision 2** combines the first version (head `8ff08c2`) with two advisory reviews of it:
Codex's comment on this PR, and Gemini's review, which Joshua pasted into the drafting session.
"Review changes" below says what each review changed. Both reviews are advisory; Joshua rules.

**This session, both reviewers and anyone who reads this file know the candidate sources, so
they know which change in each source was merged.** None of them may act as the forecaster or
the coordinator of the counted run (F11).

## The decisions

| # | Decision | Recommendation | State |
|---|---|---|---|
| F1 | Forecaster model | `claude-opus-5-5`; reword the draft's "a dated snapshot and not an alias" as "the model's pinned API identifier" | Ruled by Joshua, 2026-12-24: "keep claude-opus-5-5 as the forecaster"; delegated before that, 2026-11-25; wording applied in PR #64 |
| F2 | Forecaster effort | `high` | Delegated, 2026-11-25 |
| F3 | Output cap and transport | 32,000 tokens, streamed, with the raw bytes kept as evidence: item P1 of the pre-freeze PR | Delegated, 2026-11-25 |
| F4 | Admission cutoff | Freeze date + 14 days, 23:59:59Z | Delegated, 2026-11-25 |
| F5 | Run deadline | Admission cutoff + 10 days | Delegated, 2026-11-25 |
| F6 | Review-only control | On, subject to the draft's rule: if it would delay or displace the counted tasks, it is turned off at the freeze, never mid-run (`REGISTRATION-DRAFT.md`, "Review-only control") | Delegated, 2026-11-25 |
| F7 | The 8 counted tasks, in order | `g2-01` to `g2-08` below: 4 First Passage, 1 Prefrontal, 3 open-source | Delegated, 2026-11-25 |
| F8 | Spare order | `g2-s1`, then `g2-s2` | Delegated, 2026-11-25 |
| F9 | Fallback order and exposure risks | `g2-f1`, then `g2-f2` (exposure high) | Delegated, 2026-11-25 |
| F10 | Surface cues | Builder targets as guidance, the joint cue table shown to Joshua before any counted send (flagging any single cue at 5 of 8 or more), and 3.5% described only as the benchmark under independence | Delegated, 2026-11-25 (flag at 5 of 8: log row 05:50) |
| F11 | Who may coordinate | A fresh session that has not read this file, the reviews or the source mapping; add key recoverability to "Limits" | Delegated, 2026-11-25 |
| F12 | Spend | A dedicated scoped key with a $200 limit set at the provider (recommended $300) | Ruled by Joshua, 2026-11-25: "$200 limit"; the key and its limit are his to create |
| F13 | Pre-freeze PR | Authorise one PR with items P1 to P8 below, reviewed and merged before the freeze | Approved by Joshua, 2026-11-24 |

"Delegated" means decided under the delegation of 2026-11-25 (`docs/operator-delegation.md`,
log row 05:10), Claude and Codex agreeing; not Joshua's words.

He approved the whole on 2026-12-18; his words are in `docs/rulings.md`.

## Review changes

| Raised by | Finding (checked here) | Change |
|---|---|---|
| Codex, P1 on `1da2ec0` | `build_split.py` in `65231ac` documents its defect and leaves it in place | Removed; every Python source is now compared by AST before and after its fix |
| Gemini | `g2-01`'s existing tests import `minexp` and read `experiments/min-experiment/run/ledger.jsonl`: confirmed at `80cc187^:tests/worldview/test_model.py:20,25`. Its parent would carry the seeded-test design into the prompt | `g2-01` replaced |
| Gemini, Codex | `g2-05`'s parent tests assert the old behaviour (`agents.md` is a miss) and require `AGENTS.md`, `.claude/settings.json`, the guard scripts and their acceptance test on disk: confirmed at `0cb0f6f^:tests/test_security_review_config.py:97-101` | `g2-05` replaced; the old `g2-s2` also conflicted with it through `guard_operator_acts.py` (Codex) |
| Gemini | `g2-07` (`summarize.py`) has no tests at its parent and a one-expression fix, leaving little room for a plausible-wrong candidate | `g2-07` replaced |
| Codex | `tests/calibration_registration/test_frozen.py:71-73` expects the real `tasks.json` to be refused, so filling it fails CI | P4 |
| Gemini | The draft and `test_frozen.py` name one ledger, and `elicit.register` refuses once any send exists, so the instrument run would block the counted run's registration. `elicit.py` takes the ledger path as an argument, so the fix is two named ledgers | P2, P3 |
| Codex, Gemini | A larger cap without streaming risks idle disconnects; HTTP error bodies are discarded (`elicit.py:102-103`) | F3, P1 |
| Codex | Nothing records why a spare or fallback took a place | P5 |
| Codex | Registered checks and follow-ups must be chosen before the plausible-wrong candidate is written, or checks can be picked to suit it | Construction rule |
| Codex | 72 requests at 50K input and 32K output cost $60.48; with three attempts each, $181.44 | F12 |
| Gemini | `minexp.ledger` commit not pinned; no "authored by" column in `build_bundle.py surface-cues`; `tasks.json` `status` text | P6, P7 |
| Disagreement | Q4: Gemini says publishing the sources for review was right; Codex would have kept the mapping private until the reveal | F11 takes Codex's remedy (a fresh coordinator); the sources stay published because the reviews needed them |

## Model (F1) and effort (F2)

- **Still the pilot's model.** All seven worker dispatches in the run ledger name `claude-opus-5-5`
  (seq 3, 12, 29, 40, 48, 59, 79);
  `docs/rulings.md` holds no ruling naming another. Joshua confirmed it on 2026-12-24.
- **Anthropic's models page** (fetched 2026-11-24): API ID `claude-opus-5-5`, and "Dateless IDs
  are their own pinned snapshot". Training data cutoff Jun 2026; default effort `medium`;
  retirement not sooner than 2027-09-22. Both reviewers agree.
- **Not checked live.** No scoped Anthropic credential exists here, so no request was sent. P1's
  transport check and the first instrument send record `model_reported`.
- **Admission rule, made concrete:** the fix's pull request was opened on or after 2026-07-01.
  The opening date, not the merge date, is when the fix first became public.
- **Effort `high`:** the API default is `medium`, so it must be named. Anthropic's guidance sets
  `high` as the minimum for intelligence-sensitive work. The ledger records no worker effort.

## Dates (F4, F5)

The T1 to T4 packs were built and rebased over four days (PR #6 on 2026-11-16 to PR #23 on
2026-11-19). The counted set needs 8 packs plus spares, Claude's private check, Joshua's review
of each plausible-wrong candidate, the cue table and the instrument run. The pre-freeze PR comes
first. Both reviewers agree with the intervals. Joshua checks his own availability once the
freeze date is known.

## Candidates (F7–F9)

**Construction, one rule for every task.**

1. **Before anything is written,** the key holder records privately, with a salted hash: the
   parent commit, the fix commit, and which tests are registered checks and which are follow-ups.
2. **Parent:** the source at the commit before the fix, cut to the files the fixed module and its
   tests need. The rendered parent is checked: no file may describe seeded candidates,
   forecasting or this test, and no existing test may need a file outside the cut.
3. **Reference:** the merged fix. It must change behaviour, not only describe it (AST comparison
   for Python, docstrings removed).
4. **Registered checks:** the existing tests, in their post-fix version where the fix edits them,
   plus the new tests designated in step 1. **Follow-ups:** the remaining new tests, plus any
   Codex adds.
5. **Plausible-wrong:** written by Codex after step 1, passing the registered checks and failing
   the follow-ups. Where it can, Codex derives it by editing the reference.

**Excluded sources.** `experiments/min-experiment/` and this directory, and any parent whose tests
reach into them, because their text describes seeded candidates. `scripts/check_order.py` (the
T1 to T4 lineage). `eval-nool` and `eval-qodo` (goal 7). Prefrontal's security-review
lineage (its tests need repository files on disk), and the rest of the guard lineage, which
`g2-03` already uses. Within any codebase, at most one task per
lineage.

### Counted, in recommended order

| Task | Codebase | Source | What the fix does | Notes |
|---|---|---|---|---|
| `g2-01` | pypa/packaging | PR #1519, opened and merged 2026-11-13 | Reports self-inclusion for an unnormalised include in `dependency_groups.py` | Fix +1/-3; tests +34; parent needs `requirements.py` and what it imports |
| `g2-02` | First Passage | PR #1162, merged 2026-11-08 | Soft-degrades only when a directory has no CSV at all (`check_data_manifests.py`) | Tests +22/-2; standard library |
| `g2-03` | Prefrontal | Commits `d79ba4e` and `854578c` in PR #19, 2026-11-19 | Reads PowerShell text and grouped short flags as gh does (`remind_babysit_on_pr.py`) | Found by Codex's review of `65663c0`; tests +51; parent needs `_shell_tokens.py` and `guard_operator_acts.py`, which contain no seeded or calibration terms |
| `g2-04` | First Passage | PR #1047, merged 2026-11-03 | Holds a PR until its "Merge on or after" date (`merge_train.py`) | Tests +32 |
| `g2-05` | cpburnz/python-pathspec | PR #173, opened 2026-10-28, merged 2026-11-07 | Strips repeated `./` prefixes before matching (`util.py`) | Fix +5/-3; tests +21 |
| `g2-06` | First Passage | PR #1098, merged 2026-11-05 | Makes the repo scout correct from linked worktrees (`repo_hygiene.py`) | Tests +158/-1; needs `git` |
| `g2-07` | tox-dev/platformdirs | PR #733, opened and merged 2026-11-19 | Creates missing parent directories iteratively (`api.py`) | Fix +19/-18; tests +10/-1; check the tests run on the harness's OS |
| `g2-08` | First Passage | PR #1160, merged 2026-11-08 | Binds the archive identity and pinned digests (`evidence_archive.py`) | Tests +259/-21 |

Four tasks are outside First Passage, from four codebases. The First Passage repository was
created 2026-08-15, so every First Passage fix is after the cutoff; Codex confirmed their dates.

### Spares, in order

| Task | Codebase | Source | Notes |
|---|---|---|---|
| `g2-s1` | more-itertools | PR #1342, opened 2026-10-26, merged 2026-10-30: `chunked_even` validates its chunk size | `more.py` is 5,659 lines and its test file is large, so check the request fits and what it costs |
| `g2-s2` | tox-dev/filelock | PR #1101, opened and merged 2026-11-20: soft-lock markers recover after `ENOSPC` | Its tests may depend on the platform; check them on the harness |

Both are outside First Passage, so a failed admission cannot drop that count below 4.

### Fallback, in order (only if fewer than 8 are admitted by the cutoff)

| Task | Source | Exposure risk |
|---|---|---|
| `g2-f1` | python-attrs/attrs PR #1513, merged 2026-03-14: `validators.disabled()` saves and restores state when nested | **High.** Public and popular before the Jun 2026 cutoff |
| `g2-f2` | jaraco/zipp PR #135, merged 2025-08-18: `str(Path(...))` no longer raises `TypeError` | **High**, as above |

The first version's packaging fallbacks were dropped: `g2-01`'s parent imports `specifiers.py`,
so a packaging fallback would fail the parent rule against it.

### Independence

- Each counted or spare task comes from its own codebase, except First Passage (4 tasks), so the
  parent rule matters only there. The four First Passage scripts import only the standard
  library; `g2-02` and `g2-08` share a base commit that holds neither fix.
- The open-source fixes' modules import only within their own package (checked from the fixed
  file's imports).
- **Not checked:** the rendered parents, fixtures and data (Codex: check every permitted
  substitution), and whether each harness reproduces the labels. That is admission's job.

## Exposure and the coordinator (F11)

| Codebase | Forecaster's training data | Who can recover the key |
|---|---|---|
| Prefrontal | Public (checked 2026-12-24); repository created 2026-11-13, fix opened 2026-11-19 | Anyone |
| First Passage | Public; repository created 2026-08-15 | Anyone |
| packaging, pathspec, platformdirs, more-itertools, filelock | Public; each fix opened after 2026-07-01 | Anyone |
| attrs, zipp (fallback) | Public before the cutoff | Anyone |

A bundle's parent names its files, so whoever holds it can find the source and the merged fix.
The forecaster's request stays blind; the coordinator's does not. Codex's remedy, adopted here:
the counted run's coordinator is a fresh session that has not read this file, the reviews or the
mapping, and receives each bundle only when its order entry is written. Plausible-wrong patches
and blind labels stay private until the single reveal. State the limit under "Limits".

**Prefrontal is public.** The first version of this table called it private. GitHub reported it
public on 2026-12-24; when that changed was not found. What follows:

- **`g2-03` stays eligible, on its date alone.** Decision 6 takes private code or a fix newer
  than the forecaster's training data. The repository itself is newer than the Jun 2026 cutoff.
  No counted task now rests on privacy, so a forecaster with a later cutoff would need every
  source's date checked again.
- **This file is public too,** so anyone can read which source each task uses, without a
  checkout. The forecaster cannot: its request has no tools, files or network. The coordinator
  could, so F11's fresh session rests on its not looking, which nothing here enforces.
- **"Private until the reveal" means off this repository.** A pushed branch, pull request or
  comment here is public. Packs, salts, labels, plausible-wrong patches and blind bundles go in
  none of them before the reveal. The draft says only "Never on `main` before the reveal".

**For the freeze pull request,** since the draft on `main` does not yet do either: widen that
line to every public place, and add the key-recoverability limit F11 asks for to "Limits".

## Surface cues (F10)

Both reviewers: balancing marginal cues helps but cannot establish independence. Eight orderings
that follow one shared fair cue pass half the time.

- Builder targets: the plausible-wrong diff is the larger in roughly half the tasks, and
  contained in the reference in no more than half; where it can, it is derived by editing the
  reference.
- The table Joshua sees before any counted send adds "authored by" and comment or docstring
  lines changed (P6), shows the cues jointly, and flags any single cue that orders 5 or more of
  the 8 pairs the right way, marking one at 7 or more as enough to pass on its own. The flag
  was lowered from 7 of 8 under the delegation of 2026-11-25 (`docs/operator-delegation.md` log
  row 05:50, Claude and Codex agreeing; not Joshua's words). It changes only what he is shown,
  not admission or the pass mark.
- Mixing four codebases and human-written open-source references weakens the authorship cue the
  first version had (all references by Claude, all plausible-wrong candidates by Codex).
- 3.5% is described only as the benchmark under independent fair orderings; the registered
  threshold does not change.

## Spend (F12)

Codex's figures: 72 requests (4 instrument and 8 counted tasks, 3 candidates each, forecast plus
control) at 50K input and 32K output tokens cost $60.48 at $4 and $20 per million; with three
attempts each, $181.44. A lost response may still be billed. Recommended: a $300 limit on the
coordinator's own scoped key, set at the provider. Rendered inputs are counted with the
token-counting endpoint at admission instead of the 50K estimate.

**Ruling, 2026-11-25.** Asked why the key needs a $300 limit, Joshua answered, in his words
(relayed by the coordinator session): "$200 limit". So the key's limit is $200, set at the
provider by him. The margin is small: $200 is $18.56 above the $181.44 worst planned case, and
that case assumes 50K input tokens per request. If the input counts at admission come in
higher, the limit can be reached; any request left unsent then is missing under the deadline
procedure, and its pair is not right.

## Pre-freeze PR (F13)

One PR, reviewed by Codex (code and security) and merged before the freeze. It changes frozen
files, so it must land before `REGISTRATION.sha256` is computed. **Landed:** PR #64 (merged
2026-11-25), with follow-up fixes on `main` up to `5c47011`.

| Item | Change | Raised by |
|---|---|---|
| P1 | `elicit.py`: 32,000-token cap; streaming, keeping the raw response bytes, with a frozen replay parser for complete and interrupted streams; no SDK retries; HTTP error bodies recorded; one non-seeded transport check before the freeze | Codex, Gemini |
| P2 | Two ledgers, `run/instrument/` and `run/counted/`, each with its own `responses/`; draft and `test_frozen.py` updated | Gemini |
| P3 | A written two-commit freeze sequence, so the `registration` entry can name the freeze commit | Gemini |
| P4 | `test_frozen.py`: move the placeholder refusal to a fixture; check the real manifest loads once frozen | Codex |
| P5 | `elicit.py`: record each admission refusal and the ordered vacancies at the cutoff | Codex |
| P6 | Pin the `minexp.ledger` commit in the draft; add "authored by" and comment-line columns to `build_bundle.py surface-cues` | Gemini |
| P7 | Fill `tasks.json` at the freeze, including its `status` text | Gemini |
| P8 | Budget: token counts at admission; the key limit ($200, his ruling of 2026-11-25) recorded with the registration | Codex |

## Proposed `tasks.json` values (not applied)

```json
{
  "tasks": ["g2-01", "g2-02", "g2-03", "g2-04", "g2-05", "g2-06", "g2-07", "g2-08"],
  "spares": ["g2-s1", "g2-s2"],
  "fallback": [
    {"task": "g2-f1", "exposure_risk": "high: python-attrs/attrs PR #1513, public before the forecaster's Jun 2026 training cutoff"},
    {"task": "g2-f2", "exposure_risk": "high: jaraco/zipp PR #135, public before the forecaster's Jun 2026 training cutoff"}
  ],
  "admission_cutoff": "<freeze date + 14 days>T23:59:59Z",
  "run_deadline": "<admission cutoff + 10 days>T23:59:59Z",
  "control": true,
  "spend_limit_usd": 200,
  "forecasters": [{"name": "registered", "registered": true, "model": "claude-opus-5-5", "effort": "high"}]
}
```

## Rulings since this package (read 2026-12-24)

This section changes no registered or proposed value.

- **2026-12-13, Calibration:** "a cross-cutting, experimental mechanism"; "Preserve Goal 2’s
  existing criteria". The test, threshold and cut rule this package fills stand unchanged.
- **2026-12-13, First Passage hold:** "Retain T1–T4 for Goal 2’s instrument check" covers the
  instrument run. The same ruling says "Prefer independent codebases for future validation".
  F7 counts four First Passage tasks (`g2-02`, `g2-04`, `g2-06`, `g2-08`), built from its
  merged history. Joshua kept F7 on 2026-12-18.
- **2026-12-13, no experiment starts:** the freeze does not start the counted run. It waits for
  his separate start, as he ruled on 2026-12-18.
- **2026-12-17, operator time no longer logged:** no value here uses operator minutes. His
  steps (F4's review time, F10's cue table) are steps, not measured time.
- **2026-12-17, the mission:** PR #96 (merged 2026-12-24) replaces the 2026-12-13 mission
  sentence. Nothing here depends on the mission's wording.
- **2026-12-24, the forecaster:** "keep claude-opus-5-5 as the forecaster". F1 stands.

## Checks behind this revision

- 2026-12-24: merged `origin/main` at `44868fc` and read `docs/rulings.md` there.
- 2026-12-24: `gh repo view` (visibility, creation date) and `gh pr view 19` for the exposure
  table; read the draft's "Where the 8 come from", "Blinding" and "Limits" at `a4c2508`.
- 2026-12-18: merged `origin/main` at `74b7353`; read `docs/rulings.md` and `docs/goals.md`
  there for the section above; `gh pr view` for PRs #64, #74 and #96.
- Read `AGENTS.md`, `docs/goals.md`, `docs/rulings.md`, `REGISTRATION-DRAFT.md`, `tasks.json`,
  `elicit.py`, `score.py` and `tests/calibration_registration/test_frozen.py` at `8ff08c2`.
- Re-checked the reviews' findings with `git show` on the lines cited in "Review changes".
- Open-source candidates: `gh pr list` and `gh pr view` (opened and merged dates, author, files);
  each fixed module fetched at the PR's base and merge commits and compared by AST with
  docstrings removed (all changed), and its imports listed.
- `g2-03`'s four parent files scanned for seeded, forecast, calibration and ledger terms: none.
- Not checked: any harness run, label or rendered parent; whether platform-specific tests run on
  the harness; the live model identifier; the reviewers' cost and transport figures beyond
  their arithmetic.
