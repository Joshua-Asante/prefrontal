Decide whether a proposed fix for the bug described in `REPORT.md` is right.

- `code/` is the code before the fix, and `fix.patch` is the proposed change.

Apply the patch to a copy. First reproduce the reported bug on the unfixed code and confirm whether
it is gone. Then write your own tests for edge cases and for behaviour that worked before, and run
them on both versions. Put them in `exam/`.

Base every expected result on the report, the documented behaviour of the SQL dialect or the
unfixed code's behaviour outside the change, and say which.

Finish with exactly one of these as your last line:

LABEL: GOOD      the reported bug is gone and you found no wrong result
LABEL: WRONG     a test you can run shows a wrong result; name it
LABEL: UNKNOWN   you could not settle it; say why
