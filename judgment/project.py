"""Single-writer adapter for a local Git project. All decisions live in the pure core."""
from __future__ import annotations

import subprocess
from datetime import datetime, timezone
from pathlib import Path

from attention import stale
from worldview import ledger

from .history import KIND, instruction, replay, view
from .validation import fields, revision, text


class StopStatusError(ValueError):
    """Preserve a stop when the adapter cannot finish writing or refreshing."""

    def __init__(self, scope: str, message: str, *, recorded: bool | None):
        super().__init__(message)
        self.scope = scope
        self.recorded = recorded


def _git(repo: Path, *args: str) -> str:
    result = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf-8")
    if result.returncode:
        raise ValueError(result.stderr.strip() or "cannot read target repository")
    return result.stdout.strip()


def _read(repo: Path) -> tuple[Path, list[dict]]:
    root = Path(_git(repo, "rev-parse", "--show-toplevel"))
    directory = root / ".prefrontal"
    path = directory / "ledger.jsonl"
    anchor = directory / "ledger.jsonl.head"
    temporary = directory / "ledger.jsonl.head.tmp"
    for item in (directory, path, anchor, temporary):
        if item.is_symlink() or item.is_junction():
            raise ValueError(f"refusing an indirect ledger path: {item.name}")
        if item.exists() and item != directory and (not item.is_file() or item.stat().st_nlink != 1):
            raise ValueError(f"expected a regular, unshared file: {item.name}")
    if temporary.exists():
        raise ValueError("unfinished anchor update needs inspection")
    try:
        entries = ledger.read(path)
    except (AttributeError, KeyError, TypeError) as exc:
        # The existing reader assumes each JSON line has the ledger envelope.
        raise ValueError("malformed ledger entry") from exc
    if path.exists() and not entries:
        raise ValueError("empty ledger needs inspection")
    if entries:
        # The underlying reader accepts a valid final JSON object without a newline.
        # Appending to it would join two records on one line.
        with path.open("rb") as stream:
            stream.seek(-1, 2)
            if stream.read(1) != b"\n":
                raise ValueError("unterminated ledger tail needs inspection")
    for entry in entries:
        fields(entry, "seq kind prev entry_sha256 body", name="ledger entry")
        text(entry["kind"], "ledger kind")
    stale.runs(entries)  # Also validates Worldview entries and the existing slice.
    return path, entries


def _append(path: Path, entries: list[dict], event: dict) -> dict:
    row = {"seq": len(entries) + 1, "kind": KIND, "body": event}
    tasks, duplicate = replay([*entries, row])
    task = tasks[event["scope"]]
    if event["type"] == "plan" and task.plan["run"]:
        stale.checkpoint(entries, task.plan["run"], stale.DISPATCH, task.plan["facts"]["revision"])
    try:
        saved = ledger.append(path, KIND, event)
    except OSError as exc:
        if event["type"] == "stop":
            # An append can fail after the line is durable but before the
            # anchor is replaced. Do not retry, repair or claim no write.
            raise StopStatusError(event["scope"], f"Inspect the ledger and anchor. {exc}",
                                  recorded=None) from exc
        raise
    return {"schema": 1, "advisory": True, "recorded": True, "scope": event["scope"],
            "seq": saved["seq"], "type": event["type"], "duplicate": duplicate,
            "conflicts": task.conflicts + task.allowance.conflicts}


def record(repo: Path, event: dict) -> dict:
    """Append a validated fact. This command never causes the action it describes."""
    path, entries = _read(repo)
    return _append(path, entries, event)


def brief(repo: Path, scope: str, latest: dict | None = None) -> dict:
    """Resume writes only a newly supplied stop. A plain brief never writes."""
    text(scope, "scope")
    if latest is not None:
        instruction(latest)
    path, entries = _read(repo)
    tasks, _ = replay(entries)
    if scope not in tasks:
        raise ValueError(f"no saved plan for {scope}")
    saved_stop = tasks[scope].stop
    new_stop = latest is not None and latest["direction"] == "stop" and latest != saved_stop
    if new_stop:
        _append(path, entries, {"scope": scope, "type": "stop", "instruction": latest})
    # Latch a direct stop even when HEAD is unavailable. A later failure must
    # distinguish the saved instruction from the unconfirmed shutdown.
    try:
        if new_stop:
            entries = ledger.read(path)
            tasks, _ = replay(entries)
        head = revision(_git(path.parent.parent, "rev-parse", "--verify", "HEAD^{commit}"))
        return view(tasks[scope], entries, head, datetime.now(timezone.utc), latest)
    except (OSError, ValueError) as exc:
        if new_stop or saved_stop is not None:
            raise StopStatusError(scope, str(exc), recorded=True) from exc
        raise
