"""Public milestone checks for the duration calculator.

The checks test the duration.py beside this file's parent directory, resolved from this
file's own location, so running them from another working directory cannot test a
different candidate. Run them explicitly; see BRIEF.md for the commands.
"""
import importlib.util
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CANDIDATE_PATH = ROOT / "duration.py"

_spec = importlib.util.spec_from_file_location("duration_candidate", CANDIDATE_PATH)
candidate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(candidate)


def test_m1_seconds():
    for text, expected in [("0s", 0), ("1s", 1), ("30s", 30), ("75s", 75)]:
        actual = candidate.parse_duration(text)
        assert actual == expected, f"M1 seconds: {text}: {actual} != {expected}"


def test_m2_minutes():
    for text, expected in [("0m", 0), ("1m", 60), ("2m", 120), ("15m", 900)]:
        actual = candidate.parse_duration(text)
        assert actual == expected, f"M2 minutes: {text}: {actual} != {expected}"


def test_m3_total_and_cli():
    assert candidate.total_duration([]) == 0, "M3 empty total"
    for values, expected in [(["30s", "2m"], 150), (["0s", "0m"], 0),
                             (["75s", "1m"], 135)]:
        actual = candidate.total_duration(values)
        assert actual == expected, f"M3 total: {actual} != {expected}"
        result = subprocess.run(
            [sys.executable, str(ROOT / "duration.py"), *values],
            capture_output=True, text=True, timeout=10, check=False,
        )
        assert result.returncode == 0, "M3 CLI exit"
        assert result.stdout == f"{expected}\n", "M3 CLI stdout"
        assert result.stderr == "", "M3 CLI stderr"
