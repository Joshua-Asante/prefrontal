#!/usr/bin/env python3
"""guard_operator_acts.py — agent calls that would perform an operator act.

The operator is the person who runs the agents (the kit's `PRACTICE.md`). The
capability ids, their decisions and their
messages live in this file (`DECISION`, `MESSAGES`); there is no external registry.

**An accident guard, not the enforcement boundary.** This hook reads the common ways a
Claude Code session writes an operator act and puts the call in front of the operator
(``ask``) or refuses it (``deny``). It reads command text, so a determined or unusual
form gets past it (see *Not read* below). Server-side enforcement:

  * The repository setting that disallows auto-merge, if you turn it on: GitHub then
    refuses to enable auto-merge on any PR, whoever asks.
  * A branch protection rule or ruleset on ``main``, if you add one: it refuses direct and
    forced pushes to ``main`` and can require a pull request and passing checks. An admin
    bypass is within an agent's reach if the agent acts as an admin's account. And a
    credential with write access can merge a PR whose required checks are green whatever
    its reviews say: nothing server-side checks review conditions kept in writing.

Operator acts are performed by the operator through an act they already perform. When
the hook recognises one, it asks: the harness prompt is an operator interaction, which a
model's "the operator approved this" is not. A forbidden act it recognises is refused
(``deny``). One prompt names every operator act it found in the call, because one answer
approves all of them.

  * ``pr.merge``     — ask: a merge is the operator's act. The hook cannot check
                       whether a PR is ready (it sees one tool call, not the PR), so the
                       operator confirms each merge, and the agent's context lists what to
                       check first. (Prefrontal's own copy lets a pinned merge pass under
                       its operator's standing ruling; this kit asks.) The ask is given
                       **only when the merge is
                       pinned to a full 40-hex head SHA**: the GitHub MCP
                       ``merge_pull_request`` tool with ``expectedHeadSha``; ``gh pr merge
                       --match-head-commit <sha>`` (the last one given, as gh reads it); a
                       ``gh api`` call on a ``pulls/<n>/merge`` path with a ``sha`` request
                       field; or a ``mergePullRequest`` mutation whose ``expectedHeadOid``
                       argument is a SHA literal or a variable the call supplies as one (a
                       SHA in a comment or a string pins nothing, and every merge in the
                       mutation must be pinned). GitHub refuses the merge if the head moved,
                       so the merge lands exactly the head the review and CI cleared.
                       An unpinned merge is denied with the pinned form to use
                       (``pr.merge_unpinned``), and so is a ``gh api`` call whose body the
                       hook cannot read (``--input``, or a ``-F`` field read from a file): it
                       cannot prove the call is not a merge or an auto-merge. That refuses
                       a read-only ``gh api graphql --input q.json`` too. A merge call with a
                       flag the hook does not know is refused the same way: it cannot tell
                       which word is the pin. ``gh pr merge --disable-auto`` and ``--help``
                       are silent: gh disables auto-merge (or prints help) and returns
                       before merging.
  * ``pr.auto_merge``— deny: the GitHub MCP ``enable_pr_auto_merge`` tool;
                       ``gh pr merge --auto`` (unless its last value is one of pflag's
                       false spellings, which leaves a merge, judged as ``pr.merge``); an
                       ``enablePullRequestAutoMerge`` mutation.
                       Agents never use auto-merge; a merge is always pinned.
                       Server-side, the repository setting (if on) refuses it for every form.
  * ``main.direct_push`` — deny: ``git push`` with ``main`` as a destination (``main``,
                       ``HEAD:main``, ``+x:refs/heads/main``, ``--delete main``), a bulk push
                       that includes it (``--all`` / ``--branches`` / ``--mirror`` or git's
                       abbreviations of them), the matching refspec ``:``, or a glob
                       destination that covers ``main``. ``main`` takes PRs only. A push with
                       no refspec is ``main.implicit_push``; a dry run is not judged (``--dry-run`` / ``-n`` in effect after the
                       last ``--no-dry-run``): it updates nothing. A ``main`` ruleset,
                       if you add one, also refuses such a push server-side.
  * ``main.implicit_push`` — ask: a ``git push`` whose destination the hook cannot
                       see: no refspec (git pushes the current branch, or every matching
                       branch, as ``push.default`` says), or a refspec ``HEAD`` / ``@``.
                       Either can update ``main``. Name the branch (``git push origin
                       my-branch``) and the push is judged as above. A dry run is not
                       judged.
  * ``pr.merge_admin`` — ask: a pinned ``gh pr merge --admin`` (unless its last value is
                       one of pflag's false spellings). ``--admin`` asks GitHub to merge
                       past unmet requirements; it is askable so the operator can make
                       such a merge, and agents may not use it. Unpinned, it is
                       ``pr.merge_unpinned``.

**Scope — what this hook is not.** It covers the Claude Code harness only (other agents'
harnesses are not hooked). It adds a prompt where an agent session holds a credential that could
otherwise act; it does not replace branch protection, the repository settings or
keeping credentials off agent environments.

**Reading commands.** Bash and PowerShell tool commands are read with
`_shell_tokens.py` in strict mode, judging words in command position (wrappers,
``bash -c`` scripts and ``$(…)`` bodies are expanded by that module; ``pwsh`` /
``powershell`` command lines are unwrapped here; in PowerShell text a backslash is read as
a path separator and a backtick escape is resolved), so a commit message or grep pattern
that mentions ``gh pr merge`` does not prompt. ``gh`` flags are read as pflag reads them
(shorthand clusters such as ``-iX POST``, a value flag taking the next word even when it
starts with ``-``); flags before the subcommand name are read as cobra reads them while
it looks for the subcommand (only ``-h`` / ``--help`` / ``--version`` are booleans there)
and also in a looser reading kept beside it. ``git`` global flags the hook does not list
are read both as taking the next word and as not. A command the tokenizer cannot read
falls back to raw regexes over the whole text, toward refusing: unreadable text cannot
prove a pin. The complete lines before the unreadable one are also read the normal way,
because bash runs them before it reports the syntax error (`readable_prefix`). The raw
patterns do not recognise a glob refspec (``refs/heads/*``): one on a line the strict
reader cannot read is a residual, because a raw pattern for it would also deny that text
in a commit message.

**Not read (residual classes, left to the server-side boundaries above).**

  * Values the shell computes at run time: shell or PowerShell variables and
    expressions (``$b='main'; git push origin $b``), ``Invoke-Expression``,
    ``Start-Process``, ``pwsh -Command -`` (stdin), and encodings other than
    ``-EncodedCommand``.
  * PowerShell structure beyond a plain pipeline: script blocks (``1..1 |
    ForEach-Object { … }``, ``try { … } catch {}``, ``$s = { … }; & $s``) and
    dot-sourcing (``. gh pr merge …``).
  * Commands run from text or through programs the tokenizer does not unwrap: ``trap
    '…' EXIT`` bodies, a ``$(…)`` inside an unquoted heredoc body, the contents of a
    script, and acts passed as arguments to one (``./build.ps1 gh pr merge …``,
    ``pwsh -File ./build.ps1 …``), and wrappers outside its table (``doas``,
    ``stdbuf``, ``chronic``, ``watch``, ``script -c``).
  * Configuration that changes what a command does: user-defined ``gh`` / ``git``
    aliases, ``git -c alias.x=push``, ``push.default`` / ``remote.<r>.push`` /
    ``remote.<r>.mirror``, and gh or git flags this hook's tables do not list.
  * Other routes to the same effect: GitHub API writes to ``main`` other than a merge
    (a ``git/refs`` update, for example), other clients or scripts that call GitHub, and
    commands run on another machine (``ssh host '…'``, for example).

Contract: JSON on stdin (``tool_name``, ``tool_input``); on a match, Claude Code's
PreToolUse decision JSON on stdout; on anything else, nothing (a hook ``allow`` would
override the operator's permission settings). Fail-open on malformed input.
"""
from __future__ import annotations

import base64
import binascii
import fnmatch
import functools
import json
import re
import sys
from typing import NamedTuple

# Run as a script, this file's folder is sys.path[0]; `_shell_tokens.py` sits beside it.
from _shell_tokens import expand, program, readable_prefix, segments

PASS, ASK, DENY = "pass", "ask", "deny"

MCP_MERGE = "mcp__github__merge_pull_request"
MCP_AUTO_MERGE = "mcp__github__enable_pr_auto_merge"
SHELL_TOOLS = frozenset({"Bash", "PowerShell"})
_SHA = re.compile(r"[0-9a-fA-F]{40}")

# Every capability id the hook emits and its decision: the in-file capability table. A
# deny is a forbidden act (or the unpinned form of `pr.merge`); an ask is an operator act.
# A pinned merge asks: the operator confirms each merge, and the pin keeps it to the
# exact head that was reviewed. An admin merge asks too, with a stronger warning.
DECISION = {
    "pr.merge": ASK,
    "pr.merge_admin": ASK,
    "pr.merge_unpinned": DENY,
    "pr.auto_merge": DENY,
    "main.direct_push": DENY,
    "main.implicit_push": ASK,
}
_PINNED = frozenset({"pr.merge", "pr.merge_admin"})  # caps whose detail is the head SHA

MESSAGES = {
    "pr.merge_unpinned": ("Merge refused: not pinned to a head SHA (pr.merge). Re-issue it "
                          "pinned so the merge covers exact bytes.",
                          "A merge, and any approval of it, must bind to the exact head. "
                          "Re-issue the merge pinned to the full 40-hex head SHA that was "
                          "reviewed: MCP `expectedHeadSha`, `gh pr merge --match-head-commit "
                          "<sha>`, a REST `sha` field, or GraphQL `expectedHeadOid`."),
    "pr.merge": ("Pinned merge (pr.merge): confirm only if this merge is yours to make "
                 "and the PR is ready at the pinned head.",
                 "A merge is the operator's act, so this call waits for the operator. The "
                 "guard has not checked whether the PR is ready and cannot. Check against "
                 "the host now, not from memory: the required checks finished "
                 "successfully at the pinned head (pending, failed or cancelled runs do "
                 "not count); a reviewer other than the author reviewed that exact head "
                 "clean; every review thread is resolved; nothing was pushed after the "
                 "reviewed head. If any of these cannot be shown, do not merge: report "
                 "the PR as ready with its head SHA and what is missing, and stop."),
    "pr.merge_admin": ("Admin merge (pr.merge_admin): --admin asks GitHub to merge past "
                       "unmet requirements. Confirm only if you, the operator, are making "
                       "this merge.",
                       "`--admin` is never an agent's: it merges past unmet "
                       "requirements. Report the PR as ready, or what blocks it, and "
                       "stop."),
    "pr.auto_merge": ("Auto-merge is forbidden to agents (pr.auto_merge).",
                      "Agents never use auto-merge. Ask for a merge pinned to the "
                      "reviewed head SHA when the PR is ready, or report it as ready "
                      "instead."),
    "main.direct_push": ("Pushing to main is forbidden (main.direct_push): main takes PRs "
                         "only.",
                         "`main` takes changes by PR only; a direct push bypasses "
                         "review and CI. Push a branch and open a PR."),
    "main.implicit_push": ("Push with no named destination (main.implicit_push): git "
                           "will push the current branch, or every matching branch, and "
                           "that can include main. Confirm only if you know where it goes.",
                           "The guard cannot see which branch this push updates: with no "
                           "refspec, or with `HEAD` or `@`, it goes wherever the current "
                           "branch and `push.default` send it, which can be `main`. Name "
                           "the branch instead (`git push origin <branch>`); `main` takes "
                           "changes by PR only."),
}

# Details that change a hit's message; its capability and decision stay the same.
OPAQUE = "opaque"
UNREAD = "unread"
LONG = "long"  # a multi-line construct too long to read the lines after it
_DETAIL_MESSAGES = {
    ("pr.merge_unpinned", OPAQUE): (
        "Refused: the request body is in a file the guard cannot read (pr.merge / "
        "pr.auto_merge). Re-issue it with the query and fields inline.",
        "`gh api --input` and `-F name=@file` hide the request from the guard, so it "
        "cannot prove the call is not a merge or an auto-merge. Put the query and fields "
        "inline (`-f query='…'`); a merge must still pin the head SHA."),
    ("pr.merge_unpinned", UNREAD): (
        "Refused: this gh call has a flag the guard does not know, or one missing its "
        "value, so it cannot read the request or the pin (pr.merge / pr.auto_merge).",
        "The guard reads `gh` flags as gh v2.92.0 does; with an unknown flag it cannot tell "
        "an option's value from a flag, so it cannot prove the call is not an unpinned "
        "merge. Re-issue it with the documented flags only; a merge must pin the head SHA."),
    ("main.direct_push", LONG): (
        "Refused: a line of this command cannot be parsed, and a multi-line construct "
        "before it is too long for the guard to read the push after it (main.direct_push).",
        "bash runs the complete lines before a syntax error, but the guard could not read "
        "past a long multi-line `$(…)` to judge a later `git push`. Split the command or "
        "fix the unparseable line; a push must not reach main."),
    ("pr.merge_unpinned", LONG): (
        "Refused: a line of this command cannot be parsed, and a multi-line construct "
        "before it is too long for the guard to read the merge after it (pr.merge).",
        "bash runs the complete lines before a syntax error, but the guard could not read "
        "past a long multi-line `$(…)` to judge a later merge. Split the command or fix "
        "the unparseable line; a merge must pin the head SHA."),
}

class Hit(NamedTuple):
    """One operator or forbidden act found in a call."""

    cap: str
    detail: str | None = None  # the pinned head SHA for `_PINNED`; a message detail otherwise

    @property
    def decision(self) -> str:
        return DECISION[self.cap]


_MERGE_PATH = re.compile(r"pulls/+[^/\s]+/+merge\b", re.IGNORECASE)
_FALLBACK = (
    (re.compile(r"\bgh\b.*\bpr\s+merge\b.*--auto\b"), "pr.auto_merge"),
    (re.compile(r"enablePullRequestAutoMerge"), "pr.auto_merge"),
    (re.compile(r"\bgh\b.*\bpr\s+merge\b"), "pr.merge_unpinned"),
    (re.compile(_MERGE_PATH.pattern + r"|mergePullRequest", re.IGNORECASE),
     "pr.merge_unpinned"),
    (re.compile(r"\bgit\b[^;&|\n]*\bpush\b[^;&|\n]*(?:[\s:+'\"](?:(?:refs/)?heads/)?main"
                r"(?![\w./:-])|\s--(?:all?|b[a-z]*|m[a-z]*)(?![\w-])|\s\+?:(?=[\s'\"]|$))"),
     "main.direct_push"),
)

# Flag tables: long name -> (shorthand, takes a value), as `--help` lists them. gh
# v2.92.0 (`gh api --help`, `gh pr merge --help`, inherited flags included).
_GH_API_FLAGS = {
    "cache": ("", True), "field": ("F", True), "header": ("H", True),
    "hostname": ("", True), "include": ("i", False), "input": ("", True),
    "jq": ("q", True), "method": ("X", True), "paginate": ("", False),
    "preview": ("p", True), "raw-field": ("f", True), "silent": ("", False),
    "slurp": ("", False), "template": ("t", True), "verbose": ("", False),
    "help": ("h", False)}
_GH_MERGE_FLAGS = {
    "admin": ("", False), "author-email": ("A", True), "auto": ("", False),
    "body": ("b", True), "body-file": ("F", True), "delete-branch": ("d", False),
    "disable-auto": ("", False), "match-head-commit": ("", True), "merge": ("m", False),
    "rebase": ("r", False), "squash": ("s", False), "subject": ("t", True),
    "repo": ("R", True), "help": ("h", False)}
_GH_TRUE = frozenset({"1", "t", "T", "TRUE", "true", "True"})  # pflag's true spellings
_GH_FALSE = frozenset({"0", "f", "F", "FALSE", "false", "False"})  # and its false ones
_GRAPHQL_ENDPOINT = re.compile(r"(^|/)graphql/?(\?|$)", re.IGNORECASE)
_GIT_GLOBAL_VALUES = frozenset({"-C", "-c", "--git-dir", "--work-tree", "--namespace",
                                "--config-env", "--exec-path", "--attr-source",
                                "--super-prefix"})
_GIT_GLOBAL_BOOLS = frozenset({"-p", "-P", "--paginate", "--no-pager", "--bare",
                               "--no-replace-objects", "--literal-pathspecs",
                               "--glob-pathspecs", "--noglob-pathspecs",
                               "--icase-pathspecs", "--no-optional-locks", "--no-advice",
                               "-v", "--version", "-h", "--help"})
# Push options that take their value as the next word. `--signed` and
# `--force-with-lease` take one only after `=`, and `--force-if-includes` none.
_GIT_PUSH_VALUES = frozenset({"-o", "--push-option", "--receive-pack", "--exec",
                              "--repo", "--recurse-submodules"})
_GIT_PUSH_SHORT_BOOLS = frozenset("vqnfud46")  # `git push -h`: the short booleans
_GIT_BULK_PUSH = ("all", "branches", "mirror")  # git accepts any unambiguous prefix
# Every `git push` long option (`git push -h`, git 2.50): what a `--no-<prefix>` must be
# unique among before git reads it as the negation of one.
_GIT_PUSH_LONG = ("all", "atomic", "branches", "delete", "dry-run", "exec", "follow-tags",
                  "force", "force-if-includes", "force-with-lease", "ipv4", "ipv6",
                  "mirror", "no-verify", "porcelain", "progress", "prune", "push-option",
                  "quiet", "receive-pack", "recurse-submodules", "repo", "set-upstream",
                  "signed", "tags", "thin", "verbose", "verify")
_MAIN = frozenset({"main", "heads/main", "refs/heads/main"})


# pwsh 7.6 and Windows PowerShell 5.1 command-line parameters (`pwsh -?`, `powershell
# -?`), with each alias that is not a prefix of its name: what the parameter does with
# the words after it. A typed name may be any prefix; every parameter it could name is
# taken, and one that names none (pwsh then fails) is read as a switch and as taking a value.
_PS_PARAMS = {
    "command": "command", "commandwithargs": "command", "cwa": "command",
    "file": "file", "encodedcommand": "encoded", "ec": "encoded",
    "configurationfile": "value", "configurationname": "value", "custompipename": "value",
    "encodedarguments": "value", "ea": "value", "executionpolicy": "value", "ep": "value",
    "inputformat": "value", "if": "value", "outputformat": "value", "of": "value",
    "psconsolefile": "value", "settingsfile": "value", "version": "value",
    "windowstyle": "value", "workingdirectory": "value", "wd": "value",
    "help": "switch", "?": "switch", "interactive": "switch", "login": "switch",
    "mta": "switch", "sta": "switch", "noexit": "switch", "nologo": "switch",
    "noninteractive": "switch", "noprofile": "switch", "noprofileloadtime": "switch",
    "namedpipeservermode": "switch", "servermode": "switch", "socketservermode": "switch",
    "sshservermode": "switch"}
# A PowerShell backtick escape: `` `u{…} ``, a line break (continuation), or one character.
_PS_ESCAPE = re.compile(r"`(u\{[0-9A-Fa-f]{1,6}\}|\r\n|[\s\S])")
_PS_CONTROL = {"n": "\n", "r": "\n", "t": "\t", "0": " ", "a": " ", "b": " ", "e": " ",
               "f": " ", "v": " "}
_PS_PLAIN = re.compile(r"[\w.,:=@+%/-]")  # characters with no meaning to the POSIX reader

# GraphQL lexical grammar, enough to tell arguments from comments and strings.
_GQL_TOKEN = re.compile(
    r'(?P<skip>[\s,﻿]+|#[^\n\r]*)'
    r'|(?P<block>"""(?:\\"""|(?!""")[\s\S])*""")'
    r'|(?P<str>"(?:\\.|[^"\\\n\r])*")'
    r'|(?P<var>\$[_A-Za-z][_0-9A-Za-z]*)'
    r'|(?P<name>[_A-Za-z][_0-9A-Za-z]*)'
    r'|(?P<num>-?[0-9][_0-9A-Za-z.+-]*)'
    r'|(?P<punct>\.\.\.|[!&():=@\[\]{|}])')
_OPEN, _CLOSE = frozenset("([{"), frozenset(")]}")


def _command_paths(args: list[str], values: frozenset[str], bools: frozenset[str],
                   depth: int) -> list[tuple[int, ...]]:
    """Every way a cobra program could pick its first `depth` command words from `args`,
    as their indices. While it looks for subcommands cobra skips a flag's value: a
    ``-x`` or ``--name`` written without ``=`` takes the next word unless it is a boolean.
    A flag the guard knows is read that way; any other is read both ways."""
    paths, seen, todo = set(), set(), [(0, ())]
    while todo:
        state = todo.pop()
        if state in seen:
            continue
        seen.add(state)
        i, picked = state
        if len(picked) == depth or i >= len(args) or args[i] == "--":
            paths.add(picked)
            continue
        arg = args[i]
        if arg and not arg.startswith("-"):
            todo.append((i + 1, picked + (i,)))
            continue
        takes = "=" not in arg and (arg.startswith("--") or len(arg) == 2)
        if takes and arg not in bools:
            todo.append((i + 2, picked))
        if not takes or arg not in values:
            todo.append((i + 1, picked))
    return sorted(paths)


def _without(args: list[str], indices: tuple[int, ...]) -> list[str]:
    return [arg for i, arg in enumerate(args) if i not in indices]


class _Parsed(NamedTuple):
    options: list[tuple[str, str]]  # (long name, value) in command-line order
    words: list[str]                # positional arguments
    unread: bool                    # a flag the table does not know, or one missing its value


def _pflag(args: list[str], table: dict) -> _Parsed:
    """`args` read as pflag (gh) reads them against `table`. A value flag takes the
    rest of its shorthand cluster (``-XPOST``, ``-f=k=v``) or else the next word, even
    one that starts with ``-``; a boolean takes none; ``--`` ends the flags."""
    shorts = {short: name for name, (short, _) in table.items() if short}
    options: list[tuple[str, str]] = []
    words: list[str] = []
    unread, i = False, 0
    while i < len(args):
        arg, i = args[i], i + 1
        if arg == "--":
            words += args[i:]
            break
        if len(arg) < 2 or arg[0] != "-":
            words.append(arg)
        elif arg[1] == "-":
            name, eq, value = arg[2:].partition("=")
            spec = table.get(name)
            if spec is None or (not eq and spec[1] and i >= len(args)):
                unread = True
            elif eq:
                options.append((name, value))
            elif spec[1]:
                options.append((name, args[i]))
                i += 1
            else:
                options.append((name, "true"))
        else:
            rest = arg[1:]
            while rest:
                name, rest = shorts.get(rest[0]), rest[1:]
                if name is None or (table[name][1] and not rest and i >= len(args)):
                    unread = True
                    break
                if len(rest) > 1 and rest[0] == "=":
                    value, rest = rest[1:], ""
                elif not table[name][1]:
                    value = "true"
                elif rest:
                    value, rest = rest, ""
                else:
                    value, i = args[i], i + 1
                options.append((name, value))
    return _Parsed(options, words, unread)


def _merge_hit(sha: object) -> Hit:
    if isinstance(sha, str) and _SHA.fullmatch(sha):
        return Hit("pr.merge", sha)
    return Hit("pr.merge_unpinned")


def _judge_pr_merge(args: list[str]) -> list[Hit]:
    parsed = _pflag(args, _GH_MERGE_FLAGS)
    value = dict(parsed.options)  # pflag: the last occurrence wins
    # An `--auto` whose last value is not one of pflag's false spellings is auto-merge
    # (a value gh cannot parse is refused the same way); an explicit false is a merge.
    if ("auto" in value and value["auto"] not in _GH_FALSE) or (
            parsed.unread and any(a == "--auto" or a.startswith("--auto=") for a in args)):
        return [Hit("pr.auto_merge")]
    if parsed.unread:
        return [Hit("pr.merge_unpinned", UNREAD)]
    if value.get("help") in _GH_TRUE or value.get("disable-auto") in _GH_TRUE:
        return []  # gh prints help, or disables auto-merge and returns before merging
    hit = _merge_hit(value.get("match-head-commit"))
    if hit.cap == "pr.merge" and value.get("admin", "false") not in _GH_FALSE:
        return [Hit("pr.merge_admin", hit.detail)]  # merges past unmet requirements
    return [hit]


def _api_fields(parsed: _Parsed) -> tuple[dict[str, str], bool]:
    """The request fields of a ``gh api`` call (last value wins), and whether any part
    of the request is read from a file the guard cannot see."""
    fields: dict[str, str] = {}
    opaque = parsed.unread  # an unknown flag: which words are fields is not known either
    for name, value in parsed.options:
        if name == "input":
            opaque = True
        elif name in ("raw-field", "field"):
            key, eq, field = value.partition("=")
            if eq:
                opaque |= name == "field" and field.startswith("@")  # `-F k=@file`
                fields[key] = field
    return fields, opaque


def _gql_tokens(text: str) -> list[tuple[str, str]] | None:
    out, pos = [], 0
    while pos < len(text):
        match = _GQL_TOKEN.match(text, pos)
        if not match:
            return None
        if match.lastgroup != "skip":
            out.append((match.lastgroup, match.group()))
        pos = match.end()
    return out


def _gql_close(toks: list[tuple[str, str]], start: int) -> int | None:
    depth = 0
    for j in range(start, len(toks)):
        kind, text = toks[j]
        if kind == "punct" and text in _OPEN:
            depth += 1
        elif kind == "punct" and text in _CLOSE:
            depth -= 1
            if depth == 0:
                return j
    return None


def _gql_pin(arguments: list[tuple[str, str]], fields: dict[str, str]) -> str | None:
    """The head SHA one ``mergePullRequest(…)`` argument list pins, or None."""
    for j in range(len(arguments) - 2):
        (kind, text), colon, (vkind, value) = arguments[j:j + 3]
        if kind != "name" or colon != ("punct", ":"):
            continue
        if text == "expectedHeadOid":
            if vkind == "str":
                return value[1:-1]
            return fields.get(value[1:]) if vkind == "var" else None
        if text == "input" and vkind == "var":
            return fields.get(f"{value[1:]}[expectedHeadOid]")
    return None


def _graphql_pins(query: str, fields: dict[str, str]) -> list[str | None]:
    """The pin of each ``mergePullRequest`` field the query executes (comments and
    string contents are not arguments); empty when there is none or it cannot be read."""
    toks = _gql_tokens(query)
    if toks is None:
        return []
    pins: list[str | None] = []
    for i, tok in enumerate(toks):
        if tok == ("name", "mergePullRequest") and toks[i + 1:i + 2] == [("punct", "(")]:
            end = _gql_close(toks, i + 1)
            if end is None:
                return []
            pins.append(_gql_pin(toks[i + 2:end], fields))
    return pins


def _judge_api(args: list[str]) -> list[Hit]:
    """`args` are the ``gh api`` arguments without the ``api`` word."""
    parsed = _pflag(args, _GH_API_FLAGS)
    text = " ".join(args)
    if "enablePullRequestAutoMerge" in text:
        return [Hit("pr.auto_merge")]
    if not parsed.unread and dict(parsed.options).get("help") in _GH_TRUE:
        return []  # gh prints help and sends nothing
    fields, opaque = _api_fields(parsed)
    detail = UNREAD if parsed.unread else OPAQUE
    # With an unknown flag the endpoint is not known either: any word may be it.
    endpoints = args if parsed.unread else parsed.words[:1]
    if any(_GRAPHQL_ENDPOINT.search(e) for e in endpoints) or "mergePullRequest" in text:
        if opaque or "query" not in fields:
            return [Hit("pr.merge_unpinned", detail)]
        if "mergePullRequest" not in text:
            return []
        pins = _graphql_pins(fields["query"], fields)
        if pins and all(isinstance(p, str) and _SHA.fullmatch(p) for p in pins):
            return [Hit("pr.merge", p) for p in pins]
        return [Hit("pr.merge_unpinned")]
    if _MERGE_PATH.search(text):
        return [Hit("pr.merge_unpinned", detail) if opaque else _merge_hit(fields.get("sha"))]
    return []


# The boolean flags gh's root and `pr` commands define. While cobra looks for the
# subcommand, every other flag written without `=` takes the next word.
_GH_ROOT_BOOLS = frozenset({"-h", "--help", "--version"})
_GH_PR_BOOLS = frozenset({"-h", "--help"})
_GH_LOOSE_VALUES = frozenset({"-R", "--repo", "--hostname"})


def _cobra_strip(args: list[str], indices: list[int], bools: frozenset[str]) -> list[int]:
    """cobra's `stripFlags` over ``args[i] for i in indices``: the indices left as command
    words. ``--name`` or a two-character ``-x`` written without ``=`` takes the next word
    unless it is in `bools`; followed by only one word, cobra stops there."""
    out, k = [], 0
    while k < len(indices):
        arg = args[indices[k]]
        k += 1
        if arg == "--":
            break
        if arg.startswith("-") and "=" not in arg and (arg.startswith("--") or len(arg) == 2) \
                and arg not in bools:
            if len(indices) - k <= 1:
                break
            k += 1
        elif arg and not arg.startswith("-"):
            out.append(indices[k - 1])
    return out


def _gh_paths(args: list[str]) -> list[tuple[int, ...]]:
    """The indices of ``api`` or ``pr merge`` in a gh command line under two readings:
    cobra's (how gh finds its subcommand) and a loose one that takes every flag except
    ``-R`` / ``--repo`` / ``--hostname`` as a boolean (the reading this hook used before
    the cobra one; kept so that no form it caught is lost)."""
    paths: list[tuple[int, ...]] = []
    everything = list(range(len(args)))
    root = _cobra_strip(args, everything, _GH_ROOT_BOOLS)
    if root and args[root[0]] == "api":
        paths.append((root[0],))
    elif root and args[root[0]] == "pr":
        sub = _cobra_strip(args, [i for i in everything if i != root[0]], _GH_PR_BOOLS)
        if sub and args[sub[0]] == "merge":
            paths.append((root[0], sub[0]))
    loose, skip = [], False
    for i, arg in enumerate(args):
        if skip:
            skip = False
        elif arg in _GH_LOOSE_VALUES:
            skip = True
        elif not arg.startswith("-"):
            loose.append(i)
    if loose[:1] and args[loose[0]] == "api":
        paths.append((loose[0],))
    elif [args[i] for i in loose[:2]] == ["pr", "merge"]:
        paths.append(tuple(loose[:2]))
    return list(dict.fromkeys(paths))


def _judge_gh(args: list[str]) -> list[Hit]:
    """`gh pr merge` and `gh api` (cobra takes a subcommand's flags before its name too:
    ``gh -b x pr merge 1``)."""
    hits: list[Hit] = []
    for path in _gh_paths(args):
        if len(path) == 1:
            hits += _judge_api(_without(args, path))
        else:
            hits += _judge_pr_merge(_without(args, path))
    return hits


def _bulk_push(arg: str) -> bool:
    """`--all` / `--branches` / `--mirror`, or a prefix git would expand to one."""
    if not arg.startswith("--"):
        return False
    name = arg[2:].split("=", 1)[0]
    return bool(name) and any(opt.startswith(name) for opt in _GIT_BULK_PUSH)


def _covers_main(spec: str) -> bool:
    body = spec.lstrip("+")
    if body == ":":
        return True  # the matching refspec pushes every branch both sides have
    dst = body.split(":", 1)[1] if ":" in body else body
    return dst in _MAIN or ("*" in dst and any(fnmatch.fnmatchcase(n, dst) for n in _MAIN))


def _judge_git(args: list[str]) -> list[Hit]:
    """`git push` whose destination is `main` — by refspec, bare branch, `--delete`, a
    bulk option, the matching refspec or a glob.

    A push whose destination the guard cannot see (`_push_implicit`) asks, as
    ``main.implicit_push``, unless another reading of the words is a push to main. A dry
    run is not judged: it updates nothing (`_push_dry_run`). A global option the guard
    does not list is read both as taking the next word and as not taking it.
    """
    hits: list[Hit] = []
    for path in _command_paths(args, _GIT_GLOBAL_VALUES, _GIT_GLOBAL_BOOLS, 1):
        if not path or args[path[0]] != "push":
            continue
        push_args = args[path[0] + 1:]
        if _push_dry_run(push_args):
            continue
        if _push_covers_main(push_args):
            return [Hit("main.direct_push")]
        if _push_implicit(push_args):
            hits = [Hit("main.implicit_push")]
    return hits


def _push_implicit(push_args: list[str]) -> bool:
    """Whether the push's destination depends on the current branch: no refspec (git
    then pushes as ``push.default`` says, which can be ``main`` or every matching
    branch), or a refspec ``HEAD`` / ``@``, forced or not. Asked only after
    `_push_covers_main`, so a bulk push is already a push to main."""
    refspecs = _push_positional(push_args)[1:]
    return not refspecs or any(spec.lstrip("+") in {"HEAD", "@"} for spec in refspecs)


def _push_dry_run(push_args: list[str]) -> bool:
    """Whether git only simulates this push (it updates nothing): the last of
    ``--dry-run`` / ``-n`` (alone or in a short cluster) and ``--no-dry-run`` wins, each
    long form in any abbreviation git accepts. The value of a value option is skipped
    (``-o -n`` pushes), as is anything after ``--``. A word the guard cannot place — an
    ambiguous abbreviation, ``--dry-run=x``, an unknown short option — reads as not a dry
    run, so the push is judged."""
    dry, skip = False, False
    for arg in push_args:
        if skip:
            skip = False
        elif arg == "--":
            break
        elif arg.startswith("--"):
            name, eq, _ = arg[2:].partition("=")
            if _push_takes_next(arg):
                skip = True  # a value option (or an abbreviation of one)
            elif name and ("dry-run".startswith(name) or (
                    name.startswith("no-") and "no-dry-run".startswith(name))):
                # `--d` is ambiguous (`--delete`), and `--no-d` too (`--no-delete`).
                dry = not eq and len(name) >= 2 and not name.startswith("no-")
        elif arg.startswith("-") and len(arg) > 1:
            for char in arg[1:]:
                if char == "n":
                    dry = True
                elif char == "o":  # `-o`: its value is the rest of the cluster
                    break
                elif char not in _GIT_PUSH_SHORT_BOOLS:
                    dry = False
                    break
            skip = _push_takes_next(arg)  # `-no x`: a dry run whose `-o` takes `x`
    return dry


def _push_takes_next(arg: str) -> bool:
    """Whether git reads the word after this ``git push`` option word as its value: a
    long value option (or an abbreviation of one) written without ``=``, or a short
    cluster whose first ``o`` is its last character (``-o x``, ``-vo x``). In ``-ox`` the
    value is the rest of the word, so the next word is read on its own."""
    if arg.startswith("--"):
        name = arg[2:]
        return bool(name) and "=" not in name and any(
            o[2:].startswith(name) for o in _GIT_PUSH_VALUES if o.startswith("--"))
    return arg.startswith("-") and len(arg) > 1 and arg.find("o", 1) == len(arg) - 1


def _push_positional(push_args: list[str]) -> list[str]:
    """The repository and refspec words of a ``git push``: every word that is neither an
    option nor an option's value (`_push_takes_next`), and every word after ``--``."""
    out, skip = [], False
    for i, arg in enumerate(push_args):
        if skip:
            skip = False
        elif arg == "--":
            out += push_args[i + 1:]
            break
        elif arg.startswith("-") and len(arg) > 1:
            skip = _push_takes_next(arg)
        else:
            out.append(arg)
    return out


def _bulk_bit(name: str) -> str:
    return "mirror" if "mirror".startswith(name) else "all"  # `--branches` aliases `--all`


def _bulk_in_effect(push_args: list[str]) -> bool:
    """Whether a bulk option is still set once git has read every option, last wins per
    bit: ``--all`` / ``--branches`` (one bit; git 2.46+ aliases them) and ``--mirror``,
    each cleared by a later ``--no-<name>`` in any abbreviation git accepts as unique
    among `_GIT_PUSH_LONG`. Both count only in option position — not as a value option's
    value (``-o --all`` sends the push option ``--all``; ``--repo --all`` names a
    repository) and not after ``--`` (a refspec, judged as one). A bulk word in option
    position counts in any prefix, even an ambiguous one or one with ``=`` (fail closed:
    git refuses those); a negation does not count with ``=`` or when ambiguous
    (``--no-a``: git refuses the push)."""
    bits = {"all": False, "mirror": False}
    skip, options = False, True
    for arg in push_args:
        value, skip = skip, False
        if value or not options:
            continue
        if _bulk_push(arg):
            bits[_bulk_bit(arg[2:].split("=", 1)[0])] = True
        elif arg == "--":
            options = False
        elif _push_takes_next(arg):
            skip = True  # `-o x`, `-vo x`, `--push-opt x`; `-ox` carries its own value
        elif arg.startswith("--no-") and "=" not in arg:
            rest = arg[5:]
            named = [o for o in _GIT_PUSH_LONG if o == rest] or [
                o for o in _GIT_PUSH_LONG if o.startswith(rest)]
            if rest and len(named) == 1 and named[0] in _GIT_BULK_PUSH:
                bits[_bulk_bit(named[0])] = False
    return any(bits.values())


def _push_covers_main(push_args: list[str]) -> bool:
    if _bulk_in_effect(push_args):
        return True
    # The first positional word is the repository, whatever `--repo` says: git reads
    # `--repo` only when no repository word is given (`repo = argv[0]` in
    # builtin/push.c; git 2.50: `git push -n --repo=origin main` looks for a repository
    # called `main`). Every later word is a refspec.
    return any(_covers_main(s) for s in _push_positional(push_args)[1:])


def _decode_powershell(value: str) -> str:
    try:
        return base64.b64decode(value, validate=True).decode("utf-16-le")
    except (binascii.Error, UnicodeDecodeError, ValueError):
        return ""


def _ps_kinds(arg: str) -> set[str]:
    """What a pwsh parameter could do: every `_PS_PARAMS` entry the typed name is a
    prefix of (case-insensitive). A name that matches none is read both as a switch and
    as taking a value."""
    name = arg.lstrip("-/").casefold()
    return {kind for param, kind in _PS_PARAMS.items() if param.startswith(name)} or {
        "switch", "value"}


def _judge_powershell(args: list[str]) -> list[Hit]:
    """What `pwsh` / `powershell` would run: -Command / -CommandWithArgs text, a -File
    script and its arguments, an -EncodedCommand, or a bare first argument (a -File for
    pwsh, a -Command for Windows PowerShell; judged both ways). Every reading of an
    ambiguous parameter is followed, so a parameter's value is not taken for the script."""
    hits: list[Hit] = []
    reach = {0}
    for i, arg in enumerate(args):
        if i not in reach:
            continue
        if not (arg.startswith("-") or (arg.startswith("/") and "/" not in arg[1:])):
            hits += _words_hits(args[i:]) + _powershell_hits(" ".join(args[i:]))
            continue
        kinds, rest = _ps_kinds(arg), args[i + 1:]
        if "command" in kinds:
            hits += _powershell_hits(" ".join(rest))
        if "file" in kinds:
            hits += _words_hits(rest)
        if "encoded" in kinds and rest:
            hits += _powershell_hits(_decode_powershell(rest[0]))
        if "switch" in kinds:
            reach.add(i + 1)
        if "value" in kinds:
            reach.add(i + 2)
    return hits


def _words_hits(words: list[str]) -> list[Hit]:
    """Acts in one simple command (`words[0]` in command position)."""
    if not words:
        return []
    base, args = program(words[0], strict=True), [str(w) for w in words[1:]]
    if base == "gh":
        return _judge_gh(args)
    if base == "git":
        return _judge_git(args)
    if base in ("pwsh", "powershell"):
        return _judge_powershell(args)
    return []


def _fallback_hits(command: str) -> list[Hit]:
    hits = []
    for pattern, cap in _FALLBACK:
        if pattern.search(command):
            hits.append(Hit(cap))
    return hits


def _command_hits(command: str) -> list[Hit]:
    """Every act in a shell command, in order."""
    return list(_command_hits_cached(command))


@functools.lru_cache(maxsize=4096)
def _command_hits_cached(command: str) -> tuple[Hit, ...]:
    # Cached by text: following every reading of nested `pwsh -c` parameters judges the
    # same suffix text many times, which would otherwise grow exponentially.
    try:
        out: list[Hit] = []
        for tokens in segments(command, strict=True):
            if tokens:
                for words in expand([str(t) for t in tokens], strict=True):
                    out += _words_hits([str(w) for w in words])
        return tuple(dict.fromkeys(out))
    except Exception:  # unreadable (or unjudgeable): raw patterns, toward refusing
        # bash runs the complete lines before a syntax error (`git push origin
        # 'refs/heads/*:…'` then an unterminated quote still pushes), so they are
        # judged the normal way too
        cut, finished = readable_prefix(command, _reads)
        before = _command_hits_cached(command[:cut]) if cut else ()
        unread = [] if finished else _unread_hits(command[cut:])
        return tuple(dict.fromkeys([*before, *unread, *_fallback_hits(command)]))


# A push or merge word in text the guard could not read (`_unread_hits`).
_UNREAD_PUSH = re.compile(r"\bpush\b")
_UNREAD_MERGE = re.compile(r"merge", re.IGNORECASE)


def _unread_hits(rest: str) -> list[Hit]:
    """Refusals for text past a prefix scan that stopped unfinished: bash may run
    its complete lines, but the guard could not read them, so a push or merge
    there is refused (toward refusing) rather than left to the raw patterns,
    which miss forms such as a glob refspec."""
    hits = []
    if _UNREAD_PUSH.search(rest):
        hits.append(Hit("main.direct_push", LONG))
    if _UNREAD_MERGE.search(rest):
        hits.append(Hit("pr.merge_unpinned", LONG))
    return hits


def _reads(chunk: str) -> bool:
    """Whether the strict reader accepts `chunk`."""
    try:
        for tokens in segments(chunk, strict=True):
            if tokens:
                expand([str(t) for t in tokens], strict=True)
    except Exception:
        return False
    return True


def _ps_escape(match: re.Match) -> str:
    esc = match.group(1)
    if esc.startswith("u{") and len(esc) > 2:
        code = int(esc[2:-1], 16)
        esc = chr(code) if code <= 0x10FFFF else " "
    elif esc in ("\r\n", "\n", "\r"):
        return " "  # a backtick at a line end continues the line
    elif esc in _PS_CONTROL:
        return _PS_CONTROL[esc]
    if esc in ("\n", "\r"):
        return "\n"
    return esc if _PS_PLAIN.fullmatch(esc) else "\\" + esc


def _powershell_hits(command: str) -> list[Hit]:
    r"""`_command_hits` for PowerShell text. A backslash is a path separator there, not an
    escape (`.\build.ps1`, `C:\tools\gh.exe`), so it is read as `/`. The backtick is the
    escape: `` `m `` is `m`, `` `u{6d} `` is `m`, `` `n `` / `` `r `` a newline (toward
    splitting: a newline separates statements once the text reaches a nested
    `pwsh -c`), `` `t `` and the other control escapes a blank, and an escaped shell
    character (`` `" ``, `` `$ ``, `` `  ``) a POSIX-escaped literal."""
    return _command_hits(_PS_ESCAPE.sub(_ps_escape, command.replace("\\", "/")))


def _verdict(hits: list[Hit]) -> Hit | None:
    """A deny anywhere wins over any ask, and an ask over any allow: one wrapper cannot
    launder a forbidden act or an operator act behind an allowed merge."""
    for level in (DENY, ASK):
        for hit in hits:
            if hit.decision == level:
                return hit
    return hits[0] if hits else None


def _payload_hits(payload: dict) -> list[Hit]:
    name = payload.get("tool_name") or ""
    tool_input = payload.get("tool_input") or {}
    if name == MCP_AUTO_MERGE:
        return [Hit("pr.auto_merge")]
    if name == MCP_MERGE:
        return [_merge_hit(tool_input.get("expectedHeadSha"))]
    if name in SHELL_TOOLS:
        command = tool_input.get("command")
        if isinstance(command, str):
            return _powershell_hits(command) if name == "PowerShell" else _command_hits(command)
    return []


def classify_command(command: str) -> tuple[str, str] | None:
    """(decision, capability) for a shell command, or None when it is not an operator act."""
    hit = _verdict(_command_hits(command))
    return (hit.decision, hit.cap) if hit else None


def classify(payload: dict) -> tuple[str, str] | None:
    """(decision, capability) for a PreToolUse payload, or None."""
    hit = _verdict(_payload_hits(payload))
    return (hit.decision, hit.cap) if hit else None


def _message(hit: Hit) -> tuple[str, str]:
    return _DETAIL_MESSAGES.get((hit.cap, hit.detail), MESSAGES[hit.cap])


def _reasons(hits: list[Hit], first: Hit) -> tuple[str, str]:
    """(operator prompt, agent context). A deny names the refused act; an ask names every
    operator act in the call and every head SHA it pins, since one answer approves all. A
    pass has no prompt, so its context names the pinned head instead."""
    if first.decision == DENY:
        return _message(first)
    users, agents, seen = [], [], set()
    for hit in hits:
        key = (hit.cap, None if hit.cap in _PINNED else hit.detail)
        if key not in seen:
            seen.add(key)
            user, agent = _message(hit)
            users.append(user)
            agents.append(agent)
    shas = list(dict.fromkeys(h.detail for h in hits if h.cap in _PINNED and h.detail))
    if shas:
        label = "Head SHA" if len(shas) == 1 else "Head SHAs"
        users.append(f"{label} being approved: {', '.join(shas)}.")
        if first.decision == PASS:  # no prompt is shown, so the context names the pin
            agents.append(f"{label} this call pins: {', '.join(shas)}.")
    return " ".join(users), " ".join(agents)


def main() -> int:
    try:
        payload = json.load(sys.stdin)
        hits = _payload_hits(payload) if isinstance(payload, dict) else []
    except Exception:  # fail-open: a broken hook must not block unrelated work
        return 0
    first = _verdict(hits)
    if first:
        user_msg, agent_msg = _reasons(hits, first)
        block = {"hookEventName": "PreToolUse", "additionalContext": agent_msg}
        if first.decision != PASS:  # a pass never pre-approves the call
            block.update(permissionDecision=first.decision,
                         permissionDecisionReason=user_msg)
        sys.stdout.write(json.dumps({"hookSpecificOutput": block}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
