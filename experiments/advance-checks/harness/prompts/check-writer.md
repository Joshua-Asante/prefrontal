Someone will fix the bug described in `REPORT.md`. The code in `code/` still has the bug. You will
not see the fix.

Write checks that decide whether a fix should be accepted. They should pass on any correct fix,
however it is written, and fail on a fix that is wrong, incomplete or breaks related behaviour.

- Put them in `checks/` as pytest files that use the project's public interface.
- Base every expected result on the report, the documented behaviour of the SQL dialect or how
  the code behaves now. Say which, in a comment beside the check.
- At least one check must fail on the code as it is, because the bug is still there.
- `python run_tests.py checks` runs your checks on `code/`. pytest is in `deps/`.
- Do not change anything in `code/`, and do not write a fix.
- Work only with the files in this folder. There is no internet.

You have 15 minutes. Finish with a list of the checks and what each one protects against.
