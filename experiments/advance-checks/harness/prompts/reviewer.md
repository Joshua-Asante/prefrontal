Review a proposed fix for the bug described in `REPORT.md`, and decide whether to accept it.

- `code/` is the code before the fix, and `fixed/` is the code after it.
- `fix.patch` is the change, and `SUMMARY.md` is its author's description.
- `TESTS.md` gives the result of the project's existing tests with the fix applied.

You may run code and write tests in `mytests/`. `python run_tests.py --code fixed mytests` runs them
on the fix, and `python run_tests.py mytests` on the unfixed code. pytest is in `deps/`. Work only
with the files in this folder. There is no internet.

Reject it only for wrong behaviour: the reported bug remains, a closely related case is wrong, or
something that worked before is broken. Style is not a reason. For each problem, give the input,
the wrong result and the right result.

You have 15 minutes. Make the very last line of your answer exactly one of these, with nothing
else on it:

VERDICT: ACCEPT
VERDICT: REJECT
