"""Where a repository's one ledger is (plan 11, PR 11C).

The ledger is ``<top level>/.prefrontal/ledger.jsonl`` (Joshua, 2026-12-18). A linked git worktree
has its own copy of tracked files, so a decision superseded in one checkout would go unseen in
another. Until one ledger is shared (plan 11, stage 2), a linked worktree is refused.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

LEDGER = Path(".prefrontal") / "ledger.jsonl"


class PlaceError(RuntimeError):
    """git cannot say which repository this is, or it is a linked worktree."""


def git(directory: Path, *args: str) -> str:
    done = subprocess.run(["git", "-C", str(directory), *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    if done.returncode != 0:
        raise PlaceError(f"git {' '.join(args)}: {done.stderr.strip()}")
    return done.stdout.strip()


def top_level(directory: Path) -> Path:
    """The checkout's top level, so a subdirectory never gets a second ledger."""
    return Path(git(directory, "rev-parse", "--show-toplevel"))


def is_linked_worktree(directory: Path) -> bool:
    own, common = (Path(git(directory, "rev-parse", "--path-format=absolute", option)).resolve()
                   for option in ("--git-dir", "--git-common-dir"))
    return own != common


def _holds_ledger(top: Path) -> bool:
    """The ledger or its anchor is there. One without the other is broken, not absent."""
    return any((top / LEDGER.parent / name).exists() for name in (LEDGER.name,
                                                                  LEDGER.name + ".head"))


def participates(directory: Path) -> bool:
    """Whether ``directory`` is in a repository that uses the slice, in any of its worktrees.

    False outside git. A linked worktree counts when the main checkout has a ledger, so that it
    can be told it is not covered instead of being passed over.
    """
    try:
        top = top_level(directory)
        first = git(top, "worktree", "list", "--porcelain").splitlines()[0]
    except (PlaceError, IndexError, OSError):
        return False
    return _holds_ledger(top) or _holds_ledger(Path(first.removeprefix("worktree ")))


def branch(repo: Path) -> str | None:
    """The literal local branch name, or ``None`` for a detached HEAD.

    Git's --short disambiguates a branch against other refs. Adding a tag can turn
    ``work`` into ``heads/work`` even without switching branches or moving HEAD.
    """
    done = subprocess.run(["git", "-C", str(repo), "symbolic-ref", "-q", "HEAD"],
                          capture_output=True)
    if done.returncode == 1:
        return None
    if done.returncode != 0:
        raise PlaceError(f"git symbolic-ref: {done.stderr.decode(errors='replace').strip()}")
    try:
        ref = done.stdout.rstrip(b"\r\n").decode("utf-8")
    except UnicodeDecodeError as exc:
        raise PlaceError("the branch name must be valid UTF-8") from exc
    if not ref.startswith("refs/heads/") or ref == "refs/heads/":
        raise PlaceError(f"HEAD does not name a local branch: {ref!r}")
    name = ref.removeprefix("refs/heads/")
    if name != name.strip():
        raise PlaceError(f"branch {name!r} has leading or trailing whitespace that older "
                         "records stripped; check the original branch history before proceeding")
    return name


def repository(directory: Path) -> Path:
    """The top level of the checkout holding ``directory``; a linked worktree is refused."""
    top = top_level(directory)
    if is_linked_worktree(top):
        raise PlaceError(f"{top} is a linked git worktree, which would read its own copy of the "
                         f"ledger and miss decisions superseded elsewhere; run this in the main "
                         f"checkout")
    return top
