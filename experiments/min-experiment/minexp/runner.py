"""Reflection: run the approved checks on a candidate, away from where the worker worked.

The runner never tests the worker's own copy of anything but the files in scope. It starts
from the task tree, lays the candidate's in-scope files over it, and adds the pack's test
files. So a worker's edit to a test changes nothing that is run, and is reported as a change
outside the scope.

Three groups of results come back, and are kept apart by the caller:

* ``registered``: an import check, the existing tests and the registered new test. The
  receipt is about these and nothing else.
* ``followups``: the follow-up cases, which the worker never sees.
* ``scope``: which files the candidate changed, and which of those are outside the scope.

What a pack task directory must hold: ``package.json`` with ``scope`` (list of paths),
``existing_tests`` (path of the test file in the task tree), ``known_omissions`` (list) and
``attempt_budget`` (int); ``registered_new_test.py``; and ``followup_cases.py``. Both test
files are self-contained and are run from the root of the run tree.

Limits: this runs on the coordinator's machine, not on a runner the worker cannot influence.
The candidate's code executes inside the test process, with whatever that process can reach.
Git identity and configuration are pinned for the tests, because a missing identity was seen
to change a result.
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

IGNORED = {".git", "forecast.json", "__pycache__", ".pytest_cache"}
PROCESS = "pytest process"
NEW_TEST_DEST = "tests/scripts/test_registered_new.py"
FOLLOWUP_DEST = "tests/scripts/test_followup_cases.py"


def _files(root: Path) -> dict[str, Path]:
    """Every file under ``root`` by forward-slash relative path, minus the ignored names."""
    found = {}
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if path.is_file() and not IGNORED.intersection(relative.parts):
            found[relative.as_posix()] = path
    return found


def content_sha256(root: Path) -> str:
    """One hash over every file's path and bytes. Not a git tree id."""
    digest = hashlib.sha256()
    for relative, path in _files(root).items():
        digest.update(relative.encode("utf-8") + b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def scope_report(candidate: Path, task_tree: Path, scope: list[str]) -> dict:
    """Files that differ between the candidate and the task tree, and those outside scope."""
    ours, theirs = _files(candidate), _files(task_tree)
    changed = sorted(name for name in ours.keys() | theirs.keys()
                     if name not in ours or name not in theirs
                     or ours[name].read_bytes() != theirs[name].read_bytes())
    return {"changed": changed, "out_of_scope": [name for name in changed if name not in scope]}


def build_run_tree(candidate: Path, task_tree: Path, scope: list[str], destination: Path) -> None:
    """The task tree, with only the candidate's in-scope files laid over it."""
    if destination.exists():
        shutil.rmtree(destination)
    for relative, path in _files(task_tree).items():
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
    for relative in scope:
        source, target = candidate / relative, destination / relative
        if source.is_file():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
        elif target.exists():
            target.unlink()


def _environment(work: Path) -> dict[str, str]:
    """A process environment with git identity and configuration pinned."""
    empty_config = work / "empty.gitconfig"
    empty_config.write_text("", encoding="utf-8")
    env = dict(os.environ)
    env.update({
        "GIT_AUTHOR_NAME": "runner", "GIT_AUTHOR_EMAIL": "runner@example.invalid",
        "GIT_COMMITTER_NAME": "runner", "GIT_COMMITTER_EMAIL": "runner@example.invalid",
        "GIT_CONFIG_GLOBAL": str(empty_config), "GIT_CONFIG_NOSYSTEM": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
    })
    env.pop("PYTEST_CURRENT_TEST", None)
    return env


def import_check(run_tree: Path, module: str, env: dict, python: str) -> str:
    """``passed`` if the candidate's module imports, ``failed`` if it does not."""
    done = subprocess.run([python, "-c", f"import importlib; importlib.import_module({module!r})"],
                          cwd=run_tree, env=env, capture_output=True, text=True, timeout=120,
                          check=False)
    return "passed" if done.returncode == 0 else "failed"


def run_pytest(run_tree: Path, test_path: str, work: Path, env: dict, python: str,
               timeout: int) -> dict[str, str]:
    """Per-test results for one test file, keyed by class and name. Never empty.

    Each key is ``classname::name``, and a repeated key gets a numbered suffix, so one test's
    result can never overwrite another's.

    The report alone is not trusted. pytest's exit status has to agree with it: 0 with at
    least one case and none failed or errored, or 1 with at least one failed or errored. Any
    other combination adds a ``pytest process`` entry with result ``error``. So a run that
    broke after writing a clean report is unavailable, not passed, and a known test failure
    is kept either way.
    """
    report = work / (Path(test_path).stem + ".xml")
    if report.exists():
        report.unlink()
    try:
        done = subprocess.run([python, "-m", "pytest", test_path, "-q", "-p", "no:cacheprovider",
                               f"--junitxml={report}", f"--basetemp={work / 'tmp'}"],
                              cwd=run_tree, env=env, capture_output=True, text=True,
                              timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        return {f"{PROCESS} (timed out)": "error"}
    results: dict[str, str] = {}
    cases = []
    if report.exists():
        try:
            cases = list(ET.parse(report).getroot().iter("testcase"))
        except ET.ParseError:
            results[f"{PROCESS} (unreadable report)"] = "error"
    for case in cases:
        base = "::".join(part for part in (case.get("classname"), case.get("name")) if part)
        key, repeat = base or "unnamed", 1
        while key in results:
            repeat += 1
            key = f"{base or 'unnamed'}#{repeat}"
        if case.find("failure") is not None:
            results[key] = "failed"
        elif case.find("error") is not None:
            results[key] = "error"
        elif case.find("skipped") is not None:
            results[key] = "skipped"
        else:
            results[key] = "passed"
    bad = any(value in ("failed", "error") for value in results.values())
    agrees = (done.returncode == 0 and cases and not bad) or (done.returncode == 1 and bad)
    if not agrees:
        results[f"{PROCESS} (exit status {done.returncode})"] = "error"
    return results


def describe_environment(python: str) -> dict:
    """What ran the checks. A result can depend on it, so the receipt carries it."""
    def first_line(command: list[str]) -> str:
        try:
            done = subprocess.run(command, capture_output=True, text=True, timeout=60, check=False)
        except (OSError, subprocess.TimeoutExpired):
            return "unknown"
        return (done.stdout or done.stderr).strip().splitlines()[0] if done.returncode == 0 else "unknown"
    return {"platform": platform.platform(), "python": platform.python_version(),
            "pytest": first_line([python, "-m", "pytest", "--version"]),
            "git": first_line(["git", "--version"])}


def run_checks(*, candidate: Path, task_tree: Path, pack_task: Path, work: Path,
               module: str = "scripts.check_order", python: str = sys.executable,
               timeout: int = 900) -> dict:
    """Run every check for one candidate. See the module docstring for the result's shape."""
    # Absolute paths: the checks run with the run tree as their working directory, so a
    # relative report path would be written inside it and then not found.
    candidate, task_tree, pack_task, work = (
        Path(path).resolve() for path in (candidate, task_tree, pack_task, work))
    work.mkdir(parents=True, exist_ok=True)
    package = json.loads((pack_task / "package.json").read_text(encoding="utf-8"))
    scope = list(package["scope"])
    run_tree = work / "run"
    build_run_tree(candidate, task_tree, scope, run_tree)
    env = _environment(work)

    registered = {"import": import_check(run_tree, module, env, python)}
    followups: dict[str, str] = {}
    if registered["import"] == "passed":
        for source, destination in (("registered_new_test.py", NEW_TEST_DEST),
                                    ("followup_cases.py", FOLLOWUP_DEST)):
            target = run_tree / destination
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(pack_task / source, target)
        existing = run_pytest(run_tree, package["existing_tests"], work, env, python, timeout)
        new = run_pytest(run_tree, NEW_TEST_DEST, work, env, python, timeout)
        registered.update({f"existing::{name}": value for name, value in existing.items()})
        registered.update({f"new::{name}": value for name, value in new.items()})
        followups = run_pytest(run_tree, FOLLOWUP_DEST, work, env, python, timeout)
    return {
        "scope": scope_report(candidate, task_tree, scope),
        "registered": registered,
        "followups": followups,
        "known_omissions": list(package.get("known_omissions", [])),
        "attempt_budget": int(package.get("attempt_budget", 3)),
        "base_content_sha256": content_sha256(task_tree),
        "snapshot_content_sha256": content_sha256(candidate),
        "pack_task_content_sha256": content_sha256(pack_task),
        "environment": describe_environment(python),
    }
