#!/usr/bin/env python3
"""guard_shell_command.py — surface hook-bypass and destructive shell commands.

Two classes are surfaced so the operator confirms before they run:

  * **Git hook / signing bypass** — ``--no-verify`` / ``--no-gpg-sign``. Not the
    standing path (AGENTS.md: don't bypass hooks with ``--no-verify``). A git
    hook cannot guard this by construction — ``--no-verify`` is precisely what
    skips git hooks — so an agent-facing check is the only place the rule can
    be enforced at all.
  * **Destructive git / fs** — ``reset --hard``, ``clean -f``, ``checkout --``,
    ``restore``, ``switch --discard-changes``, force-push, ``branch -D``,
    ``rm -rf``. The guard's own message asks for a ``git status`` plus
    stash/commit first.

**Commands, not text.** Searching the raw command string asks on destructive
text that is only data (a heredoc probe file, a grep pattern, a commit
message) — and a background agent has nobody to answer that prompt, so its
tool call never returns — while real spellings git accepts go through.
`classify()` therefore tokenizes with `scripts/_shell_tokens.py` in strict
mode and judges only words in **command position**: each segment after
``sudo``, ``env``, ``command``, ``exec``, ``nohup``, ``time``, ``timeout``
(and the other runners the tokenizer unwraps) are stripped, the script of
``bash -c``/``sh -c`` re-parsed, and the body of every ``$(…)``, backquote
and ``<(…)``/``>(…)`` substitution re-parsed — also inside a redirection
target or a ``<<<`` word (``echo x > "$(cmd)"`` runs ``cmd``).

**Fail toward asking.** The command-position reading alone misses text bash
runs without a readable ``-c`` script (``bash <<EOF``, ``… | sh``,
``source <(…)``, a ``$(…)`` in an unquoted heredoc, runners such as
``stdbuf``/``coproc``, git's own ``submodule foreach``/``rebase -x``/
``bisect run``). So after it, the raw-string regexes below still run over the
command with only **proven data** blanked: a comment; a heredoc body whose
delimiter is quoted, or unquoted with no ``$(``, backquote or ``<(``; a
literal redirection target or here-string word; a quoted argument of
``echo``/``printf``/``grep``/``rg``; a git commit/merge/tag message or log
``--grep`` pattern; the text value of a gh ``--title``/``-t``,
``--body``/``-b``, ``--notes``/``-n``, ``--message``/``-m`` or ``--subject``
option (pr/issue/release create/edit/comment/review/merge); a ``python -c``
string. A ``$(…)`` inside such data is code and stays visible. Nothing is
blanked when the command runs text the guard cannot read (a shell with no
``-c`` script, ``source``/``.``/``eval``, a command word built from ``$…``),
and a command the tokenizer cannot read at all (an unterminated quote or
substitution, a ``case`` inside ``$(…)``) gets the raw regexes whole — after
each complete line before the failing one is still read the normal way (bash
runs those lines first; the cuts honour quotes and heredocs). The guard
therefore asks wherever the raw-string reading alone would ask, except on
that data.

What asks (git global options such as ``-C``, ``-c``, ``--no-pager``,
``--git-dir=``, ``--work-tree=`` are skipped to find the subcommand; option
clusters are read the way git reads them, so a letter inside an option's value
— ``-mn`` is the message "n" — is not a flag, and neither is the word after a
long option that takes one — ``--message '-n …'`` is a message):

  * bypass, for ``commit``/``merge``/``pull``/``push``/``am``/``rebase``/
    ``cherry-pick``/``revert``: a long option that is a prefix of
    ``--no-verify`` or ``--no-gpg-sign`` at least 6 characters long; ``-n`` in
    a ``commit`` or ``am`` short cluster (``-n`` is ``--no-verify`` for ``am``
    in git 2.43; it is ``--dry-run`` for push and ``--no-stat`` for merge and
    pull); config that disables signing or redirects hooks —
    ``core.hooksPath`` at any value, and ``commit.gpgSign``/``tag.gpgSign``
    set false, matched case-insensitively — whether it comes from a
    ``-c``/``--config-env`` global option or from the segment's leading
    ``GIT_CONFIG_COUNT``/``GIT_CONFIG_KEY_<n>``/``GIT_CONFIG_VALUE_<n>`` or
    ``GIT_CONFIG_PARAMETERS`` environment assignments (a ``--config-env``
    ``<name>=<envvar>`` names the key but reads the value from the environment,
    so naming one of these keys asks). ``pull`` is included because it
    merges, so ``git pull --no-verify`` skips the pre-merge-commit hook;
  * an alias judged as what it runs: ``git -c alias.<name>=<value> <name> …``
    reads the value as the subcommand plus its arguments; a value starting
    with ``!`` is a shell command, re-parsed with the strict reader. The
    definition may come from a ``-c``/``--config-env`` option or from the
    segment's leading ``GIT_CONFIG_*`` environment assignments; an alias set by
    ``--config-env`` runs text the guard cannot read, so it asks. A dashed
    ``git-<sub>`` program, with or without a path, is judged as ``git <sub>``;
  * destructive: ``reset`` with a prefix of ``--hard`` (``--h`` already resets
    hard in git 2.43) or of
    ``--merge`` (``--me``; ``--keep`` keeps the work tree and never asks);
    ``clean -f``/``--force`` or ``-i``/``--interactive``, and any non-dry-run
    ``clean`` once ``clean.requireForce`` is set false (``-n`` alone is a dry
    run); ``checkout`` with ``--``, ``-f``/``--force``, or restoring files —
    two or more operands (a tree-ish and paths), ``--pathspec-from-file``, or
    a sole operand that cannot be a ref (``.``, a glob, a ``:`` pathspec) or
    names an existing path in the directory git runs in (the hook's ``cwd``
    with any ``-C``) — unless it creates or moves with
    ``-b``/``-B``/``--orphan``/``--detach`` (any other sole operand is a
    branch switch); ``restore`` unless
    it only touches the index (``--staged``/``-S`` without
    ``--worktree``/``-W``); ``switch -f``/``--force``/``--discard-changes``;
    ``push -f``/``--force``, ``--mirror`` or a ``+refspec`` — including a
    ``+`` on the ``remote.<name>.push`` refspec configured for the remote
    being pushed to; ``branch -D`` or delete plus force across arguments;
    ``rm`` (any path to the binary) with recursive plus force across
    arguments. Other long options match their unambiguous abbreviations too
    (git 2.43 accepts ``clean --f``, ``checkout --forc``, ``restore --w``,
    ``switch --disc``).

This is a **warn-class** gate: it returns ``ask``, never ``deny``. It keeps the
operator in control and never blocks outright: the operator may explicitly ask
for one of these commands.

**``--force-with-lease`` does not match.** A bare ``.*--force`` pattern would
sweep it up while this hook's own message recommends it as the safe
alternative — a warn-class gate that fires on its own recommended path teaches
the operator to click through. Plain ``--force`` and ``-f`` still ask.

**Wiring.** Registered as a `PreToolUse` Bash hook in `.claude/settings.json`:

    {"matcher": "Bash",
     "hooks": [{"type": "command",
                "command": "python \\"$CLAUDE_PROJECT_DIR/scripts/guard_shell_command.py\\""}]}

Output contract: Claude Code's PreToolUse shape
(`hookSpecificOutput.permissionDecision`) — see `_emit`. Stdin carries the
command at `tool_input.command`.

Contract: read a JSON payload on stdin, write a decision JSON on stdout.
Fail-open — an unrelated or malformed command is never blocked, and benign
input emits *nothing* rather than ``allow``, because a hook ``allow`` silently
overrides the operator's permission settings. `classify()` is the pure
function; it is what the tests pin, independent of any harness wiring.
"""
from __future__ import annotations

import json
import os
import re
import sys

try:  # imported as `scripts.guard_shell_command` (tests, repo root on sys.path)
    from scripts._shell_tokens import (SHELLS, ShellSyntaxError, Word, expand, is_assignment,
                                       program, readable_prefix, segments)
except ImportError:  # run as `python scripts/guard_shell_command.py`: scripts/ is sys.path[0]
    from _shell_tokens import (SHELLS, ShellSyntaxError, Word, expand, is_assignment,
                               program, readable_prefix, segments)

# The raw-string reading: the guard's original form. It asks on any match left
# after proven data is blanked (`_residual`), and on the whole command when the
# tokenizer cannot read it or the command runs text the guard cannot read.
NO_VERIFY = re.compile(r"--no-verify|--no-gpg-sign")
DESTRUCTIVE = re.compile(
    r"git\s+reset\s+--hard"
    r"|git\s+clean\s+-[a-zA-Z]*f"
    r"|git\s+checkout\s+--"
    # `--force-with-lease` is deliberately excluded: it is the alternative this
    # guard's own message recommends. Asking on it trains the operator to click
    # through the prompt, which is how a warn-class gate stops working; a plain
    # `.*--force` would match it.
    r"|git\s+push\b.*--force(?!-with-lease)"
    r"|git\s+push\b.*\s-f(\s|$)"
    r"|git\s+branch\s+-D"
    r"|rm\s+-rf"
)

NO_VERIFY_AGENT_MSG = (
    "`--no-verify` / `--no-gpg-sign` skips the repo's git hooks and signing. "
    "Not the standing path — fix the hook failure and re-commit unless Joshua "
    "explicitly asked to bypass."
)
DESTRUCTIVE_AGENT_MSG = (
    "Destructive command — `git status` first and stash (`-u`) or commit "
    "anything present. Never force-push main; prefer --force-with-lease / "
    "git restore / a revert commit."
)
NO_VERIFY_USER_MSG = "Command bypasses git hooks/signing. Confirm to proceed."
DESTRUCTIVE_USER_MSG = "Potentially destructive git/fs command. Confirm to proceed."
UNREAD_AGENT_MSG = (
    "The guard could not read this command: a line fails to parse and a multi-line "
    "construct before it is too long to read line by line. Split it, or confirm it "
    "neither skips hooks nor discards work."
)
UNREAD_USER_MSG = "Command too complex for the guard to read. Confirm to proceed."

# git subcommands that run hooks or sign, and the long options that skip them.
# `pull` is here because it merges: `git pull --no-verify` skips the
# pre-merge-commit and commit-msg hooks (`git pull -h`, git 2.43).
HOOKED = frozenset({"commit", "merge", "pull", "push", "am", "rebase", "cherry-pick",
                    "revert"})
BYPASS_OPTIONS = ("--no-verify", "--no-gpg-sign")
# git config keys that disable signing or redirect hooks when set on a HOOKED
# subcommand: `core.hooksPath` at any value, and commit.gpgSign /
# tag.gpgSign set false. Keys match case-insensitively; the settings reach git
# through `-c`/`--config-env` or leading GIT_CONFIG_* environment assignments.
HOOK_PATH_KEY = "core.hookspath"
SIGN_OFF_KEYS = frozenset({"commit.gpgsign", "tag.gpgsign"})
# the values git's config parser reads as a false boolean
GIT_FALSE = frozenset({"", "false", "no", "off", "0"})
# The value recorded for a `--config-env <name>=<envvar>` setting: git reads it
# from `<envvar>`, which this guard cannot see, so every reader of a setting
# treats this value as the worst case for its key (fail toward asking). A NUL
# cannot occur in a shell word, so no literal `-c` value equals it.
ENV_VALUE = "\0"
# git resolves an alias chain at most this deep here
ALIAS_LIMIT = 5
# The subcommands this guard judges. All are git builtins, and git ignores an
# alias named after a builtin ("aliases that hide existing Git commands are
# ignored", git help config), so `alias.reset=status` never shadows them.
GUARDED_SUBS = HOOKED | frozenset({"reset", "clean", "checkout", "restore", "switch",
                                   "push", "branch"})
# git global options that take the next word as their value
GIT_GLOBAL_VALUES = frozenset({"-C", "-c", "--git-dir", "--work-tree", "--namespace",
                               "--config-env", "--super-prefix", "--attr-source",
                               "--shallow-file"})
# Programs whose quoted arguments are only printed or matched.
DATA_PROGRAMS = frozenset({"echo", "printf", "grep", "egrep", "fgrep", "rg"})
# gh options whose value is only text, on pr/issue/release create/edit/comment/
# review/merge: their values are data, like a git message. A $(…)
# inside such a value stays code (`_residual` restores substitution spans).
GH_TEXT_VALUES = frozenset({"--title", "-t", "--body", "-b", "--notes", "-n",
                            "--message", "-m", "--subject"})
GH_TEXT_ATTACHED = ("--title=", "--body=", "--notes=", "--message=", "--subject=")
# git subcommands whose -m/--message value is a message, and those whose --grep
# value is a pattern.
MESSAGE_SUBS = frozenset({"commit", "merge", "tag"})
GREP_SUBS = frozenset({"log", "shortlog", "rev-list"})
# Short options whose value is the rest of the cluster or, when the letter ends
# the cluster, the next word (git's parse-options; per subcommand).
SHORT_VALUES = {
    "commit": "mFCct", "merge": "mFsX", "pull": "sXo", "push": "o", "clean": "e",
    "checkout": "bB", "switch": "cC", "restore": "s", "branch": "u", "rebase": "sXx",
    "cherry-pick": "mX", "revert": "mX",
}
# Short options whose optional value can only be joined: the rest of the cluster.
JOINED_VALUES = {
    "commit": "uS", "merge": "S", "pull": "rjS", "rebase": "S", "cherry-pick": "S",
    "revert": "S", "am": "SCp",
}
# Long options whose value may be the next word, so that word is data, never a
# flag or an operand (`commit --message '-n …'`; per `git <sub> -h`, git 2.43).
_PICK_VALUES = frozenset({"--cleanup", "--mainline", "--strategy", "--strategy-option"})
LONG_VALUES = {
    "push": frozenset({"--repo", "--receive-pack", "--exec", "--push-option"}),
    "commit": frozenset({"--message", "--file", "--author", "--date", "--template",
                         "--reuse-message", "--reedit-message", "--squash", "--fixup",
                         "--trailer", "--cleanup", "--pathspec-from-file"}),
    "merge": frozenset({"--message", "--file", "--strategy", "--strategy-option",
                        "--cleanup", "--into-name"}),
    "pull": frozenset({"--strategy", "--strategy-option", "--cleanup", "--upload-pack",
                       "--depth", "--deepen", "--shallow-since", "--shallow-exclude",
                       "--refmap", "--server-option", "--negotiation-tip"}),
    "rebase": frozenset({"--onto", "--whitespace", "--exec", "--strategy",
                         "--strategy-option"}),
    "cherry-pick": _PICK_VALUES,
    "revert": _PICK_VALUES,
    "am": frozenset({"--quoted-cr", "--whitespace", "--directory", "--exclude",
                     "--include", "--patch-format"}),
}

_SHORT, _LONG, _END, _OPERAND = "short", "long", "end", "operand"


def command_of(data: dict) -> str:
    """Extract the shell command from any of the payload shapes we accept.

    Kept tolerant on purpose: a top-level ``command``/``shell_command``/``cmd``
    is accepted as well as Claude Code's ``PreToolUse`` shape
    (``tool_input.command``). An unrecognised shape yields "" → allow.
    """
    if not isinstance(data, dict):
        return ""
    for key in ("command", "shell_command", "cmd"):
        val = data.get(key)
        if isinstance(val, str) and val:
            return val
    tool_input = data.get("tool_input")
    if isinstance(tool_input, dict):
        val = tool_input.get("command")
        if isinstance(val, str):
            return val
    return ""


# --- reading options the way git and rm do ------------------------------------

def _options(args: list[str], sub: str = "") -> list[tuple[str, str]]:
    """(kind, word) for each flag, long option, `--` marker and operand in `args`.

    Short clusters yield one entry per letter and stop at a letter that takes a
    value (``-anm wip`` is -a -n -m; ``-mn`` is -m with the value "n"); options
    may follow operands; everything after ``--`` is an operand.
    """
    values, joined = SHORT_VALUES.get(sub, ""), JOINED_VALUES.get(sub, "")
    long_values = LONG_VALUES.get(sub, frozenset())
    out: list[tuple[str, str]] = []
    i, ended = 0, False
    while i < len(args):
        arg = args[i]
        i += 1
        if ended or arg == "-" or not arg.startswith("-"):
            out.append((_OPERAND, arg))
        elif arg == "--":
            ended = True
            out.append((_END, arg))
        elif arg.startswith("--"):
            out.append((_LONG, arg))
            # git reads a unique prefix of a long option as the option itself
            if arg in long_values or len([n for n in long_values if _abbrev(arg, n)]) == 1:
                i += 1
        else:
            for pos, letter in enumerate(arg[1:], 1):
                out.append((_SHORT, letter))
                if letter in joined:
                    break
                if letter in values:
                    i += 1 if pos == len(arg) - 1 else 0
                    break
    return out


def _abbrev(word: str, name: str, shortest: int = 3) -> bool:
    """Whether `word` spells the long option `name` (exactly, or a prefix of it)."""
    return word == name or (len(word) >= shortest and name.startswith(word))


def _has(opts: list[tuple[str, str]], letters: str = "", longs: tuple[str, ...] = ()) -> bool:
    """Whether a short flag in `letters` or a spelling of a long option in `longs` is set."""
    return any((kind == _SHORT and word in letters)
               or (kind == _LONG and any(_abbrev(word, name) for name in longs))
               for kind, word in opts)


def _env_setting(spec: str) -> list[str]:
    """The setting a `--config-env <name>=<envvar>` spec makes: `<name>` with the
    unknown value `ENV_VALUE`. git splits the spec at its last `=` and refuses a
    spec with none (git 2.50: `invalid config format`), so that sets nothing."""
    name, sep, _ = spec.rpartition("=")
    return [f"{name}={ENV_VALUE}"] if sep and name else []


def _git_parts(words: list[str]) -> tuple[list[str], str | None, list[str]]:
    """(config settings from global options, subcommand, its args) for a git command."""
    configs: list[str] = []
    i = 1
    while i < len(words) and words[i].startswith("-"):
        word = words[i]
        if word in GIT_GLOBAL_VALUES and i + 1 < len(words):
            if word == "-c":
                configs.append(words[i + 1])
            elif word == "--config-env":
                configs += _env_setting(words[i + 1])
            i += 2
            continue
        if word.startswith("--config-env="):
            configs += _env_setting(word.split("=", 1)[1])
        i += 1
    if i >= len(words):
        return configs, None, []
    return configs, words[i], words[i + 1:]


# --- the two classes -----------------------------------------------------------

def _config_bypasses(configs: list[str]) -> bool:
    """Whether a git config setting disables signing or redirects hooks.

    `core.hooksPath` set to anything redirects the hooks; `commit.gpgSign` /
    `tag.gpgSign` set to a value git reads as false skip signing. Keys match
    case-insensitively. A `--config-env` setting's value (`ENV_VALUE`) is
    unknown, so naming one of these keys that way asks (fail toward asking).
    """
    for config in configs:
        name, has_value, value = config.partition("=")
        key = name.strip().casefold()
        if key == HOOK_PATH_KEY:
            return True
        if key in SIGN_OFF_KEYS and has_value and (
                value == ENV_VALUE or value.strip().casefold() in GIT_FALSE):
            return True
    return False


def _bypasses(words: list[str], configs: tuple[str, ...] = ()) -> bool:
    """Whether this command runs git with its hooks or signing skipped.

    `configs` adds settings gathered outside the command's own words — the
    leading `GIT_CONFIG_*` environment assignments of its segment.
    """
    if program(words[0], strict=True) != "git":
        return False
    found, sub, args = _git_parts(words)
    if sub not in HOOKED:
        return False
    if _config_bypasses([*found, *configs]):
        return True
    for kind, word in _options(args, sub):
        if kind == _LONG and any(_abbrev(word, name, 6) for name in BYPASS_OPTIONS):
            return True
        # `-n` is --no-verify for commit and for am (git 2.43); for push it is
        # --dry-run and for merge/pull --no-stat
        if kind == _SHORT and word == "n" and sub in ("commit", "am"):
            return True
    return False


def _restore_discards(opts: list[tuple[str, str]]) -> bool:
    """`git restore` touches the work tree unless it only restores the index."""
    staged = worktree = False
    for kind, word in opts:
        if kind == _SHORT:
            staged |= word == "S"
            worktree |= word == "W"
        elif kind == _LONG:
            if word == "--no-staged":
                staged = False
            elif word == "--no-worktree":
                worktree = False
            elif _abbrev(word, "--staged"):
                staged = True
            elif _abbrev(word, "--worktree"):
                worktree = True
    return not staged or worktree


def _config_is_false(configs: tuple[str, ...] | list[str], key: str) -> bool:
    """Whether `key` is set to a value git reads as false among `configs`, or
    to a `--config-env` value the guard cannot see (fail toward asking)."""
    for config in configs:
        name, has_value, value = config.partition("=")
        if has_value and name.strip().casefold() == key \
                and (value == ENV_VALUE or value.strip().casefold() in GIT_FALSE):
            return True
    return False


def _config_push_forces(configs: tuple[str, ...] | list[str],
                        operands: list[str]) -> bool:
    """Whether a `remote.<name>.push` refspec forces this push.

    git uses `remote.<name>.push` when pushing to `name`, and a leading `+` on
    its refspec is a force push. With no remote operand the push goes to the
    current branch's remote, which the guard cannot read, so a configured `+`
    asks there too (fail toward asking). A `--config-env` refspec is unknown,
    so it is read as forcing.
    """
    for config in configs:
        name, has_value, value = config.partition("=")
        parts = name.strip().casefold().split(".")
        if not has_value or len(parts) != 3 or parts[0] != "remote" or parts[2] != "push":
            continue
        if parts[1] and (value.startswith("+") or value == ENV_VALUE) and (
                not operands or parts[1] in (word.casefold() for word in operands)):
            return True
    return False


# The base `_git_base` returns when a `-C` value is computed by the shell.
UNKNOWN_DIR = "\0dir"
# bash brace expansion: `{a,b}` or `{x..y}` (`@{-1}` and `main@{1}` are not)
BRACE_EXPANSION = re.compile(r"\{[^{}]*(?:,|\.\.)[^{}]*\}")


def _maybe_path(word: str) -> bool:
    """Whether a sole `git checkout` operand may be a pathspec whatever the
    working directory holds: git could never read it as a branch or commit, or
    the shell computes it at run time.

    A ref name has no glob character, space or backslash, does not start with
    `~`, `/` or end with `/`, and has no path component starting with `.`
    (`git check-ref-format`); a leading `:` is pathspec magic (`:/` is the
    whole tree) or a commit-message search, and either way the guard asks. A
    `$` or backquote is a value the shell computes (`$F`, `$(…)`), which the
    guard cannot see, and brace expansion (`f.py{,}`, `{HEAD,f.py}`) makes one
    word several operands (fail toward asking)."""
    return (any(ch in word for ch in "*?[\\ $`") or word.startswith((":", "/", "~"))
            or word.endswith("/") or any(part.startswith(".") for part in word.split("/"))
            or BRACE_EXPANSION.search(word) is not None)


def _native_dir(path: str) -> str:
    """`path` as the OS reads it: `~` expanded, and on Windows an MSYS drive
    path (`/c/Users`, which Git Bash passes to git as `C:/Users`) given its
    drive letter. Any other path starting with `/` on Windows is an MSYS mount
    (`/tmp`, `/usr`) the guard cannot map without asking Git Bash, so it is
    `UNKNOWN_DIR`."""
    path = os.path.expanduser(path)
    if os.name == "nt" and path.startswith("/"):
        match = re.match(r"/([A-Za-z])(?=/|$)", path)
        return f"{match.group(1)}:/{path[3:]}" if match else UNKNOWN_DIR
    return path


def _checkout_restores(opts: list[tuple[str, str]], base: str | None = None) -> bool:
    """Whether `git checkout` with these options restores files.

    Without ``-b``/``-B``/``--orphan``/``--detach`` (which create or move to a
    branch), checkout discards work-tree changes when it has two or more
    operands (a tree-ish followed by paths), when the paths come from
    ``--pathspec-from-file``, or when its only operand is a path: git reads a
    sole operand as a branch or commit when one exists, and otherwise as a
    pathspec, restoring it from the index (``git checkout file.py``). The
    guard cannot list the repository's refs, so a sole operand asks when it
    may be a path whatever the directory holds (`_maybe_path`), when a ``-C``
    value is computed by the shell (`UNKNOWN_DIR`), or when it names an
    existing path under `base`, the directory git runs in (the hook's working
    directory with any ``-C``). With no `base` only the first test applies; a
    branch that shares a path's name asks too (fail toward asking). A ``cd``
    or ``env -C`` earlier in the command, and the top-level directory git runs
    a ``!`` alias from, are not followed.
    """
    operands = [word for kind, word in opts if kind == _OPERAND]
    if _has(opts, "bB", ("--orphan", "--detach")):
        return False
    if any(kind == _LONG and word.startswith("--pathspec-from-file")
           for kind, word in opts):
        return True
    if len(operands) >= 2:
        return True
    if len(operands) != 1 or operands[0] in ("-", ""):
        return False
    word = operands[0]
    if _maybe_path(word) or base == UNKNOWN_DIR:
        return True
    return base is not None and os.path.lexists(os.path.join(base, word))


def _git_destroys(sub: str, opts: list[tuple[str, str]],
                  configs: tuple[str, ...] = (), base: str | None = None) -> bool:
    """Whether `git <sub>` with these options discards work."""
    if sub == "reset":
        # `--h` is already a hard reset in git 2.43: no other reset option starts
        # with h; `--me` reaches --merge the same way (--m stays ambiguous with
        # --mixed); --keep keeps the work tree, so it never asks
        return any(kind == _LONG and (_abbrev(word, "--hard", 3) or _abbrev(word, "--merge", 4))
                   for kind, word in opts)
    if sub == "clean":
        # without requireForce=false git refuses to clean unforced; with it set
        # false every non-dry-run clean discards, so `-d` or paths are not needed
        if _has(opts, "f", ("--force",)) or _has(opts, "i", ("--interactive",)):
            return True
        return not _has(opts, "n", ("--dry-run",)) \
            and _config_is_false(configs, "clean.requireforce")
    if sub == "checkout":
        return any(kind == _END for kind, _ in opts) \
            or _has(opts, "f", ("--force",)) or _checkout_restores(opts, base)
    if sub == "restore":
        return _restore_discards(opts)
    if sub == "switch":
        return _has(opts, "f", ("--force", "--discard-changes"))
    if sub == "push":
        operands = [word for kind, word in opts if kind == _OPERAND]
        return _has(opts, "f", ("--force",)) \
            or any(kind == _LONG and _abbrev(word, "--mirror") for kind, word in opts) \
            or any(word.startswith("+") for word in operands) \
            or _config_push_forces(configs, operands)
    if sub == "branch":
        return _has(opts, "D") or (_has(opts, "d", ("--delete",))
                                   and _has(opts, "f", ("--force",)))
    return False


def _git_base(words: list[str], cwd: str | None) -> str | None:
    """The directory git runs in: `cwd` moved by each ``-C <dir>`` global option
    in turn (an absolute one replaces it, an empty one is ignored; see
    `_native_dir`), `UNKNOWN_DIR` when a ``-C`` value holds a `$` or backquote
    the shell expands, or None when `cwd` is unknown."""
    base, i = cwd, 1
    while i < len(words) and words[i].startswith("-"):
        if words[i] in GIT_GLOBAL_VALUES:
            value = words[i + 1] if i + 1 < len(words) else ""
            if words[i] == "-C" and value:
                if "$" in value or "`" in value:
                    return UNKNOWN_DIR
                native = _native_dir(value)
                if native == UNKNOWN_DIR:
                    return UNKNOWN_DIR
                if base is not None:
                    base = os.path.join(base, native)
            i += 2
        else:
            i += 1
    return base


def _destroys(words: list[str], configs: tuple[str, ...] = (),
              cwd: str | None = None) -> bool:
    """Whether this command is a destructive git or rm operation. `cwd` is the
    hook's working directory, used to tell a path from a branch name."""
    name = program(words[0], strict=True)
    if name == "rm":
        opts = _options(words[1:])
        return _has(opts, "rR", ("--recursive",)) and _has(opts, "f", ("--force",))
    if name != "git":
        return False
    found, sub, args = _git_parts(words)
    if sub is None:
        return False
    if sub not in GUARDED_SUBS and _unread_alias((*configs, *found), sub):
        return True
    return _git_destroys(sub, _options(args, sub), (*found, *configs), _git_base(words, cwd))


def _unread_alias(configs: tuple[str, ...] | list[str], sub: str) -> bool:
    """Whether the last `alias.<sub>` definition is a `--config-env` setting:
    git runs whatever the environment variable holds, which the guard cannot
    read (fail toward asking)."""
    wanted = f"alias.{sub}".casefold()
    for config in reversed(configs):
        name, has_value, value = config.partition("=")
        if has_value and name.strip().casefold() == wanted:
            return value == ENV_VALUE
    return False


def _alias_target(configs: list[str], sub: str) -> tuple[bool, str] | None:
    """(is a shell command, its text) for the `alias.<sub>` setting among
    `configs`, or None when none defines it. git uses the last definition, so
    `configs` lists the sources in git's order: `GIT_CONFIG_COUNT` pairs, then
    `GIT_CONFIG_PARAMETERS`, then `-c` (git 2.50).

    A value starting with `!` is a shell command git runs through the shell;
    any other value is the subcommand plus its arguments. A `--config-env`
    alias (`ENV_VALUE`) runs text the guard cannot see, so it is not followed
    here; `_destroys` asks on it instead.
    """
    wanted = f"alias.{sub}".casefold()
    for config in reversed(configs):
        name, has_value, value = config.partition("=")
        if not has_value or name.strip().casefold() != wanted:
            continue
        if value == ENV_VALUE:
            return None
        value = value.strip()
        if value.startswith("!"):
            return True, value[1:]
        return (False, value) if value else None
    return None


def _judged(words: list[str], configs: tuple[str, ...] = (),
            depth: int = 0) -> list[list[str]]:
    """The command words to judge: a dashed `git-<sub>` program, with or without
    a path, is `git <sub>`, and `git -c alias.<name>=… <name> …`
    is judged as what the alias runs.

    `configs` adds alias definitions gathered outside the command's own words —
    the leading `GIT_CONFIG_*` environment assignments of its segment. A `!`
    alias value is re-parsed with strict `segments`/`expand` (a fresh process:
    the surrounding `-c` settings and assignments do not reach it); any other
    value takes the alias name's place as the subcommand and its arguments
    (the alias's own `-c` definition stays in front of it, as the command's
    other global options do). Unreadable input raises, and `classify` then
    falls back to the raw-string reading whole — fail toward asking.
    """
    name = program(words[0], strict=True)
    if name.startswith("git-") and len(name) > 4:
        return _judged(["git", name[4:], *words[1:]], configs, depth)
    if name != "git" or depth >= ALIAS_LIMIT:
        return [words]
    found, sub, args = _git_parts(words)
    if sub is None or sub in GUARDED_SUBS:
        return [words]
    alias = _alias_target([*configs, *found], sub)
    if alias is None:
        return [words]
    is_shell, value = alias
    if not is_shell:
        lines = segments(value, strict=True)
        if not lines:
            return [words]
        # words[:i] keeps the global options (and the alias definition); args
        # are contiguous after words[i], so i = len(words) - len(args) - 1
        head = words[:len(words) - len(args) - 1]
        out = _judged([*head, *lines[0], *args], configs, depth + 1)
        for extra in lines[1:]:
            out.extend(_judged(extra, (), depth + 1))
        return out
    out: list[list[str]] = []
    for segment in segments(value, strict=True):
        for inner in expand(segment, strict=True):
            if inner:
                out.extend(_judged(inner, (), depth + 1))
    return out


def _env_configs(assignments: list[str]) -> list[str]:
    """The git config settings one segment's leading `GIT_CONFIG_*` assignments
    name: `GIT_CONFIG_COUNT` with `GIT_CONFIG_KEY_<n>`/`GIT_CONFIG_VALUE_<n>`
    pairs, and `GIT_CONFIG_PARAMETERS` (git quotes each `key=value` entry)."""
    env = {}
    for word in assignments:
        env_name, _, value = word.partition("=")
        env[env_name] = value
    configs = []
    count = env.get("GIT_CONFIG_COUNT", "")
    if count.isdigit():
        for i in range(int(count)):
            key = env.get(f"GIT_CONFIG_KEY_{i}")
            if key is not None:
                configs.append(f"{key}={env.get(f'GIT_CONFIG_VALUE_{i}', '')}")
    parameters = env.get("GIT_CONFIG_PARAMETERS", "")
    if parameters:
        configs += [quoted or bare for quoted, bare
                    in re.findall(r"'([^']*)'|([^'\s]+)", parameters)]
    return configs


def _env_git_configs(cmd: str) -> list[tuple[list[str], list[list[str]]]]:
    """(config settings, the commands they prefix) for each segment whose
    leading `GIT_CONFIG_*` assignments name git config settings.

    Those assignments reach the git command of their segment as `-c` settings
    do, so the commands are judged with them — an alias the
    assignments define is resolved with the same rules as a `-c` alias.
    """
    pairs = []
    for segment in segments(cmd, strict=True):
        i = 0
        while i < len(segment) and is_assignment(segment[i]):
            i += 1
        if i == 0:
            continue
        configs = _env_configs(segment[:i])
        if not configs:
            continue
        commands = [judged for words in expand(segment[i:], strict=True) if words
                    for judged in _judged(words, tuple(configs))]
        if commands:
            pairs.append((configs, commands))
    return pairs


def _commands(cmd: str, bodies: list | None = None) -> list[list[str]]:
    """Every command the shell would run for `cmd`, wrappers stripped and git
    aliases and dashed `git-<sub>` programs resolved (strict read).

    With `bodies`, words carry their source spans and heredoc bodies are collected.
    """
    found: list[list[str]] = []
    for segment in segments(cmd, strict=True, bodies=bodies):
        for words in expand(segment, strict=True):
            if words:
                found.extend(_judged(words))
    return found


# --- fail toward asking --------------------------------------------------------

def _runs_unread_text(words: list[str]) -> bool:
    """Whether this command runs text the guard cannot read as commands.

    A shell with no `-c` script (it reads stdin — a heredoc, a here-string, a
    pipe — or a file or `<(…)`), `source`/`.`/`eval` (whose strict re-parse
    leaves a substituted word), and a command word built from `$…` or a
    backquote. `expand` has already replaced `bash -c '…'` by its script's
    commands, so a shell still standing here has no readable script.
    """
    first = words[0]
    if "$" in first or "`" in first:
        return True
    return program(first, strict=True) in SHELLS | {"source", ".", "eval"}


def _git_data(words: list[str], index: int) -> bool:
    """Whether words[index] is a git commit/merge/tag message or a log --grep pattern."""
    _, sub, args = _git_parts(words)
    first = len(words) - len(args)
    if sub is None or index < first:
        return False
    word, prev = words[index], words[index - 1] if index > first else ""
    if sub in MESSAGE_SUBS:
        return (word.startswith("--") and _abbrev(word.split("=", 1)[0], "--message")
                and "=" in word) \
            or (bool(re.fullmatch(r"-[A-Za-z]*m", prev)) or _abbrev(prev, "--message")) \
            or bool(re.match(r"-[A-Za-z]*m.", word))
    if sub in GREP_SUBS:
        return word.startswith("--grep=") or prev == "--grep"
    return False


_RUNS = re.compile(r"\$\(|`|[<>]\(")  # text bash would run inside an expanding word


def _dropped_is_data(literal: bool, text: str, kind: str) -> bool:
    """Whether text the tokenizer dropped (see `segments`' `bodies`) is only data.

    A comment; a heredoc body whose delimiter was quoted, or with no `$(`,
    backquote or `<(`; a redirection target or here-string word with none of
    those outside single quotes (a quote inside an unquoted heredoc body is
    only a character, so that stripping applies to words alone).
    """
    if kind == "substitution":
        return False
    if literal:
        return True
    if kind == "target":
        text = re.sub(r"'[^']*'", "", text)
    return not _RUNS.search(text)


def _data_spans(commands: list[list[str]], bodies: list) -> list[tuple[int, int]]:
    """Source spans that are only data, and nothing that bash executes.

    Dropped text that `_dropped_is_data` accepts; a quoted argument of an
    echo/printf/grep/rg; a git commit/merge/tag message or log --grep pattern;
    a gh --title/--body/… text value; a `python -c` string.
    """
    spans = [(start, end) for start, end, literal, text, kind in bodies
             if _dropped_is_data(literal, text, kind)]
    for words in commands:
        name = program(words[0], strict=True)
        spans += [(word.start, word.end) for index, word in enumerate(words[1:], 1)
                  if isinstance(word, Word) and _is_data_word(name, words, index)]
    return spans


def _gh_data(words: list[str], index: int) -> bool:
    """Whether words[index] is the text of a gh --title/--body/… option.

    The value is data whether it follows the option (`--body '…'`) or is
    attached to it (`--body=…`); a ``$(…)`` inside it still runs, and
    `_residual` keeps substitution spans visible as code.
    """
    word, prev = words[index], words[index - 1] if index else ""
    return prev in GH_TEXT_VALUES or word.startswith(GH_TEXT_ATTACHED)


def _is_data_word(name: str, words: list[str], index: int) -> bool:
    """Whether words[index] of a `name` command is only printed, matched or run as Python."""
    if name in DATA_PROGRAMS:
        return words[index].quoted
    if name == "git":
        return _git_data(words, index)
    if name == "gh":
        return _gh_data(words, index)
    return name.startswith("python") and bool(re.fullmatch(r"-[A-Za-z]*c", words[index - 1]))


def _residual(cmd: str, data: list[tuple[int, int]], bodies: list) -> str:
    """`cmd` with its data blanked (same length, so nothing else moves).

    A substitution inside a data word is code: it is restored, and only the
    data inside it (a quoted heredoc, a printf argument) is blanked again. The
    spans nest, so applying them outermost first gets every level right.
    """
    marks = [(start, end, True) for start, end in data]
    marks += [(start, end, False) for start, end, _, _, kind in bodies if kind == "substitution"]
    chars = list(cmd)
    for start, end, blank in sorted(marks, key=lambda mark: mark[0] - mark[1]):
        chars[start:end] = " " * (end - start) if blank else cmd[start:end]
    return "".join(chars)


def _classify_text(cmd: str) -> tuple[str, str, str]:
    """The raw-string reading, for commands the tokenizer cannot read."""
    if NO_VERIFY.search(cmd):
        return "ask", NO_VERIFY_AGENT_MSG, NO_VERIFY_USER_MSG
    if DESTRUCTIVE.search(cmd):
        return "ask", DESTRUCTIVE_AGENT_MSG, DESTRUCTIVE_USER_MSG
    return "allow", "", ""


def _asks_before_failure(cmd: str, cwd: str | None = None) -> tuple[str, str, str] | None:
    """The ask the complete lines before the failing one produce, or None.

    bash runs every complete line before the one it cannot parse, so when the
    strict reader raises, the lines up to the failure are still read the
    normal way: `readable_prefix` finds where they end (never inside an open
    quote, heredoc or a construct spanning lines). The whole command keeps its
    raw-string reading. A chunk is read with the same parse `classify` runs,
    so classifying the prefix does not fail again. When the scan stops
    unfinished (a multi-line construct too long to read line by line), the
    lines past it are unread, so the guard asks (fail toward asking).
    """
    def reads(chunk: str) -> bool:
        try:
            _commands(chunk)
            _env_git_configs(chunk)
        except (ShellSyntaxError, IndexError, RecursionError):
            return False
        return True

    cut, finished = readable_prefix(cmd, reads)
    if not finished:
        return "ask", UNREAD_AGENT_MSG, UNREAD_USER_MSG
    if not cut:
        return None
    verdict = classify(cmd[:cut], cwd)
    return verdict if verdict[0] == "ask" else None


def classify(cmd: str, cwd: str | None = None) -> tuple[str, str, str]:
    """Return (permission, agent_message, user_message) for one command.

    `cwd` is the directory the command starts in (the hook payload's ``cwd``);
    `git checkout <operand>` uses it to tell a path from a branch name. A
    ``cd`` earlier in the command is not followed.

    Fail toward asking: the command-position reading asks on its own, and the
    raw-string reading still asks on whatever is left once proven data is
    blanked. So the guard asks at least where the raw-string reading alone
    would, except on that data.
    """
    if not cmd:
        return "allow", "", ""
    bodies: list = []
    try:
        commands = _commands(cmd, bodies)
        env_pairs = _env_git_configs(cmd)
    except (ShellSyntaxError, IndexError, RecursionError):
        asked = _asks_before_failure(cmd, cwd)
        if asked is not None:
            return asked
        return _classify_text(cmd)
    if any(_bypasses(words) for words in commands) \
            or any(_bypasses(words, tuple(configs))
                   for configs, group in env_pairs for words in group):
        return "ask", NO_VERIFY_AGENT_MSG, NO_VERIFY_USER_MSG
    if any(_destroys(words, cwd=cwd) for words in commands) \
            or any(_destroys(words, tuple(configs), cwd)
                   for configs, group in env_pairs for words in group):
        return "ask", DESTRUCTIVE_AGENT_MSG, DESTRUCTIVE_USER_MSG
    if any(_runs_unread_text(words) for words in commands):
        return _classify_text(cmd)
    return _classify_text(_residual(cmd, _data_spans(commands, bodies), bodies))


def _emit(permission: str, agent_msg: str = "", user_msg: str = "") -> None:
    """Write Claude Code's PreToolUse decision contract.

    Not a flat `{"permission", "agentMessage", "userMessage"}` shape: Claude Code
    ignores that, which would make the documented wiring a silent no-op.

    Claude Code reads `hookSpecificOutput.permissionDecision` (allow|deny|ask),
    with `permissionDecisionReason` shown to the user and `additionalContext`
    passed to the model. Exit 0 means "parse this JSON".
    """
    block: dict = {
        "hookEventName": "PreToolUse",
        "permissionDecision": permission,
    }
    if user_msg:
        block["permissionDecisionReason"] = user_msg
    if agent_msg:
        block["additionalContext"] = agent_msg
    sys.stdout.write(json.dumps({"hookSpecificOutput": block}))


def main() -> int:
    """Emit a decision only when the command must be confirmed or blocked.

    A hook ``allow`` bypasses the operator's permission rules outright, so
    benign or unparsable input produces no output at all and defers to the
    normal permission flow; ``classify()`` still returns ``allow`` internally.
    """
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    cwd = data.get("cwd") if isinstance(data, dict) else None
    permission, agent_msg, user_msg = classify(
        command_of(data), cwd if isinstance(cwd, str) and cwd else os.getcwd())
    if permission != "allow":
        _emit(permission, agent_msg, user_msg)
    return 0


if __name__ == "__main__":
    sys.exit(main())
