#!/usr/bin/env python3
"""Build the process kit's copies of Prefrontal's hooks, skills and hook settings.

The kit ships copies of reviewed files from this repository, with the text that only fits
Prefrontal (its operator's name, its other agent, its own rules and dates) replaced, and
one behaviour changed: a pinned merge asks the operator instead of passing (goal 5 ruling of
2026-11-24, `experiments/user-search/PLAN.md` section 2). Every other line is the reviewed
source, byte for byte.

    python kit/build_kit.py           # write the copies under kit/
    python kit/build_kit.py --check   # exit 1 if a copy differs from what the build makes

Each replacement must match its source exactly the stated number of times, or the build
stops: when a source file changes under a replacement, the kit is rebuilt by hand, not
silently. `tests/test_process_kit.py` runs `--check` logic, so CI fails while a copy is
stale.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "kit"

class Span(NamedTuple):
    """Replace everything from `start` (found exactly once) through the first `end` after it."""

    start: str
    end: str
    new: str


# (old, new, expected count), or a Span, for each source, applied in order.
Replacement = "tuple[str, str, int] | Span"

_OPERATOR_ACTS: list[Replacement] = [
    ("The operator is Joshua (AGENTS.md Roles). The capability ids",
     "The operator is the person who runs the agents (the kit's `PRACTICE.md`). The\n"
     "capability ids", 1),
    ("""  * The repository setting that disallows auto-merge (in place): GitHub then refuses to
    enable auto-merge on any PR, whoever asks.
  * A ruleset named ``main`` (in place since 2026-11-21, see AGENTS.md Guards): it
    refuses direct and forced pushes to ``main`` and requires a pull request and the
    ``pytest`` check. Its admin bypass, for pull requests only, is within an agent's
    reach while agents act as Joshua's account. And a credential with write access can
    merge a PR whose required check is green whatever its reviews say: nothing
    server-side checks the review conditions, so for a merge this hook only informs.""",
     """  * The repository setting that disallows auto-merge, if you turn it on: GitHub then
    refuses to enable auto-merge on any PR, whoever asks.
  * A branch protection rule or ruleset on ``main``, if you add one: it refuses direct and
    forced pushes to ``main`` and can require a pull request and passing checks. An admin
    bypass is within an agent's reach if the agent acts as an admin's account. And a
    credential with write access can merge a PR whose required checks are green whatever
    its reviews say: nothing server-side checks review conditions kept in writing.""", 1),
    ("""  * ``pr.merge``     — pass, with context: since Joshua's ruling of 2026-11-21 a Claude
                       session may merge the PR it owns when every condition in
                       docs/security-review.md holds for the exact head. The hook cannot
                       check those conditions (it sees one tool call, not the PR), so it
                       neither approves nor prompts: it adds the conditions to the
                       agent's context and leaves the call to the session's normal
                       permission handling. A pass is given **only when the merge is""",
     """  * ``pr.merge``     — ask: a merge is the operator's act. The hook cannot check
                       whether a PR is ready (it sees one tool call, not the PR), so the
                       operator confirms each merge, and the agent's context lists what to
                       check first. (Prefrontal's own copy lets a pinned merge pass under
                       its operator's standing ruling; this kit asks.) The ask is given
                       **only when the merge is""", 1),
    ("Auto-merge is never used (AGENTS.md); a merge is always pinned.",
     "Agents never use auto-merge; a merge is always pinned.", 1),
    ("Server-side, the repository setting refuses it for every form.",
     "Server-side, the repository setting (if on) refuses it for every form.", 1),
    ("""it updates nothing. The ``main`` ruleset
                       also refuses such a push server-side (see above).""",
     """it updates nothing. A ``main`` ruleset,
                       if you add one, also refuses such a push server-side.""", 1),
    ("""It covers the Claude Code harness only (Codex sessions
are not hooked).""",
     """It covers the Claude Code harness only (other agents'
harnesses are not hooked).""", 1),
    ("it does not replace the ``main`` ruleset, the repository setting or",
     "it does not replace branch protection, the repository settings or", 1),
    ("`scripts/_shell_tokens.py`", "`_shell_tokens.py`", 1),
    ("""try:  # imported as `scripts.guard_operator_acts` (tests, repo root on sys.path)
    from scripts._shell_tokens import expand, program, readable_prefix, segments
except ImportError:  # run as `python scripts/guard_operator_acts.py`
    from _shell_tokens import expand, program, readable_prefix, segments""",
     """# Run as a script, this file's folder is sys.path[0]; `_shell_tokens.py` sits beside it.
from _shell_tokens import expand, program, readable_prefix, segments""", 1),
    ("""# A pinned merge passes: it emits no permission decision, so it never pre-approves the
# call, and only adds the merge conditions to the agent's context (Joshua, 2026-11-21:
# "if the code passes codex review and security review it can merge"). The pin keeps the
# merge to the exact head that was reviewed. An admin merge still asks: it is Joshua's.
DECISION = {
    "pr.merge": PASS,""",
     """# A pinned merge asks: the operator confirms each merge, and the pin keeps it to the
# exact head that was reviewed. An admin merge asks too, with a stronger warning.
DECISION = {
    "pr.merge": ASK,""", 1),
    # A span, not an exact match: the middle of this message changes with the repository's
    # merge conditions (PR #61 names a second required check), and none of it ships.
    Span("""    "pr.merge": ("Pinned merge (pr.merge): allowed to a Claude session for its own PR on "
                 "the conditions in docs/security-review.md.",""",
         """"is missing, and stop."),""",
     """    "pr.merge": ("Pinned merge (pr.merge): confirm only if this merge is yours to make "
                 "and the PR is ready at the pinned head.",
                 "A merge is the operator's act, so this call waits for the operator. The "
                 "guard has not checked whether the PR is ready and cannot. Check against "
                 "the host now, not from memory: the required checks finished "
                 "successfully at the pinned head (pending, failed or cancelled runs do "
                 "not count); a reviewer other than the author reviewed that exact head "
                 "clean; every review thread is resolved; nothing was pushed after the "
                 "reviewed head. If any of these cannot be shown, do not merge: report "
                 "the PR as ready with its head SHA and what is missing, and stop."),"""),
    ("""                       "`--admin` is never an agent's: it merges past unmet requirements "
                       "(AGENTS.md Review and merge). Report the PR as ready, or what "
                       "blocks it, and stop."),""",
     """                       "`--admin` is never an agent's: it merges past unmet "
                       "requirements. Report the PR as ready, or what blocks it, and "
                       "stop."),""", 1),
    ("""                      "Auto-merge is never used (AGENTS.md Review and merge). Merge pinned "
                      "to the reviewed head SHA when the conditions hold, or report the PR "
                      "as ready instead."),""",
     """                      "Agents never use auto-merge. Ask for a merge pinned to the "
                      "reviewed head SHA when the PR is ready, or report it as ready "
                      "instead."),""", 1),
    ("""                         "`main` takes changes by PR only (AGENTS.md Review and merge); "
                         "a direct push bypasses review and CI. Push a `codex/` or `claude/` branch and "
                         "open a PR."),""",
     """                         "`main` takes changes by PR only; a direct push bypasses "
                         "review and CI. Push a branch and open a PR."),""", 1),
    # A push whose destination the hook cannot see asks in the kit: a user may have no
    # server rule on `main`, and a bare `git push` from `main` updates it (Codex's security
    # review of PR #62 at cefe9bd). Prefrontal's guard leaves that case to its `main` ruleset.
    ("""destination that covers ``main``. ``main`` takes PRs only. A push with
                       no refspec is not judged (the current branch is not visible to the
                       hook), nor is a dry run (""",
     """destination that covers ``main``. ``main`` takes PRs only. A push with
                       no refspec is ``main.implicit_push``; a dry run is not judged (""", 1),
    ("""  * ``pr.merge_admin`` — ask:""",
     """  * ``main.implicit_push`` — ask: a ``git push`` whose destination the hook cannot
                       see: no refspec (git pushes the current branch, or every matching
                       branch, as ``push.default`` says), or a refspec ``HEAD`` / ``@``.
                       Either can update ``main``. Name the branch (``git push origin
                       my-branch``) and the push is judged as above. A dry run is not
                       judged.
  * ``pr.merge_admin`` — ask:""", 1),
    ("""    "main.direct_push": DENY,
}""",
     """    "main.direct_push": DENY,
    "main.implicit_push": ASK,
}""", 1),
    ("""                         "review and CI. Push a branch and open a PR."),
}""",
     """                         "review and CI. Push a branch and open a PR."),
    "main.implicit_push": ("Push with no named destination (main.implicit_push): git "
                           "will push the current branch, or every matching branch, and "
                           "that can include main. Confirm only if you know where it goes.",
                           "The guard cannot see which branch this push updates: with no "
                           "refspec, or with `HEAD` or `@`, it goes wherever the current "
                           "branch and `push.default` send it, which can be `main`. Name "
                           "the branch instead (`git push origin <branch>`); `main` takes "
                           "changes by PR only."),
}""", 1),
    ("""    A push with no refspec pushes the current branch, which this guard cannot see;
    that case is left to branch protection (not yet in place); so is a dry run, which updates nothing
    (`_push_dry_run`). A global option the guard does not list is
    read both as taking the next word and as not taking it.
    \"\"\"
    for path in _command_paths(args, _GIT_GLOBAL_VALUES, _GIT_GLOBAL_BOOLS, 1):
        if not path or args[path[0]] != "push":
            continue
        push_args = args[path[0] + 1:]
        if not _push_dry_run(push_args) and _push_covers_main(push_args):
            return [Hit("main.direct_push")]
    return []
""",
     """    A push whose destination the guard cannot see (`_push_implicit`) asks, as
    ``main.implicit_push``, unless another reading of the words is a push to main. A dry
    run is not judged: it updates nothing (`_push_dry_run`). A global option the guard
    does not list is read both as taking the next word and as not taking it.
    \"\"\"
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
    \"\"\"Whether the push's destination depends on the current branch: no refspec (git
    then pushes as ``push.default`` says, which can be ``main`` or every matching
    branch), or a refspec ``HEAD`` / ``@``, forced or not. Asked only after
    `_push_covers_main`, so a bulk push is already a push to main.\"\"\"
    refspecs = _push_positional(push_args)[1:]
    return not refspecs or any(spec.lstrip("+") in {"HEAD", "@"} for spec in refspecs)
""", 1),
]

_SHELL_COMMAND: list[Replacement] = [
    ("""standing path (AGENTS.md: don't bypass hooks with ``--no-verify``). A git""",
     """standing path (the kit's `PRACTICE.md`: don't bypass hooks). A git""", 1),
    ("`scripts/_shell_tokens.py`", "`_shell_tokens.py`", 1),
    ("Registered as a `PreToolUse` Bash hook in `.claude/settings.json`:",
     "Registered as a `PreToolUse` Bash hook in `~/.claude/settings.json`:", 1),
    ("$CLAUDE_PROJECT_DIR/scripts/guard_shell_command.py",
     "$HOME/.claude/hooks/prefrontal-kit/guard_shell_command.py", 1),
    ("""try:  # imported as `scripts.guard_shell_command` (tests, repo root on sys.path)
    from scripts._shell_tokens import (SHELLS, ShellSyntaxError, Word, expand, is_assignment,
                                       program, readable_prefix, segments)
except ImportError:  # run as `python scripts/guard_shell_command.py`: scripts/ is sys.path[0]
    from _shell_tokens import (SHELLS, ShellSyntaxError, Word, expand, is_assignment,
                               program, readable_prefix, segments)""",
     """# Run as a script, this file's folder is sys.path[0]; `_shell_tokens.py` sits beside it.
from _shell_tokens import (SHELLS, ShellSyntaxError, Word, expand, is_assignment, program,
                           readable_prefix, segments)""", 1),
    ("""fix the hook failure and re-commit unless Joshua "
    "explicitly asked to bypass.\"""",
     """fix the hook failure and re-commit unless the "
    "operator explicitly asked to bypass.\"""", 1),
]

_SHELL_TOKENS: list[Replacement] = [
    ("""`scripts/guard_shell_command.py` and `scripts/guard_operator_acts.py` read
commands with this one module rather than each keeping a copy.""",
     """`guard_shell_command.py` and `guard_operator_acts.py` read commands with this one
module rather than each keeping a copy. (In the process kit this is a copy of Prefrontal's
module of the same name; its tests stay in Prefrontal's repository, which is private.)""", 1),
    ("""fail open on input it cannot read (`tests/scripts/test_shell_tokens_modes.py`
    pins it).""",
     """fail open on input it cannot read (a test in Prefrontal's repository
    pins it).""", 1),
]

# The kit ships three skills, so references to skills it does not ship are replaced with
# self-contained instructions (Codex's review of PR #62 at fdc7650).
_FABLE_METHOD: list[Replacement] = [
    ("For a code defect, `superpowers:systematic-debugging` governs diagnosis and the fix; the",
     "For a code defect, find the root cause before changing code: reproduce it, read the "
     "evidence, test one hypothesis at a time, and fix the cause, not the symptom; the", 1),
    ("use the input-shaped protocol in `work-decomposition`.",
     "split it into disjoint parts, each read or done with its own check, and spot-check each "
     "part's sources before combining them.", 1),
    ("(for a code defect, back into `superpowers:systematic-debugging`)",
     "(for a code defect, back to finding the root cause)", 1),
]

_HANDOFF_VERIFY: list[Replacement] = [
    ("correcting the plan's implementation steps follows `superpowers:executing-plans`.",
     "carry out the plan's steps in order, and stop and report if one turns out to be wrong.", 1),
    ("the coordinator does that with `superpowers:verification-before-completion`.",
     "check it against its evidence instead: the commands it ran and their real output.", 1),
    ("Use before executing a handoff, Codex note, pasted plan,",
     "Use before executing a handoff, another agent's note, pasted plan,", 1),
    ("""- `docs/plans/README.md` lists the open questions that block each handoff. If one is still open on disk, return `NEEDS_CONTEXT`; do not decide it yourself.""",
     """- If the project keeps a list of open questions that block handoffs (a plans index, or the rulings log), read it. If one is still open on disk, return `NEEDS_CONTEXT`; do not decide it yourself.""", 1),
]

# kit path -> (source path, replacements)
COPIES: dict[str, tuple[str, list[Replacement]]] = {
    "hooks/guard_operator_acts.py": ("scripts/guard_operator_acts.py", _OPERATOR_ACTS),
    "hooks/guard_shell_command.py": ("scripts/guard_shell_command.py", _SHELL_COMMAND),
    "hooks/_shell_tokens.py": ("scripts/_shell_tokens.py", _SHELL_TOKENS),
    "skills/handoff-verify/SKILL.md": (".claude/skills/handoff-verify/SKILL.md", _HANDOFF_VERIFY),
    "skills/handoff-verify/agents/openai.yaml": (".claude/skills/handoff-verify/agents/openai.yaml", []),
    "skills/verify-source/SKILL.md": (".claude/skills/verify-source/SKILL.md", []),
    "skills/verify-source/agents/openai.yaml": (".claude/skills/verify-source/agents/openai.yaml", []),
    "skills/fable-method/SKILL.md": (".claude/skills/fable-method/SKILL.md", _FABLE_METHOD),
    "skills/fable-method/agents/openai.yaml": (".claude/skills/fable-method/agents/openai.yaml", []),
    "skills/fable-method/references/failure-modes.md": (
        ".claude/skills/fable-method/references/failure-modes.md", []),
}


# The hooks live in the user's home, outside every checkout, and are wired in user settings:
# a hook inside the project is a file the agent may rewrite, and Claude Code runs it before
# any permission decision (Codex's security review of PR #62 at 4ffe715).
HOOK_DIR = "$HOME/.claude/hooks/prefrontal-kit"

# Added to this repository's denials: Claude Code's edit tools may not change the kit's hooks
# or the user settings that wire them. Shell commands are not covered (README, Limits).
KIT_DENY = [
    "Edit(~/.claude/hooks/prefrontal-kit/**)",
    "Edit(~/.claude/settings.json)",
]


def settings_example() -> bytes:
    """`settings.example.json`, for the user settings: this repository's secret-path read
    denials, the kit's own edit denials, and its PreToolUse guard wiring pointed at the
    kit's hook folder in the user's home. The allow list (this repository's own
    conveniences) and the PostToolUse reminder (tied to its review workflow) are left out."""
    settings = json.loads((ROOT / ".claude/settings.json").read_text(encoding="utf-8"))
    hooks = json.loads(json.dumps(settings["hooks"]["PreToolUse"])
                       .replace("$CLAUDE_PROJECT_DIR/scripts/", f"{HOOK_DIR}/"))
    for entry in hooks:
        for hook in entry["hooks"]:
            if f"{HOOK_DIR}/" not in hook["command"]:
                raise BuildError(f"hook outside the kit's folder: {hook['command']}")
    example = {
        "permissions": {"deny": [*settings["permissions"]["deny"], *KIT_DENY]},
        "hooks": {"PreToolUse": hooks},
    }
    return (json.dumps(example, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


GENERATED = {"settings.example.json": settings_example}


class BuildError(Exception):
    pass


def build_one(kit_path: str) -> bytes:
    """The bytes the kit should hold at `kit_path`, from its source in this repository."""
    source, replacements = COPIES[kit_path]
    # A CRLF working copy (Windows autocrlf) builds the same LF bytes as a Linux checkout.
    text = (ROOT / source).read_bytes().decode("utf-8").replace("\r\n", "\n")
    for replacement in replacements:
        if isinstance(replacement, Span):
            found = text.count(replacement.start)
            if found != 1:
                raise BuildError(f"{source}: expected 1 match of span start "
                                 f"{replacement.start[:60]!r}, found {found}")
            begin = text.index(replacement.start)
            stop = text.find(replacement.end, begin + len(replacement.start))
            if stop < 0:
                raise BuildError(f"{source}: span end {replacement.end[:60]!r} not found")
            text = text[:begin] + replacement.new + text[stop + len(replacement.end):]
            continue
        old, new, count = replacement
        found = text.count(old)
        if found != count:
            raise BuildError(f"{source}: expected {count} match(es) of {old[:60]!r}, found {found}")
        text = text.replace(old, new)
    return text.encode("utf-8")


def built(kit_path: str) -> bytes:
    """The bytes a fresh build writes at `kit_path`."""
    return GENERATED[kit_path]() if kit_path in GENERATED else build_one(kit_path)


def kit_paths() -> list[str]:
    return [*COPIES, *GENERATED]


def stale() -> list[str]:
    """Kit paths whose committed bytes differ from a fresh build (line endings ignored)."""
    out = []
    for kit_path in kit_paths():
        target = KIT / kit_path
        want = built(kit_path)
        have = target.read_bytes().replace(b"\r\n", b"\n") if target.is_file() else None
        if have != want:
            out.append(kit_path)
    return out


def main(argv: list[str]) -> int:
    if argv == ["--check"]:
        bad = stale()
        for kit_path in bad:
            print(f"stale: kit/{kit_path} (run python kit/build_kit.py)")
        return 1 if bad else 0
    if argv:
        print(__doc__)
        return 2
    for kit_path in kit_paths():
        target = KIT / kit_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(built(kit_path))
        print(f"wrote kit/{kit_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
