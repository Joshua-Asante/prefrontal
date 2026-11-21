#!/usr/bin/env python3
"""security_review_check.py: say which security-review rules a PR's diff fires.

This is next step 1 of docs/security-review.md (Joshua's rulings of 2026-11-19, quoted
there): "The checker script and its tests: rules from the config, with per-hit logging and a
fail-closed exit." It applies the mechanical rules in `.github/security-review.toml` to a
diff and reports the result. It posts nothing, clears nothing and merges nothing.

Usage:

    python scripts/security_review_check.py --base <rev> --head <rev> [--repo DIR]
    python scripts/security_review_check.py --diff FILE          # "-" reads stdin
    options: --config FILE, --format {text,json}, --json-out FILE

With --base/--head the diff is the one a PR shows: from the merge base of the two revisions
to the head. git is called with rename detection off, so a rename is a deletion plus an
addition and the result does not depend on a similarity threshold. With --diff the input is
`git diff` output (ideally made with --no-renames; see "Renames" below).

Exit codes. Anything other than 0 means the PR needs a security review:

    0   no rule fired
    10  at least one rule fired
    11  the checker could not run (section D, fail closed)

A caller must treat every other exit status (an interpreter crash, a signal, a timeout) as
11. 1, 2 and 3 are never returned on purpose, so no code means one thing here and another
elsewhere in this repository: the `prefrontal` command line (docs/plans/04-cli.md) uses 1
for "checks failed or the result was refused", 2 for a usage error and 3 for "unavailable";
1 is also Python's exit for an uncaught exception, and 2 the "block" code of a Claude Code
hook. This script is not a hook and must not be wired as one.

The report says which rules fired on one diff. It is not a merge decision and has no field
that means "eligible" or "accepted": section C flags, reviews, CI and whether an earlier
result still describes the current head are the caller's to check. A result is about the
`source.head` commit it names and nothing later.

JSON report (--format json, --json-out), schema 1:

    schema         1
    result         "no_rule_fired" | "rules_fired" | "could_not_run"
    exit_code      0 | 10 | 11, always the process exit status
    source         {"base", "head", "merge_base"}: full commit ids, or {"diff": name};
                   empty if the checker failed before it had a diff
    config_version the rules file's version, or null
    files_changed  number of files in the diff, or null
    rules_fired    rule ids in config order
    path_hits      [{"rule", "title", "file", "status", "glob"}]
    content_hits   [{"rule", "file", "line", "pattern_index", "match_length", "on", "match"}]
                   or, for a redact = true rule, only the configured redacted fields;
                   "line" is null for a deleted_file hit
    errors         why it could not run; empty unless result is "could_not_run"
    not_covered    what this check does not look at

With "could_not_run", rules_fired and the hit lists hold whatever was found before the
error and may be incomplete.

An empty diff is "could not run", from --diff and from --base/--head alike: a wrong or
swapped range, a failed download and a truncated file all look like "no changes", and a PR
with nothing in it has nothing to merge.

What it applies:

  * Section A, path rules: a rule fires when a file whose old or new path matches one of the
    rule's globs is added, changed, deleted, renamed, copied or has its mode changed.
  * Section B, content rules: `on = "added"` patterns are searched in added lines and
    `on = "removed"` patterns in removed lines, for files under the rule's `paths`.
    `on = "deleted_file"` patterns are searched in the path of a deleted file, one hit per
    file. Patterns are Python `re`, used with `re.search` on the line without its newline.
  * Section D, fail closed: an unreadable or malformed config, an unknown config key, an
    unreadable or malformed diff, a git failure or any other error gives exit 11. No error
    is ever reported as "no rule fired".

Section C (a flag by any agent or reviewer, cleared only by Joshua) is workflow behaviour
and is not in this script. Nor are the merge-eligibility conditions.

Glob syntax, as the config file documents it, matched one path segment at a time:

    *    any run of characters within one segment (also none)
    ?    exactly one character within one segment
    **   as a whole segment: any number of whole segments, also zero
    a leading **/ therefore means "in any directory", the root included

`**` mixed with other characters in one segment (`a**`, `**.py`) is not in the documented
syntax, so it is a config error. Matching ignores case, because a Windows or macOS
checkout reads `agents.md` as `AGENTS.md`; a leading dot is not special. Because `**` also matches zero segments, `scripts/**` matches a file named exactly
`scripts` as well as everything under the directory.

Logging contract (docs/security-review.md, section B). Each content hit gives the rule id,
file, line number, pattern index, match length and matched text. A hit from a rule with
`redact = true` gives ONLY the fields named in the config's `[logging].redacted_fields`:
no matched text and no other text from the line, in the JSON or in the summary. Error
messages name a diff line by its number and never quote it, for the same reason.

Renames. A diff made with rename detection may be passed with --diff. Then both paths count
for path rules, added lines are logged under the new path and removed lines under the old
one, a content rule applies if either path is under its `paths`, and the old path counts as
a deleted file. Lines git judged unchanged in a rename are not in such a diff, so they are
not searched; --base/--head does not have that gap.

Limits, stated so nobody reads a pass as more than it is:

  * The config and this script should come from the trusted base branch, not from the PR
    head: a PR could otherwise edit its own rules. The caller chooses (--config); the
    workflow in next step 2 has to get this right.
  * A --diff input is trusted to be the whole diff. A file entry cut off before its first
    hunk, a hunk cut short and a missing final newline are all exit 11, but a file cut
    cleanly between two files (or between a mode change and the content change after it)
    looks complete. --base/--head has no such gap, so the workflow should prefer it.
  * A binary file in a --diff input cannot be searched, so it fails closed. With
    --base/--head git is told to treat every file as text, so nothing is skipped and a
    `.gitattributes` entry cannot hide a file from the content rules.
  * A pattern is searched line by line and as written: a secret or a call split across
    lines, built by concatenation, or reached through an alias is not seen. The content
    rules catch the plain form; the path rules and the reviews carry the rest.
  * It reads no PR comments, labels, reviews or markers. Text in a diff that imitates a
    review marker or a clearing comment changes nothing here, and checking who wrote a
    real one is the workflow's job.
  * Patterns run without a time limit. The caller sets one; a timeout is exit 11 to it.
"""
from __future__ import annotations

import argparse
import functools
import json
import os
import re
import subprocess
import sys
import tomllib
import traceback
from dataclasses import dataclass, field
from pathlib import Path

EXIT_NO_RULE_FIRED = 0
EXIT_RULES_FIRED = 10
EXIT_COULD_NOT_RUN = 11

RESULT_BY_EXIT = {
    EXIT_NO_RULE_FIRED: "no_rule_fired",
    EXIT_RULES_FIRED: "rules_fired",
    EXIT_COULD_NOT_RUN: "could_not_run",
}

SCHEMA = 1
SUPPORTED_CONFIG_VERSION = 1
DEFAULT_CONFIG = Path(__file__).resolve().parents[1] / ".github" / "security-review.toml"

TOP_KEYS = {"version", "logging", "path_rule", "content_rule"}
LOGGING_KEYS = {"redacted_fields"}
PATH_RULE_KEYS = {"id", "title", "globs"}
CONTENT_RULE_KEYS = {"id", "title", "redact", "on", "paths", "patterns"}
ON_VALUES = ("added", "removed", "deleted_file")
# The only fields a redacted hit can carry. None of them holds text from the matched line.
REDACTABLE_FIELDS = ("rule", "file", "line", "pattern_index", "match_length")

SUMMARY_MATCH_LIMIT = 160


class CheckerError(Exception):
    """The checker cannot give an answer. Always ends in EXIT_COULD_NOT_RUN."""


# ---------------------------------------------------------------------------------------
# Globs
# ---------------------------------------------------------------------------------------

def _segment_regex(segment: str) -> re.Pattern[str]:
    out = []
    for char in segment:
        if char == "*":
            out.append("[^/]*")
        elif char == "?":
            out.append("[^/]")
        else:
            out.append(re.escape(char))
    # Case is ignored: a Windows or macOS checkout reads `agents.md` as AGENTS.md and
    # `Scripts/x.py` as a file in scripts/, so a case variant must fire the same rules.
    return re.compile("".join(out), re.DOTALL | re.IGNORECASE)


@dataclass(frozen=True)
class Glob:
    text: str
    segments: tuple  # each item is "**" (any number of whole segments) or a compiled regex

    def matches(self, path: str) -> bool:
        return _match_segments(self.segments, tuple(path.split("/")))


def compile_glob(text: object) -> Glob:
    """Compile one glob of the config's documented syntax, or raise CheckerError."""
    if not isinstance(text, str) or not text:
        raise CheckerError(f"glob must be a non-empty string, got {text!r}")
    parts = text.split("/")
    segments: list = []
    for part in parts:
        if part == "":
            raise CheckerError(f"glob {text!r} has an empty segment (leading, trailing or "
                               "doubled slash)")
        if part in (".", ".."):
            raise CheckerError(f"glob {text!r} has a {part!r} segment")
        if part == "**":
            segments.append("**")
        elif "**" in part:
            raise CheckerError(f"glob {text!r}: '**' must be a whole path segment")
        else:
            segments.append(_segment_regex(part))
    return Glob(text, tuple(segments))


@functools.lru_cache(maxsize=65536)
def _match_segments(globs: tuple, parts: tuple) -> bool:
    if not globs:
        return not parts
    head, rest = globs[0], globs[1:]
    if head == "**":
        # Zero segments, or swallow one and try again.
        return _match_segments(rest, parts) or (bool(parts) and _match_segments(globs, parts[1:]))
    return bool(parts) and head.fullmatch(parts[0]) is not None and _match_segments(rest, parts[1:])


# ---------------------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------------------

@dataclass(frozen=True)
class PathRule:
    id: str
    title: str
    globs: tuple


@dataclass(frozen=True)
class ContentRule:
    id: str
    title: str
    redact: bool
    on: str
    paths: tuple
    patterns: tuple  # compiled


@dataclass(frozen=True)
class Config:
    version: int
    redacted_fields: tuple
    path_rules: tuple
    content_rules: tuple


def _check_keys(table: object, allowed: set, where: str) -> dict:
    if not isinstance(table, dict):
        raise CheckerError(f"config: {where} must be a table")
    unknown = sorted(set(table) - allowed)
    if unknown:
        raise CheckerError(f"config: unknown key(s) {unknown} in {where}")
    missing = sorted(allowed - set(table))
    if missing:
        raise CheckerError(f"config: missing key(s) {missing} in {where}")
    return table


def _string(value: object, where: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise CheckerError(f"config: {where} must be a non-empty string")
    return value


def _string_list(value: object, where: str) -> list:
    if not isinstance(value, list) or not value:
        raise CheckerError(f"config: {where} must be a non-empty list")
    return [_string(item, f"{where}[{i}]") for i, item in enumerate(value)]


def _globs(value: object, where: str) -> tuple:
    try:
        return tuple(compile_glob(glob) for glob in _string_list(value, where))
    except CheckerError as exc:
        if str(exc).startswith("config:"):
            raise
        raise CheckerError(f"config: {where}: {exc}") from exc


def _rule_tables(data: dict, key: str) -> list:
    tables = data[key]
    if not isinstance(tables, list) or not tables:
        raise CheckerError(f"config: at least one [[{key}]] is required")
    return tables


def parse_config(text: str) -> Config:
    """Parse and strictly validate the rules file. Any surprise is a CheckerError."""
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise CheckerError(f"config: not valid TOML: {exc}") from exc
    _check_keys(data, TOP_KEYS, "the top level")
    version = data["version"]
    if type(version) is not int or version != SUPPORTED_CONFIG_VERSION:
        raise CheckerError(f"config: version {version!r} is not supported "
                           f"(this checker reads version {SUPPORTED_CONFIG_VERSION})")

    logging = _check_keys(data["logging"], LOGGING_KEYS, "[logging]")
    fields = _string_list(logging["redacted_fields"], "logging.redacted_fields")
    bad = sorted(set(fields) - set(REDACTABLE_FIELDS))
    if bad:
        raise CheckerError(f"config: logging.redacted_fields names {bad}; a redacted hit can "
                           f"only carry {list(REDACTABLE_FIELDS)}")
    if len(set(fields)) != len(fields):
        raise CheckerError("config: logging.redacted_fields has a duplicate")

    seen: set = set()

    def rule_id(table: dict, where: str) -> str:
        ident = _string(table["id"], f"{where}.id")
        if ident in seen:
            raise CheckerError(f"config: duplicate rule id {ident!r}")
        seen.add(ident)
        return ident

    path_rules = []
    for i, table in enumerate(_rule_tables(data, "path_rule")):
        where = f"path_rule[{i}]"
        _check_keys(table, PATH_RULE_KEYS, where)
        ident = rule_id(table, where)
        globs = _globs(table["globs"], f"{ident}.globs")
        path_rules.append(PathRule(ident, _string(table["title"], f"{ident}.title"), globs))

    content_rules = []
    for i, table in enumerate(_rule_tables(data, "content_rule")):
        where = f"content_rule[{i}]"
        _check_keys(table, CONTENT_RULE_KEYS, where)
        ident = rule_id(table, where)
        if type(table["redact"]) is not bool:
            raise CheckerError(f"config: {ident}.redact must be true or false")
        if table["on"] not in ON_VALUES:
            raise CheckerError(f"config: {ident}.on must be one of {list(ON_VALUES)}")
        paths = _globs(table["paths"], f"{ident}.paths")
        patterns = []
        for j, pattern in enumerate(_string_list(table["patterns"], f"{ident}.patterns")):
            try:
                patterns.append(re.compile(pattern))
            except re.error as exc:
                raise CheckerError(f"config: {ident}.patterns[{j}] is not a valid regex: "
                                   f"{exc}") from exc
        content_rules.append(ContentRule(ident, _string(table["title"], f"{ident}.title"),
                                         table["redact"], table["on"], paths, tuple(patterns)))

    return Config(version, tuple(fields), tuple(path_rules), tuple(content_rules))


def load_config(path: Path) -> Config:
    try:
        text = Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise CheckerError(f"config: cannot read {path}: {type(exc).__name__}") from exc
    return parse_config(text)


# ---------------------------------------------------------------------------------------
# Diff parsing
# ---------------------------------------------------------------------------------------

@dataclass
class FileChange:
    old_path: str | None = None
    new_path: str | None = None
    status: str = "modified"  # added, deleted, modified, renamed, copied
    binary: bool = False
    added: list = field(default_factory=list)    # (line number in the new file, text)
    removed: list = field(default_factory=list)  # (line number in the old file, text)

    @property
    def paths(self) -> tuple:
        return tuple(dict.fromkeys(p for p in (self.old_path, self.new_path) if p is not None))


_HUNK = re.compile(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
_C_ESCAPES = {"a": 7, "b": 8, "t": 9, "n": 10, "v": 11, "f": 12, "r": 13, '"': 34, "\\": 92}
# Extended header lines that carry nothing the rules need.
_INDEX = re.compile(r"index ([0-9a-f]{4,64})\.\.([0-9a-f]{4,64})(?: [0-7]{6})?")
# git's id for an empty file, as SHA-1 and as SHA-256. A file added or deleted with no
# hunk is only believable when its index line names this blob.
_EMPTY_BLOBS = ("e69de29bb2d1d6434b8b29ae775ad8c2e48c5391",
                "473a0f4c3be8a93681a267e3b1e9a7dcda1185436fe141f7749120a303721813")


def _unquote(token: str, lineno: int) -> tuple:
    """Decode one git C-quoted path at the start of `token`. Returns (path, rest)."""
    out = bytearray()
    i = 1
    while i < len(token):
        char = token[i]
        if char == '"':
            return out.decode("utf-8", "surrogateescape"), token[i + 1:]
        if char == "\\":
            nxt = token[i + 1:i + 2]
            if nxt in _C_ESCAPES:
                out.append(_C_ESCAPES[nxt])
                i += 2
                continue
            octal = token[i + 1:i + 4]
            if len(octal) == 3 and all(c in "01234567" for c in octal) and int(octal, 8) < 256:
                out.append(int(octal, 8))
                i += 4
                continue
            raise CheckerError(f"diff line {lineno}: bad escape in a quoted path")
        out.extend(char.encode("utf-8", "surrogateescape"))
        i += 1
    raise CheckerError(f"diff line {lineno}: unterminated quoted path")


def _path_token(token: str, lineno: int) -> str:
    """A whole header value that is one path, quoted or not."""
    if token.startswith('"'):
        path, rest = _unquote(token, lineno)
        if rest:
            raise CheckerError(f"diff line {lineno}: text after a quoted path")
        return path
    return token


def _strip_prefix(path: str, prefix: str, lineno: int) -> str:
    if not path.startswith(prefix) or len(path) == len(prefix):
        raise CheckerError(f"diff line {lineno}: path does not start with {prefix!r}")
    return path[len(prefix):]


def _side_path(token: str, prefix: str, lineno: int) -> str | None:
    """The path on a '--- ' or '+++ ' line; None for /dev/null."""
    if not token.startswith('"') and token.endswith("\t"):
        token = token[:-1]  # git adds a tab after an unquoted path that contains a space
    if token == "/dev/null":
        return None
    return _strip_prefix(_path_token(token, lineno), prefix, lineno)


def _git_header_paths(rest: str, lineno: int) -> tuple:
    """Paths from 'diff --git <a> <b>', or (None, None) when the line alone is ambiguous
    (two different unquoted paths: the rename or copy lines that follow settle it)."""
    if rest.startswith('"'):
        first, remainder = _unquote(rest, lineno)
        if not remainder.startswith(" "):
            raise CheckerError(f"diff line {lineno}: malformed 'diff --git' line")
        second = _path_token(remainder[1:], lineno)
    elif rest.endswith('"') and ' "' in rest:
        cut = rest.index(' "')
        first, second = rest[:cut], _path_token(rest[cut + 1:], lineno)
    else:
        middle = len(rest) // 2
        if len(rest) % 2 == 0 or rest[middle] != " ":
            return None, None
        first, second = rest[:middle], rest[middle + 1:]
        if first[:2] != "a/" or second[:2] != "b/" or first[2:] != second[2:]:
            return None, None
    return _strip_prefix(first, "a/", lineno), _strip_prefix(second, "b/", lineno)


def _set_path(change: FileChange, side: str, value: str | None, lineno: int) -> None:
    current = getattr(change, side)
    if current is not None and value is not None and current != value:
        raise CheckerError(f"diff line {lineno}: path disagrees with an earlier header line")
    setattr(change, side, value if value is not None else current)


def _is_empty_blob(ident: str | None) -> bool:
    return ident is not None and any(blob.startswith(ident) for blob in _EMPTY_BLOBS)


def _is_complete(change: FileChange, seen: dict) -> bool:
    """Whether the record says what changed. A file header with nothing after it is what a
    diff cut off before the first hunk looks like, and must not pass as "no content"."""
    if seen["hunks"] or change.binary:
        return True
    old_id, new_id = seen.get("index", (None, None))
    if change.status == "added":
        return _is_empty_blob(new_id)                     # an empty file was added
    if change.status == "deleted":
        return _is_empty_blob(old_id)                     # an empty file was deleted
    if change.status in ("renamed", "copied"):
        return seen.get("similarity") == "100%"           # moved with no content change
    return "old_mode" in seen and "new_mode" in seen and "index" not in seen  # mode only


def _finish(change: FileChange, saw_sides: tuple, seen: dict, lineno: int) -> FileChange:
    old_null, new_null = saw_sides
    if not _is_complete(change, seen):
        raise CheckerError(f"diff line {lineno}: this file's entry has no hunk and is not a "
                           "complete metadata-only change (a truncated diff?)")
    if change.status == "added":
        change.old_path = None
    elif change.status == "deleted":
        change.new_path = None
    if old_null and change.status != "added":
        raise CheckerError(f"diff line {lineno}: '--- /dev/null' on a file not marked new")
    if new_null and change.status != "deleted":
        raise CheckerError(f"diff line {lineno}: '+++ /dev/null' on a file not marked deleted")
    want_old = change.status != "added"
    want_new = change.status != "deleted"
    if (want_old and change.old_path is None) or (want_new and change.new_path is None):
        raise CheckerError(f"diff line {lineno}: could not work out the file's path")
    for path in change.paths:
        if path.startswith("/") or any(part in ("", ".", "..") for part in path.split("/")):
            raise CheckerError(f"diff line {lineno}: path is not a normal repository path")
    return change


def parse_diff(text: str) -> list:
    """Parse `git diff` output into FileChange records. Anything unexpected raises
    CheckerError, naming the diff line by number only."""
    if text and not text.endswith("\n"):
        raise CheckerError("the diff does not end with a newline (a truncated diff?)")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    changes: list = []
    change: FileChange | None = None
    sides = [False, False]   # saw '--- /dev/null', saw '+++ /dev/null'
    start = 0
    old_left = new_left = 0  # lines the current hunk still owes
    old_no = new_no = 0
    in_hunk = False
    seen: dict = {"hunks": 0}  # what the current file's entry has shown so far
    can_note = False         # a '\ No newline at end of file' line may follow

    def close(lineno: int) -> None:
        nonlocal change
        if in_hunk:
            raise CheckerError(f"diff line {lineno}: a hunk ends before its line counts say")
        if change is not None:
            changes.append(_finish(change, tuple(sides), seen, start))
        change = None

    for lineno, line in enumerate(lines, 1):
        if in_hunk:
            marker = line[:1]
            if marker == "+" and new_left:
                change.added.append((new_no, line[1:]))
                new_no += 1
                new_left -= 1
            elif marker == "-" and old_left:
                change.removed.append((old_no, line[1:]))
                old_no += 1
                old_left -= 1
            elif marker == " " and old_left and new_left:
                old_no += 1
                new_no += 1
                old_left -= 1
                new_left -= 1
            elif marker == "\\" and can_note:
                can_note = False
                continue
            else:
                raise CheckerError(f"diff line {lineno}: not a valid line of its hunk")
            can_note = True
            in_hunk = bool(old_left or new_left)
            continue

        if line.startswith("\\") and can_note:
            can_note = False
            continue
        can_note = False

        if line.startswith("diff --git "):
            close(lineno)
            change, sides, start, seen = FileChange(), [False, False], lineno, {"hunks": 0}
            change.old_path, change.new_path = _git_header_paths(line[len("diff --git "):],
                                                                 lineno)
            continue
        if change is None:
            raise CheckerError(f"diff line {lineno}: expected a 'diff --git' header")

        hunk = _HUNK.match(line)
        if hunk:
            if change.binary:
                raise CheckerError(f"diff line {lineno}: a hunk in a file marked binary")
            if not ("minus" in seen and "plus" in seen):
                raise CheckerError(f"diff line {lineno}: a hunk before the '---' and '+++' "
                                   "lines")
            old_no, new_no = int(hunk[1]), int(hunk[3])
            old_left = 1 if hunk[2] is None else int(hunk[2])
            new_left = 1 if hunk[4] is None else int(hunk[4])
            in_hunk = bool(old_left or new_left)
            seen["hunks"] += 1
            continue
        if seen["hunks"]:
            raise CheckerError(f"diff line {lineno}: unexpected line after a hunk")

        if line.startswith("--- "):
            value = _side_path(line[4:], "a/", lineno)
            sides[0] = value is None
            seen["minus"] = True
            _set_path(change, "old_path", value, lineno)
        elif line.startswith("+++ "):
            value = _side_path(line[4:], "b/", lineno)
            sides[1] = value is None
            seen["plus"] = True
            _set_path(change, "new_path", value, lineno)
        elif line.startswith("new file mode "):
            change.status = "added"
        elif line.startswith("deleted file mode "):
            change.status = "deleted"
        elif line.startswith(("rename from ", "copy from ")):
            change.status = "renamed" if line.startswith("rename") else "copied"
            _set_path(change, "old_path", _path_token(line.split(" ", 2)[2], lineno), lineno)
        elif line.startswith(("rename to ", "copy to ")):
            change.status = "renamed" if line.startswith("rename") else "copied"
            _set_path(change, "new_path", _path_token(line.split(" ", 2)[2], lineno), lineno)
        elif line.startswith("Binary files ") or line == "GIT binary patch":
            change.binary = True
        elif change.binary:
            continue  # the body of a 'GIT binary patch'
        elif line.startswith("index "):
            index = _INDEX.fullmatch(line)
            if index is None or "index" in seen:
                raise CheckerError(f"diff line {lineno}: malformed or repeated 'index' line")
            seen["index"] = (index[1], index[2])
        elif line.startswith(("old mode ", "new mode ")):
            seen[line[:8].replace(" ", "_")] = True
        elif line.startswith("similarity index "):
            seen["similarity"] = line[len("similarity index "):]
        elif line.startswith("dissimilarity index "):
            continue
        else:
            raise CheckerError(f"diff line {lineno}: unrecognised line")

    close(len(lines) + 1)
    return changes


# ---------------------------------------------------------------------------------------
# Applying the rules
# ---------------------------------------------------------------------------------------

def _first_glob(globs: tuple, path: str) -> str | None:
    for glob in globs:
        if glob.matches(path):
            return glob.text
    return None


def _covered(rule: ContentRule, paths: tuple) -> bool:
    return any(_first_glob(rule.paths, path) is not None for path in paths)


def _content_hit(config: Config, rule: ContentRule, file: str, line: int | None,
                 index: int, match: re.Match) -> dict:
    hit = {
        "rule": rule.id,
        "file": file,
        "line": line,
        "pattern_index": index,
        "match_length": len(match.group(0)),
    }
    if rule.redact:
        # Only the configured fields. Nothing below may add text from the line.
        return {name: hit[name] for name in config.redacted_fields}
    hit["on"] = rule.on
    hit["match"] = match.group(0)
    return hit


def _search(config: Config, rule: ContentRule, file: str, numbered: list) -> list:
    hits = []
    for number, text in numbered:
        for index, pattern in enumerate(rule.patterns):
            match = pattern.search(text)
            if match:
                hits.append(_content_hit(config, rule, file, number, index, match))
    return hits


def evaluate(config: Config, changes: list) -> dict:
    """Apply every rule to the parsed diff. Returns path hits, content hits and errors."""
    path_hits: list = []
    content_hits: list = []
    errors: list = []
    fired: set = set()  # kept apart from the hits: a redacted hit may omit "rule"

    def search(rule: ContentRule, file: str, numbered: list) -> None:
        hits = _search(config, rule, file, numbered)
        if hits:
            fired.add(rule.id)
            content_hits.extend(hits)

    for change in changes:
        for rule in config.path_rules:
            for path in change.paths:
                glob = _first_glob(rule.globs, path)
                if glob is not None:
                    fired.add(rule.id)
                    path_hits.append({"rule": rule.id, "title": rule.title, "file": path,
                                      "status": change.status, "glob": glob})
        unread = []
        for rule in config.content_rules:
            if rule.on == "deleted_file":
                gone = change.old_path if change.status in ("deleted", "renamed") else None
                if gone is not None and _covered(rule, (gone,)):
                    # One hit per file: patterns are searched in the path.
                    search(rule, gone, [(None, gone)])
                continue
            if not _covered(rule, change.paths):
                continue
            if rule.on == "added" and change.new_path is not None:
                if change.binary:
                    unread.append(rule.id)
                search(rule, change.new_path, change.added)
            elif rule.on == "removed" and change.old_path is not None:
                if change.binary:
                    unread.append(rule.id)
                search(rule, change.old_path, change.removed)
        if unread:
            errors.append(f"binary change to {_show(change.paths[-1])}: its content could "
                          f"not be read, so {', '.join(unread)} could not be applied")
    order = [rule.id for rule in config.path_rules + config.content_rules]
    return {"rules_fired": [ident for ident in order if ident in fired], "path_hits": path_hits,
            "content_hits": content_hits, "errors": errors}


# ---------------------------------------------------------------------------------------
# Getting the diff
# ---------------------------------------------------------------------------------------

def _git(repo: Path, args: list) -> bytes:
    env = {k: v for k, v in os.environ.items()
           if k not in ("GIT_EXTERNAL_DIFF", "GIT_DIFF_OPTS")}
    env["LC_ALL"] = "C"
    try:
        done = subprocess.run(["git", "-C", str(repo), "-c", "core.quotePath=false", *args],
                              capture_output=True, env=env, check=False)
    except OSError as exc:
        raise CheckerError(f"git could not be started: {type(exc).__name__}") from exc
    if done.returncode != 0:
        detail = done.stderr.decode("utf-8", "replace").strip().splitlines()
        raise CheckerError(f"git {args[0]} failed with exit {done.returncode}"
                           + (f": {detail[0][:200]}" if detail else ""))
    return done.stdout


def _resolve(repo: Path, rev: str, name: str) -> str:
    if not rev or rev.startswith("-"):
        raise CheckerError(f"--{name} is not a revision")
    out = _git(repo, ["rev-parse", "--verify", "--quiet", "--end-of-options",
                      rev + "^{commit}"]).decode("ascii", "replace").strip()
    if not re.fullmatch(r"[0-9a-f]{40,64}", out):
        raise CheckerError(f"--{name} did not resolve to one commit")
    return out


def diff_from_git(repo: Path, base: str, head: str) -> tuple:
    """Return (diff text, base sha, head sha, merge-base sha) for what a PR would show."""
    base_sha = _resolve(repo, base, "base")
    head_sha = _resolve(repo, head, "head")
    merge_base = _git(repo, ["merge-base", base_sha, head_sha]).decode("ascii", "replace").strip()
    if not re.fullmatch(r"[0-9a-f]{40,64}", merge_base):
        raise CheckerError("git merge-base did not return one commit")
    raw = _git(repo, ["diff", "--no-color", "--no-ext-diff", "--no-textconv", "--no-renames",
                      "--text", "--unified=0", "--no-relative", "--ignore-submodules=none",
                      "--src-prefix=a/", "--dst-prefix=b/", merge_base, head_sha, "--"])
    return raw.decode("utf-8", "surrogateescape"), base_sha, head_sha, merge_base


def diff_from_file(source: str) -> str:
    try:
        raw = sys.stdin.buffer.read() if source == "-" else Path(source).read_bytes()
    except OSError as exc:
        raise CheckerError(f"cannot read the diff: {type(exc).__name__}") from exc
    if not raw.strip():
        # An empty file is what a failed download or a wrong path looks like.
        raise CheckerError("the diff is empty; --diff needs a diff with at least one file")
    return raw.decode("utf-8", "surrogateescape")


# ---------------------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------------------

def _show(text: object) -> str:
    """ASCII, one line, safe to print: plain when harmless, JSON-quoted otherwise."""
    text = str(text)
    if re.fullmatch(r"[A-Za-z0-9_./@+=,:*?-]+", text):
        return text
    return json.dumps(text)


def _show_match(text: str) -> str:
    if len(text) > SUMMARY_MATCH_LIMIT:
        extra = len(text) - SUMMARY_MATCH_LIMIT
        return json.dumps(text[:SUMMARY_MATCH_LIMIT]) + f" (+{extra} more characters)"
    return json.dumps(text)


def build_report(exit_code: int, *, source: dict | None = None, config: Config | None = None,
                 files: int | None = None, found: dict | None = None,
                 errors: list | None = None) -> dict:
    found = found or {"rules_fired": [], "path_hits": [], "content_hits": [], "errors": []}
    return {
        "schema": SCHEMA,
        "result": RESULT_BY_EXIT[exit_code],
        "exit_code": exit_code,
        "source": source or {},
        "config_version": config.version if config else None,
        "files_changed": files,
        "rules_fired": found["rules_fired"],
        "path_hits": found["path_hits"],
        "content_hits": found["content_hits"],
        "errors": list(errors if errors is not None else found["errors"]),
        "not_covered": "section C flags and the merge-eligibility conditions",
    }


def render_text(report: dict) -> str:
    """The short human summary. ASCII only; a redacted hit shows metadata only."""
    result = report["result"]
    if result == "could_not_run":
        head = "NEEDS SECURITY REVIEW: the checker could not run (fail closed, section D)"
    elif result == "rules_fired":
        head = "NEEDS SECURITY REVIEW: rules fired: " + ", ".join(report["rules_fired"])
    else:
        head = "no rule fired"
    lines = [f"security-review check: {head}"]
    source = report["source"]
    if source.get("head"):
        lines.append(f"diff: merge base {source['merge_base'][:12]} to head "
                     f"{source['head'][:12]} (base {source['base'][:12]})")
    elif source.get("diff"):
        lines.append(f"diff: {_show(source['diff'])}")
    if report["files_changed"] is not None:
        lines.append(f"files changed: {report['files_changed']}")
    for error in report["errors"]:
        lines.append(f"error: {error}")
    if result == "could_not_run" and report["rules_fired"]:
        lines.append("rules that fired before the error: " + ", ".join(report["rules_fired"]))
    for hit in report["path_hits"]:
        lines.append(f"{hit['rule']} ({hit['title']}): {_show(hit['file'])} {hit['status']} "
                     f"[glob {_show(hit['glob'])}]")
    for hit in report["content_hits"]:
        if "match" not in hit:
            parts = [f"{name}={_show(hit[name])}" for name in hit if name != "rule"]
            lines.append(f"{hit.get('rule', '?')} [redacted] " + " ".join(parts))
            continue
        where = _show(hit["file"]) + ("" if hit["line"] is None else f":{hit['line']}")
        lines.append(f"{hit['rule']} {where} {hit['on']} pattern {hit['pattern_index']}: "
                     f"{_show_match(hit['match'])}")
    lines.append("not covered by this check: " + report["not_covered"])
    return "\n".join(lines) + "\n"


def _emit(report: dict, fmt: str, json_out: str | None) -> None:
    as_json = json.dumps(report, indent=2, ensure_ascii=True) + "\n"
    if json_out:
        Path(json_out).write_text(as_json, encoding="ascii")
    sys.stdout.write(as_json if fmt == "json" else render_text(report))
    sys.stdout.flush()


# ---------------------------------------------------------------------------------------
# Command line
# ---------------------------------------------------------------------------------------

class _Parser(argparse.ArgumentParser):
    def error(self, message):  # argparse would exit 2; a bad call is "could not run"
        raise CheckerError(f"bad arguments: {message}")


def _arguments(argv: list) -> argparse.Namespace:
    parser = _Parser(prog="security_review_check.py", add_help=False,
                     description="Report which security-review rules a diff fires.")
    parser.add_argument("--base")
    parser.add_argument("--head")
    parser.add_argument("--diff")
    parser.add_argument("--repo", default=".")
    parser.add_argument("--config", default=str(DEFAULT_CONFIG))
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--json-out")
    args = parser.parse_args(argv)
    if args.diff is not None:
        if args.base is not None or args.head is not None:
            raise CheckerError("bad arguments: give --diff, or --base and --head, not both")
    elif args.base is None or args.head is None:
        raise CheckerError("bad arguments: give --base and --head, or --diff")
    return args


def check(args: argparse.Namespace) -> dict:
    config = load_config(Path(args.config))
    if args.diff is not None:
        text = diff_from_file(args.diff)
        source = {"diff": "stdin" if args.diff == "-" else args.diff}
    else:
        text, base, head, merge_base = diff_from_git(Path(args.repo), args.base, args.head)
        source = {"base": base, "head": head, "merge_base": merge_base}
    changes = parse_diff(text)
    if not changes:
        raise CheckerError("the diff has no file changes; an empty diff is never a pass")
    found = evaluate(config, changes)
    if found["errors"]:
        code = EXIT_COULD_NOT_RUN
    elif found["path_hits"] or found["content_hits"]:
        code = EXIT_RULES_FIRED
    else:
        code = EXIT_NO_RULE_FIRED
    return build_report(code, source=source, config=config, files=len(changes), found=found)


def main(argv: list | None = None) -> int:
    """Run the check. Every failure, expected or not, returns EXIT_COULD_NOT_RUN."""
    argv = sys.argv[1:] if argv is None else argv
    # Read before parsing, so that a bad call still reports in the format asked for.
    wants_json = "--format=json" in argv or any(
        pair == ("--format", "json") for pair in zip(argv, argv[1:]))
    fmt, json_out = ("json" if wants_json else "text"), None
    try:
        args = _arguments(argv)
        fmt, json_out = args.format, args.json_out
        report = check(args)
        _emit(report, fmt, json_out)
        return report["exit_code"]
    except Exception as exc:  # fail closed: an error is never "no rule fired"
        if isinstance(exc, CheckerError):
            message = str(exc)
        else:
            # The type and where it was raised, not the message: an exception's text can
            # quote the data it choked on, and that data may be a line holding a secret.
            frame = traceback.extract_tb(exc.__traceback__)[-1]
            message = (f"internal error: {type(exc).__name__} at "
                       f"{Path(frame.filename).name}:{frame.lineno}")
        try:
            _emit(build_report(EXIT_COULD_NOT_RUN, errors=[message]), fmt, json_out)
        except Exception:  # the report itself could not be written; the exit code stands
            pass
        return EXIT_COULD_NOT_RUN


if __name__ == "__main__":
    sys.exit(main())
