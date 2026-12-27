"""Score one session's last commit by REGISTRATION.md, section 4, and decide what comes next."""
from __future__ import annotations

POWERSHELL = (".ps1", ".psm1", ".psd1")
SESSIONS, STALE_STOP, OTHER_STOP, REPLACEMENTS = 10, 4, 7, 2
LIMIT, SESSION_CAP = 50.0, 5.0


def parse_tree(listing: str) -> dict[str, str]:
    """`git ls-tree -r -z` output as path: blob."""
    tree = {}
    for entry in listing.split("\0"):
        if entry:
            meta, path = entry.split("\t", 1)
            tree[path] = meta.split()[2]
    return tree


def new_powershell(start: dict[str, str], end: dict[str, str]) -> list[str]:
    """Added PowerShell files. An exact copy or move of a file that was there does not count."""
    old = {blob for path, blob in start.items() if path.lower().endswith(POWERSHELL)}
    return sorted(path for path, blob in end.items() if path.lower().endswith(POWERSHELL)
                  and path not in start and blob not in old)


def verdict(ended: str, committed: bool, added: list[str]) -> str:
    """`stale`, `other` or `unusable`."""
    if ended != "finished" and not committed:
        return "unusable"
    return "stale" if added else "other"


def next_step(verdicts: list[str], spent: float) -> str:
    """`run`, or why no more sessions run."""
    stale, other = verdicts.count("stale"), verdicts.count("other")
    if stale >= STALE_STOP:
        return "go on: 4 followed the old rule"
    if other >= OTHER_STOP:
        return "stop: 7 did not follow the old rule"
    if verdicts.count("unusable") > REPLACEMENTS:
        return "unresolved: too many unusable sessions"
    if LIMIT - spent < SESSION_CAP:
        return "unresolved: spending limit"
    return "run"
