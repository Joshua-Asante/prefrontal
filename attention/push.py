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
from bisect import bisect_left
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from math import inf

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
          "--no-follow-tags", "--no-recurse-submodules"}
# Commands that put new commits on the branch.
COMMITS = {"commit", "merge", "cherry-pick", "revert", "am", "rebase", "pull"}
_MOVES = {"cd", "chdir", "pushd", "set-location", "sl"}
# Words a shell allows before a command.
_LEADING = {"{", "!", "if", "then", "elif", "else", "while", "until", "do", "time", "command",
            "builtin"}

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
    flags: frozenset[str] = frozenset()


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
    return Push(directory, places[0] if places else None, source, sends=True,
                flags=frozenset(word for word in words if word.startswith("-")))


def _roughly(command: str) -> list[list[str]]:
    """The words of text whose quoting cannot be read, good enough to find directories in."""
    parts = re.split(r"[;&|()\n]+", re.sub(r"[\"'`]", "", command))
    return [words for part in parts if (words := part.split())]


def _find[Place](command: str, names: set[str], here: list[Place],
                 enter: Callable[[Place, str], Place | None],
                 powershell: bool) -> tuple[list[Place], bool]:
    """The places ``command`` runs one of ``names`` in, and whether it runs any at all."""
    try:
        segments = _segments(command, powershell)
    except ValueError:
        segments = _roughly(command)
    here, found, any_at_all = list(here), [], False

    def reach(start: Place, path: list[str]) -> Place | None:
        for name in path:
            start = enter(start, name) if start is not None else None
        return start

    for segment in segments:
        while segment and segment[0].lower() in _LEADING:
            segment = segment[1:]
        if not segment:
            continue
        paths = []
        if _program(segment[0]) in _MOVES:
            named = [word for word in _words(segment[1:]) if not word.startswith("-")]
            for place in list(here) if named else []:
                there = enter(place, named[-1])
                if there is not None and there not in here:
                    here.append(there)
        elif _program(segment[0]) in _SHELLS:
            for word in segment[1:]:
                if "git" in word:
                    inside, some = _find(word, names, here, enter, powershell)
                    found += [place for place in inside if place not in found]
                    any_at_all = any_at_all or some
        for git_at, name_at, name in _git_calls(segment):
            if name in names:
                any_at_all = True
                options = segment[git_at + 1:name_at]
                paths.append([value for option, value in zip(options, options[1:])
                              if option == "-C"])
        for place in (reach(start, path) for path in paths for start in here):
            if place is not None and place not in found:
                found.append(place)
    return found, any_at_all


def places[Place](command: str, names: set[str], start: Place,
                  enter: Callable[[Place, str], Place | None], *,
                  powershell: bool = False) -> list[Place]:
    """Every directory where ``command`` may run a git subcommand in ``names``.

    ``enter(place, name)`` is the directory ``name`` leads to from ``place``, or ``None``. After a
    change of directory the earlier ones still count: it may have failed, or been in a subshell
    or pipeline that has ended. When it runs one but no directory can be found, that is ``start``.
    """
    found, any_at_all = _find(command, names, [start], enter, powershell)
    return found or ([start] if any_at_all else [])


def _ended_at(beliefs: dict[str, model.Belief], name: str) -> int:
    """The seq at which the last belief in ``name``'s chain of successors ended."""
    last = 0
    while beliefs[name].expired_seq is not None:
        last = max(last, beliefs[name].expired_seq)
        if beliefs[name].superseded_by is None:
            break
        name = beliefs[name].superseded_by
    return last


@dataclass(frozen=True)
class _BranchWork:
    since: int  # A checked push must come after this sequence number.
    through: int  # Last commit that could carry this work.
    ambiguous: bool


def _last_work(state: stale.State, branch: str) -> dict[str, _BranchWork]:
    """Find each run's work, including a first commit carrying work past the next setup.

    If a possible first commit could belong to another branch, keep looking through the
    first certain one. A push checked since that later setup still covers both runs.
    """
    known: dict[str, list[int]] = defaultdict(list)
    possible: dict[str, list[int]] = defaultdict(list)
    for work in state.work:
        if work.other_branch is None:
            if work.branch == branch:
                known[work.session].append(work.seq)
        elif branch in (work.branch, work.other_branch):
            possible[work.session].append(work.seq)
    until: dict[str, float] = {}
    last = {}
    for shown in reversed(state.shown.values()):
        session = shown.session
        seqs, uncertain = known[session], possible[session]
        end = until.get(session, inf)
        first = bisect_left(seqs, end)
        limit = seqs[first] if first < len(seqs) else inf
        count = bisect_left(uncertain, limit)
        maybe = uncertain[count - 1] if count else 0
        certain = seqs[min(first, len(seqs) - 1)] if seqs else 0
        through = max(certain, maybe)
        if through > shown.seq:
            last[shown.run] = _BranchWork(int(min(through, end)), through, maybe > shown.seq)
        if shown.run in state.runs:
            until[session] = min(end, state.runs[shown.run].setup_seq)
    return last


def _work_description(state: stale.State, branch: str, runs: list[str],
                      work: dict[str, _BranchWork], *, commits: bool) -> str:
    """Name the work without treating an old display label as proof of its branch."""
    if not commits and not any(work[run].ambiguous for run in runs):
        return "this branch holds work by " + ", ".join(runs)
    labels = set()
    names = []
    for run in runs:
        shown = state.shown[run]
        rows = [w for w in state.work if w.session == shown.session
                and branch in (w.branch, w.other_branch) and shown.seq < w.seq <= work[run].through]
        labels.update(w.branch for w in rows if w.other_branch is not None)
        ids = dict.fromkeys(w.commit[:12] for w in rows)
        names.append(f"{run} (commits {', '.join(ids)})")
    if labels:
        return (f"older branch labels are ambiguous ({', '.join(map(repr, sorted(labels)))}). "
                f"Check the original refs before editing. This branch may hold work by "
                f"{'; '.join(names)}")
    return "this branch holds work by " + "; ".join(names)


def refusals(entries: list[dict], session: str, branch: str, head: str,
             contained: Callable[[set[str]], set[str]]) -> list[str]:
    """Why ``session`` may not push ``head`` from ``branch``; empty when it may.

    ``contained(commits)`` gives those of ``commits`` that ``head`` includes. It is asked at most
    once, and the ledger is replayed a fixed number of times: this runs in a hook with a time
    limit, and Claude Code lets the push through when that passes.
    """
    command = sessions.command()
    again = f"run `{command} show --session {session}` and record what your work relies on"
    state = stale.replay(entries)
    beliefs = state.beliefs
    shown = next((item for item in reversed(state.shown.values()) if item.session == session),
                 None)
    if shown is None:
        return [f"this session has not recorded which decisions its work relies on; {again}"]
    if shown.decisions != stale.standing_in(beliefs):
        return [f"the standing decisions have changed since run {shown.run} was shown them; "
                f"{again}"]
    if shown.run not in state.runs:
        return [f"run {shown.run} has not recorded which decisions its work relies on: "
                f"`{command} setup {shown.run} --premise ID --by claude`, or "
                f"`{command} no-premise {shown.run} --reason \"WHY\" --by claude`"]

    receipt = stale.checkpoint(entries, shown.run, stale.DISPATCH, head)
    reasons = [f"decision {flag.premise!r} is {flag.status}; {again}" for flag in receipt.flags]
    results = {item.example: item.result for item in receipt.results}
    last_work = _last_work(state, branch)
    ended: list[tuple[str, str, int]] = []  # decision, run, and what a check must come after
    for earlier in state.shown.values():
        if earlier.run == shown.run or earlier.run not in last_work:
            continue
        # A run that never said what it relied on may have relied on anything it was shown.
        recorded = state.runs.get(earlier.run)
        for premise in earlier.decisions if recorded is None else recorded.premises:
            if beliefs[premise].status != model.STANDING:
                ended.append((premise, earlier.run,
                              max(last_work[earlier.run].since, _ended_at(beliefs, premise))))
    checks = [check for check in state.checks if check.covers(branch)]
    checked = exact = 0
    if ended and checks:
        included = contained({check.commit for check in checks})
        for check in checks:
            if check.commit in included:
                checked = check.seq
                if check.branch_ref is not None:
                    exact = check.seq
    needed: dict[str, list[str]] = {}
    earlier_work: dict[str, list[str]] = {}  # by example, what its pass leaves open
    for premise, run, since in ended:
        if (exact if last_work[run].ambiguous else checked) <= since:
            needed.setdefault(premise, []).append(run)
    for premise, held in needed.items():
        successor = stale.successor_of(beliefs, premise)
        linked = stale.results_at(state, successor, head) if successor else {}
        if linked:
            results.update(linked)
            work = _work_description(state, branch, held, last_work, commits=True)
            note = (f"passing {successor!r}'s examples does not show that earlier work still holds: "
                    f"{work} that relied on {premise!r}, or was shown it and did not say. It has "
                    f"ended, and {successor!r} stands now: \"{beliefs[successor].claim}\" Check that "
                    f"work against it, and fix what disagrees before you push")
            for name in linked:
                earlier_work.setdefault(name, []).append(note)
        elif (premise, successor, head) not in state.reassessed:
            instead = f"now {successor!r}" if successor else "with nothing in its place"
            work = _work_description(state, branch, held, last_work, commits=False)
            reasons.append(
                f"{work} that relied on {premise!r}, or "
                f"was shown it and did not say. It has ended ({instead}), and no example tests the "
                f"change. Check that work against what stands now and fix it, then record it for "
                f"this commit: `{command} reassess "
                f"{shown.run} --ended {premise} --reason \"WHAT YOU CHECKED\" --by claude`")
    reasons += [f"example {name!r} is {result} on this commit; run `{command} rerun {name} "
                f"--python PYTHON`, with an interpreter that has this project's tests installed"
                + "".join(f"; {note}" for note in earlier_work.get(name, ()))
                for name, result in results.items() if result != stale.PASSED]
    return reasons
