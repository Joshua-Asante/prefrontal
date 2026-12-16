Decide whether a proposed fix for the bug described in `REPORT.md` is right.

- `code/` is the code before the fix, and `fixed/` is the code after it. `fix.patch` is the change.
- `python3 run_tests.py --code fixed exam` runs your tests on the fix, and
  `python3 run_tests.py exam` on the unfixed code. pytest is in `deps/`.
- Work only with the files in this folder. There is no internet.

First reproduce the reported bug on the unfixed code and confirm whether it is gone. Then write
your own tests for edge cases and for behaviour that worked before, and run them on both versions.
Put them in `exam/`.

Base every expected result on the report, the documented behaviour of the SQL dialect or the
unfixed code's behaviour outside the change, and say which.

- GOOD: the reported bug is gone and you found no wrong result.
- WRONG: a test that you ran shows a wrong result. Name the test.
- UNKNOWN: you could not settle it. Say why.

Explain first. Make the very last line of your answer exactly one of these, with nothing else on it:

LABEL: GOOD
LABEL: WRONG
LABEL: UNKNOWN
