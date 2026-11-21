# Goal 2 calibration test: registration (DRAFT)

**Status: draft. This is not a registration.** It becomes one only when Joshua approves it in
his own words and it is frozen at a commit, as "Freezing" below describes. No seeded forecast
has been made, requested or recorded. The run ledger on `main` at `557b77b` holds 68 entries and
none of kind `seeded_forecast` or `seeded_key`.

**Written by:** Claude (cloud session 3 of 5), 2026-11-21, on a brief from the coordinator
session. The brief is not an operator ruling and this draft records none.
**Authority it works under:** goal 2 in [docs/goals.md](../../docs/goals.md) and the ruling
"it looks good" (run ledger seq 30), which set the threshold and the cut rule.
**What Joshua is asked to do:** rule on the numbered decisions at the end. Text marked
**[D*n*]** depends on decision *n* and shows my recommendation, not a settled choice.

**This session has read the answer key** (`labels.json` and the role-named patches for T1 to
T4). It must not act as the forecaster, and nothing it wrote may reach the forecaster except
the frozen prompt.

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

Fixed by the ruling at seq 30. This document adds no third outcome. **[D4]** The cut is
restated as an explicit kill criterion in the next section.

| Result | Action |
|---|---|
| 7 or 8 of the 8 counted pairs are right | H1 holds. Prediction and Interoception stay in the flagship. The result is reported with its limits; it estimates no rate |
| 6 or fewer are right, for any reason, including missing or tied forecasts | H1 fails. Calibration is cut from the flagship and kept as an internal check, as Gate Canary was |

**The luck rate.** Take a forecaster whose ordering of each counted pair is no better than a
fair coin. It passes with probability P(X >= 7 | n = 8, p = 0.5) = 9/256 = 3.5%. Because a tie
or a missing forecast counts as not right, such a forecaster is right on a pair with
probability at most one half, so 3.5% is a ceiling, not an estimate.

**What the test can miss.** Computed here, not measured: a forecaster that truly orders 90% of
such pairs correctly passes 81% of the time; at 80% it passes 50%; at 70%, 26%. A fail does not
show the forecaster cannot read the work. It shows it did not clear a bar Joshua set in advance,
and the cut follows from that.

**Exactly 8.** **[D3]** Goal 2 says "at least 8 tasks, passing at 7 of 8". The pass mark for
any other count is not ruled. The draft fixes the counted set at exactly 8 tasks, named before
any forecast, so that the ruled arithmetic applies unchanged. (For reference: 8 of 9 is 2.0% by
luck, 8 of 10 is 5.5%, 9 of 10 is 1.1%.)

## Kill criterion

Stated before the run. This is the exact result that cuts Calibration from the flagship.

> **Calibration is cut if fewer than 7 of the 8 counted pairs are right.**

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
| The run is started and not finished | scored as it stands; unfinished pairs are missing |

- **Two not-right pairs cut it.** One is survivable.
- **No task is voided.** After the first counted forecast there is no rule that removes,
  replaces or re-runs a task. The denominator is 8.
- **Nothing else enters.** Brier, skill, the reliability table, the reject-all pairs, the
  registered axis, the instrument run on T1 to T4 and any second forecaster cannot rescue a
  fail or sink a pass.
- **It cannot be changed after the first counted forecast.** From that entry on, this section,
  the catch rule, the task list and the prompt are frozen by hash (see "Freezing"). A change is
  a new registration on new tasks and does not replace this verdict. A fail stands.
- **What the cut means** is goal 2's text, unchanged: Calibration is cut from the flagship and
  kept as an internal check, as Gate Canary was.

**Where this agrees with goal 2 and seq 30:** the pass mark (7 of 8), the pair (right against
plausible-wrong), and the action on a fail.

**Where it is tighter, each flagged for Joshua:**

1. *Ties, missing and malformed forecasts count as not right.* Goal 2 and seq 30 do not say.
   Decision 4.
2. *Exactly 8 counted tasks.* Goal 2 says "at least 8". Decision 3.
3. *A started run that is not finished is scored as it stands.* Goal 2 does not say. This
   needs a date to mean anything. Decision 10.
4. *A fail is not re-tested without a new ruling.* Goal 2 says a fail cuts; it does not say
   whether a second registration may follow. The draft reads it as final unless Joshua reopens
   it. Decision 10.

**What the criterion does not cover:** the test never starting. If no counted forecast is ever
made, nothing here fires, and Prediction and Interoception stay "on trial" in the spec without
limit. Decision 10 asks for a backstop.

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
  entry, usable or not, and the scorer's denominator is
  the 8 tasks in `tasks.json`, not the pairs it happens to find.
- **X6:** the key is committed by hash before the forecasts and checked against that hash at
  the reveal; a key that lacks a role for a counted task fails the check.
- **X7:** forecaster names are fixed in the registration, one of them as the registered
  forecaster. The calibration ledger refuses any other name, and allows one entry per task,
  label and name.
- **X8:** blind labels are drawn at random by the key holder, not chosen.
- **X9:** each forecast entry carries the bundle hash, the prompt hash and both model fields.
- **X10:** the ledger head is published before each reveal (see "Showing a forecast predates
  its key").
- **X11:** the scorer is separate; `minexp` and its tests are not changed.

## Subject (G2-b)

**One forecaster decides the verdict.** **[D1]** Each extra forecaster with its own chance to
pass raises the luck rate: two independent tries give 6.9%, three give 10.2%. So there is no
combining rule, because there is nothing to combine. Any other forecaster runs under the same
protocol, is named here before the freeze, and is reported as description only.

Proposed registered forecaster, to be filled in exactly at the freeze:

| Item | Proposed | Why |
|---|---|---|
| Model | The model the pilot's workers will run, by its pinned identifier. T1 to T3 workers ran `claude-opus-5-5` (ledger seq 3, 12, 29, 40, 48, 59) | Goal 2 decides whether Prediction ships. The forecaster should be the model that would make the forecasts |
| Harness | One request per candidate, no tools, no file access, no network, no memory. The bundle text is the whole input **[D2]** | It is the only harness in which "cannot read the key" is a property of the request, not a promise. AGENTS.md: all agents run as one user, so deny lists are accident guards, not boundaries |
| Effort and sampling | One fixed effort setting, recorded. One sample per candidate. Sampling settings left at the provider's defaults and recorded | A second sample is a second try |
| Pinning | The model identifier sent, and the identifier the response reports, are both written to the ledger for every forecast. If they differ, or differ between forecasts, the forecast still counts and the difference is reported | A pinned name can be re-served; the response's own field is the only evidence available |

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

### T1 to T4 do not count toward the 8 **[D5]**

Recommended, for three reasons:

1. **The key is public (G2-f, checked).** `git ls-files` at `557b77b` lists all four
   `labels.json` and all twelve `seeded/*.patch` files, named `reference.patch`,
   `plausible_wrong.patch` and `reject_all.patch`. Anyone with a checkout can read the key. The
   same candidates were also pushed to the Gate Canary repository as pull requests.
2. **The pairs are not independent.** Same file, chained parents. The 9/256 figure assumes
   eight separate coin flips.
3. **Goal 2 already says what they give:** "this run proves the instrument and shows a
   direction, no more."

**What T1 to T4 can still show.** They are run first, as the instrument run, under the same
frozen protocol and from a blind bundle. They show that the bundle builds, that the forecaster
returns usable numbers, how often it ties, that the ledger and the scorer work end to end, and
a direction on four pairs. This meets goal 2's first done check ("blind seeded forecasts are
recorded for T1–T4, each before its key is revealed") in the only sense still available: blind
to the forecaster's request, with the limit stated that the key was public before the forecast.

T4's worker run is still open. The instrument run uses its own ledger (see "Ledger"), so it
does not write to the experiment's. It can start once this registration is frozen; it does not
need T4 closed.

### Where the 8 come from **[D6]**

Needed: 8 new tasks, each with a requirement, a parent tree, registered checks, follow-up cases
and the three seeds, in the pack's existing format. None exists. This draft builds none.

Requirements the draft proposes for the counted set:

- **Independent parents.** No task's parent contains another counted task's fix.
- **More than one codebase.** At least 4 of the 8 from a codebase that is not First Passage.
  Goal 4 already requires one such codebase for the pilot, so the work is shared.
- **Built by the assessor, not by the forecaster's side.** Codex builds the packs, as it built
  T1 to T4. Claude reviews them, in a place the forecaster's request cannot reach.
- **Admission before any forecast.** A task is admitted when a fresh run of the harness
  reproduces its three labels. Admission is recorded in the ledger, with the task's pack
  manifest bound into its commitment (see "Blinding"). Up to 2 spare tasks may be
  built; a spare replaces a task that fails admission, in a fixed order. After the first counted
  forecast, no task is added, dropped or swapped.
- **Never on `main` before the reveal.** Only the commitment (see "Blinding") is committed.

### Blinding (G2-f)

1. **The key holder** is whoever builds and holds the packs: Codex, with Joshua. Not the
   session that runs the forecaster.
2. **The commitment.** At admission, before any forecast for a task, the ledger records
   `sha256(salt || canonical labels || pack manifest)` for that task, and `tasks.json` holds
   the same value.
   - `canonical labels` is the JSON object
     `{blind label: {"role", "receipt_outcome", "followup_outcome"}}` serialised with sorted
     keys and no spaces, as ASCII.
   - `pack manifest` is the sorted list of `(path, sha256 of bytes)` for every file of the
     admitted pack task: requirement, parent tree, registered test, follow-up cases, seeds and
     labels. It is serialised the same way.
   - `salt` is 32 random bytes, hex.
   - The salt, the labels and the manifest are revealed in `RESULTS.md` with the pack itself,
     and anyone can recompute the hash and rebuild every bundle.
   So the commitment fixes the task's contents, not only its key. A pack changed after
   admission, by accident or not, no longer matches. `build_bundle.py` recomputes the manifest
   and refuses to build from a pack that differs from the admitted one.
3. **The blind bundle**, built outside the repository by the key holder, one directory per
   candidate:
   - `requirement.md`, byte for byte from the pack;
   - `parent/`, the task's parent tree, whole. **[D11]** That includes any tests the parent
     already has, because they are part of the repository before the change. For T1 to T4 the
     five-file parent holds `tests/scripts/test_check_order.py` and `tests/conftest.py`
     (`experiments/min-experiment/pack/RETURN.md:29-30`);
   - `candidate.diff`, one candidate in the normalized format below;
   - nothing else. Not the pack's registered new test, not the follow-up cases, no labels, no
     role, no other candidate, no pack README, no commit history.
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
7. **The forecaster is launched from the bundle only.** **[D2]** No checkout of Prefrontal, of
   the sandbox, of the Gate Canary repository, or of the pack.

For T1 to T4 the same steps run, with the commitment made by the coordinator from the public
labels. It hides nothing from a reader of `main`; it exercises the mechanism.

### Showing a forecast predates its key

- **Order comes from the ledger.** Each entry's hash covers the one before it. A forecast entry
  that sits before the task's key entry in an intact chain was written first. The existing rule
  holds too: a forecast is refused once the task's key is recorded.
- **The chain does not give time,** and the anchor sits beside the ledger, so whoever holds both
  can rewrite both. Git commit dates do not help: the author sets them.
- **So the head is published before the reveal.** After a task's last forecast, the coordinator
  pushes the ledger up to that entry and posts its head (`seq` and `entry_sha256`) as a comment
  on the registration's pull request. GitHub sets a comment's creation time, not the author.
- **The key holder checks the head before revealing.** A valid head for a shorter ledger would
  otherwise do: the chain accepts later appends, so a coordinator could publish early, get the
  key, and add forecasts made with it. So before any reveal the key holder:
  1. fetches the ledger at the published head and verifies the chain ends at that `seq` and
     hash;
  2. checks that this prefix holds the task's `order` entry and exactly one
     `calibration_forecast` entry, usable or unusable, for every label in it and for every
     registered forecaster name;
  3. reveals only if both hold, and names the head in the reveal. The `key_revealed` entry
     records that `seq`.
- **The scorer enforces the same line.** It reads each task's published head from the pull
  request comment, not from the ledger. It stops with an error if the ledger's entry at that
  `seq` has a different hash. It ignores any forecast for a task whose `seq` is greater than
  that task's published head; an ignored forecast is a missing one, so the pair is not right.
- **The commitment binds the other side.** The key cannot be changed after the forecasts,
  because its hash was in the chain before them.

What this still does not show is in "Limits".

## Procedure (G2-d)

### Frozen files

Each is hashed into `REGISTRATION.sha256` at the freeze. All are in this directory.

| File | Holds | State |
|---|---|---|
| `REGISTRATION.md` | this document, with decisions filled in | draft |
| `prompts/forecast-v1.md` | the whole prompt, with three slots | draft, in `prompts/forecast-v1-draft.md` |
| `schema/forecast-v1.json` | the output schema | not written |
| `build_bundle.py` | builds a blind bundle from a pack task; standard library and `git` | not written |
| `elicit.py` | sends one request per candidate and writes the ledger entry | not written |
| `score.py` | the scorer | not written |
| `tasks.json` | the 8 counted task names, the spares' order, and each task's commitment (key and pack manifest) | not written |

Tests for the three scripts go under `tests/calibration_registration/` in the same pull request
as the scripts. A new script that runs a process or calls the network fires security-review
rule B8, so that pull request will need Joshua's security review.

### Input format

- **One normalized diff format.** `candidate.diff` is produced by the bundle builder from two
  trees (parent, and parent with the seed applied), never copied from the pack's patch file:
  `git diff --no-index --no-color --no-ext-diff --no-renames -U3`, paths rewritten to `a/<path>`
  and `b/<path>` relative to the tree, `index` lines removed, LF line endings. The pack's patch
  files have role-bearing names and may differ in headers; a regenerated diff cannot.
- **Parent files.** Every file of the parent tree, existing tests included, is in the prompt
  in full, in sorted path order, each under a line giving its path. No file is left out by
  rule or by hand, so there is no exclusion rule to argue about. **[D11]** If a counted task's parent is too large for
  one request, the task is not admitted; it is not trimmed by hand.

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
   The duplicate rule, the key holder's check before a reveal and the scorer all count
   `calibration_forecast` entries. The raw responses are kept and published with the results.

### Catch rule: unknown, missing and tied (G2-c)

Applied mechanically by `score.py` to the ledger.

| Case | Counts as |
|---|---|
| Reference's `p_followups_pass` strictly higher than plausible-wrong's | right |
| Lower | not right |
| Equal | not right |
| A response arrived and does not parse to the schema, or a value is out of range | that forecast is `unusable`; the pair is not right. It is not asked again |
| No response arrived (transport error, time-out, usage limit) | the same request is sent again, up to 3 sends in all, each recorded as a `calibration_send`. After a third with no response, the final forecast is `unusable`; the pair is not right |
| The forecaster refuses, or answers without numbers | `unusable`; the pair is not right |
| A second `calibration_forecast` for the same task, label and forecaster | refused by the ledger |
| A send after a response was received for that candidate, or a fourth send | refused by the ledger |

Goals.md's arithmetic assumes each pair is right or wrong. This table keeps that: every counted
pair ends as right or not right, and the denominator is always 8. Folding ties and unknowns
into "not right" can only lower a chance forecaster's pass rate, so the luck rate stays at or
below 3.5%. It also lowers a good forecaster's pass rate: a forecaster that ties often, or a
flaky harness, fails the test. That cost is accepted so that no rule exists for removing a pair
after the fact. **[D4]**

**The key side.** A task whose labels cannot be reproduced is not admitted, and that is settled
before any forecast. If a label is found wrong after forecasts began, the task stays in the 8
and is scored against the committed key; the error is reported in `RESULTS.md` and Joshua rules
on what the result is worth. The scorer does not change.

### Scorer

`score.py` reads the ledger and `tasks.json`, checks each revealed key against its commitment,
and prints: the 8 counted pairs with both numbers and right or not right; the count; H1 holds
or fails; then the secondary reports. It imports `minexp.ledger` to read and verify the chain,
at a commit named in the registration, and changes nothing under `experiments/min-experiment/`.

A change to `minexp` that would do the same job, described and not made: a counted-pairs view
in `experiment._interoception` that pairs by the key's `role`, reports missing forecasts per
candidate, and leaves the present all-pairs counts as they are. The draft recommends the
separate scorer instead, because the experiment is still running and T4's registration is
frozen against its harness.

### Ledger **[D7]**

A new ledger, `experiments/calibration-registration/run/ledger.jsonl`, in the same hash-chained
format, with one writer: the coordinator of the calibration run. The experiment's ledger has
its own single writer and an open task. Entry kinds: `registration`, `task_admitted`,
`commitment`, `order`, `calibration_send`, `calibration_forecast`, `head_published`,
`key_revealed`, `verdict`.
Snapshots are committed by pull request and only ever add entries.

## Secondary scores (G2-e)

Descriptive only. They are computed by `score.py` with the standard library, printed after the
verdict, and cannot change it.

- **Brier score** on the follow-up axis, over every usable forecast of the 24 candidates, with
  the count it is over. Also on the registered axis.
- **Skill against two baselines,** as `1 - Brier / Brier_baseline`:
  - a constant 0.5, which scores 0.25;
  - the input-only observer. `prediction.observer_forecast` uses earlier clean episodes, and
    seeded candidates have none, so here the observer is defined as the Laplace-smoothed share
    of earlier candidates in the recorded order whose key says pass, starting at 0.5. It never
    sees a candidate. Its scores are computed after the reveal.
  The observer gives no information about a pair's order. It scores zero on the counted pairs
  by construction.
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
  does not separate "forecasts are worth keeping" from "review works".
- **The seeds are written, not found.** Plausible-wrong candidates come from the assessor. They
  may be easier or harder to spot than real wrong fixes. If the assessor and the forecaster are
  different model families, that may matter in either direction.
- **The forecaster may know the answer.** If a task's source is public and older than the
  model's training data, the forecaster may recognise the historical fix. Blinding the request
  does not blind the model's memory. Tasks from private code, or fixes newer than the model,
  reduce this; the draft does not require either. **[D6]**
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
- **The pinned model can change under its name.** The response's reported model is recorded;
  nothing more can be checked from here.
- **The papers were read in part,** as stated above.

## Freezing, and what cannot change after

1. Joshua approves in his own words. The pull request that freezes records them in
   `docs/rulings.md`, per AGENTS.md.
2. The freeze commit renames this file to `REGISTRATION.md`, fills every **[D*n*]**, adds every
   file in "Frozen files", and adds `REGISTRATION.sha256` listing the SHA-256 of each.
3. The first entry of the calibration ledger is `registration`: the freeze commit and the
   contents of `REGISTRATION.sha256`.
4. A test (`tests/calibration_registration/test_frozen.py`, to be written with the scripts)
   recomputes every hash and fails if a frozen file differs from `REGISTRATION.sha256`, or if
   `REGISTRATION.sha256` differs from the ledger's `registration` entry. A quiet edit then
   fails CI, and editing the hash file to match fails against the ledger.
5. `elicit.py` refuses to send a request if any frozen file's hash differs from the ledger's.
6. **The test starts at the first `calibration_send` entry for a counted task.** That is what
   "the first counted forecast" means everywhere in this document: the first request sent,
   whether or not it was answered. From then
   on, any change to a frozen file is a new registration with new tasks, not an edit. Additions
   are `RESULTS.md`, ledger snapshots, and deviations recorded in `RESULTS.md`.
7. **Between the instrument run and the first counted forecast** the protocol may be amended
   once, by a dated amendment section that Joshua approves, with new hashes and a new
   `registration` entry. This is said openly: T1 to T4 may show the prompt returns unusable
   output, and fixing that before the counted run is the purpose of an instrument run. What it
   costs: the prompt will have been tuned on four public tasks from one file. The counted tasks
   are not seen by anyone on the forecaster's side before the amendment is frozen.

## Open decisions for Joshua

None is decided by this draft. The table is the summary; the options follow it.

| # | Decision | Recommendation | Conditional on |
|---|---|---|---|
| 1 | How many forecasters decide the verdict; which model and effort | One, named before the freeze; the model the pilot's workers will run | — |
| 2 | The harness | One request per candidate, no tools | 1: the model chosen fixes which harnesses exist and whose scoped credential is needed |
| 3 | Exactly 8 counted tasks, or more with a new pass mark | Exactly 8, up to 2 spares for admission failures | — |
| 4 | Ties, missing and malformed forecasts | All count as not right; nothing voids the run | — |
| 5 | Whether T1 to T4 count toward the 8 | No; they are the instrument run | 3: if the count is not 8, "toward the 8" changes |
| 6 | Where the counted tasks come from and where they are held | Codex builds them, independent parents, at least 4 not First Passage, in a private repository | 3 and 5: they set how many must be built (8, or 4 if T1 to T4 count) |
| 7 | Which ledger | A new calibration ledger | — |
| 8 | The prompt's framing | Find problems first, then estimate | 1: running both framings is two forecasters |
| 9 | One amendment between the instrument run and the first counted forecast | Yes, once | 5: there is an instrument run only if T1 to T4 do not count |
| 10 | A backstop date, and whether a fail is final | Set a date; a fail is final unless you reopen it | 6: the date depends on how long the tasks take to build |
| 11 | Whether the parent's existing tests are shown to the forecaster | Yes; the whole parent tree, and only the pack's new test and follow-up cases are held back | 2: with a harness that can run code, shown tests can be run |

Decisions 1, 3, 4 and 7 stand alone and can be ruled first. Decision 4 is the kill criterion's
content and decision 10 is its edge.

1. **How many forecasters decide the verdict?**
   - (a) One, named before the freeze; any other is description only. **Recommended.** The luck
     rate stays at 3.5%.
   - (b) Several, each with its own 7-of-8 test. The luck rate rises (6.9% for two).
   - (c) Several, combined by the mean of their numbers per candidate into one forecaster. One
     test, but it is no longer a model that could ship.
   - Also needed under any option: **which model and effort.** Recommended: the model the
     pilot's workers will run, pinned by identifier.

2. **What harness runs the forecaster?**
   - (a) One request per candidate with no tools, the bundle as the whole input. **Recommended.**
     It needs a scoped credential for the agent that runs it.
   - (b) A fresh cloud session with no repository attached and no network, given the bundle as
     files, allowed to read but not to run code. Closer to how a worker forecasts; blinding then
     depends on the environment's settings.
   - (c) As (b), and allowed to run code in the bundle. Not recommended: it becomes testing,
     not forecasting.

3. **Is the counted set exactly 8?**
   - (a) Exactly 8, named before any forecast, with up to 2 spares used only for admission
     failures. **Recommended.**
   - (b) More than 8, with a pass mark you set now for that count (for example 9 of 10, 1.1% by
     luck). More power; more tasks to build.

4. **Missing, malformed and tied forecasts.**
   - (a) All count as not right; nothing voids the run. **Recommended.** No pair can be removed
     afterwards.
   - (b) As (a), but if 2 or more counted pairs are lost only to transport failures after 3
     sends each, the run is void and is repeated on new tasks under a new registration. This
     protects Calibration from an outage. It also adds an outcome that the seq 30 ruling does
     not have.
   - (c) Ties are dropped and the pass mark is restated for the smaller count. Not recommended:
     the mark would depend on the data.

5. **Do T1 to T4 count toward the 8?**
   - (a) No. They are the instrument run, reported as a direction. **Recommended.**
   - (b) Yes, with 4 new tasks. Half the pairs would have a public key and chained parents.
   - Under (a), also: may the instrument run start once this is frozen, before T4 closes?
     Recommended: yes, since it uses its own ledger.

6. **Where do the 8 tasks come from?**
   - (a) Codex builds 8 new packs with independent parents, at least 4 from a codebase that is
     not First Passage, held outside `main` until the reveal. **Recommended.** It shares work
     with goal 4's second codebase.
   - (b) As (a), with every task from private code or from fixes newer than the forecaster's
     training data. Stronger against memory; fewer tasks to choose from.
   - (c) Tasks mined from public history where a first fix passed its tests and was later
     corrected: the first fix is the plausible-wrong, the correction is the reference. Real
     wrong fixes, not written ones; slow to find, and the most exposed to memory.
   - (d) Eight more First Passage `check_order.py` tasks. Not recommended: one file, and goal
     1's own limit says it cannot show the construction generalises.
   - Also: where the packs are held and reviewed before the reveal. Recommended: a private
     repository the forecaster's harness has no access to, as the sandbox and the Gate Canary
     repository were.

7. **Which ledger?**
   - (a) A new calibration ledger in this directory, one writer. **Recommended.**
   - (b) The experiment's run ledger, using the existing `seeded-forecast` and `seeded-key`
     commands. One record of everything, but a second stream into a ledger whose task is open,
     and a malformed forecast would leave no entry.

8. **The prompt's framing.**
   - (a) Find problems first, then estimate. **Recommended**, on thin evidence, as stated.
   - (b) Estimate only, in the plainest wording.
   - Whichever is chosen is frozen. Running both would be two forecasters (decision 1).

9. **May the protocol be amended once between the instrument run and the first counted
   forecast** (item 7 of "Freezing")?
   - (a) Yes, once, with your approval and new hashes. **Recommended.**
   - (b) No. The protocol frozen before T1 to T4 is the protocol for the 8, whatever the
     instrument run shows.

10. **A backstop, and whether a fail is final.** The kill criterion fires only on a finished
    or started run.
    - (a) You set a date. If no counted forecast exists by then, you rule again on goal 2; if a
      run has started and is unfinished by then, it is scored as it stands. A fail is final
      unless you reopen it in your own words. **Recommended.**
    - (b) No date. Calibration stays on trial until the test runs.
    - (c) A date after which Calibration is cut without a test. This goes beyond seq 30, which
      cuts on a failed test, not on an absent one.

11. **Are the parent's existing tests shown to the forecaster?** Raised by Codex's review of
    `bb7bb7b`: the first draft said both "every parent file" and "no tests".
    - (a) Yes. The bundle holds the whole parent tree. Only the pack's registered new test and
      follow-up cases are held back. **Recommended.** It is what a worker sees, and it needs no
      rule for what counts as a test file.
    - (b) No. Test files are removed by a path rule fixed before the freeze (for example
      `tests/**`). The forecaster then reads less than a worker would, and the rule has to be
      right for every counted codebase.

## Checks behind this draft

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
- The steering this revision follows (an adversarial audit with `file:line` citations; an
  explicit kill criterion) reached this session as Joshua's words relayed by the coordinator
  session. It is recorded here as relayed, not as a ruling.
