"""Whether a session may push HEAD (plan 11, PR 11E): reading the command, then the rules.

``read`` accepts only what it can read with confidence: one ``git push`` that comes first in the
command and sends HEAD. Anything after it cannot change what it sends. Anything else that pushes
is refused with the form to use, because the check runs before the command does: in
``git commit && git push`` it would look at the wrong commit.

``refusals`` applies the rules Joshua approved on 2026-12-23. It reads the ledger and asks git
only whether one commit is an ancestor of another; nothing here writes.
"""
from __future__ import annotations

import re
import shlex
from collections.abc import Callable
from dataclasses import dataclass

from attention import sessions, stale
from worldview import model

_SEPARATORS = ";&|()\n"
_GIT_VALUES = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env",
               "--super-prefix", "--exec-path"}
_SHELLS = {"bash", "sh", "zsh", "dash", "pwsh", "powershell", "cmd", "eval", "iex",
           "invoke-expression", "xargs"}
_FLAGS = {"-u", "--set-upstream", "-q", "--quiet", "-v", "--verbose", "--progress",
          "--no-progress", "-f", "--force", "--force-with-lease", "--force-if-includes",
          "--porcelain", "--verify", "--no-verify", "--atomic", "--thin", "--no-thin",
          "--no-follow-tags"}
# Commands that put new commits on the branch.
_COMMITS = {"commit", "merge", "cherry-pick", "revert", "am", "rebase", "pull"}
_MOVES = {"cd", "chdir", "pushd", "set-location", "sl"}

ALONE = ("run `git push` as its own command, from the repository, sending HEAD "
         "(for example `git push -u origin HEAD`)")


class Unreadable(ValueError):
    """The command pushes, or may, in a form that cannot be checked beforehand."""


@dataclass(frozen=True)
class Push:
    directory: str | None  # git -C, relative to the hook's directory
    remote: str | None
    source: str | None  # the refspec's source; None when the command names none
    sends: bool  # False for a dry run or a deletion, which send no work


def _segments(command: str, powershell: bool) -> list[list[str]]:
    """The command's words, split where one command ends and the next begins."""
    joined = command.replace("\r\n", "\n").replace("`\n" if powershell else "\\\n", " ")
    lexer = shlex.shlex(joined, posix=True, punctuation_chars=_SEPARATORS)
    lexer.whitespace, lexer.whitespace_split, lexer.commenters = " \t\r", True, ""
    if powershell:
        lexer.escape = "`"
    segments, redirecting = [[]], False
    for word in lexer:
        if word == "&" and segments[-1] and segments[-1][-1].endswith((">", "<")):
            segments[-1][-1] += "&"  # 2>&1, which is not a separator
            redirecting = True
        elif redirecting:
            segments[-1][-1] += word
            redirecting = False
        elif word and all(character in _SEPARATORS for character in word):
            segments.append([])
        else:
            segments[-1].append(word)
    return [segment for segment in segments if segment]


def _program(word: str) -> str:
    return re.split(r"[\\/]", word)[-1].lower().removesuffix(".exe")


def _subcommand(words: list[str]) -> tuple[int, str] | None:
    """Where ``git``'s subcommand is in the words after it."""
    index = 0
    while index < len(words):
        if words[index] in _GIT_VALUES:
            index += 2
        elif words[index].startswith("-"):
            index += 1
        else:
            return index, words[index]
    return None


def _git_calls(segment: list[str]) -> list[tuple[int, int, str]]:
    """(where git is, where its subcommand is, the subcommand) for every ``git`` word."""
    found = []
    for index, word in enumerate(segment):
        if _program(word) == "git":
            named = _subcommand(segment[index + 1:])
            if named is not None:
                found.append((index, index + 1 + named[0], named[1]))
    return found


def _hidden_push(segment: list[str]) -> bool:
    """A shell given its command as text: ``bash -c "git push"``."""
    return (_program(segment[0]) in _SHELLS
            and any(re.search(r"\bgit\b.*\bpush\b", word, re.S) for word in segment[1:]))


def _words(segment: list[str]) -> list[str]:
    """The words without redirections."""
    kept, skip = [], False
    for word in segment:
        if skip:
            skip = False
        elif re.fullmatch(r"\d*(>>?|<)", word):
            skip = True
        elif not re.match(r"\d*(>>?|<)", word):
            kept.append(word)
    return kept


def read(command: str, *, powershell: bool = False) -> Push | None:
    """The push in ``command``; ``None`` when it has none. Raises ``Unreadable``."""
    if "push" not in command:
        return None
    try:
        segments = _segments(command, powershell)
    except ValueError as exc:
        if re.search(r"\bgit\b.*\bpush\b", command, re.S):
            raise Unreadable(f"the command could not be read ({exc}); {ALONE}") from exc
        return None
    pushes = [(number, call) for number, segment in enumerate(segments)
              for call in _git_calls(segment) if call[2] == "push"]
    if any(_hidden_push(segment) for segment in segments):
        raise Unreadable(f"the push is inside another shell's command; {ALONE}")
    if not pushes:
        return None
    number, (git_at, push_at, _) = pushes[0]
    if len(pushes) > 1 or number != 0 or git_at != 0:
        raise Unreadable(f"something runs before or around the push, so the commit it will send "
                         f"is not known yet; {ALONE}")
    segment = segments[0]
    if any("$" in word or (not powershell and "`" in word) for word in segment):
        raise Unreadable(f"the push uses a variable or a nested command; {ALONE}")
    before = segment[1:push_at]
    directory = None
    if before:
        if len(before) != 2 or before[0] != "-C":
            raise Unreadable(f"git options before `push` can change what it sends; {ALONE}")
        directory = before[1]
    words = _words(segment[push_at + 1:])
    if any(word in ("--dry-run", "-n", "--delete", "-d") for word in words):
        return Push(directory, None, None, sends=False)
    places = []
    for word in words:
        if word.startswith("-"):
            if word.split("=", 1)[0] not in _FLAGS:
                raise Unreadable(f"`{word}` can send more than HEAD, or is not known here; "
                                 f"{ALONE}")
        else:
            places.append(word)
    if len(places) > 2:
        raise Unreadable(f"the push names more than one ref; {ALONE}")
    source = places[1].removeprefix("+").split(":", 1)[0] if len(places) == 2 else None
    if source == "":
        return Push(directory, places[0], None, sends=False)  # `:branch` deletes it
    return Push(directory, places[0] if places else None, source, sends=True)


def commit_places(command: str, *, powershell: bool = False) -> list[tuple[str, ...]]:
    """Where ``command`` may add commits: each place is the directories to enter in turn.

    ``()`` is where the command started. After a ``cd``, the directories before it still count,
    since a subshell may have ended. Unreadable text counts as a commit where it started.
    """
    try:
        segments = _segments(command, powershell)
    except ValueError:
        return [()]
    bases: list[tuple[str, ...]] = [()]
    places: list[tuple[str, ...]] = []
    for segment in segments:
        if _program(segment[0]) in _MOVES:
            named = [word for word in _words(segment[1:]) if not word.startswith("-")]
            bases += [(*bases[-1], named[-1])] if named else []
        for git_at, name_at, name in _git_calls(segment):
            if name in _COMMITS:
                options = segment[git_at + 1:name_at]
                inside = tuple(value for option, value in zip(options, options[1:])
                               if option == "-C")
                places += [place for base in bases if (place := base + inside) not in places]
    return places


def _ended_at(beliefs: dict[str, model.Belief], name: str) -> int:
    """The seq at which the last belief in ``name``'s chain of successors ended."""
    last = 0
    while beliefs[name].expired_seq is not None:
        last = max(last, beliefs[name].expired_seq)
        if beliefs[name].superseded_by is None:
            break
        name = beliefs[name].superseded_by
    return last


def _work_under(entries: list[dict], shown: stale.Shown, branch: str) -> int | None:
    """The seq of the last commit on ``branch`` that may hold the work of ``shown``'s run.

    That is every commit the session made from when it was shown the decisions until it recorded a
    later run, and the first after that, which can carry what was left uncommitted.
    """
    same = {item.run for item in stale.shown(entries)
            if item.session == shown.session and item.seq > shown.seq}
    until = min((run.setup_seq for run in stale.runs(entries) if run.run in same),
                default=len(entries) + 1)
    seqs = [work.seq for work in stale.work(entries)
            if work.session == shown.session and work.branch == branch and work.seq > shown.seq]
    during = [seq for seq in seqs if seq < until]
    after = [seq for seq in seqs if seq > until][:1]
    return max(during + after, default=None)


def refusals(entries: list[dict], session: str, branch: str, head: str,
             contains: Callable[[str], bool]) -> list[str]:
    """Why ``session`` may not push ``head`` from ``branch``; empty when it may.

    ``contains(commit)`` says whether ``head`` includes ``commit``.
    """
    command = sessions.command()
    again = f"run `{command} show --session {session}` and record what your work relies on"
    shown = sessions.latest(entries, session)
    if shown is None:
        return [f"this session has not recorded which decisions its work relies on; {again}"]
    if shown.decisions != stale.standing_ids(entries):
        return [f"the standing decisions have changed since run {shown.run} was shown them; "
                f"{again}"]
    if sessions.declared(entries, shown.run) is None:
        return [f"run {shown.run} has not recorded which decisions its work relies on: "
                f"`{command} setup {shown.run} --premise ID --by claude`, or "
                f"`{command} no-premise {shown.run} --reason \"WHY\" --by claude`"]

    beliefs = model.replay(entries)
    receipt = stale.checkpoint(entries, shown.run, stale.DISPATCH, head)
    reasons = [f"decision {flag.premise!r} is {flag.status}; {again}" for flag in receipt.flags]
    results = {item.example: item.result for item in receipt.results}
    checks = [check for check in stale.push_checks(entries)
              if check.branch == branch and contains(check.commit)]
    needed: dict[str, list[str]] = {}
    for earlier in stale.shown(entries):
        if earlier.run == shown.run:
            continue
        work = _work_under(entries, earlier, branch)
        if work is None:
            continue
        # A run that never said what it relied on may have relied on anything it was shown.
        recorded = sessions.declared(entries, earlier.run)
        for premise in earlier.decisions if recorded is None else recorded.premises:
            if beliefs[premise].status == model.STANDING:
                continue
            since = max(work, _ended_at(beliefs, premise))
            if not any(check.seq > since for check in checks):
                needed.setdefault(premise, []).append(earlier.run)
    for premise, held in needed.items():
        successor = stale.successor_of(beliefs, premise)
        linked = stale.results_at(entries, successor, head) if successor else {}
        if linked:
            results.update(linked)
        elif not stale.is_reassessed(entries, premise, successor, head):
            instead = f"now {successor!r}" if successor else "with nothing in its place"
            reasons.append(
                f"this branch holds work by {', '.join(held)} that relied on {premise!r}, or "
                f"was shown it and did not say. It has ended ({instead}), and no example tests the "
                f"change. Check that work against what stands now and fix it, then record it for "
                f"this commit: `{command} reassess "
                f"{shown.run} --ended {premise} --reason \"WHAT YOU CHECKED\" --by claude`")
    reasons += [f"example {name!r} is {result} on this commit; run `{command} rerun {name} "
                f"--python PYTHON`, with an interpreter that has this project's tests installed"
                for name, result in results.items() if result != stale.PASSED]
    return reasons
