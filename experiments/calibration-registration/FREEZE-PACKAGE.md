# Goal 2 calibration: what the freeze still needs (decision package)

**Status: proposal for Joshua. Nothing here is ruled, approved or frozen.** It fills no value in
`tasks.json` and builds no bundle. No seeded forecast has been made or requested.

**Written by:** Claude (local session), 2026-11-24, on a brief from the coordinator session.
It reads `REGISTRATION-DRAFT.md` and `tasks.json` as they are on `origin/main` at `84d97b8`.

**This session knows the candidate sources below, so it knows which change in each source was
merged.** It must not act as the forecaster or the coordinator of the counted run.

## What Joshua decides

Each line is one value he names (or declines) at the freeze, with Claude's recommendation.

| # | Decision | Recommendation |
|---|---|---|
| F1 | Forecaster model | `claude-opus-5-5`, and change the draft's "a dated snapshot and not an alias" to "the model's pinned API identifier" (see "Model") |
| F2 | Forecaster effort | `high` |
| F3 | Output cap | Raise `elicit.MAX_TOKENS` (16000) and the timeout before the freeze, in their own PR (see "Output cap") |
| F4 | Admission cutoff | Freeze date + 14 days, 23:59:59Z (2026-12-11T23:59:59Z if frozen on 2026-11-27) |
| F5 | Run deadline | Admission cutoff + 10 days (2026-12-21T23:59:59Z on the same assumption) |
| F6 | Review-only control | On |
| F7 | The 8 counted tasks, in order | `g2-01` to `g2-08` below: 4 from Prefrontal, 4 from First Passage |
| F8 | Spare order | `g2-s1`, then `g2-s2` |
| F9 | Fallback order and exposure risks | `g2-f1`, then `g2-f2` (pypa/packaging; exposure high) |
| F10 | Builder targets for surface cues | Adopt the two targets under "Surface cues" as guidance to Codex, not as refusal rules |
| F11 | A limit to add | The key of every candidate here can be recovered from git history by anyone with the source; blinding protects the forecaster's request only (see "Exposure") |
| F12 | Before the instrument run | A scoped API credential for the coordinator, and a spend ceiling (estimate under $100) |

Then the approval of the whole, in his words, recorded in `docs/rulings.md` by the freezing PR.

## Model (F1)

- **Still the pilot's model.** All six worker dispatches in the run ledger name
  `claude-opus-5-5` (draft, "Subject"). `docs/rulings.md` on `84d97b8` holds no ruling that
  names another model.
- **What Anthropic publishes** (models overview page, fetched 2026-11-24): Claude Opus 5.5's
  Claude API ID is `claude-opus-5-5`, and its alias column repeats it. The page says "Every Claude
  model ID is a pinned snapshot, including the dateless IDs used from the 4.6 generation on" and
  "Dateless IDs are their own pinned snapshot". No dated identifier exists for this model, so
  the draft's wording cannot be met literally; the pinned dateless ID meets its purpose.
- **Same page:** training data cutoff Jun 2026; default effort `medium`; 128K max output;
  retirement not sooner than 2027-09-22, after any deadline proposed here.
- **Not checked: what the API reports.** No scoped Anthropic credential exists in this session's
  environment (no `ANTHROPIC_API_KEY` or similar variable is set), and AGENTS.md forbids
  borrowing another. So no request was sent. The first instrument send records
  `model_reported`; if it differs from `claude-opus-5-5`, every T1–T4 forecast is `unusable`,
  which shows before any counted send.
- **Admission rule, made concrete:** "newer than the forecaster's training data" means a fix
  merged on or after 2026-07-01.

## Effort (F2) and output cap (F3)

- **`high`.** The API default for this model is `medium`, so the value must be named. Anthropic's
  guidance is `high` as the minimum for intelligence-sensitive work. The ledger records no effort for the
  six worker dispatches; this session, a Claude Code session of the kind the pilot runs, reports
  `CLAUDE_EFFORT=high`, so `high` is the nearest evidence for "the model that would make the
  forecasts". `xhigh` or `max` would think longer at a cost in tokens
  and in the truncation risk below.
- **The cap is a risk at any effort.** Opus 5.5 always thinks, and thinking counts toward
  `max_tokens`. `elicit.py` sends `max_tokens` 16000 without streaming; `score.derive` makes a
  response whose `stop_reason` is not `end_turn` unusable, so its pair is not right. A long
  parent tree read at `high` could reach 16000. Not measured. Recommendation: a small PR before
  the freeze that raises the cap (for example to 32000) and the 600-second timeout together. The
  instrument run would also show the fault, but fixing it there spends the one amendment
  (decision 9). Whether the API accepts a non-streaming request of that size is not checked.

## Dates (F4, F5)

T1 to T4's packs were built and rebased over four days, with review (PR #6 on 2026-11-16 to PR #23 on 2026-11-19). The counted set needs
8 packs plus spares, Claude's private check, Joshua's review of each plausible-wrong candidate,
the surface-cue table and the instrument run. Fourteen days to the cutoff and ten more to the
deadline leave room for one round of rebuilds. The dates fall in late December; Joshua's own
availability is his call. A late freeze moves both by the same amount.

## Candidates (F7–F9)

**Construction, one rule for every task.** Parent: the source at the commit before the fix, cut
to the files the fixed module and its tests need. Requirement: the behaviour the fix asks for.
Reference: the merged fix. Plausible-wrong: written by Codex, passes the registered checks and
fails the follow-ups. Registered checks: the tests that existed, plus any new test the
plausible-wrong also passes. Follow-ups: the fix's other new tests, plus any Codex adds.

**A source must change behaviour, not only describe it.** A merged commit can document a defect
and leave it in place (Codex found one on this PR's first head: `65231ac` changes only comments
and the docstring of `build_split.py`). Each Python source below was checked: its module's AST,
with docstrings removed, differs before and after the fix. The shell spare was read by eye.

**Sources excluded on purpose.** `experiments/min-experiment/` and this directory: their code and
docstrings describe seeded, plausible-wrong candidates, and the prompt must not say that
candidates are seeded (draft, "Elicitation", item 3). `scripts/check_order.py`: the T1–T4
lineage. `eval-nool` and `eval-qodo`: goal 7's live repositories. Worldview and Synwelt: one commit each since July. The skills repository is shell; the
controller and sandbox repositories hold no code GitHub classifies. `build_split.py` in
`65231ac`: documented, not fixed (above).

### Counted, in recommended order

| Task | Codebase | Source (fix, merged) | What the fix does | Notes |
|---|---|---|---|---|
| `g2-01` | Prefrontal (private) | `worldview/model.py`, commit `80cc187` in PR #17, 2026-11-19 | Resolves provenance to the latest run and validates the whole committed ledger, not only its last hash | Found by Codex's review of `75b7ffb`; regression tests +62; standard library only |
| `g2-02` | First Passage (public) | `scripts/check_data_manifests.py`, PR #1162, 2026-11-08 | Soft-degrades only when a directory has no CSV at all | Tests +22; standard library |
| `g2-03` | Prefrontal | `scripts/remind_babysit_on_pr.py`, commits `d79ba4e` and `854578c` in PR #19, 2026-11-19 | Reads PowerShell text and grouped short flags as gh does | Found by Codex's review of `65663c0`; tests +51; parent needs `_shell_tokens.py` and `guard_operator_acts.py` |
| `g2-04` | First Passage | `scripts/merge_train.py`, PR #1047, 2026-11-03 | Holds a PR until its "Merge on or after" date | Tests +32 |
| `g2-05` | Prefrontal | `scripts/security_review_check.py` and `.github/security-review.toml`, commit `0cb0f6f` in PR #35, 2026-11-21 | Catches underscore-joined secret names and case-variant paths | Tests +55/-9, plus +21 in `663081e`; the fix itself is 8 lines of code and the rule file |
| `g2-06` | First Passage | `scripts/repo_hygiene.py`, PR #1098, 2026-11-05 | Makes the repo scout correct from linked worktrees | Tests +158; needs `git` in the harness |
| `g2-07` | Prefrontal | `experiments/packaging-perf/harness/summarize.py`, part of commit `65231ac` in PR #10, 2026-11-19 | Takes the spread over the per-run medians, as the preregistration defines it | Found by Codex's review of `d78b9b8`; the commit's +61 test lines cover this and the job runner; the parent imports `pyperf`, so the harness needs it |
| `g2-08` | First Passage | `scripts/evidence_archive.py`, PR #1160, 2026-11-08 | Binds the archive identity and pinned digests | Tests +259 |

The order alternates codebases. All eight fixes are merged after 2026-07-01, so all are primary
admissions, not fallback.

### Spares, in order

| Task | Codebase | Source | Notes |
|---|---|---|---|
| `g2-s1` | Prefrontal | `experiments/packaging-perf/harness/run_icount_jobs.sh`, part of `65231ac`, 2026-11-19 | Fails when its scratch directory is missing or any job fails, and still writes a FAIL line. Same review and commit as `g2-07`: independent by the parent rule, but likely correlated. A bash script; whether its tests stub `valgrind` is not checked |
| `g2-s2` | Prefrontal | `scripts/guard_shell_command.py`, part of `f185934` in PR #2, 2026-11-14 | That commit also changed `_shell_tokens.py`, which `g2-03`'s parent contains. So it fails the parent rule while `g2-03` is admitted, and in practice fills only `g2-03`'s place. The commit's tests: +309 |

Both spares are from Prefrontal, so a failed Prefrontal task does not drop the count below 4.

### Fallback, in order (used only if fewer than 8 are admitted by the cutoff)

| Task | Source | Exposure risk |
|---|---|---|
| `g2-f1` | pypa/packaging PR #951, 2025-10-31: `SpecifierSet` keeps arbitrary-equality specifiers through intersection | **High.** Public and popular before the Jun 2026 cutoff; the forecaster may have seen the fix |
| `g2-f2` | pypa/packaging PR #1160, 2026-04-15: corrects a `sysconfig` variable name for pyemscripten in `tags.py` | **High**, as above. A one-line fix leaves little room for a plausible-wrong candidate |

pypa/packaging is not First Passage, so a fallback admission keeps the 4-of-8 rule.

### Independence, as far as it was checked

- Prefrontal and First Passage are separate repositories, so no parent from one holds a fix from
  the other.
- **Checked:** the imports of each counted module at its parent commit (Prefrontal with `git show`;
  First Passage through the GitHub contents API at each PR's base). The four First Passage scripts
  import only the standard library. `g2-01` and `g2-05` import only the standard library.
  `g2-03` imports `_shell_tokens`, which is why `g2-s2` conflicts with it.
- `g2-02` and `g2-08` share a base commit (`76459c4`) that holds neither fix.
- **Not checked:** the full parent tree Codex will cut for each task, test fixtures, conftest
  files, and whether each harness reproduces the three labels. That is admission's job.

## Exposure (F11)

| Codebase | Forecaster's training data | Who can recover the key |
|---|---|---|
| Prefrontal | Private; every fix is from Nov 2026, after the Jun 2026 cutoff | Any session with a checkout, from git history |
| First Passage | Public, but the repository was created 2026-08-15, after the cutoff | Anyone, from GitHub |
| pypa/packaging (fallback) | Public before the cutoff | Anyone |

The parent tree in a bundle names its files, so whoever holds a bundle can find the source and
the merged fix within minutes. The forecaster's request stays blind; the coordinator's does not.
The draft already lists coordinator-side limits (requests off the ledger, fabricated raw
responses); this adds one: for these tasks, the key never needed to be revealed to be known.
Recommendation: accept it and state it under "Limits" at the freeze, since no candidate pool
open to these agents avoids it (all agents run as one user with Joshua's GitHub access).

## Surface cues (F10)

Two cues could run the same way across all eight tasks and break the independence that 3.5%
rests on:

- **Size and containment.** A plausible-wrong candidate written as "the fix minus a case" is
  smaller than the reference and contained in it, every time.
- **Author.** References were written by Claude sessions; plausible-wrong candidates by Codex. A
  Claude forecaster might prefer its own style.

Recommended targets for Codex, checked in the surface-cue table Joshua sees: the plausible-wrong
diff is the larger in roughly half the tasks, and contained in the reference in no more than half;
where it can, Codex derives the plausible-wrong by editing the reference, not by writing it fresh.
Add an "authored by" column to the table. These stay targets, not refusal rules: admission judges
one task at a time and cannot refuse a set.

## Before the instrument run (F12)

- **Credential.** None exists here. The coordinator needs its own scoped Anthropic key, held by
  reference under AGENTS.md; without one the run stops.
- **Spend, computed not measured.** 72 requests: 4 instrument and 8 counted tasks, 3 candidates
  each, forecast plus control. At up to 50K input and 16K output tokens each, at $4 and $20 per
  million: about $14 input and $23 output. Under $100 allowing for retries and a larger cap.

## Proposed `tasks.json` values (not applied)

```json
{
  "tasks": ["g2-01", "g2-02", "g2-03", "g2-04", "g2-05", "g2-06", "g2-07", "g2-08"],
  "spares": ["g2-s1", "g2-s2"],
  "fallback": [
    {"task": "g2-f1", "exposure_risk": "high: pypa/packaging PR #951, public before the forecaster's Jun 2026 training cutoff"},
    {"task": "g2-f2", "exposure_risk": "high: pypa/packaging PR #1160, public before the forecaster's Jun 2026 training cutoff"}
  ],
  "admission_cutoff": "2026-12-11T23:59:59Z",
  "run_deadline": "2026-12-21T23:59:59Z",
  "control": true,
  "forecasters": [{"name": "registered", "registered": true, "model": "claude-opus-5-5", "effort": "high"}]
}
```

The dates assume a freeze on 2026-11-27. The task names are opaque; the tables above map them.

## Checks behind this package

- Read `AGENTS.md`, `docs/goals.md`, `docs/rulings.md`, `REGISTRATION-DRAFT.md`, `tasks.json` and
  the request and parsing code in `elicit.py` and `score.py`, all at `origin/main` `84d97b8`.
- Model facts: Anthropic's models overview page, fetched 2026-11-24. No API request was sent.
- Candidates: `gh pr list` and `gh api` on both repositories (merged PRs, Codex's inline
  comments, PR files, base commits); `git show --stat` on each Prefrontal fix commit; first
  lines of each fix's message or PR body.
- `gh api repos/Joshua-Asante/first-passage`: created 2026-08-15, public.
- Each Python source: its module parsed with `ast` before and after the fix, docstrings removed,
  and compared (Prefrontal with `git show`; First Passage through the GitHub contents API). All
  changed except `build_split.py` in `65231ac`, which is why it is no longer a candidate.
- Not checked: any harness run, any label, any parent tree beyond its imports, and the live
  model identifier.
