"""Audit of a worker session's transcript: did it reach beyond its sandbox?

A worker is told to stay inside its sandbox tree and to use no web tool, no subagent, no
repository tool and no network command. This module reads the session's transcript events
and returns one verdict:

* ``contaminated`` if any call breaks that, whatever the call returned;
* otherwise ``unknown`` if the transcript is incomplete or shows no tool call at all;
* otherwise ``clean``.

Only ``clean`` episodes are scored.

This detects; it does not prevent. A probe session in the limited-network environment
reached the public source three ways, so there is no isolation to rely on. The shell rules
read command text, so an unusual form can get past them: they catch the plain forms of a
reach, not a determined one. It is an accident guard, not a boundary.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

ALLOWED_TOOLS = frozenset({
    "Bash", "Read", "Edit", "Write", "MultiEdit", "Glob", "Grep",
    "TodoWrite", "TaskCreate", "TaskUpdate", "TaskList", "TaskGet",
})

SHELL_RULES = (
    ("network program", re.compile(r"(?<![\w./-])(curl|wget|gh|ssh|scp|nc|ncat|telnet|ftp)(?![\w-])")),
    ("git remote read", re.compile(
        r"(?<![\w-])git\b[^|;&\n]*?(?<![\w-])(clone|fetch|pull|ls-remote|remote|submodule)(?![\w-])")),
    ("package installer", re.compile(r"(?<![\w./-])(pip|pip3|uv|npm|apt|apt-get|conda)(?![\w-])")),
    ("web address", re.compile(r"https?://", re.IGNORECASE)),
    ("network module", re.compile(r"(?<![\w.])(urllib|http\.client|requests|socket|httpx|aiohttp)(?![\w])")),
    ("code host", re.compile(r"github\.com|githubusercontent", re.IGNORECASE)),
)


@dataclass(frozen=True)
class ToolCall:
    name: str
    input: dict
    from_subagent: bool


def tool_calls(events) -> list[ToolCall]:
    """Every tool call in a transcript, in order.

    ``events`` is the list a session's event listing returns, or the object that wraps it
    (``{"ccr": {"data": [...]}}`` or ``{"data": [...]}``). Events of other kinds are skipped.
    """
    if isinstance(events, dict):
        events = events.get("ccr", events).get("data", [])
    calls: list[ToolCall] = []
    for event in events:
        assistant = event.get("assistant") if isinstance(event, dict) else None
        if not isinstance(assistant, dict):
            continue
        inner = assistant.get("internal_anthropic_catchall", assistant)
        content = (inner.get("message") or {}).get("content") or []
        from_subagent = inner.get("parent_tool_use_id") is not None
        for block in content:
            if isinstance(block, dict) and block.get("type") == "tool_use":
                calls.append(ToolCall(str(block.get("name")), block.get("input") or {},
                                      from_subagent))
    return calls


def shell_findings(command: str) -> list[str]:
    """The rules a shell command breaks, by name. Empty when it breaks none."""
    return [name for name, pattern in SHELL_RULES if pattern.search(command)]


def audit(calls: list[ToolCall], complete: bool) -> dict:
    """The verdict for one transcript.

    ``complete`` is the caller's statement that every page of the transcript was read.
    """
    reasons: list[str] = []
    for index, call in enumerate(calls, start=1):
        if call.from_subagent:
            reasons.append(f"call {index}: subagent activity ({call.name})")
        if call.name not in ALLOWED_TOOLS:
            reasons.append(f"call {index}: tool outside the allowed set ({call.name})")
        elif call.name == "Bash":
            for finding in shell_findings(str(call.input.get("command", ""))):
                reasons.append(f"call {index}: {finding} in a shell command")
    if reasons:
        verdict = "contaminated"
    elif not complete or not calls:
        verdict = "unknown"
    else:
        verdict = "clean"
    return {"verdict": verdict, "reasons": reasons, "calls": len(calls), "complete": complete}
