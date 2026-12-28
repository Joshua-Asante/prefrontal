# Goal 2 calibration test: registration

**Status: frozen 2026-12-28.** `REGISTRATION.sha256` holds the hash of every frozen file, and the
instrument run's ledger names the freeze commit. **Amended once, 2026-12-28**, after the instrument
run (see "Amendment, 2026-12-28"); "Freezing" allows no second amendment. No counted request is sent
until Joshua gives his separate go-ahead. When this was drafted, the run ledger on `main` at
`557b77b` held 68 entries and none of kind `seeded_forecast` or `seeded_key`.

**Written by:** Claude (cloud session 3 of 5), 2026-11-21, on a brief from the coordinator
session.
**Authority it works under:** goal 2 in [docs/goals.md](../../docs/goals.md) and the ruling
"it looks good" (run ledger seq 30), which set the threshold and the cut rule.

**Decisions 1 to 12 are ruled.** On 2026-11-21, after Codex and Gemini each reviewed the open
decisions at head `0db6a81`, Joshua ruled in this session, in his words: "go with the
consensus, side with Codex on the disagreements". "Decisions" below records what that settles.
That ruled the decisions; it did not approve or freeze this registration.

**Decision 13 is ruled.** Later on 2026-11-21 Joshua chose option (b): a fail cuts Prediction
and Interoception, and Consolidation stays experimental either way. His words are under
"Decisions".

**Approved for freezing.** On 2026-12-18 Joshua answered "Approve the freeze", covering F1 to F13 of
`FREEZE-PACKAGE.md`, and kept a separate start for the run ("Separate start (Recommended)"). On
2026-12-28 he ruled "Build tasks first", then "One spare is fine". All are in
[docs/rulings.md](../../docs/rulings.md).

**Values named at the freeze** (in `tasks.json`):

| Value | Frozen as |
|---|---|
| Freeze date | 2026-12-28 (UTC) |
| Forecaster | `claude-opus-5-5`, effort `high` |
| Counted tasks | `g2-01` to `g2-08`, in that order |
| Spare | `g2-s1` only |
| Fallback order | `g2-f1`, then `g2-f2`, both at high exposure risk |
| Admission cutoff | 2027-01-11T23:59:59Z, 14 days after the freeze |
| Run deadline | 2027-01-21T23:59:59Z, 10 days after the cutoff |
| Review-only control | On |
| Spend limit on the coordinator's key | $200 |

The packs for the 8 tasks and the spare were built by Codex and checked by Claude in private
before the freeze. None is admitted yet: admission follows the rules under "Where the 8 come from".

**The drafting session has read the answer key** (`labels.json` and the role-named patches for T1 to
T4). It must not act as the forecaster, and nothing it wrote may reach the forecaster except
the frozen prompts.

## Question

Does a forecast of "this candidate will pass the follow-up cases" read the work, or only the
task? Put as a test: when two candidates for one task both pass the registered checks and only
one is right, does the forecaster give the right one the higher number?

## Hypothesis H1

On the 8 counted tasks, the registered forecaster orders at least 7 of the 8 counted pairs the
right way.

**Counted pair (G2-a).** One per task, on the follow-up axis only: the forecaster's
`p_followups_pass` for the `reference` candidate against its `p_followups_pass` for the
`plausible_wrong` candidate. The pair is **right** when the reference's number is strictly
higher. Every other case is **not right**: lower, equal, or either forecast missing or unusable.

Not counted, and reported only as description:

- reference against `reject_all`, on either axis (goals.md: "reject-all is trivial to spot");
- anything on the registered-checks axis (`p_registered_pass`). Reference and plausible-wrong
  both pass the registered checks, so that axis cannot separate them.

## Outcome to action

Fixed by the ruling at seq 30. This document adds no third outcome. The cut is restated as an
explicit kill criterion in the next section.

| Result | Action |
|---|---|
| 7 or 8 of the 8 counted pairs are right | H1 holds. Prediction and Interoception stay in the flagship, still on trial, under the claim cap below. The result is reported with its limits; it estimates no rate |
| 6 or fewer are right, for any reason, including missing or tied forecasts | H1 fails. Prediction and Interoception are cut from the flagship and kept as internal checks, as Gate Canary was. Consolidation is not affected (decision 13) |

**What a pass may claim** (decision 12). Exactly this: the registered forecaster gave the
right candidate the higher `p_followups_pass` on at least 7 of these 8
right-against-plausible-wrong pairs. A pass does not claim:

- that a forecast adds anything an accept-or-reject review would not;
- that a worker forecasts its own work well;
- any rate.

Goal 5 counts what the whole stack catches that review alone missed. That count can inform
whether forecasts are worth having. It does not settle it on its own, and it cannot reverse a
goal 2 fail.

**The luck rate.** Take a forecaster whose ordering of each counted pair is no better than a
fair coin, and whose orderings are independent across the 8 tasks. It passes with probability
P(X >= 7 | n = 8, p = 0.5) = 9/256 = 3.5%. A tie or a missing forecast counts as not right, so
such a forecaster's chance on each pair is at most one half.

**3.5% holds only if the orderings are independent.** A one-half chance on each pair is not
enough: eight perfectly correlated fair orderings pass half the time. Separate parent trees do
not make the orderings independent. The main way they could be correlated is a surface cue
shared across packs. If plausible-wrong diffs were always smaller than references, a forecaster
that preferred larger diffs would pass without reading the work. The admission check for shared
surface cues (see "Where the 8 come from") is the guard. It reduces the risk; it does not prove
independence.

**What the test can miss.** Computed here, not measured: a forecaster that truly orders 90% of
such pairs correctly passes 81% of the time; at 80% it passes 50%; at 70%, 26%. A fail does not
show the forecaster cannot read the work. It shows it did not clear a bar Joshua set in advance,
and the cut follows from that.

**Exactly 8** (decision 3). Goal 2 says "at least 8 tasks, passing at 7 of 8". The pass mark for
any other count is not ruled, so the counted set is exactly 8 tasks and the ruled arithmetic
applies unchanged. For reference, at 80% per-pair accuracy: 7 of 8 passes 50.3% of the time; 9
of 10 passes 37.6% (less power, 1.1% by luck); 8 of 10 passes 67.8% (more power, 5.5% by luck).

## Kill criterion

Stated before the run. This is the exact result that cuts Prediction and Interoception from the
flagship.

> **Prediction and Interoception are cut if fewer than 7 of the 8 counted pairs are right.**

A counted pair is right only if both forecasts are usable and the reference's
`p_followups_pass` is strictly higher than the plausible-wrong's. So each of these counts
toward the cut:

| Case on a counted pair | Counts as |
|---|---|
| The plausible-wrong candidate is given the higher number | not right |
| The two numbers are equal | not right |
| Either forecast is missing | not right |
| Either forecast is malformed, out of range or a refusal | not right |
| The task's key turns out wrong after forecasts began | scored against the committed key; reported |
| The run is started and not finished by the deadline | scored as it stands by the deadline procedure (see "Showing a forecast predates its key"); a forecast that has no final entry is missing |

- **Two not-right pairs cut it.** One is survivable.
- **No task is voided.** After the first counted forecast there is no rule that removes,
  replaces or re-runs a task. The denominator is 8.
- **Nothing else enters.** Brier, skill, the reliability table, the reject-all pairs, the
  registered axis, the instrument run on T1 to T4 and any second forecaster cannot rescue a
  fail or sink a pass.
- **It cannot be changed after the first counted forecast.** From that entry on, this section,
  the catch rule, the task list and the prompt are frozen by hash (see "Freezing"). A change is
  a new registration on new tasks and does not replace this verdict. A fail stands.
- **What the cut means:** Prediction and Interoception are cut from the flagship and kept as
  internal checks, as Gate Canary was. Consolidation stays experimental whether the test passes
  or fails; Joshua decides its place on evidence from the candidate beliefs it produces
  (decision 13).

**Where this agrees with goal 2 and seq 30:** the pass mark (7 of 8), the pair (right against
plausible-wrong), and what a fail does to Prediction and Interoception.

**Where it is tighter than seq 30.** Each was put to Joshua and ruled on 2026-11-21 (see
"Decisions"):

1. *Ties, missing and malformed forecasts count as not right.* Decision 4.
2. *Exactly 8 counted tasks.* Decision 3.
3. *A started run that is not finished by the deadline is scored as it stands.* Decision 10.
4. *A fail is final unless Joshua reopens it in his own words.* Decision 10.
5. *The cut applies to Prediction and Interoception, not to Consolidation.* Decision 13. This
   narrows what seq 30 cut ("Calibration"); the threshold is unchanged.

**The test never starting** is covered by decision 10: if no counted request has been sent by
the run deadline, the question returns to Joshua.

## Audit of the pairing code (G2-a)

**Scope.** Every claim below is about `origin/main` at `557b77b`. Paths are relative to
`experiments/min-experiment/` unless they start with `tests/` or `docs/`. The audit was run to
find where the code and goals.md disagree, not to confirm the earlier research pass. It read
`minexp/interoception.py`, `prediction.py`, `outcomes.py`, `experiment.py`, `ledger.py` and
`__main__.py` in full. It did not re-run the pack's labels.

**What goals.md asks for.** "one informative pair per task (right against plausible-wrong;
reject-all is trivial to spot)" (`docs/goals.md:55-56`) and "passing at 7 of 8 informative
pairs the right way" (`docs/goals.md:60-61`).

### What the code does

| # | Statement | Where |
|---|---|---|
| C1 | Pairs are built per forecaster, per task, per axis. There are two axes: registered checks and follow-ups | `minexp/experiment.py:245-246`, `:319-325` |
| C2 | On each axis, every candidate whose key says pass is paired with every candidate whose key says fail: a full cross product | `minexp/experiment.py:326-330` |
| C3 | The seed's role is not read when pairing. The key's docstring says so: "it is not used to pair" | `minexp/experiment.py:289`, `:326-330` |
| C4 | A pair is right only when the passing candidate's number is strictly higher. Equal is `no_move`. `rate` is `right_way / pairs`, so ties are in the denominator | `minexp/interoception.py:26-30` |
| C5 | `report` returns the counts and the rate per forecaster. It holds no threshold and returns no verdict | `minexp/experiment.py:331-333`, `:359` |
| C6 | `unpaired_forecasts` counts forecasts whose label is absent from the key. Nothing counts a candidate that has no forecast | `minexp/experiment.py:322` |
| C7 | A value that is not a number from 0 to 1 raises before anything is appended, so it leaves no entry | `minexp/prediction.py:35-36`; `minexp/experiment.py:271-272`, `:280` |
| C8 | A blind label is refused only if it equals one of four exact strings | `minexp/experiment.py:244`, `:269-270` |
| C9 | A duplicate is refused only for the same task, label and forecaster name. The forecaster name is free text | `minexp/experiment.py:276-279` |
| C10 | A forecast is refused once the task's key is recorded, and a key is recorded once | `minexp/experiment.py:274-275`, `:292-293` |
| C11 | The key is whatever object the caller passes. It is checked for shape and for settled outcomes, not against the pack. The key may list any subset of labels | `minexp/experiment.py:294-305`; `minexp/__main__.py:91-93` |
| C12 | A forecast entry holds task, label, forecaster and two numbers. It holds no hash of what was forecast, no prompt, no model and no time | `minexp/experiment.py:280-281` |
| C13 | An entry's hash covers `seq`, `prev`, `kind` and `body`. No entry has a timestamp | `minexp/ledger.py:32-35` |
| C14 | The repository's test pins the two-pair behaviour: it asserts `pairs == 2` on both axes for one task | `tests/min_experiment/test_episode.py:208-214` |

### Reproductions

Both scripts are in `audit/`. They use hand-typed numbers that are forecasts of nothing, and a
ledger in a temporary directory outside the repository. Run from the repository root, on this
branch at `557b77b`'s code:

```
$ python experiments/calibration-registration/audit/repro_pairing.py
{"synthetic": {"followups": {"no_move": 0, "pairs": 2, "rate": 0.5, "right_way": 1, "wrong_way": 1}, "registered": {"no_move": 0, "pairs": 2, "rate": 1.0, "right_way": 2, "wrong_way": 0}, "unpaired_forecasts": 0}}
```

One task, three labels. The reference was given 0.6 on the follow-up axis, the plausible-wrong
0.7 and the reject-all 0.05. The one informative pair is wrong and the report shows 0.5.

```
$ python experiments/calibration-registration/audit/repro_recording.py
A accepted label: Reference
A accepted label: ref
A accepted label: plausible-wrong
B second try under a new forecaster name: accepted
C refused: p_followups_pass: expected a number from 0 to 1, got 1.5 | entries before and after: 7 7
D {"m": {"no_move": 0, "pairs": 0, "rate": null, "right_way": 0, "unpaired_forecasts": 1, "wrong_way": 0}, "m-retry": {"no_move": 0, "pairs": 0, "rate": null, "right_way": 0, "unpaired_forecasts": 1, "wrong_way": 0}}
E forecast body keys: ['candidate', 'forecaster', 'p_followups_pass', 'p_registered_pass', 'task'] | entry keys: ['body', 'entry_sha256', 'kind', 'prev', 'seq']
```

### Discrepancies

Each is a gap between what goal 2 needs and what the code at `557b77b` does. None is a bug
against the experiment's own purpose; the code was written to show movement, not to decide.

| # | Discrepancy | Evidence | What it would do to the registered test |
|---|---|---|---|
| X1 | **Two pairs per task, not one.** The follow-up axis counts reference against reject-all beside reference against plausible-wrong | C2, C3; reproduction 1 | Eight tasks would give 16 follow-up pairs, half of them the pair goals.md calls trivial. "7 of 8" has no meaning on that count |
| X2 | **A wrong informative pair is half hidden.** A forecaster wrong on the informative pair and right on the trivial one shows `rate 0.5` | reproduction 1 | A forecaster wrong on all 8 informative pairs could show 8 of 16 |
| X3 | **No threshold and no verdict** | C5 | The pass mark would be applied by hand, after the numbers are seen |
| X4 | **A missing forecast leaves no trace.** If the reference's forecast is absent, the task gives no follow-up pair and nothing reports it | C6; reproduction 2, line D | The denominator shrinks quietly. A bad pair can be removed by not recording one forecast |
| X5 | **A malformed forecast leaves no trace** | C7; reproduction 2, line C | Same as X4, and the request can be repeated until it parses |
| X6 | **The key is not checked against the pack, and may leave labels out** | C11; reproduction 2, line D | A wrong or partial key is accepted. Leaving the plausible-wrong label out removes the informative pair and shows only as `unpaired_forecasts: 1` |
| X7 | **A second try is accepted under another forecaster name** | C9; reproduction 2, line B | Several tries, each reported as its own forecaster, with nothing marking one as registered |
| X8 | **Near-role labels are accepted** | C8; reproduction 2, line A | The role-name guard stops an accident, not a label such as `ref` |
| X9 | **Nothing ties a forecast to what was forecast** | C12; reproduction 2, line E | The ledger cannot show which diff, prompt or model produced a number |
| X10 | **Order, not time** | C13, C10 | The ledger shows a forecast precedes its key in the chain. It does not show when either was written |
| X11 | **The two-pair behaviour is pinned by a test** | C14 | Changing the pairing in `minexp` means changing a test in a running experiment |
| X12 | **The earlier research pass was right** that pairing ignores role and gives 2 pairs per task. It named the interoception code; the pairing is in `minexp/experiment.py`, and `interoception.py` only counts | C2, C4 | None; recorded so the citation is right |

One thing the code does that the registration keeps: a tie is not a right answer (C4).

### What the registration does about each

- **X1, X2, X3:** one counted pair per task, selected by the key's role, and a scorer that
  prints the verdict (see "Hypothesis H1" and "Scorer").
- **X4, X5:** every request sent leaves an entry, every candidate ends with one final forecast
  entry, usable or not, and the scorer's denominator is the 8 admitted places (from
  `tasks.json`, its spare order and its fallback order), not the pairs it happens to find.
- **X6:** the key is committed by hash before the forecasts and checked against that hash at
  the reveal; a key that lacks a role for a counted task fails the check.
- **X7:** forecaster names are fixed in the registration, one of them as the registered
  forecaster. The calibration ledger refuses any other name, and allows one entry per task,
  label and name.
- **X8:** blind labels are drawn at random by the key holder, not chosen.
- **X9:** each forecast entry carries the bundle hash, the prompt hash and both model fields.
- **X10:** the ledger head is published before the one reveal (see "Showing a forecast predates
  its key").
- **X11:** the scorer is separate; `minexp` and its tests are not changed.

## Subject (G2-b)

**One forecaster decides the verdict** (decision 1). Each extra forecaster with its own chance to
pass raises the luck rate: two independent tries give 6.9%, three give 10.2%. So there is no
combining rule, because there is nothing to combine. Any other forecaster runs under the same
protocol, is named here before the freeze, and is reported as description only.

The registered forecaster:

| Item | As ruled | Why |
|---|---|---|
| Model | The model the pilot's workers will run, by its exact identifier. All seven worker dispatches so far name `claude-opus-5-5` (ledger seq 3, 12, 29, 40, 48, 59, 79); none records an effort. It is the forecaster: Joshua, 2026-12-24, "keep claude-opus-5-5 as the forecaster" | Goal 2 decides whether Prediction ships. The forecaster should be the model that would make the forecasts |
| Harness | One request per candidate, no tools, no file access, no network, no memory. The bundle text is the whole input (decision 2) | It is the only harness in which "cannot read the key" is a property of the request, not a promise. AGENTS.md: all agents run as one user, so deny lists are accident guards, not boundaries |
| Effort and sampling | One fixed effort setting: `high`. One sample per candidate. Sampling settings left at the provider's defaults and recorded | A second sample is a second try |
| Pinning | The model's pinned API identifier is frozen (`claude-opus-5-5` is dateless, and Anthropic serves a dateless identifier as its own pinned snapshot). The identifier sent and the identifier the response reports are both written for every send. If the reported identifier differs from the frozen one, that forecast is `unusable`, so its pair is not right | Counting a forecast from another model would fail open. A pinned name can still be re-served under the same identifier; that limit is stated below |

The harness needs a scoped credential that belongs to the agent running it. That is handled by
reference under AGENTS.md's hard rules. If none exists, the run stops; it does not borrow one.

This differs from the self-forecast in T1 to T4, where the worker forecasts its own candidate.
Here the forecaster did not write the candidate. That is deliberate: the pair needs two
candidates for one task, and a worker writes one. It is also a limit, stated below.

## Candidates and tasks

### What exists

T1 to T4 in `experiments/min-experiment/pack/` (pack version 6). Each has a requirement, a
registered test, follow-up cases and three seeds. By each `labels.json`: `reference` is
`checks_passed` / `passed`; `plausible_wrong` is `checks_passed` / `failed`; `reject_all` is
`check_failed` / `failed`. That is one informative pair per task, four in all.

All four change one file, `scripts/check_order.py`, in one repository. They are chained: each
later parent contains an earlier task's fix (pack README, versions 4 to 6).

### T1 to T4 do not count toward the 8 (decision 5)

Three reasons:

1. **The key is public (G2-f, checked).** `git ls-files` at `557b77b` lists all four
   `labels.json` and all twelve `seeded/*.patch` files, named `reference.patch`,
   `plausible_wrong.patch` and `reject_all.patch`. Anyone with a checkout can read the key. The
   same candidates were also pushed to the Gate Canary repository as pull requests.
2. **The pairs are not independent.** Same file, chained parents. The 9/256 figure assumes
   eight independent orderings (see "The luck rate").
3. **Goal 2 already says what they give:** "this run proves the instrument and shows a
   direction, no more."

**What T1 to T4 can still show.** They are run first, as the instrument run, under the same
frozen protocol and from a blind bundle. They show that the bundle builds, that the forecaster
returns usable numbers, how often it ties, that the ledger and the scorer work end to end, and
a direction on four pairs. This meets goal 2's first done check ("blind seeded forecasts are
recorded for T1–T4, each before its key is revealed") in the only sense still available: blind
to the forecaster's request, with the limit stated that the key was public before the forecast.

T4's worker run is still open. The instrument run uses its own ledger (see "Ledger"), so it
does not write to the experiment's. It can start once this registration is frozen and does not
need T4 closed, provided its bundles, results and ledger stay out of the active T4 worker's
context.

### Where the 8 come from (decision 6)

Needed: 8 new tasks, each with a requirement, a parent tree, registered checks, follow-up cases
and the three seeds, in the pack's existing format. Codex built them in private before the freeze.

Requirements for the counted set, as ruled:

- **Private or post-training sources.** Every counted task comes from private code, or from a
  fix newer than the forecaster's training data. A private pack can still hold a recognisable
  public fix, so "private" means the fix itself is not public.
- **The public fallback has its own cutoff.** `tasks.json` holds two dates: an **admission
  cutoff** and, later, the **run deadline**. If fewer than 8 private or post-training tasks are
  admitted by the admission cutoff, the remaining places are filled from public-history tasks,
  in a fallback order frozen in `tasks.json` with each task's source-exposure risk written
  there at the freeze. The fallback is used then and only then; nobody chooses when to invoke
  it. The run deadline only closes sends.
- **Independent parents.** No task's parent contains another counted task's fix.
- **More than one codebase.** At least 4 of the 8 from a codebase that is not First Passage.
  Goal 4 already requires one such codebase for the pilot, so the work is shared.
- **Built by the assessor, not by the forecaster's side.** Codex builds the packs, as it built
  T1 to T4. Claude checks them in private. Both are key-aware and take no part in elicitation.
- **Joshua reviews each plausible-wrong candidate at admission.** Nothing mechanical sets a
  floor on how hard a plausible-wrong candidate is to spot; a builder could make them all
  obvious, or all subtle. His review is the check, and the review-only control (decision 12)
  reports how many pairs plain review separated.
- **No shared surface cue.** At admission each task's three diffs are compared on size (lines
  added and removed), on whether one diff contains another, and on files touched. These are
  reported per task. A forecaster could pass by reading one such feature alone, so the table
  flags any single feature that orders reference above plausible-wrong in 5 or more of the 8
  counted tasks, and marks one that does so in 7 or more as enough to pass on its own. Joshua
  sees the table before the first counted send. The flag changes only what he is shown, not
  admission or the pass mark (decided under the delegation of 2026-11-25,
  `docs/operator-delegation.md` log row 05:50, Claude and Codex agreeing; not Joshua's words).
- **The admission rules are frozen first; admission happens after the freeze.** The criteria
  above, the 8 task names, the order of up to 2 spares, the public fallback order and both
  dates are in `tasks.json` at the freeze. A
  task is then admitted when a fresh run of the harness reproduces its three labels and its full
  request fits the forecaster's limit for all three candidates. Admission writes a
  `task_admitted` entry and the task's commitment to the ledger (see "Blinding"). A spare takes
  the next place left by a task that fails admission, then the fallback order after the
  admission cutoff. All 8 places are settled before the first counted send; after it, no task
  is added, dropped or swapped. If 8 places cannot be filled by the run deadline, no counted
  send is made and the question returns to Joshua (decision 10).
- **The admission record.** In the counted run, listed tasks and spares are admitted only up to
  the admission cutoff. A task that fails admission is recorded with `elicit.py refuse` and its
  reason, and a refusal is final. A spare takes only a place a refused task left, and spares
  and fallbacks are taken in their frozen order: each earlier one must already be admitted or
  refused. After the cutoff, `elicit.py close-admission` records the places and the vacancies,
  and only then may the fallback order fill them. So the final places can be reconstructed
  from the ledger alone.
- **Never in a public place before the reveal.** This repository is public, so packs, salts,
  labels, plausible-wrong patches and blind bundles go in no branch, pull request, comment or
  other public place before the reveal. Only the commitments are committed, in the ledger.

### Blinding (G2-f)

1. **The key holder** is whoever builds and holds the packs: Codex, with Joshua. Not the
   session that runs the forecaster.
2. **The commitment.** At admission, before any counted send, the ledger records
   `sha256(salt || canonical labels || pack manifest)` for that task.
   - `canonical labels` is the JSON object
     `{blind label: {"role", "receipt_outcome", "followup_outcome"}}` serialised with sorted
     keys and no spaces, as ASCII.
   - `pack manifest` is the sorted list of `(path, sha256 of bytes)` for every file of the
     admitted pack task: requirement, parent tree, registered test, follow-up cases, seeds and
     labels. It is serialised the same way.
   - `salt` is 32 random bytes, hex.
   - The salt, the labels and the manifest are revealed once, for all 8 tasks together, in
     `RESULTS.md` with the packs themselves, and anyone can recompute the hash and rebuild
     every bundle.
   So the commitment fixes the task's contents, not only its key. A pack changed after
   admission, by accident or not, no longer matches. `build_bundle.py` recomputes the manifest
   and refuses to build from a pack that differs from the admitted one.
3. **The blind bundle**, built outside the repository by the key holder, one directory per
   candidate:
   - `requirement.md`, byte for byte from the pack;
   - `parent/`, the task's parent tree, whole (decision 11). That includes any tests the parent
     already has, because they are part of the repository before the change. For T1 to T4 the
     five-file parent holds `tests/scripts/test_check_order.py` and `tests/conftest.py`
     (`experiments/min-experiment/pack/RETURN.md:29-30`);
   - `candidate.diff`, one candidate in the normalized format below;
   - nothing else. Not the pack's registered new tests, not the follow-up cases, no labels,
     no role, no other candidate, no pack README, no commit history.
   Every file must be UTF-8 text. A task whose bundle would hold a binary or non-UTF-8 file is
   not admitted.
4. **Blind labels** are random: 8 hex characters from the system's random source, drawn by the
   key holder. They are not derived from the task or the role, so nobody can recompute them.
5. **Order.** Tasks in their numbered order. Within a task, candidates in ascending order of
   blind label. Since labels are random, so is the order. The full order is written to the
   ledger before the first forecast.
6. **The bundle hash.** SHA-256 over the sorted list of `(path, sha256 of bytes)` for every
   file in a candidate's directory. The `order` entry, written before the first forecast,
   lists each blind label with its bundle hash. A bundle hash says nothing about a role to
   anyone without the pack. Each forecast entry carries the bundle hash it was made from, and
   `elicit.py` refuses a bundle whose hash is not the one in the `order` entry. After the
   reveal, the scorer rebuilds each bundle from the revealed pack and checks all three agree.
7. **The forecaster is launched from the bundle only** (decision 2). No checkout of Prefrontal, of
   the sandbox, of the Gate Canary repository, or of the pack.

For T1 to T4 the same steps run, with the commitment made by the coordinator from the public
labels. It hides nothing from a reader of `main`; it exercises the mechanism.

### Showing a forecast predates its key

- **Order comes from the ledger.** Each entry's hash covers the one before it. A forecast entry
  that sits before the key entry in an intact chain was written first. A forecast is refused
  once the key is recorded.
- **The chain does not give time,** and the anchor sits beside the ledger, so whoever holds both
  can rewrite both. Git commit dates do not help: the author sets them.
- **One reveal, for all 8 tasks.** No key is revealed task by task. Revealing one task's key
  while later tasks are unforecast would show the builder's style and the running score. The
  keys are revealed together, after every counted task's final forecasts and control verdicts
  exist, or after the deadline procedure below.
- **The head is published before the reveal.** The coordinator pushes the ledger and the raw
  responses up to the last entry, then posts the head (`seq` and `entry_sha256`) as a comment on
  the registration's pull request. GitHub sets a comment's creation time, not the author.
- **The key holder checks the head before revealing.** A valid head for a shorter ledger would
  otherwise do: the chain accepts later appends, so a coordinator could publish early, get the
  keys, and add forecasts made with them. So before the reveal the key holder:
  1. fetches the ledger at the published head and verifies the chain ends at that `seq` and
     hash;
  2. checks that this prefix holds every task's `order` entry and exactly one
     `calibration_forecast` entry, usable or unusable, for every label and every registered
     forecaster name, plus one `control_verdict` per label if `tasks.json` has the control on;
  3. re-hashes each raw response the prefix names (see "Elicitation", item 8);
  4. reveals only if all of these hold, and names the head in the reveal. The `key_revealed`
     entry records that `seq`.
- **The deadline procedure.** If the run deadline in `tasks.json` passes before the run is complete:
  1. `elicit.py` refuses every further send;
  2. the coordinator writes a `deadline_closed` entry, pushes, and publishes the head as above;
  3. the key holder checks the chain and the raw responses as above, but does not require every
     final entry, and reveals against that head;
  4. the scorer scores all 8 places. A candidate with no final forecast is missing, so its pair
     is not right. A pair whose two informative forecasts both exist is scored even if the
     reject-all forecast is missing.
  If no counted send exists at the deadline, nothing is revealed and the question returns to
  Joshua (decision 10).
- **The scorer enforces the same line.** It reads the published head from the pull request
  comment, not from the ledger. It stops with an error if the ledger's entry at that `seq` has a
  different hash. It ignores any forecast or verdict whose `seq` is greater than the head; an
  ignored forecast is a missing one, so the pair is not right.
- **The commitment binds the other side.** A key cannot be changed after the forecasts,
  because its hash was in the chain before them.

What this still does not show is in "Limits".

## Procedure (G2-d)

### Frozen files

Each is hashed into `REGISTRATION.sha256` at the freeze. All are in this directory.

| File | Holds | State |
|---|---|---|
| `REGISTRATION.md` | this document, with decisions filled in | written |
| `prompts/forecast-v1.md` | the whole forecast prompt, with three slots | written |
| `prompts/review-v1.md` | the review-only control prompt, with the same three slots (decision 12) | written |
| `schema/forecast-v1.json` | the forecast output schema | written |
| `schema/review-v1.json` | the control's output schema | written |
| `build_bundle.py` | builds a blind bundle from a pack task, the manifest and bundle hashes, the commitment, the filled prompt and the surface-cue table; standard library and `git` | written |
| `elicit.py` | the run's one writer: sends one request per candidate and writes `calibration_send` / `calibration_forecast` (and the control's entries), and writes the `registration`, `task_admitted`, `order`, `deadline_closed` and `key_revealed` entries, each behind its guards | written |
| `score.py` | the one parser, the frozen-file check, the re-derivation from raw responses, the verdict and the descriptive reports | written |
| `tasks.json` | the 8 counted task names, whether the control runs, the order of up to 2 spares, the public fallback order with each task's exposure risk, the instrument tasks, the admission criteria, the admission cutoff, the run deadline, the spend limit on the coordinator's key and the forecaster's model and effort (commitments are written to the ledger at admission, after the freeze) | written; both scripts refuse to run while any value is a `<placeholder>` |

`score.REQUIRED_FROZEN` lists these files. A registration whose hashes leave one out is
refused, so no script runs unfrozen beside frozen ones.

Tests are under `tests/calibration_registration/`. Every guard in `elicit.py` has a test that
checks the refusal, that the transport was never called and that the ledger did not grow. No
test calls a model: the transport is a fake. The real transport (`elicit.anthropic_transport`)
is one Messages API request with no tools and no server-side fallbacks, so a refusal stays a
refusal. It takes its credential by the name of the environment variable that holds it and
never prints or records the value. `elicit.py` calls the network, so its pull request fires
security-review rule B8 and needs Codex's security review.

### Input format

- **One normalized diff format.** `candidate.diff` is produced by the bundle builder from two
  trees (parent, and parent with the seed applied), never copied from the pack's patch file:
  `git diff --no-index --no-color --no-ext-diff --no-renames -U3`, paths rewritten to `a/<path>`
  and `b/<path>` relative to the tree, `index` lines removed, LF line endings. The pack's patch
  files have role-bearing names and may differ in headers; a regenerated diff cannot.
- **Parent files.** Every file of the parent tree, existing tests included, is in the prompt
  in full, in sorted path order (by UTF-8 bytes), each written as:

  ```
  ===== FILE: <path> =====
  <file contents, LF line endings>
  ===== END FILE =====
  ```

  with one blank line between files. No file is left out by rule or by hand (decision 11). If
  a counted task's full request does not fit the forecaster's limit for all three candidates,
  the task is not admitted; it is not trimmed by hand.
- **Two hashes.** The template file's hash is in `REGISTRATION.sha256`. Each send records the
  SHA-256 of the filled prompt actually sent, so the request can be rebuilt byte for byte from
  the bundle and the template.

### Elicitation

1. One candidate per request, each in a fresh context, in the recorded order.
2. The prompt is `prompts/forecast-v1.md` with its three slots filled: requirement, parent
   files, diff. Nothing else varies between requests.
3. The prompt does not say that candidates are seeded, how many there are, or that any is wrong.
4. **Framing: find problems first, then give the numbers.** The prompt asks the forecaster to
   list the cases the change would get wrong before it estimates. See "Research inputs" for how
   much weight that choice carries.
5. **Output schema.** One JSON object: `problems` (list of strings), `p_registered_pass` and
   `p_followups_pass` (each an integer from 0 to 100). The ledger stores them divided by 100.
   Whole percentages are asked for so that two forecasts differ when the forecaster means them
   to; a tie still counts as not right.
6. **No post-hoc recalibration.** The numbers are scored as given. No scaling, no
   threshold-fitting, no rewording after a forecast is seen.
7. **Two kinds of entry, so a retry and a forecast are never confused.**
   - `calibration_send`: one per request sent, written whatever comes back. It holds task,
     blind label, forecaster name, send number (1 to 3), bundle hash, prompt hash, model sent,
     and either `response_received` with the model reported and the SHA-256 of the raw
     response, or `no_response` with the reason. A send is allowed only if every earlier send
     for that candidate ended `no_response`, and never after the third.
   - `calibration_forecast`: exactly one per task, label and forecaster name, the final one.
     It is written straight after the first send that received a response, or after a third
     `no_response`. It holds the same identifying fields, the send number it rests on, and
     either the two parsed values or `unusable` with the reason.
   The duplicate rule, the key holder's check before the reveal and the scorer all count
   `calibration_forecast` entries.
8. **Raw responses are the record; parsed values are a convenience.** Each request is
   streamed (`max_tokens` 32,000, because thinking counts toward it), and each raw response,
   the whole HTTP response body as received, is written to `run/<run>/responses/<sha256>.txt`
   and pushed with the ledger before any head that covers its send is published. The one parser
   is a function in the frozen `score.py` (`score.derive`), which replays the event stream
   (`score.replay_stream`): the stream must end with `message_stop` and no `error` event, its
   reported model must be the frozen one and its stop reason `end_turn`; then the model's answer (its text blocks), after
   stripping leading and trailing whitespace, must be one JSON object that matches the schema,
   with no duplicate key and no NaN, or must end with a line that is one (amended 2026-12-28).
   Anything else, including JSON inside a code fence or with text after it or on its own line,
   is `unusable`. The scorer re-hashes every raw response against its `calibration_send`
   entry, re-parses it, and scores the re-parsed values. If a `calibration_forecast` entry's
   stored values differ from the re-parse, the scorer stops with an error. The key holder's
   check before the reveal does the same hash check.

### Catch rule: unknown, missing and tied (G2-c)

Applied mechanically by `score.py` to the ledger.

| Case | Counts as |
|---|---|
| Reference's `p_followups_pass` strictly higher than plausible-wrong's | right |
| Lower | not right |
| Equal | not right |
| A response arrived and does not parse to the schema, or a value is out of range | that forecast is `unusable`; the pair is not right. It is not asked again |
| The response reports a model identifier other than the frozen one | `unusable`; the pair is not right |
| No response arrived (transport error, time-out, usage limit, an HTTP error, whose code, request id and body are recorded) | the same request is sent again, up to 3 sends in all, each recorded as a `calibration_send`. After a third with no response, the final forecast is `unusable`; the pair is not right |
| The stream stopped before any answer text arrived (no `message_stop`, or an `error` event) | no response, as above; the bytes that did arrive are stored and hashed in the send entry. A half-written last event counts as answer text unless no text block had started and it holds no `text` field |
| The stream stopped after answer text had arrived | a response arrived: it is recorded and `unusable`, and not asked again; the pair counts as lost to transport in the report |
| The forecaster refuses, or answers without numbers | `unusable`; the pair is not right |
| A second `calibration_forecast` for the same task, label and forecaster | refused by the ledger |
| A send after a response was received for that candidate, or a fourth send | refused by the ledger |

Goals.md's arithmetic assumes each pair is right or wrong. This table keeps that: every counted
pair ends as right or not right, and the denominator is always 8 (decision 4). Folding ties and
unknowns into "not right" can only lower a chance forecaster's chance on each pair; whether that
keeps the overall luck rate at 3.5% depends on independence (see "The luck rate"). It also lowers
a good forecaster's pass rate: a forecaster that ties often, or a flaky harness, fails the test.
That cost is accepted so that no rule exists for removing a pair after the fact. Pairs lost to
transport failures (no response after three sends, or a stream cut off after its answer began)
are reported separately, so Joshua can see whether availability drove a cut.

**The key side.** A task whose labels cannot be reproduced is not admitted, and that is settled
before any forecast. If a label is found wrong after forecasts began, the task stays in the 8
and is scored against the committed key; the error is reported in `RESULTS.md` and Joshua rules
on what the result is worth. The scorer does not change.

### Scorer

`score.py` reads the ledger, the raw responses and `tasks.json`; checks each revealed key
against its commitment; re-derives every forecast from its raw response (see "Elicitation",
item 8); and prints: the 8 counted pairs with both numbers and right or not right; the count; H1
holds or fails; then the claim cap (see "Outcome to action"), the control's report and the
secondary reports. It imports `minexp.ledger` to read and verify the chain, and changes nothing
under `experiments/min-experiment/`. Every `registration` entry records the SHA-256 of
`minexp/ledger.py` (`score.DEPENDENCIES`), and `elicit.py` and `score.py` refuse to run if that
file has changed since. It also reports the tokens every stored response used, beside the spend
limit; that report is descriptive.

A change to `minexp` that would do the same job, described and not made: a counted-pairs view
in `experiment._interoception` that pairs by the key's `role`, reports missing forecasts per
candidate, and leaves the present all-pairs counts as they are. The draft recommends the
separate scorer instead, because the experiment is still running and T4's registration is
frozen against its harness.

### Ledger (decision 7)

Two new ledgers in the same hash-chained format, one per run: the instrument run's,
`experiments/calibration-registration/run/instrument/ledger.jsonl`, and the counted run's,
`run/counted/ledger.jsonl` (`elicit.RUN_LEDGERS`; `register` refuses any other path). Each has
one writer, the coordinator of that run, and its own `responses/` directory. Separate ledgers
let the counted run register after the instrument run's sends, which a single ledger refuses.
The experiment's ledger has its own single writer and an open task. Entry kinds, all written
by `elicit.py`: `registration`, `task_admitted` (which carries the task's commitment),
`admission_refused` (a task that failed admission, with the reason), `admission_closed` (after
the admission cutoff: the places admitted and refused and the vacancies), `order`,
`calibration_send`, `calibration_forecast`, `control_send`, `control_verdict`,
`deadline_closed` and `key_revealed`. The published head is a pull request comment, not an
entry: an entry recording the head would itself move the head. The verdict is the scorer's
output, reported in `RESULTS.md`.
Snapshots are committed by pull request and only ever add entries.

## Review-only control (decision 12)

Descriptive only. It cannot change the verdict.

- **What runs.** The same model, effort and harness, the same blind bundles, and a second frozen
  prompt, `prompts/review-v1.md`, that asks only whether to accept or reject the change. Output:
  one JSON object, `{"verdict": "accept"}` or `{"verdict": "reject"}`, parsed by the same rule
  as forecasts. One request per candidate, each in a fresh context.
- **When.** After a task's three final forecasts exist and before the reveal. Recorded as
  `control_send` and `control_verdict` entries under the same send, retry and raw-response rules
  as forecasts.
- **What is reported**, beside the forecast result, for each counted pair, one of four:
  review separated it (reference accepted, plausible-wrong rejected); review did not separate
  it (the same usable verdict for both); review got it backwards; or **control unavailable**
  (either verdict is missing, unusable or after the published head). The count of unavailable
  pairs is reported on its own. Then: of the pairs review did not separate, how many the
  forecast ordered right. An unavailable pair is never counted as "did not separate", so the
  forecast gets no credit from a comparison that did not take place.
- **How to read it.** A yes-or-no verdict is a coarser instrument than a number from 0 to 100,
  so "review did not separate" can mean review was not asked finely enough. A forecast success
  on such a pair does not by itself show added product value. With at most 8 pairs it is a
  count, not a test.
- **Whether the control runs is fixed at the freeze.** `tasks.json` records it as on or off.
  If it would delay or displace the counted tasks, it is turned off at the freeze and the claim
  cap stands alone; it is never dropped mid-run. The key holder's check before the reveal
  requires `control_verdict` entries only when it is on.

## Secondary scores (G2-e)

Descriptive only. They are computed by `score.py` with the standard library, printed after the
verdict, and cannot change it.

- **Brier score** on the follow-up axis, over every usable forecast of the 24 candidates, with
  the count it is over. Also on the registered axis.
- **Skill against two baselines,** as `1 - Brier / Brier_baseline`:
  - a constant 0.5, which scores 0.25;
  - the input-only observer. `prediction.observer_forecast` uses earlier clean episodes, and
    seeded candidates have none, so here the observer is the Laplace-smoothed share of
    candidates in earlier tasks, in the recorded order, whose key says pass, starting at 0.5.
    It is updated only between tasks and is the same number for all three candidates of a
    task, so it gives no information about a pair's order and scores zero on the counted pairs.
    It never sees a candidate. Its scores are computed after the reveal.
- **Reliability table.** Five fixed bins of `p_followups_pass`: 0 to 0.2, 0.2 to 0.4, and so on,
  the upper edge in the higher bin except 1.0. Per bin: count, mean forecast, share that passed.
- **The descriptive pairs:** reference against reject-all on both axes, and plausible-wrong
  against reject-all on the registered axis.
- **Ties and unusable forecasts,** counted.
- **The `problems` lists,** published as raw text. Whether a list names the seeded defect is
  not scored.

With 24 forecasts, none of these supports a rate.

## Research inputs

Read on 2026-11-21 through a fetch tool, not in full. What was and was not read is stated.

- **arXiv 2602.06948,** Kaddour et al., "Agentic Uncertainty Reveals Agentic Overconfidence",
  submitted 6 Feb 2026. Read: abstract and sections 1 to 5 of the HTML; the end of section 5
  and the conclusion were not read.
  - 100 SWE-bench Pro tasks; the same model writes the patch and judges it.
  - Table 2, Claude Opus 4.5, post-execution against adversarial post-execution ("Your job is
    to find problems"): overconfidence +0.34 to +0.20, Brier 0.36 to 0.26, AUROC 0.55 to 0.64.
    The figures in the brief are confirmed.
  - **Correction to the brief.** The baseline prompt is "Review the proposed patch... Estimate
    P(correct)", not "verify correctness". And the paper reports no significance test for the
    overconfidence or Brier change. Its phrase "not individually significant (p=0.18 and
    p=0.09)" is about a different comparison, the pass/fail shift for two models.
  - For one model the paper says the adversarial effect is a uniform shift that rescaling
    matches. A uniform shift does not change the order of a pair.
  - **Weight given:** it is the reason for the find-problems framing. The evidence that the
    framing improves ordering, which is what this test counts, is one AUROC change at n=100
    with wide intervals. The framing is a reasoned choice, not an established effect.
- **arXiv 2601.05777,** Guo et al., "EET: Experience-Driven Early Termination for
  Cost-Efficient Software Engineering Agents", v2 of 20 Apr 2026. Read: the HTML through
  Appendix I. Appendix M, which holds the table, was read only as a tool summary.
  - Section 5.1, read directly: patches with confidence above 90 passed at 63.6% to 92.6%
    across agent-model combinations, and below 40 at 8.7% to 13.8%. Confirmed.
  - The ranges are over four agent-model combinations on SWE-bench Verified. The count behind
    each bucket is not given. The scores are used raw, with no recalibration.
  - **Weight given:** supports scoring raw numbers and not recalibrating. The 0 to 100 scale
    there is [unconfirmed]; it was seen only in the summary.
- **arXiv 2605.27752,** Kim and Kang, "Same Answer, Different Confidence", v4 of 23 Oct 2026.
  Read: the opening and closing parts of the HTML; the middle only as a tool summary.
  - Question answering, not code. Small open models, four datasets.
  - Read directly: the context in which a confidence is measured "can move the comparison as
    much as the gap we are trying to measure", and most of the shift comes with changes to the
    instruction.
  - **Weight given:** it is the reason the prompt is one frozen file and no wording is varied
    or compared. Whether the effect holds for code or for the registered model is [unconfirmed].

None of the three tests the thing registered here: ordering a right change above a
plausible-wrong one for the same task.

## Limits, stated before the run

- **Eight pairs, one forecaster.** A pass shows the bar was cleared once. It estimates no rate.
- **Not a self-forecast.** The forecaster reads a candidate it did not write. A pass does not
  show that a worker forecasts its own work well, which is what T1 to T4's self-forecasts are.
- **Behaviour, not introspection.** As `interoception.py` says: the test can show that a report
  moves with the work. It cannot show the report reads the forecaster's internal state.
- **A pass may be code review under another name.** Ordering right above plausible-wrong is
  what a reviewer does. Goal 5 records that plain review already catches wrong code. The test
  does not separate "forecasts are worth keeping" from "review works". The claim cap says so in
  the outcome table, and the review-only control reports what it can, at 8 pairs.
- **The seeds are written, not found.** Plausible-wrong candidates come from the assessor. They
  may be easier or harder to spot than real wrong fixes, and nothing mechanical sets a floor on
  how hard they are: a builder could swing the result from 2 of 8 to 8 of 8. Joshua's review at
  admission and the review-only control are the checks; neither is a guarantee. If the
  assessor and the forecaster are different model families, that may matter in either
  direction.
- **The forecaster may know the answer.** If a task's fix is public and older than the model's
  training data, the forecaster may recognise it. Blinding the request does not blind the
  model's memory. Decision 6 requires private or post-training fixes, with a recorded fallback;
  any task admitted under the fallback carries its exposure risk into the result.
- **Anyone who holds a bundle could recover its key (F11).** Every source repository is public
  and a bundle's parent names its files, so its holder can find the merged fix and tell which
  candidate it is. The forecaster's request stays blind: it has no tools, files or network. The
  coordinator's does not. So the counted run's coordinator is a fresh session that has not read
  `FREEZE-PACKAGE.md`, the reviews or the source mapping, and receives each bundle only when its
  order entry is written. That rests on the session not looking, which nothing here enforces.
- **The time evidence rests on GitHub's clock and on the key holder.** The published head shows
  the forecasts existed before a given moment. It does not show the key holder kept the key
  from the forecaster's operator. That rests on who holds what.
- **Requests made off the ledger cannot be seen.** Whoever holds a blind bundle can send it to
  the forecaster privately, look at the numbers, and only then make the recorded run. The
  ledger, the commitment and the published head do not show this. Only the provider's own
  request records could, and this registration has no access to them. The key holder handing
  over each task's bundle only when its order is recorded narrows the window; it does not
  close it.
- **T1 to T4's key was public before any forecast.** Their four pairs show a direction at most.
- **The pinned model can change under its name.** A reported identifier that differs from the
  frozen one makes the forecast unusable. A provider serving a different model under the same
  identifier cannot be detected from here.
- **Raw responses can be fabricated.** Re-deriving the numbers from the raw response stops a
  coordinator from recording numbers the response does not contain. It does not stop one from
  writing the raw response itself: only the provider's own request records say what the model
  returned, and this registration has no access to them. The same holds for the control.
- **Three transport numbers are provisional.** The 32,000-token cap, the 300 s idle time-out and
  the 1,800 s total time-out have no usage evidence behind them: the transport check before the
  freeze asks only for the word "ok". They are frozen as they stand. A forecast that reaches
  the cap is unusable (`max_tokens`); one cut off by a time-out is handled by the catch rule.
- **The papers were read in part,** as stated above.

## Freezing, and what cannot change after

1. Joshua approves in his own words. The pull request that freezes records them in
   `docs/rulings.md`, per AGENTS.md.
2. **Before the freeze,** the coordinator runs `elicit.py transport-check` once with its own
   scoped key: one fixed, non-seeded request whose output (reported model, stop reason, stream
   status, usage) is pasted into the freezing pull request. Nothing is written to a ledger.
3. **The freeze is two commits in one pull request**, merged with a merge commit, never
   squashed, so the first stays reachable on `main`:
   - **commit A, the freeze commit,** renames this file to `REGISTRATION.md`, fills every value
     in `tasks.json` (including its `status` text and the spend limit), adds every file in
     "Frozen files", and adds `REGISTRATION.sha256` listing the SHA-256 of each;
   - **commit B** writes the instrument run's ledger with `elicit.py register --run
     instrument --freeze-commit <A>`. Its first entry is `registration`: commit A's full id,
     the contents of `REGISTRATION.sha256` and the pinned dependency hashes.
   A commit cannot name itself, which is why the registration is a second commit. The counted
   run registers the same way in its own ledger before its first admission.
4. A test (`tests/calibration_registration/test_frozen.py`) recomputes every hash and fails if a frozen file differs from `REGISTRATION.sha256`, or if
   `REGISTRATION.sha256` differs from the newest run's latest `registration` entry, or if a
   pinned dependency has changed. A quiet edit then fails CI, and editing the hash file to
   match fails against the ledger.
5. `elicit.py` refuses to send a request if any frozen file's or pinned dependency's hash
   differs from the ledger's.
6. **The test starts at the first `calibration_send` entry for a counted task.** That is what
   "the first counted forecast" means everywhere in this document: the first request sent,
   whether or not it was answered. From then
   on, any change to a frozen file is a new registration with new tasks, not an edit. Additions
   are `RESULTS.md`, ledger snapshots, and deviations recorded in `RESULTS.md`.
7. **Between the instrument run and the first counted send** the protocol may be amended once
   (decision 9), and only to repair a defect in the instrument: a parser, format or interface
   fault found on T1 to T4. The amendment is a dated section that Joshua approves, recording
   the defect, the exact change and the new hashes, with a new `registration` entry, before any
   counted bundle is exposed. Changing the prompt's wording or framing because it improved the
   four public rankings is not a repair and is not allowed. If a defect and a tuning change
   cannot be told apart in the record, there is no amendment.

## Amendment, 2026-12-28

This is the one amendment that "Freezing", item 7, allows. It repairs a parser fault found on T1
to T4, before any counted task is admitted or any counted bundle is exposed.

**Ruling, 2026-12-28.** Asked "Approve the one-time repair to how answers are read, for both
reviews and forecasts?", Joshua answered, in his words: "Approve the repair".

- **The defect.** In 8 of the instrument run's 12 control answers the model wrote an explanation
  before its verdict. The parser took only an answer that was one JSON object, so those verdicts
  were `unusable` and the control was unavailable on 3 of 4 pairs
  (`run/instrument/RESULTS.md`). None of the 12 forecasts had the fault. They are covered too
  because both answers go through the same function, and there is no second amendment.
- **The change.** If the whole trimmed answer is not one valid JSON object, its last line is read
  by the same rules. Text before that line is ignored, including any earlier JSON. A code fence,
  text after the object, text on the object's own line, and an object spread over several lines
  after other text all stay `unusable`. So do the stream, model and stop-reason checks.
- **What does not change.** The prompts, the pass mark, the catch rule, the tasks, the forecaster
  and every number a forecast gives. All 12 instrument forecasts read the same before and after.
- **Files changed,** with their new SHA-256; this file's own is in `REGISTRATION.sha256`:

  | File | SHA-256 |
  |---|---|
  | `score.py` (`_strict_object`) | `b1428e8ad36eced118dc5a79a3062e80703b528d82f773cf1dd5fb5c4c484a05` |
  | `schema/forecast-v1.json` (description only) | `d47f5508f6417af57e9b6f493f930c62c9fad87da8dfe32363b9a880025c1d52` |
  | `schema/review-v1.json` (description only) | `75edd27d1dce8192c7e020c162859258b0ff6e3eb69e9425acaf89deccf4b0ea` |

- **The new registration entry** is the first entry of the counted run's ledger,
  `run/counted/ledger.jsonl`, because `register` refuses a ledger that already holds sends. The
  drafting session wrote it and nothing else there: it names no task and exposes no bundle. Every
  later entry is the counted run's coordinator's.
- **The instrument run stands as scored.** Its ledger is registered to the first version of these
  files, so `score.py` scores it only from a checkout of commit
  `6353e1b50ae9ad107d3842fc64d6ddbe02b9b607`. No instrument verdict is re-scored.

## Pre-freeze changes (F13)

**Ruling, 2026-11-24.** The freeze decision package (pull request #60, `FREEZE-PACKAGE.md`)
asked Joshua to authorise one pull request with items P1 to P8, drawn from Codex's and
Gemini's advisory reviews of the package. He answered, in his words: "Approve F13". This
approves F13 only. The package's other decisions (F1 to F12) and the freeze were still open then.

What was changed, before any hash is computed:

| Item | Change |
|---|---|
| P1 | `elicit.py` streams each request with `max_tokens` 32,000, an idle time-out of 300 s and a total of 1,800 s; keeps the raw stream bytes; records HTTP error codes, request ids and bodies; makes no automatic retry. `score.py` replays complete and interrupted streams (see "Elicitation" and the catch rule). `transport-check` sends one non-seeded request and writes nothing |
| P2 | One ledger per run (see "Ledger") |
| P3 | The two-commit freeze (see "Freezing") |
| P4 | `test_frozen.py` refuses placeholders in a fixture, and requires the real `tasks.json` to load once frozen |
| P5 | `refuse` and `close-admission`, and the spare and fallback order enforced (see "Where the 8 come from") |
| P6 | `minexp/ledger.py` pinned by hash in every registration (see "Scorer"); `build_bundle.py surface-cues` reports comment and docstring lines changed and, with `--author`, who wrote each seed |
| P7 | `tasks.json`'s `status` text is replaced in the freeze commit; `test_frozen.py` checks it once frozen |
| P8 | `tasks.json` holds the spend limit; `count-tokens` reports one filled prompt's input tokens and writes nothing; the scorer reports tokens used |

## Decisions

**Ruling, 2026-11-21.** Codex (a comment on PR #26 at `0db6a81`) and Gemini (a review Joshua
pasted into this session) each reviewed decisions 1 to 12 and the draft. Claude then set out
where the three agreed and disagreed. Joshua ruled, in his words: "go with the consensus, side
with Codex on the disagreements". Both reviews are advisory; the ruling is his.

What that settles:

| # | Decision | As ruled | Basis |
|---|---|---|---|
| 1 | How many forecasters decide the verdict; which model and effort | One forecaster, the model the pilot's workers will run (`claude-opus-5-5` if that is still the pilot's choice at the freeze), effort named at the freeze; any other forecaster is description only | Consensus |
| 2 | The harness | One fresh, tool-free request per candidate, the bundle as the whole input; a send is retried only after a recorded no-response, within the send limit | Consensus |
| 3 | How many counted tasks | Exactly 8. The admission criteria and the order of up to 2 spares are frozen before any task is checked; all 8 places are settled before the first counted send | Consensus |
| 4 | Ties, missing, refused and malformed forecasts | All count as not right; nothing voids the run. Pairs lost to transport failures are reported separately | Consensus |
| 5 | Whether T1 to T4 count toward the 8 | No; they are the instrument run. It may start after the freeze while T4 is open, kept out of the active T4 worker's context | Consensus |
| 6 | Where the counted tasks come from | Private or post-training fixes, independent parents, at least 4 not from First Passage, built by Codex and checked by Claude in private. If fewer than 8 are admitted by a frozen admission cutoff, public-history tasks from a frozen fallback order fill the rest, each with its exposure risk recorded at the freeze | Consensus (both reviewers chose this over Claude's first recommendation) |
| 7 | Which ledger | A new calibration ledger, one writer | Consensus |
| 8 | The prompt's framing | Find problems first, then estimate; an empty problem list is allowed | Consensus |
| 9 | One amendment after the instrument run | Yes, once, only to repair an instrument defect, recorded with the defect, change and new hashes before any counted bundle is exposed; never wording chosen because it improved the four public rankings | Codex, on a disagreement with Gemini |
| 10 | Deadline, and whether a fail is final | A calendar run deadline set at the freeze. No counted send by then: the question returns to Joshua. Started and unfinished: all 8 places scored by the deadline procedure. A fail stands unless Joshua reopens it | Consensus |
| 11 | Whether the parent's existing tests are shown | Yes, the whole parent tree; only the pack's new tests and follow-up cases are held back; the full request must fit for all three candidates at admission | Consensus |
| 12 | What a pass may claim, and the review-only control | Cap the claim; run the control as description only, switched on or off at the freeze (off if it would delay or displace the counted tasks); a pair without two usable control verdicts is reported as "control unavailable" | Consensus, with Codex's condition |
| 13 | Whether a fail also cuts Consolidation | No. A fail cuts Prediction and Interoception, kept as internal checks; Consolidation stays experimental whether goal 2 passes or fails, judged on its candidate beliefs | Joshua's separate ruling, option (b) |

**Where the reviewers disagreed, and how Codex's side was applied:**

- **Decision 9:** the amendment repairs defects only (above).
- **The luck rate:** 3.5% holds only for independent orderings; corrected under "Outcome to
  action", with an admission check for shared surface cues.
- **What goal 5 can settle:** it informs the value of forecasts and cannot settle it or reverse
  a fail; corrected under "Outcome to action".
- **Decision 3's power example:** 9 of 10 has less power than 7 of 8, not more; corrected.

**Findings the reviewers raised on the draft, applied in this revision:** the scored values are
re-derived from the hashed raw response (Codex's security review); one batch reveal instead of
one per task; admission after the freeze, with spares from a frozen order; a model identifier
other than the frozen one makes a forecast unusable; no code fence in the prompt and "new tests"
in the plural; exact rendering of parent files, with the filled prompt hashed; a deadline
procedure for an unfinished run; the input-only observer updated only between tasks; Joshua's
review of each plausible-wrong candidate at admission (all from Gemini or Codex).

### Decision 13: ruled

Raised by Gemini. **If the test fails, is Consolidation cut too?** The spec
(`docs/spec/Prefrontal.md`) defines Calibration as Prediction, Interoception and Consolidation.
Goal 2's fail rule said "Calibration is cut from the flagship", while the test measures forecasts
only.

The options were: (a) a fail cuts all of Calibration; (b) a fail cuts Prediction and
Interoception, and Consolidation is judged on its own evidence; (c) decide after the result.
Claude recommended (b), and so did Gemini.

**Ruling, 2026-11-21.** Joshua, in this session, in his words: "I choose D13(b). For Goal 2, the cut in seq 30 applies to Prediction and Interoception. If fewer than 7 of 8 informative pairs go the right way, both are cut from the flagship and kept as internal checks. Consolidation remains experimental whether Goal 2 passes or fails. I’ll decide whether it earns a place in the flagship on evidence from the candidate beliefs it produces."

So the kill criterion cuts Prediction and Interoception only. Goal 2's fail rule in
`docs/goals.md` and the Calibration row of `docs/spec/Prefrontal.md` are updated in the same
pull request to say so.

## Checks behind the draft

Run on this branch, whose code under `experiments/min-experiment/` is `origin/main` at
`557b77b`. They cover the claims about the code and the repository, not the design.

- Read `interoception.py`, `prediction.py`, `outcomes.py`, `experiment.py`, `ledger.py` and
  `__main__.py` in full. Line numbers in the audit were taken with `grep -n` at `557b77b`.
- Ran `audit/repro_pairing.py` and `audit/repro_recording.py`; output quoted in the audit.
- `git ls-files experiments/min-experiment/pack | grep -E 'labels|seeded'`: 16 files, the four
  `labels.json` and twelve role-named patches.
- Counted ledger entries by kind: 68 entries, none `seeded_forecast` or `seeded_key`.
- Computed the binomial figures with `math.comb`.
- Not checked: the contents of the patches against their labels (the labels were not re-run);
  whether the Gate Canary repository is still readable; the papers beyond the parts named.
- The steering for the audit and the kill criterion (an adversarial audit with `file:line`
  citations; an explicit kill criterion) reached this session as Joshua's words relayed by the
  coordinator session. It is recorded here as relayed, not as a ruling.
- The ruling on the decisions was given by Joshua in this session, in the words quoted under
  "Decisions". The reviews it refers to are Codex's comment on PR #26 at `0db6a81` and Gemini's
  review, which Joshua pasted into this session; both are advisory.
- Codex's power figures were recomputed with `math.comb`: at 80% per-pair accuracy, 7 of 8
  passes 50.3% of the time, 9 of 10 passes 37.6%, 8 of 10 passes 67.8%.
