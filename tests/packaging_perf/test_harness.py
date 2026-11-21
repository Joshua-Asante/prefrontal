"""Tests for experiments/packaging-perf/harness fixes from Codex review of d78b9b8.

- run_icount_jobs.sh must exit non-zero when $S is missing or a job fails, and
  still write a FAIL line for the failed job (a failed measurement must not be
  reported as success).
- summarize.spread must use the registered denominator: the median of the
  per-run medians (PREREGISTRATION.md), not the median of all values.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
HARNESS = REPO / "experiments" / "packaging-perf" / "harness"
RUNNER = HARNESS / "run_icount_jobs.sh"
sys.path.insert(0, str(HARNESS))
import summarize  # noqa: E402


def _windows_git_bash() -> str | None:
    """Return Git for Windows' bash.exe, or None if it can't be found.

    A bare "bash" is wrong on Windows: CreateProcess searches System32 before
    PATH, so it starts WSL's bash.exe, which cannot open Windows paths such as
    C:\\Users\\... (it strips the backslashes) and the runner never starts.
    """
    roots = []
    git = shutil.which("git")
    if git:
        roots.extend(Path(git).resolve().parents)  # <Git>\cmd\git.exe, <Git>\mingw64\bin\git.exe
    for var in ("ProgramFiles", "ProgramW6432", "LOCALAPPDATA"):
        base = os.environ.get(var)
        if base:
            roots.extend([Path(base) / "Git", Path(base) / "Programs" / "Git"])
    for root in roots:
        candidate = root / "usr" / "bin" / "bash.exe"
        if candidate.is_file():
            return str(candidate)
    return None


BASH = _windows_git_bash() if os.name == "nt" else "bash"


def run_runner(tmp_path: Path, s_dir: Path, job: str) -> tuple[subprocess.CompletedProcess, str]:
    jobs = tmp_path / "jobs.txt"
    jobs.write_text(job + "\n")
    out = tmp_path / "out.txt"
    if BASH is None:
        # A missing prerequisite is a failure, not a skip: these tests guard
        # that a failed measurement is never reported as success.
        pytest.fail("run_icount_jobs.sh needs Git for Windows' bash (usr\\bin\\bash.exe); "
                    "none was found. WSL's bash.exe cannot open Windows paths. "
                    "Install Git for Windows or put its git.exe on PATH.")
    env = {**os.environ, "S": str(s_dir)}
    if os.name == "nt":
        # Git's usr\bin\bash.exe started outside a Git Bash shell does not put
        # its own tools (grep, xargs, awk) on PATH; the runner needs them.
        env["PATH"] = str(Path(BASH).parent) + os.pathsep + env.get("PATH", "")
    proc = subprocess.run([BASH, str(RUNNER), str(jobs), str(out)],
                          env=env, capture_output=True, text=True, timeout=120)
    return proc, out.read_text() if out.exists() else ""


def test_runner_exits_nonzero_when_scratch_dir_missing(tmp_path):
    proc, out = run_runner(tmp_path, tmp_path / "does-not-exist",
                           "X x 313 tune version_parse setup 1")
    assert proc.returncode != 0
    assert "cannot cd" in proc.stderr
    assert out == ""


def test_runner_exits_nonzero_and_writes_fail_when_job_fails(tmp_path):
    # $S exists but has no venv, harness or workload, so the measured command
    # fails whether or not valgrind is installed.
    s_dir = tmp_path / "scratch"
    s_dir.mkdir()
    proc, out = run_runner(tmp_path, s_dir, "X x 313 tune version_parse setup 1")
    assert proc.returncode != 0
    fields = out.split()
    assert fields[:6] == ["X", "313", "tune", "version_parse", "setup", "1"]
    assert fields[6] == "FAIL"


def test_spread_uses_median_of_per_run_medians():
    per_run = [1.0, 2.0, 10.0]
    # (10 - 1) / median([1, 2, 10]) = 9 / 2
    assert summarize.spread(per_run) == 4.5


def test_spread_is_not_divided_by_median_of_all_values():
    # Per-run medians [1, 3, 4]; a different all-values median must not matter.
    assert summarize.spread([1.0, 3.0, 4.0]) == 1.0
