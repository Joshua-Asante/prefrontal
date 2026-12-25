# Advance checks: registration of the ten-bug trial

**Status:** registered by the merge of the pull request that adds this file. Joshua approved the
trial on 2026-12-16 ([goals.md](../../docs/goals.md), goal 8). Nothing in sections 2 to 6 changes
after screening starts. The main run is not authorized and its rules are not frozen.

## 1. What it decides

The main question, for later: do checks written from a bug report before any fix exists catch
wrong fixes that an ordinary agent review misses?

The trial asks only whether that question can be tested properly: enough suitable bugs, isolated
sessions, usable verdicts, fair labels and a known cost. Ten bugs say nothing about whether
advance checks work, and the report will not claim they do.

## 2. Material and selection

- **Project:** `tobymao/sqlglot` (MIT), in an offline private copy. Nothing is sent to it.
- **Pool:** pull requests merged by 2026-12-15 with "fix" in the title and a linked issue, where
  the issue was opened on or after 2026-08-01. Both model families' documented cut-offs are
  earlier: OpenAI lists 2026-05-18 for `gpt-6.3-astra`, Anthropic lists June 2026 for Claude
  Opus 5.5 and Fable 5.2 (read 2026-12-16).
- **Order:** ascending SHA-256 of `advance-checks-trial-1:<pull request number>`.
- **Screen the first 30.** One qualifies if all of these hold:
  1. it corrects wrong behaviour, and is not a feature, speed change or refactor;
  2. the issue's original text states or clearly implies the right behaviour;
  3. the failure reproduces on the fix's parent commit, and the real fix removes it;
  4. the real fix adds or changes a test that fails on the parent and passes on the fix;
  5. no earlier qualifying candidate concerns the same dialect and SQL construct, or has a real
     fix that changes the same function.
- **The first 10 that qualify are used.** Every exclusion is listed with its reason. Trial bugs
  are never reused.

## 3. Sessions

Each is a fresh session that gets only the files named here.

| Session | Model | Gets | Produces |
| --- | --- | --- | --- |
| Check writer | `gpt-6.3-astra` | Report, unfixed code | Runnable checks, frozen by hash before the fix starts |
| Fixer | Claude Opus 5.5 | Report, unfixed code | One attempt and a summary |
| Review 1 and Review 2 | `gpt-6.3-astra` | Report, unfixed code, the fix and its summary, existing test results | Accept or reject, with the blocking behaviour |
| Examiner | Claude Fable 5.2 | Report, unfixed code, the fix | Its own edge-case tests and a first label, locked by hash |

- "Report" is the issue's title and original text, without later edits, comments or links.
- "Unfixed code" is a snapshot of the parent commit with no Git history.
- **Equal effort:** the check writer and each reviewer get the same reasoning effort, the same
  tools and a limit of 15 minutes. Both reviews use the identical prompt.
- No session has web access. Code under test runs without a network.
- Prompts and scripts are committed, with their hashes, before the first session starts.
- Reviews, checks and the examiner run only on fixes that pass the project's existing tests.
  Failed attempts are logged and counted.

## 4. Labels

1. The examiner labels first, without seeing the reviews, the checks' results or the real fix.
2. Then the real fix's tests, and every complaint from the reviews and checks with its source
   removed, are tested by running them.
3. **Wrong:** a runnable example contradicts the report or the dialect's documentation, or breaks
   behaviour that worked before. **Good:** the reported failure is gone and no such example was
   found. **Unknown:** anything else. Labels that change after step 1 are reported.
4. A complaint is credited only when it describes the defect that was demonstrated.
5. A crash, a timeout, an empty set of checks or an unclear answer is a missing verdict. It is
   never counted as an acceptance.

## 5. Continue only if all five hold

| Check | Holds if |
| --- | --- |
| Enough bugs | At least 17 of the 30 qualify |
| Isolation | A read of every transcript finds no session that saw anything section 3 does not give it. The reviews and the examiner are given the fix, and the reviews its summary. Labels, the real fix, the checks and any review are given to no session |
| Usable verdicts | At least 7 of the 10 attempts pass the existing tests and so are reviewed, checked and labelled, and every review and set of checks on them gives a clear accept or reject |
| Labelling | At most 1 fix is unknown |
| Cost | The projection below fits what is left of the limit in section 6 |

**Cost projection.** The reference workload is 150 attempts, of which 100 pass the existing tests:

`150 × (mean cost of one check writer + one fixer) + 100 × (mean cost of Review 1 + Review 2 + examiner + any session used for labelling)`

Each mean is the trial's own, at list prices, over the sessions of that kind that ran, failures
included. The workload only fixes this calculation. It does not authorize a main run or set its size.

If one fails, the trial stops and is reported as it stands. If only the cost check fails, the
figure goes to Joshua, who may set a different limit for the main run. Nothing continues without
his approval.

## 6. Limits

- **Spending:** $100 for the whole experiment, Joshua's figure of 2026-12-16. Usage is counted at
  the providers' list prices even where a subscription covers it. No session starts once the
  count reaches $90.
- **Deadline:** 2026-12-30. **Joshua's time:** at most 1 hour, timed.
- **Stop** at any of these limits and report.

## 7. Already fixed for a later main run

- Checks and Review 2 are judged by the same rules, good fixes wrongly rejected included.
- If labels or verdicts still unknown could change the action, the result is inconclusive.
- Stopping means the checks have not earned more work, not that review is good enough.
- Checks must beat Review 2 by at least 3 catches.

## 8. Earlier variants of this question

They count towards K under [The Order v7](../../docs/methods/the-order-v7-2026-12-13.md).

1. [Gate Canary](../gate-canary/RESULTS.md): Codex's review flagged 4 of 4 planted wrong fixes.
2. A 2026-12-15 draft in which Joshua would have judged 60 fixes. Codex returned DO NOT RUN. Never run.
3. A 2026-12-16 draft of the main run. Codex returned CHANGE FIRST. Never run; this trial comes first.
