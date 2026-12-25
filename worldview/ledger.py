"""Append-only, hash-chained ledger with a head anchor.

Copied from ``experiments/min-experiment/minexp/ledger.py`` with the same format, so a ledger
either writes the other reads (plan 10, PR C). Unlike that copy, this one refuses links: a
repository can commit one, and a hook appends on opening it, so following it would let the
repository overwrite any file the user can write (Codex's security review of PR #112). The closed
experiment's copy stays as it is: its registered code is not swapped (Worldview ruling 1,
2026-11-19). The stale-context slice keeps one such ledger per target repository at
``.prefrontal/ledger.jsonl`` (Joshua, 2026-12-18).

One JSON object per line. Each entry's ``entry_sha256`` covers its ``seq``, ``prev``, ``kind``
and ``body``, so an edit, a reordering or an interior deletion breaks the chain. A chain alone
accepts any valid prefix, so a truncated file would read clean; the anchor ``<ledger>.head``
(the last entry's ``seq`` and hash, replaced atomically after every append) closes that.

The pattern follows ``lab/builder/ledger.py`` in First Passage (read at ``cb9962b``).

Limits, stated because they are easy to assume away:

* The anchor sits beside the ledger. Restoring both from an older copy is not detected.
* There is no lock. One writer at a time is assumed, which holds for this experiment because
  the coordinator runs every step.
* A crash between the ledger write and the anchor write leaves the ledger longer than its
  anchor. ``read`` refuses that until someone inspects the tail; nothing repairs it silently.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

GENESIS = "0" * 64


class LedgerError(ValueError):
    """The ledger or its anchor is not what an append would have left."""


def _digest(seq: int, prev: str, kind: str, body: dict) -> str:
    payload = json.dumps({"seq": seq, "prev": prev, "kind": kind, "body": body},
                         sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(payload.encode("ascii")).hexdigest()


def _anchor_path(path: Path) -> Path:
    return path.with_name(path.name + ".head")


def _scratch_path(path: Path) -> Path:
    return path.with_name(path.name + ".head.tmp")


def _refuse_links(path: Path) -> None:
    for own in (path.parent, path, _anchor_path(path), _scratch_path(path)):
        if own.is_symlink() or own.is_junction():
            raise LedgerError(f"{own} is a link; a ledger must be plain files in a plain folder")


def _open_no_follow(name: str, flags: int) -> int:
    """Refuse a link put there after the check, where the system can (not on Windows)."""
    return os.open(name, flags | getattr(os, "O_NOFOLLOW", 0), 0o666)


def read(path: Path) -> list[dict]:
    """Every entry, after checking the chain and the anchor. An absent ledger is empty."""
    path = Path(path)
    _refuse_links(path)
    anchor = _anchor_path(path)
    if not path.exists():
        if anchor.exists():
            raise LedgerError(f"{anchor.name} exists but {path.name} does not")
        return []
    entries: list[dict] = []
    prev = GENESIS
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        try:
            entry = json.loads(line)
        except json.JSONDecodeError as exc:
            raise LedgerError(f"{path.name} line {number} is not JSON: {exc}") from exc
        expected_seq = len(entries) + 1
        if entry.get("seq") != expected_seq or entry.get("prev") != prev:
            raise LedgerError(f"{path.name} line {number} breaks the chain")
        if entry.get("entry_sha256") != _digest(entry["seq"], entry["prev"], entry.get("kind"),
                                                entry.get("body")):
            raise LedgerError(f"{path.name} line {number} does not match its hash")
        entries.append(entry)
        prev = entry["entry_sha256"]
    if not entries:
        if anchor.exists():
            raise LedgerError(f"{path.name} is empty but {anchor.name} exists")
        return []
    if not anchor.exists():
        raise LedgerError(f"{path.name} has entries but no {anchor.name}")
    head = json.loads(anchor.read_text(encoding="utf-8"))
    last = entries[-1]
    if head != {"seq": last["seq"], "entry_sha256": last["entry_sha256"]}:
        raise LedgerError(f"{anchor.name} does not name the last entry of {path.name}")
    return entries


def append(path: Path, kind: str, body: dict) -> dict:
    """Append one entry and move the anchor. Returns the entry as written."""
    path = Path(path)
    entries = read(path)
    seq = len(entries) + 1
    prev = entries[-1]["entry_sha256"] if entries else GENESIS
    entry = {"seq": seq, "prev": prev, "kind": kind, "body": body,
             "entry_sha256": _digest(seq, prev, kind, body)}
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="\n", opener=_open_no_follow) as handle:
        handle.write(json.dumps(entry, sort_keys=True, separators=(",", ":")) + "\n")
        handle.flush()
        os.fsync(handle.fileno())
    anchor = _anchor_path(path)
    temporary = _scratch_path(path)
    temporary.unlink(missing_ok=True)       # a crash can leave one; never write into it
    with temporary.open("x", encoding="utf-8") as handle:
        handle.write(json.dumps({"seq": seq, "entry_sha256": entry["entry_sha256"]}))
    os.replace(temporary, anchor)
    return entry


def of_kind(entries: list[dict], kind: str) -> list[dict]:
    """The bodies of every entry of one kind, in order."""
    return [entry["body"] for entry in entries if entry["kind"] == kind]
