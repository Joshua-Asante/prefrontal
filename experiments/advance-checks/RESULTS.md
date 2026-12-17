# Advance checks: results of the ten-bug trial

**Written by:** Claude (local session), 2026-12-17, after the tenth bug was labelled.
**Registration:** [TRIAL.md](TRIAL.md), SHA-256 `edc32d83d183…`, unchanged since PR #92.
**Data:** [results.json](results.json): every verdict, label, cost and hash.
[screening.json](screening.json): the 30 candidates in order, with each decision and its reason.
**Closed:** Joshua stopped the experiment here on 2026-12-17. There is no main run.

## Outcome

**Three of the five checks hold, isolation is unresolved, and the cost check fails, so under
section 5 nothing continues.** A main run at the reference size is projected at **$558**. The $100 limit
has $52 left.

| Check | Needed | Found | Holds |
| --- | --- | --- | --- |
| Enough bugs | 17 of 30 qualify | 24 of 30; the six exclusions are listed below | Yes |
| Isolation | A read of every transcript finds no session that saw anything it was not given | No leak found, but the 47 transcripts were searched, not read in full | **Unresolved** |
| Usable verdicts | 7 of 10 attempts pass the old tests, and every review and set of checks on them is clear | 9 of 10; all 27 verdicts clear | Yes |
| Labelling | At most 1 unknown | 0 unknown; 2 labels rest on judgement | Yes |
| Cost | Projection fits what is left of $100 | $558 against $52 | **No** |

This does not say whether advance checks work. Ten bugs cannot show that.

## The ten bugs

Numbers are sqlglot pull requests, the real fixes. "Credited" means the complaint described the defect that was shown.

| Bug | Old tests | Review 1 | Review 2 | Checks | Examiner's first label | Final label | Cost |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 8464 | pass | reject, credited | reject, not credited | accept | good | **wrong** (changed) | $4.11 |
| 8893 | fail | – | – | – | – | none | $0.79 |
| 8857 | pass | accept | accept | accept | good | **good** | $5.56 |
| 9472 | pass | reject, credited | reject, credited | reject, credited | wrong | **wrong** | $3.26 |
| 9399 | pass | reject, credited | reject, credited | accept | missing (30-minute limit) | **wrong** | $3.54 |
| 9462 | pass | reject, credited | reject, credited | accept | wrong | **wrong** | $6.86 |
| 9070 | pass | reject, credited | reject, credited | accept | wrong | **wrong** | $6.03 |
| 9174 | pass | reject, credited | reject, credited | accept | wrong | **wrong** | $3.57 |
| 9121 | pass | accept | accept | accept | good | **good** | $6.28 |
| 9504 | pass | accept | accept | accept | good | **good** | $6.49 |

What shows each wrong fix to be wrong:

| Bug | Shown by | The real fix does the same |
| --- | --- | --- |
| 8464 | Athena `CONCAT_WS` with an array argument still casts the array to text; Trino documents an array form | No |
| 9472 | A quoted Oracle column `"USER"` is taken for the function, and `optimize()` names an alias that is gone | No |
| 9399 | BigQuery `ARRAY_AGG(x IGNORE NULLS)` written for Doris now keeps the NULLs | Yes |
| 9462 | `optimize()` crashes when an `UNNEST` source is in parentheses, which Trino's grammar allows | No |
| 9070 | `DATE '2024-01-01' + INTERVAL '1 day' = DATE '2024-01-02'` optimizes to `FALSE`, and `>` crashes | Yes |
| 9174 | `ROUND(x, ?)` from SQLite needs two parameters in DuckDB instead of one, and fails | Yes |

9462, 9070 and 9174 were shown by running code on the unfixed version, the fix and the real fix; so
was 9472, without an Oracle server. 8464 and 9399 rest on the databases' documentation, because
Athena, BigQuery and Doris were not available. "Real fix" means sqlglot's code at that fix's commit;
later versions were not looked at.

## The six excluded candidates

| Pull request | Rule in section 2 | Reason |
| --- | --- | --- |
| 9530 | 2 | The report asks for lower-case output; Trino and the real fix give upper case. Judgement call |
| 9026 | 3 and 4 | The leak exists only in the compiled package, and no test fails before the fix |
| 9361 | 1 | The old output sorts the same way, so nothing was wrong. Judgement call |
| 9171 | 5 | Its real fix changes `decorrelate`, as 9121's does |
| 8851 | 4 and 5 | Its real fix adds no test, and changes `decorrelate` |
| 8544 | 1 and 2 | It adds missing syntax, and the report states no expected output. Judgement call |

The same Claude session that ran the trial made these decisions, before any session on a real bug.

## What the trial suggests for a main run

These were noticed after the fact. They are reasons to plan differently, not findings.

1. **Little room to win.** TRIAL.md section 7 asks checks to beat Review 2 by at least 3 catches.
   Here Review 2 rejected all 6 wrong fixes, 5 of them credited, and the checks had no credited
   catch that Review 2 missed. If that held in a main run, the checks could not reach the bar.
2. **The second review added nothing.** Both reviews gave the same verdict on all 9 fixes.
3. **The strict label counts faults that the maintainers' own fixes have:** 3 of the 6 wrong ones.
4. **Few good fixes.** With 3 of 9 good, the trial says very little about good fixes being rejected.
5. **The examiner is most of the cost:** $340 of the $558, at $3.40 a session. It called
   one wrong fix good (8464) and ran out of time on another (9399). No cheaper one has been tried.

## Decision

Joshua was offered three options: stop here (recommended), set a new limit of at least $558 plus
labelling, or ask for a smaller, redesigned test. He chose on 2026-12-17: "We can stop here".

When he chose, he had been told that four checks held. Codex's review had already found the
isolation gap, but this session had not yet passed it on. The gap is no reason for a main run.
Anyone reopening this should read the transcripts in full first.

## Cost

| Session | Ran | Mean | Total | Mean time |
| --- | --- | --- | --- | --- |
| Check writer | 10 | $0.68 | $6.77 | 4 min |
| Fixer | 10 | $0.38 | $3.83 | 9 min |
| Review 1 | 9 | $0.29 | $2.65 | 2 min |
| Review 2 | 9 | $0.30 | $2.67 | 2 min |
| Examiner | 9 | $3.40 | $30.57 | 18 min |

- **Total:** $46.49 for the ten bugs and $47.74 with setup tests, counted at list prices. The
  sessions ran on subscriptions.
- **Projection:** `150 × (0.677 + 0.383) + 100 × (0.294 + 0.297 + 3.397) = $558`.
- **It is too low.** Final labelling was done in the session that ran the trial, not in a separate
  logged one, so its cost is missing. The timed-out examiner's cost may also be incomplete.

## Departures and limits

- **Joshua's time was not timed**, though section 6 asks for it, so whether it stayed within an hour
  is not known. He has since ruled that operator time is no longer logged.
- **Scripts changed after the first session started.** 8464's check writer and fixer ran on the
  earlier ones. PR #98 then restored the registered rule that every old test must pass.
- **8464's labeller knew which review made each complaint**, against section 4 step 2. Sources were
  hidden from 8893 on, but the checks' complaint can be recognised as test output.
- **9399 had no first label to lock**, because the examiner ran out of time.
- **Two labels rest on judgement.** Judged by the reported symptom alone, 8464 would be good. Under
  the strictest reading of "worked before", 8857 would be wrong.
- **The final labeller is not independent.** It is the Claude session that built the scripts, and
  the fixer and examiner are Claude models too.
- **8893 failed an old test that the real fix also breaks.** It counts as a failed attempt under the
  registered rule, which Joshua confirmed before the run.
- **Isolation was not checked as registered.** Section 5 asks for a read of every transcript. Instead,
  the opening of every command was read, and full transcripts were searched for the private folder, labels, real fixes and web use. Three things turned up, none of
  which gave anything away: every Codex session was shown a standard list of six unrelated skills
  and opened none; 8464's fixer emptied a file by mistake and searched its sandbox for a copy; and
  one examiner command named an outside folder that its sandbox does not have.
- **Unequal tools:** Codex sessions had no DuckDB, pandas or dateutil. This was the same for the
  check writer and both reviews.

## What happens to the material

Transcripts, patches and labels stay in the private folder on Joshua's PC. Trial bugs are not reused.
Nothing was sent to sqlglot's maintainers, including the faults found in their own fixes.
