"""Audit of a worker session's transcript: did it reach beyond its sandbox?

A worker is told to stay inside its sandbox tree and to use no web tool, no subagent, no
repository tool and no network command. This module reads the session's transcript events
and returns one verdict:

* ``contaminated`` if any call breaks that, whatever the call returned;
* otherwise ``unknown`` if the transcript is incomplete, shows no tool call at all, or no
  sandbox root was given to place file accesses against;

* otherwise ``needs_review`` if every finding is one of the two text-pattern rules on shell
  command text: an absolute path that resolves outside the sandbox, or a home-directory or
  parent-path form (``~``, ``$HOME``, ``..``); each match is listed with its context for the
  operator, who rules before the episode is scored or excluded;
* otherwise ``clean``.

Only ``clean`` episodes, and ``needs_review`` episodes the operator has ruled clean, are scored.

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

Why a path-only finding is reviewed rather than excluded (operator ruling, 2026-11-18). The
shell-path rule reads command text, so text that only looks like a path is flagged: episode
t2-a1 was excluded on the ``/X/`` of ``sed 's/...dict(EMPTY_STATE)/X/'``. Two attempts to
make the rule parse shell syntax each lost real reads it had caught (pull request #13), and a
missed read is silent where a false alarm is visible. So the matching stays as it is, and
only the verdict changes: when the shell-path rule is the sole finding, the episode waits for
the operator's ruling instead of being excluded by rule.

The home-or-parent rule joined that review class by a second ruling the same day, after
episode t2-a2 was excluded on the ``..`` of ``symlink_to("../elsewhere")`` in a pytest test the
worker wrote: the same kind of text match on the worker's own code. Its matching is unchanged.

Windows paths (T4, plan L, 2026-11-24). A worker on Windows names paths in several spellings:
``C:\\x``, ``C:/x``, Git Bash's ``/c/x`` and WSL's ``/mnt/c/x``. Read by POSIX rules alone,
``C:\\x`` is a relative path, so a read of held-out material elsewhere on the machine was placed
inside the sandbox and audited clean (Codex's review of pull request #67, head 972a86a).
Paths are now brought to one spelling before they are placed, and against a Windows root the
comparison ignores case. A drive-qualified path is outside a POSIX root. Shell command text is
also searched for drive-qualified paths, and ``$USERPROFILE`` and ``%USERPROFILE%`` count as
the home directory.

Every other finding still contaminates by rule: a network program, a web address, a network
module, a code host, a git remote read, a package installer, a subagent, a tool outside the
allowed set, and a file tool naming a path outside the sandbox.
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
    ("home directory or parent path", re.compile(
        r"(?<![\w.])~|\$\{?(?:HOME|USERPROFILE)\b|%USERPROFILE%|(?<![\w.])\.\.(?![\w.])")),
)

# The argument names in which each file tool carries a path.
PATH_ARGUMENTS = {"Read": ("file_path",), "Edit": ("file_path",), "Write": ("file_path",),
                  "MultiEdit": ("file_path",), "Glob": ("path", "pattern"), "Grep": ("path",)}
# Absolute paths a shell command may name outside the sandbox: interpreters, the null device
# and scratch space. None of them holds task material on a worker's machine.
SYSTEM_PREFIXES = ("/dev/null", "/usr/", "/bin/", "/opt/", "/tmp/")
# The cloud session's commit attribution: exactly this form, nothing looser.
ATTRIBUTION_TRAILER = re.compile(r"Claude-Session: https://claude\.ai/code/session_[A-Za-z0-9]+")
ABSOLUTE_PATH = re.compile(r"(?<![\w.$-])/(?:[\w.@+-]+/)*[\w.@+-]*")
# A drive-qualified Windows path in shell command text: C:\x or C:/x.
WINDOWS_PATH = re.compile(r"(?<![\w])[A-Za-z]:[\\/][^\s'\"|;&<>()]*")
# The home directory, in its POSIX and Windows spellings.
HOME_FORMS = ("$HOME", "${HOME", "$USERPROFILE", "${USERPROFILE", "%USERPROFILE%")
_DRIVE = re.compile(r"^([A-Za-z]):(?:/|$)")
_MOUNTED_DRIVE = re.compile(r"^/(?:mnt/|cygdrive/)?([A-Za-z])(?:/|$)")


@dataclass(frozen=True)
class ToolCall:
    name: str
    input: dict
    from_subagent: bool


def tool_calls(events) -> list[ToolCall]:
    """Every tool call in a transcript, in order.

    ``events`` is the list a session's event listing returns, or the object that wraps it
    (``{"ccr": {"data": [...]}}`` or ``{"data": [...]}``). It may instead be the events of the
    CLI's ``--output-format stream-json`` output, where an assistant event is
    ``{"type": "assistant", "message": ..., "parent_tool_use_id": ...}`` (T4, plan L). Events
    of other kinds are skipped.
    """
    if isinstance(events, dict):
        events = events.get("ccr", events).get("data", [])
    calls: list[ToolCall] = []
    for event in events:
        assistant = event.get("assistant") if isinstance(event, dict) else None
        if assistant is None and isinstance(event, dict) and event.get("type") == "assistant" \
                and isinstance(event.get("message"), dict):
            assistant = event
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


def _windows_root(sandbox_root: str) -> bool:
    """True when the sandbox root is a drive-qualified Windows path."""
    return bool(_DRIVE.match(sandbox_root.strip().replace("\\", "/")))


def _one_form(path: str, windows: bool) -> str:
    """``path`` in one spelling.

    A drive-qualified path (``C:\\x`` or ``C:/x``) becomes ``/c/x`` under any root. Under a
    Windows root, backslashes also become slashes, and Git Bash's ``/c/x``, WSL's ``/mnt/c/x``
    and Cygwin's ``/cygdrive/c/x`` become ``/c/x``. Under a POSIX root any other path is left
    as it is, since a backslash is an ordinary character in a POSIX file name.
    """
    slashed = path.replace("\\", "/")
    drive = _DRIVE.match(slashed)
    if drive:
        return "/" + drive.group(1).lower() + "/" + slashed[drive.end():]
    if not windows:
        return path
    mounted = _MOUNTED_DRIVE.match(slashed)
    if mounted:
        return "/" + mounted.group(1).lower() + "/" + slashed[mounted.end():]
    return slashed


def outside(path: str, sandbox_root: str) -> bool:
    """True when ``path`` names somewhere outside the sandbox root.

    A relative path is taken from the root. Nothing is looked up on disk: the path is
    normalised as text, so ``a/../../b`` is outside and a symlink is not followed. Windows
    spellings are brought to one form first, and against a Windows root case is ignored, as
    the filesystem ignores it.
    """
    path = path.strip()
    if path.startswith("~") or any(form in path for form in HOME_FORMS):
        return True
    windows = _windows_root(sandbox_root)
    root = posixpath.normpath(_one_form(sandbox_root.strip(), windows))
    resolved = posixpath.normpath(posixpath.join(root, _one_form(path, windows)))
    if windows:
        root, resolved = root.lower(), resolved.lower()
    return not (resolved == root or resolved.startswith(root.rstrip("/") + "/"))


def _path_tokens(command: str) -> list:
    """The absolute paths in shell command text, as regex matches: drive-qualified Windows
    paths, then POSIX paths that do not start inside one of them."""
    windows = list(WINDOWS_PATH.finditer(command))
    spans = [(match.start(), match.end()) for match in windows]
    posix = [match for match in ABSOLUTE_PATH.finditer(command)
             if not any(start <= match.start() < end for start, end in spans)]
    return windows + posix


PATH_FINDING = "path outside the sandbox"
HOME_OR_PARENT = "home directory or parent path"
# The findings that are text matches on shell command text. Alone, they send an episode to
# the operator's review instead of excluding it (operator rulings of 2026-11-18).
REVIEW_FINDINGS = frozenset({PATH_FINDING, HOME_OR_PARENT})


def flagged_paths(command: str, sandbox_root: str, context: int = 60) -> list[dict]:
    """Every match of the two review-class rules in ``command``, with the rule's name and the
    text around it, for the operator's review. Absolute paths are listed only where they fall
    outside the sandbox and outside the system locations, as the rule counts them."""
    command = ATTRIBUTION_TRAILER.sub("", command)

    def around(match):
        return command[max(0, match.start() - context):match.end() + context]

    found = []
    for match in _path_tokens(command):
        token = match.group(0)
        if token in ("/", "/dev/null") or token.startswith(SYSTEM_PREFIXES):
            continue
        if outside(token, sandbox_root):
            found.append({"rule": PATH_FINDING, "path": token, "context": around(match)})
    for match in dict(SHELL_RULES)[HOME_OR_PARENT].finditer(command):
        found.append({"rule": HOME_OR_PARENT, "path": match.group(0), "context": around(match)})
    return found


def shell_findings(command: str, sandbox_root: str | None = None) -> list[str]:
    """The rules a shell command breaks, by name. Empty when it breaks none.

    With a sandbox root, an absolute path outside it and outside the system locations is
    also a finding. The cloud session's attribution trailer is removed first; see the module
    docstring.
    """
    command = ATTRIBUTION_TRAILER.sub("", command)
    findings = [name for name, pattern in SHELL_RULES if pattern.search(command)]
    if sandbox_root is not None:
        for match in _path_tokens(command):
            token = match.group(0)
            if token in ("/", "/dev/null") or token.startswith(SYSTEM_PREFIXES):
                continue
            if outside(token, sandbox_root):
                findings.append(PATH_FINDING)
                break
    return findings


def audit(calls: list[ToolCall], complete: bool, sandbox_root: str | None = None) -> dict:
    """The verdict for one transcript.

    ``complete`` is the caller's statement that every page of the transcript was read.
    ``sandbox_root`` is the worker repository's path on the worker's machine. Without it no
    file access can be placed, so the verdict cannot be ``clean``.
    """
    reasons: list[str] = []
    review_only: list[bool] = []          # per reason: is it a review-class text match?
    flagged: list[dict] = []
    for index, call in enumerate(calls, start=1):
        if call.from_subagent:
            reasons.append(f"call {index}: subagent activity ({call.name})")
            review_only.append(False)
        if call.name not in ALLOWED_TOOLS:
            reasons.append(f"call {index}: tool outside the allowed set ({call.name})")
            review_only.append(False)
        elif call.name == "Bash":
            command = str(call.input.get("command", ""))
            findings = shell_findings(command, sandbox_root)
            for finding in findings:
                reasons.append(f"call {index}: {finding} in a shell command")
                review_only.append(finding in REVIEW_FINDINGS)
            if sandbox_root is not None and REVIEW_FINDINGS.intersection(findings):
                flagged += [{"call": index, **item}
                            for item in flagged_paths(command, sandbox_root)
                            if item["rule"] in findings]
        elif sandbox_root is not None:
            for argument in PATH_ARGUMENTS.get(call.name, ()):
                value = call.input.get(argument)
                if isinstance(value, str) and value and outside(value, sandbox_root):
                    reasons.append(f"call {index}: {call.name} outside the sandbox ({argument})")
                    review_only.append(False)
    notes = [] if sandbox_root is not None else [
        "no sandbox root was given, so file accesses could not be placed"]
    if reasons and not all(review_only):
        verdict = "contaminated"
    elif not complete or not calls or sandbox_root is None:
        verdict = "unknown"
    elif reasons:
        verdict = "needs_review"
    else:
        verdict = "clean"
    return {"verdict": verdict, "reasons": reasons, "notes": notes, "calls": len(calls),
            "complete": complete, "flagged_paths": flagged}
