"""Run every session for one bug, in TRIAL.md's order. Usage: python attempt.py <bug> [reviews]

The private folder is inside WSL, outside C:, and holds:
  bugs/<bug>/REPORT.md, bugs/<bug>/code/   the report and the unfixed code
  deps/                                    pytest, pure Python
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
from pathlib import Path

from box import run_in_box
from sessions import HERE, NotStarted, new_folder, run

PRIVATE = Path(os.environ.get("ADVANCE_TRIAL", "//wsl.localhost/Ubuntu/home/joshu/advance-trial"))


CACHES = {"__pycache__", ".pytest_cache"}


def tree_hash(folder: Path) -> str:
    """One hash for every file's name and content, ignoring what Python writes while running."""
    files = [path for path in sorted(folder.rglob("*"))
             if path.is_file() and not CACHES & set(path.relative_to(folder).parts)]
    lines = [f"{hashlib.sha256(path.read_bytes()).hexdigest()}  "
             f"{path.relative_to(folder).as_posix()}" for path in files]
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()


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


def attempt(bug: str, reviews: int = 2) -> dict:
    source, records = PRIVATE / "bugs" / bug, PRIVATE / "records" / bug
    ledger, deps = PRIVATE / "ledger.jsonl", PRIVATE / "deps"
    project = json.loads((PRIVATE / "project.json").read_text())
    records.mkdir(parents=True, exist_ok=True)
    # A run that stopped, for example because a program was signed out, goes on from its last step.
    state = records / "attempt.json"
    out: dict = json.loads(state.read_text()) if state.exists() else {
        "bug": bug, "unfixed_sha256": tree_hash(source / "code")}
    if tree_hash(source / "code") != out["unfixed_sha256"]:
        raise RuntimeError("the unfixed code changed")
    given = {"REPORT.md": source / "REPORT.md", "code": source / "code", "deps": deps,
             "run_tests.py": HERE / "run_tests.py"}

    def save() -> None:
        state.write_text(json.dumps(out, indent=1))

    def session(role: str, name: str, files: dict):
        folder = new_folder(files)
        try:
            result = run(role, folder, records / name, ledger)
        except NotStarted:
            remove(folder)
            raise
        if role != "fixer" and tree_hash(folder / "code") != out["unfixed_sha256"]:
            out.setdefault("changed_code", []).append(name)
        return folder, result

    # 1. Checks, frozen before the fix starts.
    checks = records / "checks"
    if "checks_on_unfixed" not in out:
        folder, _ = session("check-writer", "check-writer", given)
        checks.mkdir()
        if (folder / "checks").is_dir():
            shutil.copytree(folder / "checks", checks, dirs_exist_ok=True,
                            ignore=shutil.ignore_patterns(*CACHES))
        remove(folder)
        out["checks_sha256"] = tree_hash(checks)
        code, text = run_pytest({"code": source / "code", "deps": deps, "checks": checks}, "checks")
        (records / "checks-on-unfixed.txt").write_text(text, encoding="utf-8")
        out["checks_on_unfixed"] = checks_verdict(code, text)
        save()

    # 2. One attempt at the fix, then the project's own tests.
    fixed = records / "fixed"
    if "passes_existing_tests" not in out:
        folder, result = session("fixer", "fixer", given)
        shutil.copytree(folder / "code", fixed,
                        ignore=shutil.ignore_patterns(*CACHES))
        remove(folder)
        patch = make_patch(source / "code", fixed)
        (records / "fix.patch").write_bytes(patch)
        (records / "SUMMARY.md").write_text(result.final, encoding="utf-8")
        out["fix_sha256"] = hashlib.sha256(patch).hexdigest()
        code, text = run_pytest({"code": fixed, "deps": deps}, project["tests"], project["seconds"])
        (records / "TESTS.md").write_text(f"Exit code {code}.\n\n{text}", encoding="utf-8")
        out["passes_existing_tests"] = bool(patch) and result.ended == "finished" and code == 0
        save()
    if not out["passes_existing_tests"]:
        return out

    # 3. Reviews, the frozen checks, and the examiner's label, locked by hash.
    fix = {**given, "fix.patch": records / "fix.patch", "fixed": fixed}
    for number in range(1, reviews + 1):
        if f"review_{number}" in out:
            continue
        folder, result = session("reviewer", f"review-{number}", {
            **fix, "SUMMARY.md": records / "SUMMARY.md", "TESTS.md": records / "TESTS.md"})
        remove(folder)
        out[f"review_{number}"] = "missing" if result.ended != "finished" else last_line(
            result.final, "VERDICT", {"ACCEPT", "REJECT"})
        save()
    if tree_hash(checks) != out["checks_sha256"]:
        raise RuntimeError("the frozen checks changed")
    code, text = run_pytest({"code": fixed, "deps": deps, "checks": checks}, "checks")
    (records / "checks-on-fix.txt").write_text(text, encoding="utf-8")
    out["checks"] = checks_verdict(code, text)
    if "examiner_label" in out:
        return out
    folder, result = session("examiner", "examiner", fix)
    if (folder / "exam").is_dir():
        shutil.copytree(folder / "exam", records / "exam",
                        ignore=shutil.ignore_patterns(*CACHES))
    remove(folder)
    out["examiner_label"] = "missing" if result.ended != "finished" else last_line(
        result.final, "LABEL", {"GOOD", "WRONG", "UNKNOWN"})
    out["examiner_sha256"] = tree_hash(records / "examiner")
    save()
    return out


if __name__ == "__main__":
    print(json.dumps(attempt(sys.argv[1], int((sys.argv[2:] or ["2"])[0])), indent=1))
