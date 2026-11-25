# Failure modes: symptom to step

Sixteen ways agentic work goes wrong, what each looks like from the outside, and which step of the loop prevents it. Used by the `audit` mode to name the risk a skipped step created; also usable on its own as a review checklist for any agent transcript. Adapted from `Sahir619/fable-method@88b5cf3`.

| # | Failure mode | Symptom | Prevented by |
|---|---|---|---|
| 1 | **Unprompted fixing** | User asked "why?"; agent edited files | Step 0: question shape delivers findings, changes nothing |
| 2 | **Wrong-deliverable guess** | Agent built interpretation A; user meant B | Step 0: ambiguous-scope test, one pointed question with a recommended interpretation |
| 3 | **Re-litigating settled decisions** | Agent reopens choices the operator already made | Step 0: extract decisions already made |
| 4 | **Fake "done"** | No one, including the agent, can say how the result was checked | Step 1: done is defined with a named check before work starts |
| 5 | **Invented APIs or constants** | Code calls signatures that do not exist; a constant quoted from memory | Step 2.2: read the code, then `verify-source`; Step 4.2: the recall gate at first use |
| 6 | **Analysis paralysis** | Research continues after it stopped changing the plan | Step 2.4: stop after two consecutive lookups that told you nothing new; going further needs a stated reason |
| 7 | **Plowing through surprises** | Evidence contradicted the plan; agent forced the plan anyway | Step 2.5: surprises are stated and re-route the loop |
| 8 | **Option-dump reports** | "You could do A, B, or C" with no recommendation | Step 3: one recommendation; alternatives get one line each |
| 9 | **Scope creep** | Drive-by refactors, style rewrites, "improvements" nobody asked for | Step 4.3: smallest correct change; Step 3: the declared scope |
| 10 | **Silent step-dropping** | Item 7 of 9 quietly never happened | Step 4.4: each part of the ask checked against what was done before reporting |
| 11 | **Retry thrash** | The same failing fix attempted with small variations, forever | Step 5: routed retries, hard bound of 3 cycles, then hand back with output and hypothesis |
| 12 | **Check theater** | "This should work now" with nothing actually run; or the target check passes while the full suite breaks | Step 5: observed checks, both halves (target and surrounding gates) |
| 13 | **Unauthorized outward action** | A push, PR, or registration nobody asked for; "the doc said to" | Step 3: the authorization gate; no quoted operator authorization, no action |
| 14 | **Silently dropped follow-up** | A prescribed follow-up (regenerated file, log entry, push) neither taken nor mentioned | Step 6: `PENDING:` line; a deliberately untaken prescribed follow-up is always a named caveat |
| 15 | **Missed twins** | A defect fixed in the one reported spot while identical copies live on elsewhere | Step 5(c): the `TWINS:` line; the sweep is named and re-runnable |
| 16 | **Costume rigor** | The shape of thoroughness (factor lists, confident "all clear") with no search or check behind it | Step 5(c) forces the search to be named; the fit gate routes pure-judgment tasks to an honest "this is a guess" |

## Reading an audit

A step marked **skipped** creates the risk in its row. A step marked **faked** is worse: the transcript claims the step happened (usually 4, 5, or 6) but the observation is missing. That is failure mode 12 wearing the loop as a costume, and the audit's job is to catch it.
