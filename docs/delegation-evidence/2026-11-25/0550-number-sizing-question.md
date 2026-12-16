You are Codex, re-checking decisions made earlier tonight under Joshua's delegation (docs/operator-delegation.md at origin/claude/delegation-ruling). Read-only; check with `git show`.

Why: Claude and you agreed F12's $300 key limit "waits for Joshua" without questioning the number. When Joshua asked "why does the scoped key need a $300 limit?", deriving it showed the worst planned case is $181.44 and the 65% headroom was arbitrary; Joshua ruled "$200 limit". The failure: two reviewers checked that the number was safe, not that it was the right size. Apply that test now to the other numbers we delegated for goal 2, in experiments/calibration-registration/FREEZE-PACKAGE.md at origin/claude/g2-freeze-package (PR #60) and REGISTRATION-DRAFT.md / elicit.py at origin/claude/laughing-snyder-7eb456 (PR #64):
- F3: 32,000-token output cap (streamed).
- F4: admission cutoff = freeze date + 14 days.
- F5: run deadline = admission cutoff + 10 days.
- Any other number in F1-F11 that was set by choice rather than derived.

For each: derive the smallest value that still covers the planned worst case from evidence in the repo, state what the extra margin buys and what happens if the limit is hit, and say whether the chosen value is right-sized, too loose or too tight.

Answer in this exact format, one block per number:
NUMBER: name = value
DERIVATION: worst planned case and its source (file:line)
MARGIN: what the slack buys; what happens at the limit
VERDICT: KEEP | LOWER to X | RAISE to X, one line why
