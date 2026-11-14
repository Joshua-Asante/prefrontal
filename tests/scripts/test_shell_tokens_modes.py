"""The two modes of scripts/_shell_tokens.py.

Default mode is the lenient reading (never raises, substitution bodies before their
command); strict mode is the shell guards' reading (raises, bodies after). The guard
suites pin strict mode's details; these pin the split and default mode.
"""
from __future__ import annotations

import pytest

from scripts import _shell_tokens as tokens

PUSH = ["git", "push", "origin", "feat"]


def test_substitution_bodies_come_before_the_command_in_default_mode_only():
    """Default mode runs the substitution first; strict defers it to after its segment."""
    command = 'git commit -m "$(git push origin feat)" --amend'
    enclosing = ["git", "commit", "-m", "$(git push origin feat)", "--amend"]
    assert tokens.segments(command) == [PUSH, enclosing]
    assert tokens.segments(command, strict=True) == [enclosing, PUSH]


@pytest.mark.parametrize("command", [
    "echo $'abc", "x=$(git push origin feat", 'echo "abc', "echo `pwd",
    "cat <<EOF\nno end", "echo x >", "cat <<",
])
def test_default_mode_is_lenient_where_strict_mode_raises(command):
    """A default-mode caller fails open on unreadable input; the shell guard falls back
    to its regexes when strict mode raises."""
    tokens.segments(command)  # never raises
    with pytest.raises(tokens.ShellSyntaxError):
        tokens.segments(command, strict=True)


@pytest.mark.parametrize("wrapped", [
    "sudo -u me", "sudo -uroot", "sudo -Eu root", "sudo --user=me", "sudo --user me",
    "sudo --", "time -p", "nice -n 5", "nice", "exec -a name", "nohup", "command",
])
@pytest.mark.parametrize("strict", [False, True])
def test_wrapper_options_are_skipped_getopt_style_in_both_modes(wrapped, strict):
    """One option table per wrapper serves both modes (`-uroot` takes no next word)."""
    assert tokens.expand([*wrapped.split(), *PUSH], strict=strict) == [PUSH]


def test_matching_paren_skips_a_heredoc_body_with_parentheses_and_quotes():
    """The `$(cat <<'EOF' … EOF)` commit idiom stays balanced."""
    text = "$(cat <<'EOF'\nfix(guard): it's )(\nEOF\n)"
    assert tokens.matching_paren(text, 2) == len(text) - 1
    assert tokens.matching_paren("$(echo ')'", 2) == len("$(echo ')'")  # unclosed: len(text)


def test_default_mode_decodes_ansi_c_and_keeps_empty_quoted_words():
    """`$'…'` is decoded (an unterminated one runs to the end) and `''` stays a word."""
    assert tokens.segments("git push origin $'fe\\x61t' '' \"\"") == [[*PUSH, "", ""]]
    assert tokens.segments("echo $'unterminated\\tvalue") == [["echo", "unterminated\tvalue"]]


@pytest.mark.parametrize("command,first", [
    ("echo $'\\c'; git push origin feat", ["echo", "\\c"]),
    ("printf %s $'a\\c\\'b'; git push origin feat", ["printf", "%s", "a\x1c'b"]),
    ("echo $''#x; git push origin feat", ["echo", "#x"]),
])
def test_default_mode_ansi_c_ends_where_bash_ends_it(command, first):
    """`\\c` never swallows the closing quote and `$''#` is a word, so the push stays visible."""
    assert tokens.segments(command) == [first, PUSH]


@pytest.mark.parametrize("wrapped", [
    "sudo -R /jail", "sudo --role r", "/usr/bin/time --output t.txt", "nice --adjustment 5",
])
def test_default_mode_reads_value_options_from_the_shared_tables(wrapped):
    """A value option's value is not the command; the shared tables skip it."""
    assert tokens.expand([*wrapped.split(), *PUSH]) == [PUSH]


# --- default mode reads env/timeout options; comments after '' -------------------

@pytest.mark.parametrize("wrapped", [
    "timeout -k 5 60", "timeout -s KILL 60", "timeout --kill-after 5 10",
    "env -C /repo", "env --chdir /repo", "env -u NAME", "env --unset NAME",
])
def test_default_mode_skips_env_and_timeout_option_values(wrapped):
    """`timeout -k 5 60 cmd` must not leave the duration as the command, nor
    `env -C dir cmd` the directory: the shared _ENV_OPTS/_TIMEOUT_OPTS tables skip
    each option's value, and timeout's one duration word."""
    assert tokens.expand([*wrapped.split(), *PUSH]) == [PUSH]


@pytest.mark.parametrize("wrapped", ["timeout 120", "env FOO=1", "env -i"])
def test_default_mode_duration_and_assignments_are_unchanged(wrapped):
    """Neighbours: a bare duration and assignments."""
    assert tokens.expand([*wrapped.split(), *PUSH]) == [PUSH]


def test_default_mode_does_not_split_env_s_and_skips_its_value():
    """Default mode must never raise, so `env -S '…'` is not split (strict mode
    splits it): the option and its value are skipped whole."""
    assert tokens.expand(["env", "-S", "git push origin feat"]) == []


@pytest.mark.parametrize("quote", ["''", '""', '$""'])
def test_default_mode_a_quoted_empty_word_starts_a_word(quote):
    """`#` starts a comment only before a word has begun, and a quoted empty word
    has — `echo ''#x` is `echo #x`, so the push after the `;` stays visible rather
    than being swallowed as part of the comment."""
    assert tokens.segments(f"echo {quote}#x; git push origin feat") == [["echo", "#x"], PUSH]


@pytest.mark.parametrize("command", ["echo x #c", "echo x;#c"])
def test_default_mode_comments_still_start_where_bash_starts_them(command):
    """Neighbours: after a word, or after `;`, `#` is still a comment."""
    assert tokens.segments(command) == [["echo", "x"]]


def _strict_reads(chunk: str) -> bool:
    try:
        for words in tokens.segments(chunk, strict=True):
            if words:
                tokens.expand([str(w) for w in words], strict=True)
    except Exception:
        return False
    return True


@pytest.mark.parametrize("text,expected_end", [
    ('echo a\necho b\necho "open', len("echo a\necho b\n")),
    # a `$(…)` spanning lines is read whole, then the broken line is cut off
    ('x=$(\necho a\n)\necho "open', len("x=$(\necho a\n)\n")),
    # a `$(` that never closes ends the scan where it starts
    ('echo a\necho $(\necho b\necho c\n', len("echo a\n")),
    ('echo "open', 0),
])
def test_readable_prefix_ends_after_the_last_complete_readable_line(text, expected_end):
    # Fails if the shared prefix scan cuts inside a construct, or reads past it.
    assert tokens.readable_prefix(text, _strict_reads) == (expected_end, True)


def test_readable_prefix_reports_a_scan_stopped_by_a_long_construct():
    # Fails if a multi-line `$(` longer than the attempt cap is reported as read
    # through: the guards must know the lines past it are unread.
    text = "echo a\nx=$(\n" + "echo b\n" * tokens.PREFIX_ATTEMPTS + ")\necho \"open"
    assert tokens.readable_prefix(text, _strict_reads) == (len("echo a\n"), False)


@pytest.mark.parametrize("text,cuts", [
    ("echo $'it\\'s'\necho b\n", [len("echo $'it\\'s'\n"), len("echo $'it\\'s'\necho b\n")]),
    ("echo $((1<<2))\necho b\n", [len("echo $((1<<2))\n"), len("echo $((1<<2))\necho b\n")]),
    ("((x<<1))\necho b\n", [len("((x<<1))\n"), len("((x<<1))\necho b\n")]),
])
def test_line_cuts_follow_ansi_c_escapes_and_arithmetic(text, cuts):
    # Fails if `$'…\'…'` leaves a quote open or `<<` in arithmetic starts a heredoc.
    assert tokens.line_cuts(text) == cuts


def test_line_cuts_end_at_arithmetic_that_never_closes():
    # Fails if an unterminated `$((` sends the scan back to the same index: Codex
    # review of PR 2 found `echo $((1` hanging both hooks.
    assert tokens.line_cuts("echo a\necho $((1\necho b\n") == [len("echo a\n")]


def test_no_module_defines_a_top_level_name_twice():
    # Fails if a later definition silently replaces an earlier one: a second
    # `_arithmetic_end` with a different contract (-1 for unclosed) caused the hang.
    import ast
    from pathlib import Path
    for path in sorted((Path(__file__).resolve().parents[2] / "scripts").glob("*.py")):
        names = [node.name for node in ast.parse(path.read_text(encoding="utf-8")).body
                 if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
        duplicates = sorted({n for n in names if names.count(n) > 1})
        assert not duplicates, (path.name, duplicates)
