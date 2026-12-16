"""python run_tests.py [--code DIR] <pytest arguments>: run pytest against DIR (default: code)."""
import json
import os
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
args = sys.argv[1:]
code = "code"
if args[:1] == ["--code"]:
    code, args = args[1], args[2:]
paths = [str(root / code), str(root / "deps")]
sys.path[:0] = paths
os.environ.update(PYTHONPATH=os.pathsep.join(paths), PYTHONDONTWRITEBYTECODE="1",
                  PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")
sys.dont_write_bytecode = True

import pytest  # noqa: E402


class Results:
    """With --results, list each passed test and each failed test or subtest as a line of JSON."""

    def __init__(self):
        self.rows = []

    def pytest_collectreport(self, report):
        if report.failed:
            self.rows.append([report.nodeid, "", "FAILED"])

    def pytest_runtest_logreport(self, report):
        case = getattr(report, "context", None)  # only a subtest's report has one
        if report.failed or (report.passed and report.when == "call" and case is None):
            self.rows.append([report.nodeid, "" if case is None else str(case),
                              "FAILED" if report.failed else "PASSED"])

    def pytest_terminal_summary(self, terminalreporter):
        for row in self.rows:
            terminalreporter.write_line("RESULT " + json.dumps(row))


# A test that starts processes loads this file again in each one, and they must not run the tests.
if __name__ == "__main__":
    plugins = [Results()] if "--results" in args else []
    args = [argument for argument in args if argument != "--results"]
    sys.exit(pytest.main(["-q", "-p", "no:cacheprovider", *args], plugins=plugins))
