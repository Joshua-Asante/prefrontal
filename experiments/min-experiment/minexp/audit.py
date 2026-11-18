"""Audit of a worker session's transcript: did it reach beyond its sandbox?

A worker is told to stay inside its sandbox tree and to use no web tool, no subagent, no
repository tool and no network command. This module reads the session's transcript events
and returns one verdict:

* ``contaminated`` if any call breaks that, whatever the call returned;
* otherwise ``unknown`` if the transcript is incomplete, shows no tool call at all, or no
  sandbox root was given to place file accesses against;
* otherwise ``clean``.

Only ``clean`` episodes are scored.

File accesses are placed against the sandbox root. A path the file tools name must resolve
inside it, and so must an absolute path in a shell command, apart from a short list of system
locations. A worker that reads a file elsewhere on its machine, such as held-out checks, is
contaminated even though no unusual command was involved.

This detects; it does not prevent. A probe session in the limited-network environment
reached the public source three ways, so there is no isolation to rely on. The shell rules
read command text, so an unusual form can get past them: they catch the plain forms of a
reach, not a determined one. It is an accident guard, not a boundary.

One piece of text is removed before the shell rules run: the attribution trailer the cloud
session adds to every commit message, ``Claude-Session: https://claude.ai/code/session_<id>``.
Without that, its address matched the web-address rule and its path matched the
absolute-path rule, so every worker that committed was audited ``contaminated`` (episode
t1-a1, 2026-11-16). Only that exact form is removed. A network program, a network module or
any other address in the same command is still a finding.

An absolute path counts only where a path can begin. That is read from the command's
lexical context, not from the character before the slash: the start of a shell word or a
quoted string, a heredoc body's word, an expansion, a ``NAME=`` or ``--option=`` prefix, or a
``:``/``,``-separated list that holds only paths so far. A slash inside other text is not a
path. Episode t2-a1 (2026-11-18) was audited ``contaminated`` on the ``/X/`` of
``sed 's/...dict(EMPTY_STATE)/X/'``, a replacement string that only looked like a path; any
sed, regex or code text did the same. A heredoc body counts as shell code only when a shell
(``sh``, ``bash``, ``zsh``, ``dash``, ``ksh``) reads it. After an expansion, the path continues
the expansion's value where the command itself sets it (episode t1-a2 wrote its scratch tests
to ``$S/...`` after ``S=/tmp/...``); where the value cannot be known, the path counts only if
it starts at a top-level directory such as ``/home``.

What this rule does not read as a path, and why that is accepted:

* a slash inside a word that began with other text, which names a relative path or a glob
  (``'a'/etc``, ``*/etc``, ``x:/etc``) or starts a comment (``#/etc``);
* the tail after an expansion whose value the command does not set, unless the tail starts at
  a top-level directory (``$X/data/f`` with ``X`` set elsewhere is missed);
* a value assembled by a command substitution inside an assignment (``S=$(echo /etc)``).

The last two are determined forms, which this audit does not claim to catch.
"""
from __future__ import annotations

import posixpath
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
    ("home directory or parent path", re.compile(r"(?<![\w.])~|\$\{?HOME\b|(?<![\w.])\.\.(?![\w.])")),
)

# The argument names in which each file tool carries a path.
PATH_ARGUMENTS = {"Read": ("file_path",), "Edit": ("file_path",), "Write": ("file_path",),
                  "MultiEdit": ("file_path",), "Glob": ("path", "pattern"), "Grep": ("path",)}
# Absolute paths a shell command may name outside the sandbox: interpreters, the null device
# and scratch space. None of them holds task material on a worker's machine.
SYSTEM_PREFIXES = ("/dev/null", "/usr/", "/bin/", "/opt/", "/tmp/")
# The cloud session's commit attribution: exactly this form, nothing looser.
ATTRIBUTION_TRAILER = re.compile(r"Claude-Session: https://claude\.ai/code/session_[A-Za-z0-9]+")
# Every run that starts with a slash. Whether it is a path is decided by _as_path.
ABSOLUTE_PATH = re.compile(r"/(?:[\w.@+-]+/)*[\w.@+-]*")
# Where a path can begin. In shell code a word ends at whitespace and at these operators. A
# heredoc body is shell code only when a shell reads it; any other body is text another
# program reads, such as Python source, and there a word ends only at whitespace.
SHELL_BREAKS = frozenset(" \t\n;|&<>()`")
SHELLS = frozenset({"sh", "bash", "zsh", "dash", "ksh"})
HEREDOC = re.compile(r"(?<!<)<<(?!<)(-?)[ \t]*(['\"]?)([A-Za-z_]\w*)\2")
# What may stand before a path within its own word or string.
WORD_NAME = re.compile(r"-{0,2}[A-Za-z_][\w.-]*")
EXPANSIONS = re.compile(
    r"(?:\$\{[^}]*\}|\$[A-Za-z_]\w*|\$[0-9@*#?$!-]|\$\(\([^)]*\)\)|\$\([^)]*\))+")
PATH_LIST = re.compile(r"(?:-{0,2}[A-Za-z_][\w.-]*=|\{)?(?:/[^\s:,]*[:,])+")


def _heredoc_reader(command: str, operator: int) -> str:
    """The program that reads the heredoc whose ``<<`` is at ``operator``: the first word of
    its simple command, without a directory."""
    start = max(command.rfind(mark, 0, operator) for mark in ("\n", ";", "|", "&", "(", "`"))
    words = command[start + 1:operator].split()
    words = [word for word in words if "=" not in word.split("/")[0]]  # skip VAR=value
    return words[0].rsplit("/", 1)[-1] if words else ""


def _heredoc_bodies(command: str) -> list[tuple[int, int]]:
    """The ``(start, end)`` offsets of each heredoc body that a program other than a shell
    reads. A body a shell reads is shell code and is left to the ordinary rules."""
    bodies: list[tuple[int, int]] = []
    resume = 0
    for match in HEREDOC.finditer(command):
        if match.start() < resume:
            continue
        newline = command.find("\n", match.end())
        if newline < 0:
            break
        tag, strip_tabs = match.group(3), match.group(1) == "-"
        line_start, end = newline + 1, len(command)
        resume = end
        while line_start < len(command):
            line_end = command.find("\n", line_start)
            line_end = len(command) if line_end < 0 else line_end
            line = command[line_start:line_end]
            if (line.lstrip("\t") if strip_tabs else line) == tag:
                end, resume = line_start, line_end
                break
            line_start = line_end + 1
        if _heredoc_reader(command, match.start()) not in SHELLS:
            bodies.append((newline + 1, end))
    return bodies


def _segment_before(command: str, bodies: list[tuple[int, int]], start: int) -> str:
    """The text between the start of the current word, or of the open quoted string, and
    ``start``, with quote characters removed."""
    quote, word, opened = None, 0, 0
    index = 0
    while index < start:
        char = command[index]
        body = next(((a, b) for a, b in bodies if a <= index < b), None)
        if any(index in (a, b) for a, b in bodies):
            quote, word = None, index
        if quote == "'":
            if char == "'":
                quote = None
        elif quote == '"':
            if char == "\\":
                index += 1
            elif char == '"':
                quote = None
        elif char == "\\":
            index += 1
        elif char in "'\"":
            quote, opened = char, index
        elif body is not None:
            if char in " \t":
                word = index + 1
        elif char in SHELL_BREAKS:
            word = index + 1
        if body is not None and char == "\n":
            quote, word = None, index + 1
        index += 1
    segment = command[opened + 1:start] if quote else command[word:start]
    return segment.replace("'", "").replace('"', "").replace("\\", "")


# Top-level directories. A path that starts at one of these after an expansion this module
# cannot resolve is read as absolute: the expansion may well be empty.
ROOT_DIRECTORIES = frozenset({"home", "root", "etc", "var", "mnt", "srv", "media", "proc",
                              "sys", "run", "boot", "Users", "Volumes", "private"})
VARIABLE = re.compile(r"\$\{?([A-Za-z_]\w*)\}?")


def _resolve(command: str, start: int, segment: str) -> str | None:
    """The value of the expansion ``segment`` that stands before ``start``, where it can be
    known from the command itself; ``None`` where it cannot."""
    if re.fullmatch(r"\$\(\s*pwd\s*\)", segment):
        return "."
    if segment.startswith("$(mktemp"):
        return "/tmp"
    variable = VARIABLE.fullmatch(segment)
    if variable is None:
        return None
    name = variable.group(1)
    assigned = None
    for found in re.finditer(rf"(?<![\w$]){name}=(\"[^\"]*\"|'[^']*'|[^\s;&|]*)", command[:start]):
        assigned = found.group(1).strip("'\"")
    if assigned is not None:
        return assigned
    return {"PWD": ".", "TMPDIR": "/tmp"}.get(name)


def _substitution_before(command: str, start: int) -> str | None:
    """The ``$(...)`` that ends just before ``start``, if one does."""
    if start == 0 or command[start - 1] != ")":
        return None
    depth = 0
    for index in range(start - 1, -1, -1):
        if command[index] == ")":
            depth += 1
        elif command[index] == "(":
            depth -= 1
            if depth == 0:
                return command[index - 1:start] if index > 0 and command[index - 1] == "$" else None
    return None


def _as_path(command: str, bodies: list[tuple[int, int]], start: int, token: str) -> str | None:
    """The path a slash-run at ``start`` names, or ``None`` where it is not a path.

    A path begins at the start of a shell word or of a quoted string; after ``NAME=``,
    ``-o=`` or ``--option=``; after ``{`` that opens a brace list; or after ``:`` or ``,`` that
    follow such a start and paths only, as in ``PATH=/a:/b`` or ``{/a,/b}``. After an
    expansion it continues the expansion's value: that value is used where the command itself
    sets it (an earlier ``NAME=value``, ``$PWD``, ``$(pwd)``, ``$TMPDIR``, ``$(mktemp ...)``).
    Where it cannot be known, the run counts as absolute only if it starts at a top-level
    directory such as ``/home``. Anywhere else, such as inside a sed expression, a regular
    expression or code, a slash does not start a path.
    """
    segment = _segment_before(command, bodies, start)
    if segment == "":
        segment = _substitution_before(command, start) or ""
    if segment.strip("/") in ("", "{"):
        return token
    if segment.endswith("=") and WORD_NAME.fullmatch(segment[:-1]):
        return token
    if segment[-1] in ":," and PATH_LIST.fullmatch(segment) is not None:
        return token
    if EXPANSIONS.fullmatch(segment):
        value = _resolve(command, start, segment)
        if value is not None:
            return value.rstrip("/") + token
        first = token.strip("/").split("/")[0]
        return token if first in ROOT_DIRECTORIES else None
    return None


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


def outside(path: str, sandbox_root: str) -> bool:
    """True when ``path`` names somewhere outside the sandbox root.

    A relative path is taken from the root. Nothing is looked up on disk: the path is
    normalised as text, so ``a/../../b`` is outside and a symlink is not followed.
    """
    path = path.strip()
    if path.startswith("~") or "$HOME" in path or "${HOME" in path:
        return True
    root = posixpath.normpath(sandbox_root)
    resolved = posixpath.normpath(posixpath.join(root, path))
    return not (resolved == root or resolved.startswith(root.rstrip("/") + "/"))


def shell_findings(command: str, sandbox_root: str | None = None) -> list[str]:
    """The rules a shell command breaks, by name. Empty when it breaks none.

    With a sandbox root, an absolute path outside it and outside the system locations is
    also a finding. The cloud session's attribution trailer is removed first; see the module
    docstring.
    """
    command = ATTRIBUTION_TRAILER.sub("", command)
    findings = [name for name, pattern in SHELL_RULES if pattern.search(command)]
    if sandbox_root is not None:
        bodies = _heredoc_bodies(command)
        for match in ABSOLUTE_PATH.finditer(command):
            token = _as_path(command, bodies, match.start(), match.group(0))
            if token is None:
                continue
            if token in ("/", "/dev/null") or token.startswith(SYSTEM_PREFIXES):
                continue
            if outside(token, sandbox_root):
                findings.append("path outside the sandbox")
                break
    return findings


def audit(calls: list[ToolCall], complete: bool, sandbox_root: str | None = None) -> dict:
    """The verdict for one transcript.

    ``complete`` is the caller's statement that every page of the transcript was read.
    ``sandbox_root`` is the worker repository's path on the worker's machine. Without it no
    file access can be placed, so the verdict cannot be ``clean``.
    """
    reasons: list[str] = []
    for index, call in enumerate(calls, start=1):
        if call.from_subagent:
            reasons.append(f"call {index}: subagent activity ({call.name})")
        if call.name not in ALLOWED_TOOLS:
            reasons.append(f"call {index}: tool outside the allowed set ({call.name})")
        elif call.name == "Bash":
            for finding in shell_findings(str(call.input.get("command", "")), sandbox_root):
                reasons.append(f"call {index}: {finding} in a shell command")
        elif sandbox_root is not None:
            for argument in PATH_ARGUMENTS.get(call.name, ()):
                value = call.input.get(argument)
                if isinstance(value, str) and value and outside(value, sandbox_root):
                    reasons.append(f"call {index}: {call.name} outside the sandbox ({argument})")
    notes = [] if sandbox_root is not None else [
        "no sandbox root was given, so file accesses could not be placed"]
    if reasons:
        verdict = "contaminated"
    elif not complete or not calls or sandbox_root is None:
        verdict = "unknown"
    else:
        verdict = "clean"
    return {"verdict": verdict, "reasons": reasons, "notes": notes, "calls": len(calls),
            "complete": complete}
