# Honor merge dates in pull request descriptions

The merge train can recommend merging a PR before its author’s stated release date. Honor scheduling instructions in the description of an open PR, whether read through the normal PR view or the REST fallback.

A scheduling line starts with the word “Merge” and specifies “on YYYY-MM-DD” or “on or after YYYY-MM-DD”. Allow intervening words such as “LAST,”, trailing text, mixed case, indentation and Markdown headings, emphasis, quotes and bullets. Dates in ordinary prose do not schedule a merge. Report the latest requested date as `not_before`, or an empty string if there is no instruction.

Use 05:00 UTC on the stated date as the opening time year-round so the train never opens early in Eastern time. An impossible calendar date cannot open the gate. Until the gate opens, return HOLD without a merge command and include “on or after YYYY-MM-DD ET” in the reasons. Preserve all other merge rules, reasons and terminal states.

Callers should be able to read the restriction with `date_gate(body)`, check it with `date_gate_open(not_before, now)` and ask `fetch_gate` for a verdict at a supplied `now`. Use the current time when none is supplied.
