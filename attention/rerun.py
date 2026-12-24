"""Re-run a frozen example on an exact commit and record the outcome (plan 10, PR D).

The ruling of 2026-12-12 (``docs/goals.md``, goal 4): frozen examples are re-run on the exact
commit when a decision is superseded. Here an example is the test file's git blob, frozen when it
was linked (``example_linked``), and the pytest id to run in it.

``rerun`` checks out the commit into a temporary, detached ``git worktree``, writes the frozen
blob at the example's path (replacing a regular file the commit has there, or adding it where the
commit has none), runs ``python -m pytest <test_id>`` there, and records ``example_rerun``. The
interpreter is this one unless the caller names another (plan 11, PR 11A): installed on its own,
this tool has neither pytest nor the target's packages. The worktree is removed afterwards,
whatever happened.

* **What counts as passed.** Exit code 0 and a JUnit report, written outside the worktree, in which
  at least one test ran and none failed, errored or was skipped. Exit 0 otherwise (every test
  skipped, or only collected, as an ``addopts = --collect-only`` would do) is recorded as an
  error. Exit 1 is failed; anything else an error. Inherited ``PYTEST_*`` variables are dropped,
  so the caller's ``PYTEST_ADDOPTS`` cannot change what runs (Codex's review of ``4f0a3b3``).
* **What is refused, unrecorded.** A symlink, or something that is not a directory, on the
  example's path or its parents at that commit; any other failure to restore the frozen file; a
  test id starting with ``-``; an interpreter that is missing or cannot run pytest, which would
  otherwise exit 1 and read as a failed example. The example then stays untested, so a receipt
  holds.
* **Timeout and interrupts.** A run past ``timeout`` records nothing and raises. pytest runs in
  its own process group (POSIX) or process tree (Windows, ``taskkill /T``), which is killed
  before the worktree is removed, on a timeout, an interrupt or any other exception. On POSIX the
  group is also killed after a normal exit, so a test's leftover children stop. On Windows, a
  child that outlives pytest's normal exit is not tracked.

Limits, stated because they are easy to assume away: the test runs the target commit's code,
with that interpreter and its installed packages, as the person running the command. It is not
sandboxed, and the environment is not pinned (plan 1's open question 2 asks the same for the
pilot's gate).
"""
from __future__ import annotations

import os
import shutil
import signal
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ElementTree
from pathlib import Path

from attention import stale
from worldview import ledger

LEDGER = Path(".prefrontal") / "ledger.jsonl"
_popen = subprocess.Popen  # one name for starting pytest, so a test can interrupt it


class RerunError(RuntimeError):
    """The example could not be run, so nothing was recorded."""


def _git(repo: Path, *args: str, text: bool = True):
    done = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=text)
    if done.returncode != 0:
        error = done.stderr if text else done.stderr.decode("utf-8", "replace")
        raise RerunError(f"git {' '.join(args)}: {error.strip()}")
    return done.stdout


def _restore(tree: Path, relative: str, content: bytes) -> None:
    """Write the frozen test at ``relative`` inside ``tree``, refusing links and clashes."""
    current = tree
    parts = relative.split("/")
    for index, part in enumerate(parts):
        current = current / part
        shown = "/".join(parts[:index + 1])
        if current.is_symlink():
            raise RerunError(f"{shown} is a symlink at this commit; the frozen example "
                             f"{relative} is not restored through it")
        last = index == len(parts) - 1
        if current.exists() and not (current.is_file() if last else current.is_dir()):
            raise RerunError(f"{shown} is not a {'file' if last else 'directory'} at this "
                             f"commit, so the frozen example {relative} cannot be restored")
    try:
        current.parent.mkdir(parents=True, exist_ok=True)
        current.write_bytes(content)
    except OSError as exc:
        raise RerunError(f"cannot restore the frozen example {relative}: {exc}") from exc


def _stop(process: subprocess.Popen) -> None:
    """Kill pytest and the processes it started."""
    if os.name == "nt":
        # Only while pytest lives: an exited process's id may already name another process.
        if process.poll() is None:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)],
                           capture_output=True)
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
    try:
        process.wait(timeout=30)
    except subprocess.TimeoutExpired:
        process.kill()


def _ran_and_passed(report: Path) -> bool:
    """At least one test ran, and none failed, errored or was skipped."""
    try:
        root = ElementTree.parse(report).getroot()
    except (OSError, ElementTree.ParseError):
        return False
    cases = list(root.iter("testcase"))
    return bool(cases) and not any(child.tag in ("failure", "error", "skipped")
                                   for case in cases for child in case)


def _interpreter(python: str | None, environment: dict, scratch: Path) -> str:
    """An absolute path to ``python`` (default: this interpreter), once it is seen to run pytest."""
    wanted = python or sys.executable
    found = shutil.which(wanted)
    if found is None:
        raise RerunError(f"no interpreter {wanted!r}; name one that has pytest with --python")
    # Absolute, since pytest starts in another directory. Links are kept: a virtual environment's
    # python is often a link, and following it would leave the environment.
    found = os.path.abspath(found)
    try:
        probe = subprocess.run([found, "-m", "pytest", "--version"], cwd=scratch, env=environment,
                               stdin=subprocess.DEVNULL, capture_output=True, text=True,
                               errors="replace", timeout=60)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RerunError(f"{found} could not run pytest: {exc}") from exc
    if probe.returncode != 0:
        lines = (probe.stderr or probe.stdout).strip().splitlines()
        raise RerunError(f"{found} cannot run pytest ({lines[-1] if lines else 'no output'}); "
                         f"name an interpreter that has it with --python")
    return found


def rerun(repo: Path, example_id: str, commit: str, *, timeout: float = 600,
          python: str | None = None) -> dict:
    """Run ``example_id`` on ``commit`` (a full commit id) and record the outcome.

    Returns the ``example_rerun`` entry as written to ``<repo>/.prefrontal/ledger.jsonl``.
    """
    # One ledger per repository: resolve its top level, so a subdirectory never gets a second.
    repo = Path(_git(Path(repo), "rev-parse", "--show-toplevel").strip())
    path = repo / LEDGER
    entries = ledger.read(path)
    example = stale.examples(entries).get(example_id)
    if example is None:
        raise stale.StaleContextError(f"no example {example_id!r}")
    commit = _git(repo, "rev-parse", "--verify", "--end-of-options",
                  f"{commit}^{{commit}}").strip()
    if example.test_id.startswith("-"):
        raise RerunError(f"test id {example.test_id!r} would be read as an option")
    content = _git(repo, "cat-file", "blob", example.blob, text=False)
    scratch = Path(tempfile.mkdtemp(prefix="prefrontal-rerun-"))
    tree = scratch / "tree"
    report = scratch / "junit.xml"
    environment = {name: value for name, value in os.environ.items()
                   if not name.startswith("PYTEST_")}
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        interpreter = _interpreter(python, environment, scratch)
        _git(repo, "worktree", "add", "--detach", "--quiet", str(tree), commit)
        _restore(tree, example.path, content)
        group = ({"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt"
                 else {"start_new_session": True})
        process = _popen(
            [interpreter, "-m", "pytest", "-q", "-p", "no:cacheprovider",
             f"--junitxml={report}", example.test_id], cwd=tree, env=environment,
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            **group)
        try:
            code = process.wait(timeout=timeout)
        except subprocess.TimeoutExpired as exc:
            raise RerunError(f"{example_id} on {commit} ran past {timeout} s; nothing recorded "
                             f"and the example stays untested") from exc
        finally:
            # Always, before the worktree goes: on a timeout, an interrupt (Codex's review of
            # 50e3e63) or a normal exit, whose group may still hold a test's leftover children.
            _stop(process)
        passed = code == 0 and _ran_and_passed(report)
    finally:
        subprocess.run(["git", "-C", str(repo), "worktree", "remove", "--force", str(tree)],
                       capture_output=True)
        shutil.rmtree(scratch, ignore_errors=True)
        subprocess.run(["git", "-C", str(repo), "worktree", "prune"], capture_output=True)
    outcome = stale.PASSED if passed else stale.FAILED if code == 1 else stale.ERROR
    body = {"example": example_id, "commit": commit, "outcome": outcome, "exit_code": code}
    stale.check_next(entries, stale.EXAMPLE_RERUN, body)
    return ledger.append(path, stale.EXAMPLE_RERUN, body)
