"""Re-run a frozen example on an exact commit and record the outcome (plan 10, PR D).

The ruling of 2026-12-12 (``docs/goals.md``, goal 4): frozen examples are re-run on the exact
commit when a decision is superseded. Here an example is the test file's git blob, frozen when it
was linked (``example_linked``), and the pytest id to run in it.

``rerun`` checks out the commit into a temporary, detached ``git worktree``, writes the frozen
blob at the example's path (replacing whatever the commit has there, or adding it where the
commit has none), runs ``python -m pytest <test_id>`` there with this interpreter, and records
``example_rerun`` with pytest's exit code. The worktree is removed afterwards, whatever happened.

Limits, stated because they are easy to assume away:

* The test runs the target commit's code, with this interpreter and its installed packages, as
  the person running the command. It is not sandboxed, and the environment is not pinned (plan
  1's open question 2 asks the same for the pilot's gate).
* An outcome is what pytest's exit code says: 0 passed, 1 failed, anything else an error (no
  test collected, a usage error, an internal error). A run past ``timeout`` records nothing and
  raises, so the example stays untested and the receipt holds.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from attention import stale
from worldview import ledger

LEDGER = Path(".prefrontal") / "ledger.jsonl"


class RerunError(RuntimeError):
    """The example could not be run, so nothing was recorded."""


def _git(repo: Path, *args: str, text: bool = True):
    done = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=text)
    if done.returncode != 0:
        error = done.stderr if text else done.stderr.decode("utf-8", "replace")
        raise RerunError(f"git {' '.join(args)}: {error.strip()}")
    return done.stdout


def rerun(repo: Path, example_id: str, commit: str, *, timeout: float = 600) -> dict:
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
    content = _git(repo, "cat-file", "blob", example.blob, text=False)
    scratch = Path(tempfile.mkdtemp(prefix="prefrontal-rerun-"))
    tree = scratch / "tree"
    try:
        _git(repo, "worktree", "add", "--detach", "--quiet", str(tree), commit)
        target = tree.joinpath(*example.path.split("/"))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
        environment = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
        try:
            done = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                                   example.test_id], cwd=tree, env=environment,
                                  capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired as exc:
            raise RerunError(f"{example_id} on {commit} ran past {timeout} s; nothing recorded "
                             f"and the example stays untested") from exc
    finally:
        subprocess.run(["git", "-C", str(repo), "worktree", "remove", "--force", str(tree)],
                       capture_output=True)
        shutil.rmtree(scratch, ignore_errors=True)
        subprocess.run(["git", "-C", str(repo), "worktree", "prune"], capture_output=True)
    code = done.returncode
    body = {"example": example_id, "commit": commit,
            "outcome": {0: stale.PASSED, 1: stale.FAILED}.get(code, stale.ERROR),
            "exit_code": code}
    stale.check_next(entries, stale.EXAMPLE_RERUN, body)
    return ledger.append(path, stale.EXAMPLE_RERUN, body)
