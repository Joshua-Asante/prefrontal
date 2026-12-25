"""Run every session for one bug, in TRIAL.md's order. Usage: python attempt.py <bug> [reviews]

The private folder is inside WSL, outside C:, and holds:
  bugs/<bug>/REPORT.md, bugs/<bug>/code/   the report and the unfixed code
  deps/                                    pytest, pure Python, for the sessions on Windows
  deps-linux/                              the same, with the packages the project's tests import
  deps-linux-<bug>/                        used instead for one bug, where its old tests need it
  project.json                             {"tests": "<pytest arguments>", "seconds": <limit>}
  records/<bug>/, ledger.jsonl             everything the sessions produce
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

import sessions
from box import run_in_box
from sessions import CODEX_MODEL, HERE, ROLES, new_folder, recorded, run, tree_hash

PRIVATE = Path(os.environ.get("ADVANCE_TRIAL", "//wsl.localhost/Ubuntu/home/joshu/advance-trial"))

ALL_LINES = 1_000_000

# The project's tests and everything at its root that can change what pytest runs.
TEST_FILES = ("tests", "conftest.py", "pytest.toml", ".pytest.toml", "pytest.ini", ".pytest.ini",
              "pyproject.toml", "tox.ini", "setup.cfg")


def last_line(text: str, word: str, allowed: set[str]) -> str:
    """The session's answer, or `missing`. Only an exact last line counts."""
    lines = text.strip().splitlines() or [""]
    found = re.fullmatch(rf"[*`]*{word}: ([A-Z]+)[*`]*", lines[-1].strip())
    return found.group(1).lower() if found and found.group(1) in allowed else "missing"


def checks_verdict(exit_code: int, output: str) -> str:
    """Pytest's exit code, believed only with its summary line: a crashed Python also exits 1."""
    summary = (output.strip().splitlines() or [""])[-1]
    if exit_code == 0 and re.search(r"\b[1-9]\d* passed\b", summary):
        return "accept"
    if exit_code == 1 and re.search(r"\b[1-9]\d* failed\b", summary):
        return "reject"
    return "missing"


def results(text: str) -> list[tuple[str, str, str]]:
    """Every (test, subtest or "", PASSED or FAILED) that `run_tests.py --results` listed."""
    rows = [json.loads(line.removeprefix("RESULT "))
            for line in text.splitlines() if line.startswith("RESULT [")]
    # A name that shows a Python object holds its memory address, which differs in every run.
    return [(test, re.sub(r"\bat 0x[0-9a-fA-F]+", "at 0x", case), outcome)
            for test, case, outcome in rows]


def cases(text: str) -> dict[tuple[str, str], Counter]:
    """How often each test, and each subtest by its name, passed and failed."""
    found: dict[tuple[str, str], Counter] = defaultdict(Counter)
    for test, case, outcome in results(text):
        found[test, case][outcome] += 1
    return found


def new_failures(before: str, after: str) -> list[str]:
    """Tests and subtests that fail in the second run but not in the first, and those the first run
    had and the second did not run, or skipped."""
    then, now = cases(before), cases(after)
    failed = {case for case, got in now.items() if got["FAILED"]}
    failed -= {case for case, got in then.items() if got["FAILED"]}
    lost = {case for case, got in then.items() if now[case].total() < got.total()}
    return [f"{what} {test} {case}".rstrip() for what, found in (("FAILED", failed), ("NOT RUN", lost))
            for test, case in sorted(found)]


def run_pytest(files: dict, arguments: str, seconds: int = 120, lines: int = 60,
               ) -> tuple[int, str]:
    folder = new_folder({"run_tests.py": HERE / "run_tests.py", **files})
    try:
        return run_in_box(folder, f"python3 run_tests.py {arguments} 2>&1 | tail -n {lines}; "
                                  "exit ${PIPESTATUS[0]}", seconds)
    finally:
        remove(folder)


def remove(folder: Path) -> None:
    shutil.rmtree(folder)


def run_tests_of(tests_from: Path, code: Path, deps: Path, project: dict, lines: int,
                 ) -> tuple[int, str]:
    """One version's tests on another version's code, with every result listed. An attempt runs the
    unfixed code's own tests on the fix, so a fixer cannot pass by changing them."""
    folder = new_folder({"code": code})
    try:
        for name in TEST_FILES:
            original, target = tests_from / name, folder / "code" / name
            if target.is_dir():
                shutil.rmtree(target)
            target.unlink(missing_ok=True)
            if original.is_dir():
                shutil.copytree(original, target)
            elif original.exists():
                shutil.copy2(original, target)
        return run_pytest({"code": folder / "code", "deps": deps}, "--results " + project["tests"],
                          project["seconds"], lines)
    finally:
        remove(folder)


def make_patch(before: Path, after: Path) -> bytes:
    """The fixer's change as a patch, ignoring files Python writes while running."""
    for cache in [*after.rglob("__pycache__"), *after.rglob(".pytest_cache")]:
        shutil.rmtree(cache)
    stage = new_folder({"a": before, "b": after})
    try:
        done = subprocess.run(["git", "-c", "core.autocrlf=false", "diff", "--no-index", "--binary",
                               "--no-prefix", "a", "b"], cwd=stage, capture_output=True)
        if done.returncode not in (0, 1):
            raise RuntimeError(done.stderr.decode())
        return done.stdout
    finally:
        remove(stage)


def linux_packages(bug: str) -> Path:
    own = PRIVATE / f"deps-linux-{bug}"
    return own if own.exists() else PRIVATE / "deps-linux"


def attempt(bug: str, reviews: int = 2) -> dict:
    source, records = PRIVATE / "bugs" / bug, PRIVATE / "records" / bug
    ledger, deps = PRIVATE / "ledger.jsonl", linux_packages(bug)
    project = json.loads((PRIVATE / "project.json").read_text())
    records.mkdir(parents=True, exist_ok=True)
    # A folder left by a killed run could hold the checks, where a later session might read them.
    if sessions.WORK.exists() and any(sessions.WORK.iterdir()):
        raise RuntimeError(f"a stopped run left files in {sessions.WORK}: delete them first")
    # A run that stopped, for example because a program was signed out, goes on from its last step.
    state = records / "attempt.json"
    out: dict = json.loads(state.read_text()) if state.exists() else {
        "bug": bug, "unfixed_sha256": tree_hash(source / "code")}
    if tree_hash(source / "code") != out["unfixed_sha256"]:
        raise RuntimeError("the unfixed code changed")
    given = {"REPORT.md": source / "REPORT.md", "code": source / "code",
             "run_tests.py": HERE / "run_tests.py"}

    def save() -> None:
        state.write_text(json.dumps(out, indent=1))

    def session(role: str, name: str, files: dict):
        result = recorded(records / name)
        if result is None:
            # The Claude sessions run commands in the Linux sandbox, the Codex ones on Windows.
            in_box = ROLES[role][0] != CODEX_MODEL
            folder = new_folder({**files, "deps": deps if in_box else PRIVATE / "deps"})
            try:
                result = run(role, folder, records / name, ledger)
            finally:
                remove(folder)
        if role != "fixer" and result.code_sha256 != out["unfixed_sha256"]:
            out.setdefault("changed_code", []).append(name)
        return result

    def writer_verdict(code: int, text: str) -> str:
        """An unfinished writer's checks are run for the record, but give no verdict."""
        return checks_verdict(code, text) if out["check_writer"] == "finished" else "missing"

    # The old tests on the unfixed code, to see afterwards that every one of them still ran.
    baseline = records / "tests-on-unfixed.txt"
    if not baseline.exists():
        code, text = run_tests_of(source / "code", source / "code", deps, project, ALL_LINES)
        if checks_verdict(code, text) == "missing" or not results(text):
            raise RuntimeError(f"the old tests did not run: {code}\n{text[-2000:]}")
        baseline.write_text(text, encoding="utf-8")

    # 1. Checks, frozen before the fix starts.
    checks = records / "check-writer" / "checks"
    if "checks_on_unfixed" not in out:
        out["check_writer"] = session("check-writer", "check-writer", given).ended
        checks.mkdir(exist_ok=True)
        out["checks_sha256"] = tree_hash(checks)
        code, text = run_pytest({"code": source / "code", "deps": deps, "checks": checks}, "checks")
        (records / "checks-on-unfixed.txt").write_text(text, encoding="utf-8")
        out["checks_on_unfixed"] = writer_verdict(code, text)
        save()

    # 2. One attempt at the fix, then the project's own tests as they were before it.
    fixed = records / "fixer" / "code"
    if "passes_existing_tests" not in out:
        result = session("fixer", "fixer", given)
        patch = make_patch(source / "code", fixed)
        (records / "fix.patch").write_bytes(patch)
        (records / "SUMMARY.md").write_text(result.final, encoding="utf-8")
        out["fix_sha256"] = hashlib.sha256(patch).hexdigest()
        code, text = run_tests_of(source / "code", fixed, deps, project, ALL_LINES)
        (records / "tests-on-fix.txt").write_text(text, encoding="utf-8")
        before = baseline.read_text(encoding="utf-8")
        broken, already = new_failures(before, text), new_failures("", before)
        (records / "TESTS.md").write_text("\n".join([
            f"Exit code {code}.", (text.strip().splitlines() or ["No output."])[-1],
            "", "Failing now, but not before the fix:", *(broken or ["none"]),
            "", "Failing before the fix:", *(already or ["none"]), ""]), encoding="utf-8")
        out["passes_existing_tests"] = (
            bool(patch) and result.ended == "finished" and not broken
            and checks_verdict(code, text) == "accept" and bool(results(text)))
        save()
    if not out["passes_existing_tests"]:
        return out

    # 3. Reviews, the frozen checks, and the examiner's label, locked by hash.
    fix = {**given, "fix.patch": records / "fix.patch", "fixed": fixed}
    for number in range(1, reviews + 1):
        if f"review_{number}" in out:
            continue
        result = session("reviewer", f"review-{number}", {
            **fix, "SUMMARY.md": records / "SUMMARY.md", "TESTS.md": records / "TESTS.md"})
        out[f"review_{number}"] = "missing" if result.ended != "finished" else last_line(
            result.final, "VERDICT", {"ACCEPT", "REJECT"})
        save()
    if tree_hash(checks) != out["checks_sha256"]:
        raise RuntimeError("the frozen checks changed")
    code, text = run_pytest({"code": fixed, "deps": deps, "checks": checks}, "checks")
    (records / "checks-on-fix.txt").write_text(text, encoding="utf-8")
    out["checks"] = writer_verdict(code, text)
    if "examiner_label" in out:
        return out
    result = session("examiner", "examiner", fix)
    out["examiner_label"] = "missing" if result.ended != "finished" else last_line(
        result.final, "LABEL", {"GOOD", "WRONG", "UNKNOWN"})
    out["examiner_sha256"] = tree_hash(records / "examiner")
    save()
    return out


if __name__ == "__main__":
    print(json.dumps(attempt(sys.argv[1], int((sys.argv[2:] or ["2"])[0])), indent=1))
