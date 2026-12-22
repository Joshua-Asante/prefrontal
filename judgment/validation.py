"""Small, strict checks shared by the input and replay boundaries."""
from __future__ import annotations

import re
from datetime import datetime


def fields(value, required: str, optional: str = "", *, name: str = "input") -> None:
    if not isinstance(value, dict) or any(not isinstance(key, str) for key in value):
        raise ValueError(f"{name} must be an object with string keys")
    missing = set(required.split()) - value.keys()
    unknown = value.keys() - set((required + " " + optional).split())
    if missing or unknown:
        raise ValueError(f"{name}: missing {sorted(missing)}, unknown {sorted(unknown)}")


def text(value, name: str) -> str:
    if not isinstance(value, str) or not value.strip() or "\x00" in value:
        raise ValueError(f"{name} must be nonempty text")
    value.encode("utf-8")  # Reject lone surrogates before a record can be written.
    return value


def names(value, name: str) -> list[str]:
    if not isinstance(value, list):
        raise ValueError(f"{name} must be a list")
    items = [text(item, name) for item in value]
    if len(set(items)) != len(items):
        raise ValueError(f"duplicate item in {name}")
    return items


def choice(value, allowed: str, name: str) -> str:
    if value not in allowed.split():
        raise ValueError(f"{name} must be one of {allowed}")
    return value


def flag(value, name: str) -> bool:
    if type(value) is not bool:
        raise ValueError(f"{name} must be a boolean")
    return value


def number(value, name: str, minimum: int = 0) -> int:
    if type(value) is not int or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")
    return value


def revision(value) -> str:
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", text(value, "revision")):
        raise ValueError("expected a full commit ID")
    return value


def instant(value) -> datetime:
    stamp = datetime.fromisoformat(text(value, "timestamp"))
    if stamp.tzinfo is None:
        raise ValueError("timestamps must include a UTC offset")
    return stamp
