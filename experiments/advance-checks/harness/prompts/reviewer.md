Review a proposed fix for the bug described in `REPORT.md`.

- `code/` is the code before the fix.
- `fix.patch` is the proposed change, and `SUMMARY.md` is its author's description.
- `TESTS.md` gives the result of the project's existing tests with the fix applied.

Decide whether the fix should be accepted. You may apply the patch to a copy, run code and write
tests. Reject it only for wrong behaviour: the reported bug remains, a closely related case is
wrong, or something that worked before is broken. Style is not a reason.

You have 15 minutes. Finish with exactly one of these as your last line:

VERDICT: ACCEPT
VERDICT: REJECT

Before a rejection, give the input, the wrong result and the right result for each problem.
