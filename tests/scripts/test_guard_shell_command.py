"""Regression tests for scripts/guard_shell_command.py.

These tests pin the guard's *logic* independently of any harness wiring, so the
rule it enforces is still checked whether or not the PreToolUse hook is
registered; one test also pins that it is registered.
"""
from __future__ import annotations

import importlib.util
import io
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
GUARD = REPO / "scripts" / "guard_shell_command.py"
# Destructive words are built by concatenation so no test source line is itself
# a command a shell guard would stop on.
RMRF, HARD, NOV, FORCE = "rm " + "-rf", "git reset " + "--hard", "--no-" + "verify", "--for" + "ce"


def _load():
    spec = importlib.util.spec_from_file_location("guard_shell_command", GUARD)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def mod():
    return _load()


@pytest.mark.parametrize(
    "cmd",
    [
        "git commit --no-verify -m wip",
        "git commit -m x --no-gpg-sign",
        "git commit --no-verify --no-gpg-sign -m both",
    ],
)
def test_hook_bypass_asks(mod, cmd):
    """--no-verify is the one rule no git hook can enforce on itself."""
    permission, agent_msg, user_msg = mod.classify(cmd)
    assert permission == "ask"
    assert "standing path" in agent_msg
    assert user_msg


@pytest.mark.parametrize(
    "cmd",
    [
        "git reset --hard origin/main",
        "git clean -fd",
        "git clean -xdf",
        "git checkout -- .",
        "git push --force origin main",
        "git push origin main -f",
        "git branch -D feature",
        "rm -rf build/",
    ],
)
def test_destructive_asks(mod, cmd):
    permission, agent_msg, user_msg = mod.classify(cmd)
    assert permission == "ask"
    assert "git status" in agent_msg
    assert user_msg


@pytest.mark.parametrize(
    "cmd",
    [
        "git status",
        "git commit -m 'ordinary commit'",
        "git push origin my-branch",
        "git push --force-with-lease origin my-branch",
        "pytest tests/ -x",
        "rm build/artifact.o",
        "",
    ],
)
def test_benign_allows(mod, cmd):
    """Force-with-lease and a plain rm must not be swept up as destructive."""
    permission, agent_msg, user_msg = mod.classify(cmd)
    assert permission == "allow"
    assert agent_msg == ""
    assert user_msg == ""


@pytest.mark.parametrize(
    "payload,expected",
    [
        ({"command": "git status"}, "git status"),
        ({"shell_command": "ls"}, "ls"),
        ({"cmd": "pwd"}, "pwd"),
        ({"tool_input": {"command": "git diff"}}, "git diff"),
        ({"tool_input": {}}, ""),
        ({}, ""),
        ("not-a-dict", ""),
    ],
)
def test_command_extraction_accepts_both_payload_shapes(mod, payload, expected):
    """A top-level command key, and Claude Code's PreToolUse shape."""
    assert mod.command_of(payload) == expected


def test_malformed_stdin_fails_open(mod, monkeypatch, capsys):
    """Fail-open is the contract: a parse error must never block a command.

    Fail-open does not mean emitting `allow` — a hook `allow` bypasses the
    operator's permission rules — so unparsable input produces no output at
    all and defers to the normal permission flow.
    """
    monkeypatch.setattr(sys, "stdin", io.StringIO("{not json"))
    assert mod.main() == 0
    assert capsys.readouterr().out.strip() == ""


def test_end_to_end_ask_via_stdin(mod, monkeypatch, capsys):
    monkeypatch.setattr(
        sys, "stdin", io.StringIO(json.dumps({"tool_input": {"command": "rm -rf /tmp/x"}}))
    )
    assert mod.main() == 0
    out = json.loads(capsys.readouterr().out)
    block = out["hookSpecificOutput"]
    assert block["permissionDecision"] == "ask"
    assert block["permissionDecisionReason"]
    assert block["additionalContext"]


def test_emits_claude_code_decision_shape(mod, monkeypatch, capsys):
    """The whole hook is inert if it emits the wrong contract.

    A flat `{"permission", "agentMessage", "userMessage"}` shape would be a
    silent no-op once wired: Claude Code reads
    `hookSpecificOutput.permissionDecision`. This test exercises a command that
    asks (`rm -rf`), because a benign command produces no output at all.
    """
    monkeypatch.setattr(
        sys, "stdin", io.StringIO(json.dumps({"tool_input": {"command": "rm -rf /tmp/x"}}))
    )
    assert mod.main() == 0
    out = json.loads(capsys.readouterr().out)
    assert set(out) == {"hookSpecificOutput"}, "top level must be hookSpecificOutput only"
    block = out["hookSpecificOutput"]
    assert block["hookEventName"] == "PreToolUse"
    assert block["permissionDecision"] in {"allow", "deny", "ask"}
    # The flat shape's keys must not appear at either level.
    for dead in ("permission", "agentMessage", "userMessage"):
        assert dead not in out
        assert dead not in block


def test_guard_is_actually_wired(mod):
    """An unwired gate nobody knows is unwired fails silently.

    This pins that the registration exists and points at this script, so the
    rule cannot be silently lost that way.
    """
    settings = json.loads(
        (REPO / ".claude" / "settings.json").read_text(encoding="utf-8")
    )
    pre = settings.get("hooks", {}).get("PreToolUse", [])
    entries = [
        h.get("command", "")
        for group in pre
        if group.get("matcher") == "Bash"
        for h in group.get("hooks", [])
    ]
    assert any("guard_shell_command.py" in c for c in entries), (
        "guard_shell_command.py is not registered as a PreToolUse Bash hook"
    )


# --- commands, not text ----------------------------------------------------------
# The acceptance suite (tests/test_agent_guards_acceptance.py) pins the main
# cases; these pin how the strict tokenizer reads the neighbouring spellings.

@pytest.mark.parametrize(
    "cmd",
    [
        # a flag after a command substitution stays in its command
        f"git commit -m \"$(cat <<'EOF'\nfix: it's (quoted)\nEOF\n)\" {NOV}",
        f"git push origin \"$(git branch --show-current)\" {FORCE}",
        # substitutions anywhere in a double-quoted word run
        f"echo \"cleaning $({RMRF} build)\"",
        f"echo \"x `{RMRF} build` y\"",
        # runners whose arguments are a command
        f"find . -name '*.pyc' -exec {RMRF} {{}} +",
        f"ls | xargs -n1 {RMRF}",
        f"eval '{RMRF} d'",
        f"{{ {RMRF} d; }}",
        f"sudo -u root {RMRF} d",
        f"timeout -s KILL 5 {HARD}",
        f"nice -n 5 {RMRF} d",
        f"bash -ec '{HARD}'",
        f"X=1 bash -c 'Y=2 {HARD}'",
        f"cat <<< 'x'\n{RMRF} d",  # a here-string is not a heredoc
        # abbreviations git 2.43 accepts for the guarded long options
        "git clean --f", "git checkout --forc", "git restore --staged --w f",
        "git switch --disc x", "git branch --d --forc x", "rm --r --f d",
        # option values are not flags: -s takes "S", so this restores the work tree
        "git restore -sS f",
        "git checkout -fb x",
    ],
)
def test_strict_reading_still_asks(mod, cmd):
    """Spellings the shell or git would run as a destructive operation still ask."""
    assert mod.classify(cmd)[0] == "ask", cmd


@pytest.mark.parametrize(
    "cmd",
    [
        f"git commit -m \"$(cat <<'EOF'\ndon't {RMRF} (ever\nEOF\n)\"",
        f"gh pr create --body \"$(cat <<'EOF'\nNever `{RMRF}`; don't {NOV}.\nEOF\n)\"",
        f"echo 'x `{RMRF} build` y'",
        f"cat <<< '{RMRF} d'\necho ok",
        f"# {RMRF}\necho ok",
        f"git log --oneline | grep '{FORCE}'",
        "command -v rm",
        "git commit -mn",                 # -m with the message "n"
        "git commit -uno -m x",           # -u with the mode "no"
        "git commit -m x -- -n",          # after --, -n is a path
        "git -c core.editor=vim commit -m x",
        "git checkout -bfix",
        "git switch -c fix",
        "git restore --staged --no-worktree f",
        "git push -o +x origin main",     # a push option, not a refspec
        "rm -r -- -f",                    # after --, -f is a path
    ],
)
def test_strict_reading_allows(mod, cmd):
    """Data, lookups and option values never read as a guarded command."""
    assert mod.classify(cmd)[0] == "allow", cmd


@pytest.mark.parametrize(
    "cmd",
    [
        "git commit -qn -m x",
        "git --config-env=core.hooksPath=HP commit -m x",
        "git -c core.hooksPath commit -m x",
        "git commit --no-g -m x",
        f"git rebase {NOV} main",
    ],
)
def test_strict_reading_finds_bypasses(mod, cmd):
    """Clusters, config options and abbreviations that skip hooks ask."""
    permission, agent_msg, _ = mod.classify(cmd)
    assert permission == "ask" and "standing path" in agent_msg, cmd


@pytest.mark.parametrize(
    "command,expected",
    [
        (f"cat > p.py <<'EOF'\nx = '{RMRF} /'\nEOF", None),
        ("git commit -n -m x", "ask"),
    ],
)
def test_hook_runs_as_a_script(command, expected):
    """A live smoke, run the way Claude Code runs the hook (script path, stdin)."""
    result = subprocess.run(
        [sys.executable, str(GUARD)], input=json.dumps({"tool_input": {"command": command}}),
        capture_output=True, text=True, encoding="utf-8", cwd=REPO, check=False, timeout=30,
    )
    assert result.returncode == 0, result.stderr
    if expected is None:
        assert result.stdout == ""
    else:
        assert json.loads(result.stdout)["hookSpecificOutput"]["permissionDecision"] == expected


# --- spellings a naive strict read misses ----------------------------------------
BYPASS, NCOMMIT = f"git commit {NOV} -m x", "git commit -" + "n -m x"
WIN_GIT = '"C:\\Program Files\\Git\\cmd\\git.exe"'
WIN_RM = '"C:\\Program Files\\Git\\usr\\bin\\rm.exe"'


@pytest.mark.parametrize("shell", [
    "bash -euo pipefail -c", "sh -eo pipefail -c", "bash -euxo pipefail -c",
    "bash -eO extglob -c", "bash --noprofile --norc -eo pipefail -c",
    "bash -oe pipefail -c", "bash -oO pipefail extglob -c", "bash -co pipefail",
    "bash +euo pipefail -c", "bash +c", "sh +c", "bash -c -", "bash -c --",
])
@pytest.mark.parametrize("inner,message", [
    (BYPASS, "standing path"), (NCOMMIT, "standing path"),
    (HARD, "git status"), (f"{RMRF} d", "git status"),
])
def test_shell_option_groups_do_not_hide_the_script(mod, shell, inner, message):
    """Bash reads every letter of a `-`/`+` group — `c` makes the
    first operand the script, each `o`/`O` takes one word (`-euo pipefail`) —
    so the script is re-parsed and its bypass or destructive command asks."""
    permission, agent_msg, _ = mod.classify(f"{shell} '{inner}'")
    assert permission == "ask" and message in agent_msg, shell


@pytest.mark.parametrize("cmd", [
    "bash -euo pipefail -c 'echo ok'", "bash -o pipefail script.sh", "bash -eo pipefail",
])
def test_shell_option_values_are_not_scripts(mod, cmd):
    """Neighbours: an option's value is not the script."""
    assert mod.classify(cmd)[0] == "allow", cmd


@pytest.mark.parametrize("cmd,message", [
    (f"{WIN_GIT} commit {NOV} -m x", "standing path"),
    (f"{WIN_GIT} reset --" + "hard", "git status"),
    (f"{WIN_RM} -" + "rf d", "git status"),
    ("GIT.EXE reset --" + "hard", "git status"),
    (f"Git.Exe commit {NOV} -m x", "standing path"),
])
def test_windows_program_paths_are_recognised(mod, cmd, message):
    """Inside double quotes a backslash escapes only $ ` " \\ and
    newline, so a quoted Windows path keeps its backslashes; `.EXE` casefolds."""
    permission, agent_msg, _ = mod.classify(cmd)
    assert permission == "ask" and message in agent_msg, cmd


def test_double_quote_escapes_still_escape(mod):
    """Neighbours: `\\"` inside double quotes is still a quote, not an end."""
    assert mod.classify(f'echo "a \\" {HARD} \\" b"')[0] == "allow"
    assert mod.classify(f'{WIN_GIT} status')[0] == "allow"


@pytest.mark.parametrize("wrapper", [
    "sudo -Eu root", "sudo -Hu root", "sudo -iu root", "sudo -Ec cls", "sudo --user root",
    "env -iu HOME", "env -uHOME", "timeout -vk 5 10", "timeout --kill-after 5 10",
    "time -pf %e", "exec -la name", "nice -n 5", "xargs -0n 1", "command -p", "nohup",
])
@pytest.mark.parametrize("inner", [HARD, BYPASS])
def test_wrapper_option_groups_keep_their_command(mod, wrapper, inner):
    """The wrappers read option groups getopt-style — the first
    value letter takes the rest of the group or, ending it, the next word."""
    assert mod.classify(f"{wrapper} {inner}")[0] == "ask", wrapper


@pytest.mark.parametrize("cmd,expected", [
    (f"env -S '{HARD}'", "ask"),
    (f"env -iS'{BYPASS}'", "ask"),
    (f"env --split-string='{RMRF} d'", "ask"),
    (f"env --split-string '{RMRF} d'", "ask"),
    ("env -S 'echo ok'", "allow"),
    ("sudo -uE ls", "allow"),          # -u takes "E"; ls is the command
])
def test_env_split_string_runs_its_value(mod, cmd, expected):
    """`env -S '…'` splits its value into the command it runs."""
    assert mod.classify(cmd)[0] == expected, cmd


@pytest.mark.parametrize("cmd,expected", [
    (f"function f {{ {RMRF} d; }}; f", "ask"),
    (f"function f {{ {BYPASS}; }}; f", "ask"),
    (f"function f\n{{ {HARD}; }}", "ask"),
    ("function f { echo ok; }; f", "allow"),
])
def test_function_keyword_body_is_in_command_position(mod, cmd, expected):
    """`function name { body; }` — the body's first word is a command."""
    assert mod.classify(cmd)[0] == expected, cmd


@pytest.mark.parametrize("cmd,expected", [
    (f"(( x = 1 << 2 ))\n{HARD}", "ask"),
    (f"(( x <<= 1 ))\n{BYPASS}", "ask"),
    (f"for (( i = 1; i << 2; i++ )); do echo; done\n{HARD}", "ask"),
    (f"x=$(( 1 << 2 ))\n{HARD}", "ask"),
    (f"echo $[ 1 << 2 ]\n{HARD}", "ask"),              # unreadable: raw-string fallback
    (f"cat <<EOF\nno delimiter line\n{HARD}", "ask"),   # unreadable: raw-string fallback
    ("(( x = 1 << 2 ))\necho ok", "allow"),
    (f"cat <<EOF\n{HARD}\nEOF", "allow"),
    (f"cat <<EOF\n{HARD}\nEOF\necho ok", "allow"),
    (f"cat <<-EOF\n\t{HARD}\n\tEOF", "allow"),
])
def test_arithmetic_shift_is_not_a_heredoc(mod, cmd, expected):
    """`<<` inside (( … )) is a shift, so the next line is a command;
    a heredoc whose delimiter never comes falls back to the raw-string reading."""
    assert mod.classify(cmd)[0] == expected, cmd


@pytest.mark.parametrize("cmd,expected", [
    ("git commit --message '-n is dry run'", "allow"),
    (f"git commit --message '{NOV} is banned'", "allow"),
    ("git commit --file -n", "allow"),
    ("git commit --author '-n <a@b>' -m x", "allow"),
    (f"git merge --message '{NOV}' topic", "allow"),
    ("git commit --message x -" + "n", "ask"),
    ("git commit --message=-x -" + "n", "ask"),
    (f"git merge --strategy ours {NOV} topic", "ask"),
])
def test_long_option_values_are_data(mod, cmd, expected):
    """The word after `--message`/`--file`/… is the option's value."""
    assert mod.classify(cmd)[0] == expected, cmd


# --- shapes bash 5.2 runs that a naive strict read misses ---------------------------
HARD_FLAG = "--" + "hard"
NV, DE = "standing path", "git status"  # NO_VERIFY_AGENT_MSG / DESTRUCTIVE_AGENT_MSG


def _asks_with(mod, cmd, message):
    permission, agent_msg, user_msg = mod.classify(cmd)
    return permission == "ask" and message in agent_msg and bool(user_msg)


@pytest.mark.parametrize("cmd,message", [
    (f'echo x > "$({HARD})"', DE),
    (f"echo x >$({RMRF} d)", DE),
    (f"cat < $({HARD})", DE),
    (f'cat <<< "$({RMRF} d)"', DE),
    (f"cat <<< $({HARD})", DE),
    (f"echo x 2>`{RMRF} d`", DE),
    (f"echo x >> `{HARD}`", DE),
    (f'echo x &> "$(git commit {NOV} -m x)"', NV),
    (f"echo x >| $({RMRF} d)", DE),
    (f"cat < <({RMRF} d)", DE),
    (f"echo x > >({RMRF} d)", DE),
    (f"echo x >\n{RMRF} d", DE),  # a redirection with no target is unreadable: fallback
])
def test_substitutions_in_redirection_targets_run(mod, cmd, message):
    """Bash runs the `$(…)`, backquote and `<(…)`/`>(…)` inside a
    redirection target or a `<<<` word, so their bodies are read as commands."""
    assert _asks_with(mod, cmd, message), cmd


@pytest.mark.parametrize("cmd", [
    f"echo x > '$({RMRF} d)'",            # single quotes: only a file name
    f"cat <<< '{RMRF} d'",                 # a here-string word is data
    "echo x > out.txt 2>&1",
    "cat < <(git log --oneline)",
    "diff <(git show a:f) <(git show b:f)",
    f"cat <<'EOF' > \"$(mktemp)\"\n{RMRF} d\nEOF",
])
def test_redirection_targets_are_still_data(mod, cmd):
    """Neighbours: the target word itself is never a command."""
    assert mod.classify(cmd)[0] == "allow", cmd


@pytest.mark.parametrize("cmd", [
    f"git pull {NOV}", f"git -C sub pull --rebase {NOV}", "git pull --no-ver",
    "git -C x pull --no-verif", "git pull --no-gpg", "git -c core.hooksPath=/x pull",
    f"git pull -s ours {NOV} origin main", f"git pull --depth 1 {NOV}",
])
def test_pull_hook_bypass_asks(mod, cmd):
    """`git pull` merges, so `--no-verify` skips the repo's
    pre-merge-commit hook (git 2.43 `git pull -h`)."""
    assert _asks_with(mod, cmd, NV), cmd


@pytest.mark.parametrize("cmd", [
    "git pull -n",                          # pull -n is --no-stat
    "git pull -rn origin main",             # -r takes the rest of the cluster
    "git pull --rebase origin main",
])
def test_pull_neighbours_are_allowed(mod, cmd):
    """Neighbours: pull's -n and option values are not a bypass."""
    assert mod.classify(cmd)[0] == "allow", cmd


@pytest.mark.parametrize("cmd", [
    "git push --force-with-lease --force-if-includes origin x",  # contains --force
    f"git pull -X '{NOV}' origin main",       # option values, but not proven data
    f"git pull --upload-pack '{NOV}' origin",
    f"git pull --strategy-option '{NOV}' origin",
    f"git pull {NOV}-signatures",             # contains the bypass flag's text
])
def test_raw_reading_still_asks_outside_proven_data(mod, cmd):
    """Fail toward asking: the raw regexes still ask on whatever is not proven
    data, so these over-asks stay, although
    none is a bypass or a force push when read by command position."""
    assert mod.classify(cmd)[0] == "ask", cmd
    assert not any(mod._bypasses(w) or mod._destroys(w)  # pylint: disable=protected-access
                   for w in mod._commands(cmd))  # pylint: disable=protected-access


@pytest.mark.parametrize("cmd,expected", [
    ("git reset --h", "ask"),
    ("git reset -q --h HEAD~1", "ask"),
    ("git reset --ha", "ask"),
    ("git -C x reset --h", "ask"),
    ("git reset --", "allow"),              # `--` alone ends options
    ("git reset --soft HEAD~1", "allow"),
])
def test_reset_hard_three_character_prefix(mod, cmd, expected):
    """Git 2.43 resets hard on `--h`; no other reset option
    starts with h."""
    assert mod.classify(cmd)[0] == expected, cmd


@pytest.mark.parametrize("cmd,expected", [
    (f"nohup -- {RMRF} d", "ask"),
    (f"nohup -- {HARD}", "ask"),
    (f"nohup -- git commit {NOV} -m x", "ask"),
    ("nohup -- sleep 1", "allow"),
])
def test_nohup_double_dash_is_unwrapped(mod, cmd, expected):
    """GNU nohup accepts `--` before the command it runs."""
    assert mod.classify(cmd)[0] == expected, cmd


@pytest.mark.parametrize("cmd,expected", [
    (f"echo ''#; {RMRF} d", "ask"),
    (f'echo ""#; {HARD}', "ask"),
    (f"echo $''#; {RMRF} d", "ask"),
    (f"echo x #; {RMRF} d", "allow"),
    (f"echo x;#{RMRF} d", "allow"),
    (f"git commit -m '' -{'n'}", "ask"),    # an empty quoted word is still a word
])
def test_a_quote_starts_a_word(mod, cmd, expected):
    """`''#` is the word `#`, not a comment, and an empty quoted
    word stays a token (so `-m ''` does not swallow the next flag)."""
    assert mod.classify(cmd)[0] == expected, cmd


@pytest.mark.parametrize("cmd,expected", [
    # a quoted heredoc body is literal: a trailing backslash does not join lines
    (f"cat > a.sh <<'EOF'\nfoo \\\nEOF\n{RMRF} d\ncat > b.sh <<'EOF'\nbar\nEOF", "ask"),
    # a comment ends at its newline even after a backslash
    (f"# note \\\n{RMRF} d", "ask"),
    # an unquoted body joins backslash-newline, so that EOF line is still body
    (f"cat > a.sh <<EOF\nfoo \\\nEOF\n{RMRF} d\nEOF", "allow"),
    # an escaped backslash at the end of a line is no continuation
    (f"cat > a.sh <<EOF\nfoo \\\\\nEOF\n{RMRF} d", "ask"),
    # continuations still join words, in double quotes and in a -c script
    (f"git reset \\\n{HARD_FLAG}", "ask"),
    (f'bash -c "git reset \\\n{HARD_FLAG}"', "ask"),
    (f"bash -c 'git reset \\\n{HARD_FLAG}'", "ask"),
    # a backslash before a CR escapes the CR; the newline still ends the command
    (f"echo \\\r\n{RMRF} d", "ask"),
])
def test_line_continuations_join_only_where_bash_joins(mod, cmd, expected):
    """Backslash-newline is removed in words and double quotes only,
    never in single quotes, quoted heredoc bodies or comments."""
    assert mod.classify(cmd)[0] == expected, cmd


@pytest.mark.parametrize("cmd,expected", [
    (f'cat <<"E\\"F"\nx\nE"F\n{RMRF} d\nEF', "ask"),     # delimiter is E"F
    (f'cat <<"E\\F"\nx\nE\\F\n{RMRF} d\nEF', "ask"),      # "E\F" keeps the backslash
    (f"cat <<E\\F\nx\nEF\n{RMRF} d\nE\\F", "ask"),        # E\F is EF
    (f"cat <<'E\\F'\n{RMRF} d\nE\\F", "allow"),
    (f"cat <<E''OF\n{RMRF} d\nEOF", "allow"),
    # the delimiter line must match exactly, as bash compares it
    (f"cat <<EOF\nx\n EOF\n{RMRF} d\nEOF", "allow"),     # ' EOF' is body
    (f"cat <<EOF\nx\n EOF\ndon't\nEOF\n{RMRF} d", "ask"),
    (f"cat <<EOF\nb\nEOF\r\n{RMRF} d\nEOF", "allow"),    # 'EOF\r' is body
    (f"cat <<-EOF\n\tx\n\tEOF\n{RMRF} d", "ask"),        # <<- strips tabs
    (f"cat <<-EOF\n x\n EOF\n{RMRF} d\nEOF", "allow"),    # ... but not spaces
])
def test_heredoc_delimiter_quote_removal_and_exact_match(mod, cmd, expected):
    """The delimiter gets bash's quote removal, and the body ends
    only on a line equal to it (tabs stripped for `<<-`)."""
    assert mod.classify(cmd)[0] == expected, cmd


@pytest.mark.parametrize("cmd,expected", [
    (f"git commit -m \"$(cat <<'EOF'\nfix: never {RMRF} docs\nEOF)\"", "allow"),
    (f"git commit -m \"$(cat <<'EOF'\nfix: x\nEOF)\" {NOV}", "ask"),
    (f"y=\"$(cat <<'EOF'\nb\nEOF)$({RMRF} d)\"", "ask"),
    # bash cuts at `EOF x)` and `EOFz)` too, runs `x`/`z` as commands, then
    # runs the next line; read without the cut, the `EOF` in z's substitution
    # would end the heredoc and hide it
    (f"y=\"$(cat <<EOF\nb\nEOF x)\"\n{RMRF} d\nz=\"$(echo\nEOF\n)\"", "ask"),
    (f"y=\"$(cat <<EOF\nb\nEOFz)\"\n{RMRF} d\nz=\"$(echo\nEOF\n)\"", "ask"),
    (f"cat <(cat <<EOF\nx\nEOF)\n{RMRF} d", "ask"),           # <( … ) cuts as well
    (f"y=\"$(cat <<EOF\nb\nEOF x)\"\nz=\"$(echo\nEOF\n)\"", "allow"),
    (f"cat <<'EOF'\nx\nEOF)\n{RMRF} d", "ask"),   # top level: no cut, unreadable
])
def test_heredoc_cut_by_the_closing_paren(mod, cmd, expected):
    """Inside `$( … )` bash 5.2 ends a heredoc on a line that
    starts with the delimiter and has a `)` later (`EOF)"`, with a warning)."""
    assert mod.classify(cmd)[0] == expected, cmd


@pytest.mark.parametrize("cmd,expected", [
    (f"bash -c $'{HARD}\\n'", "ask"),
    ("bash -c $'git reset \\x2d-hard'", "ask"),
    (f"$'rm' -{'rf'} d", "ask"),
    (f"printf $'%s\\n' '{RMRF}'", "allow"),
    (f"echo $'it\\'s {RMRF}'", "allow"),
    (f'echo $"{RMRF}"', "allow"),
])
def test_ansi_c_quoting_is_decoded(mod, cmd, expected):
    """`$'…'` is read with bash's escapes, so the script of
    `bash -c $'…'` is re-parsed as bash runs it."""
    assert mod.classify(cmd)[0] == expected, cmd


@pytest.mark.parametrize("command", [
    f'echo x > "$({HARD})"',
    f"git pull {NOV}",
])
def test_redirection_and_pull_shapes_ask_through_the_hook(command):
    """The live hook (script path, JSON on stdin) asks on these too."""
    result = subprocess.run(
        [sys.executable, str(GUARD)], input=json.dumps({"tool_input": {"command": command}}),
        capture_output=True, text=True, encoding="utf-8", cwd=REPO, check=False, timeout=30,
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["hookSpecificOutput"]["permissionDecision"] == "ask"


# --- fail toward asking ------------------------------------------------------------

HARD_H = "git reset " + "--h"  # an abbreviation the raw regexes cannot see


@pytest.mark.parametrize("cmd", [
    # an unquoted heredoc body runs its substitutions
    f"cat <<EOF\n$({HARD})\nEOF",
    f"cat > /dev/null <<EOF\nline $({RMRF} d) here\nEOF",
    f"cat <<EOF\n`{RMRF} d`\nEOF",
    f"cat <<EOF\n${{x:-$({RMRF} d)}}\nEOF",
    f"cat <<-EOF\n\t$({HARD})\n\tEOF",
    f'echo "$(cat <<EOF\n$({HARD})\nEOF\n)"',
    # git runs these commands itself
    f"git submodule foreach {HARD}",
    f"git submodule foreach '{HARD}'",
    f"git submodule --quiet foreach '{RMRF} junk'",
    f"git rebase -q -x '{HARD}' HEAD~1",
    f"git rebase --exec '{HARD}' main",
    f"git bisect run {RMRF} d",
    f"git bisect run sh -c '{HARD}'",
    # a shell reading its script from stdin, a file or command output
    f"bash <<'EOF'\n{HARD}\nEOF",
    f"bash <<EOF\n{RMRF} d\nEOF",
    f"sh <<<'{HARD}'",
    f"bash -s <<<'{RMRF} d'",
    f"echo '{HARD}' | bash",
    f"printf '%s\\n' '{RMRF} d' | bash",
    f"cat <<'EOF' | bash\n{HARD}\nEOF",
    f"echo '{RMRF} d' | sh -s",
    f"source <(echo '{HARD}')",
    f". <(echo '{HARD}')",
    f"bash <(echo '{HARD}')",
    f"bash -c \"$(printf '{RMRF} d')\"",
    f"sh -c \"$(echo '{HARD}')\"",
    f"eval \"$(echo {RMRF} d)\"",
    # runners outside the wrapper table
    f"coproc {RMRF} d", f"coproc {{ {RMRF} d; }}", f"coproc NAME {{ {HARD}; }}",
    f"stdbuf -oL {RMRF} d", f"setsid {HARD}", f"ionice -c3 {RMRF} d",
    f"taskset -c 0 {HARD}", f"flock /tmp/l -c '{RMRF} d'", f"script -qc '{HARD}' /dev/null",
    f"$SHELL -c '{HARD}'", f"\"$BASH\" -c '{RMRF} d'", f"${{SHELL}} -c '{HARD}'",
    # bash expansions a command-position reading cannot see
    f"git commit -m x {{{NOV},-q}}",
    f"F={NOV}; git commit $F -m x",
    f'"$(command -v git)" commit {NOV} -m x',
    # the three strict-scanner misreads, and --shallow-file (read by position)
    f'echo "$(case a in a) :;; esac; {HARD})"',
    f"echo `echo \\`{HARD_H}\\``",
    f"{{fd}}>/dev/null {HARD_H}",
    f"git --shallow-file x {HARD_H.split(' ', 1)[1]}",
    "git --shallow-file x commit -nm x",
])
def test_text_bash_runs_asks(mod, cmd):
    """bash runs each of these, and the raw-string reading alone asks on them."""
    assert mod.classify(cmd)[0] == "ask", cmd


@pytest.mark.parametrize("cmd", [
    f"cat <<'EOF' | tee notes.md\n{HARD}\nEOF",       # a quoted heredoc to a non-shell
    f"python3 - <<'EOF'\nprint('{RMRF}')\nEOF",       # python code is data
    f"echo x  # {RMRF}",                              # a comment
    f"git tag -a v1 -m '{HARD} is gone'",             # a tag message
    f"git merge --message='{NOV} was never used' topic",
    "git commit -m x --mess -n",                      # --mess is --message: -n is its value
    f"cat > out.txt <<< 'never {HARD}'",              # a literal here-string to a non-shell
])
def test_proven_data_stays_allowed(mod, cmd):
    """Data the raw regexes alone would ask on is still blanked first."""
    assert mod.classify(cmd)[0] == "allow", cmd


@pytest.mark.parametrize("inner", [
    "stdbuf -oL git reset " + "--hard",   # a runner the command reading does not know
    "cat <<EOF\n$(git reset " + "--hard)\nEOF",
])
def test_a_substitution_inside_a_data_word_is_still_code(mod, inner):
    """Blanking a data word keeps its substitutions: bash runs them."""
    assert mod.classify(f'echo "$({inner})"')[0] == "ask"
    assert mod.classify(f'git commit -m "$({inner})"')[0] == "ask"


# --- am -n, config bypass, aliases, destructive additions, git-<sub> -----------------
MIRROR = "--mir" + "ror"
ALIAS_RM = 'git -c "alias.x=!rm ' + '-r -' + 'f d" x'  # the -c literal, built by concatenation


@pytest.mark.parametrize("cmd", [
    "git am -n x.patch",
    f"git am {NOV} x.patch",
])
def test_am_no_verify_asks(mod, cmd):
    """`git am -n` is `--no-verify` in git 2.43 (it bypasses the
    pre-applypatch and applypatch-msg hooks), like commit's `-n`."""
    permission, agent_msg, _ = mod.classify(cmd)
    assert permission == "ask" and "standing path" in agent_msg, cmd


@pytest.mark.parametrize("cmd", [
    "git -c commit.gpgSign=false commit -m x",
    "git -c COMMIT.GPGSIGN=false commit -m x",
    "git -c tag.gpgSign=false commit -m x",
    "git --config-env core.hooksPath=HP commit -m x",
    "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=core.hooksPath GIT_CONFIG_VALUE_0=/x git commit -m x",
    "GIT_CONFIG_COUNT=2 GIT_CONFIG_KEY_0=core.hooksPath GIT_CONFIG_KEY_1=commit.gpgSign "
    "GIT_CONFIG_VALUE_0=/x GIT_CONFIG_VALUE_1=false git push origin main",
    'GIT_CONFIG_PARAMETERS="\'core.hooksPath=/x\'" git commit -m x',
])
def test_config_that_disables_signing_or_redirects_hooks_asks(mod, cmd):
    """For the HOOKED subcommands, `core.hooksPath` at any value
    and `commit.gpgSign`/`tag.gpgSign` set false are a bypass — from a
    `-c`/`--config-env` global option or leading GIT_CONFIG_* assignments."""
    permission, agent_msg, _ = mod.classify(cmd)
    assert permission == "ask" and "standing path" in agent_msg, cmd


@pytest.mark.parametrize("cmd", [
    "git -c commit.gpgSign=true commit -m x",   # enabling signing is not a bypass
    "git -c tag.gpgSign=true commit -m x",
    "git -c core.editor=vim commit -m x",
    "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=user.name GIT_CONFIG_VALUE_0=x git commit -m y",
])
def test_benign_config_settings_stay_allowed(mod, cmd):
    """Neighbours: signing enabled, unrelated keys."""
    assert mod.classify(cmd)[0] == "allow", cmd


@pytest.mark.parametrize("cmd", [
    # git's syntax is `--config-env=<name>=<envvar>` (or the value as the next
    # word); the variable may hold `false`, so the name is not the value
    "git --config-env=commit.gpgSign=SIGN_SETTING commit -m x",
    "git --config-env commit.gpgSign=SIGN_SETTING commit -m x",
    "git --config-env=tag.gpgSign=FALSE commit -m x",   # a variable named FALSE
    "git --config-env=COMMIT.GPGSIGN=S push origin feature",
])
def test_config_env_signing_value_is_unknown_and_asks(mod, cmd):
    """Codex review of PR 2 (P2): `--config-env` reads the value from the
    environment, so a signing key named that way asks whatever the variable
    is called."""
    permission, agent_msg, _ = mod.classify(cmd)
    assert permission == "ask" and "standing path" in agent_msg, cmd


@pytest.mark.parametrize("cmd", [
    "git --config-env=clean.requireForce=RF clean -d",
    "git --config-env remote.origin.push=RS push origin",
    "git --config-env=alias.x=CMD x",
    "git --config-env alias.x=CMD x --quiet",
])
def test_config_env_values_are_read_as_the_worst_case(mod, cmd):
    """Every reader of a setting treats a `--config-env` value as unknown:
    `clean.requireForce` may be false, a `remote.<name>.push` refspec may
    force, and an alias may run anything."""
    permission, agent_msg, _ = mod.classify(cmd)
    assert permission == "ask" and "Destructive" in agent_msg, cmd


@pytest.mark.parametrize("cmd", [
    "git --config-env=user.name=N commit -m x",       # unrelated key
    "git --config-env=alias.x=CMD status",            # alias not invoked
    "git --config-env=remote.upstream.push=RS push origin feature",  # other remote
    "git -c commit.gpgSign=SIGN_SETTING commit -m x",  # `-c` value is literal
    "git --config-env core.hooksPath:HP status",       # git refuses this spec
])
def test_config_env_neighbours_stay_allowed(mod, cmd):
    """Neighbours: unrelated keys, an alias that is not run, a refspec for
    another remote, and a literal `-c` value."""
    assert mod.classify(cmd)[0] == "allow", cmd


@pytest.mark.parametrize("cmd,message", [
    ("git -c alias.ci='commit -n' ci -m x", NV),
    ("git -c alias.r='reset --h' r", DE),
    (ALIAS_RM, DE),
    ("git -c alias.b='!git commit " + NOV + " -m x' b", NV),
])
def test_aliases_are_judged_as_what_they_run(mod, cmd, message):
    """`git -c alias.<name>=<value> <name> …` is judged as the
    value's subcommand and arguments; a value starting with `!` is a shell
    command, re-parsed with the strict reader."""
    permission, agent_msg, _ = mod.classify(cmd)
    assert permission == "ask" and message in agent_msg, cmd


@pytest.mark.parametrize("cmd", [
    "git -c alias.st='status' st",
    "git -c alias.cm='commit -m' cm 'a message'",
    'git -c "alias.x=!echo ok" x',
])
def test_benign_aliases_stay_allowed(mod, cmd):
    """Neighbours: an alias to an asking-free command."""
    assert mod.classify(cmd)[0] == "allow", cmd


@pytest.mark.parametrize("cmd,expected", [
    ("git reset --merge", "ask"),
    ("git reset --me", "ask"),
    ("git reset --merge HEAD", "ask"),
    ("git reset --keep HEAD~1", "allow"),
    ("git reset --m", "allow"),               # still ambiguous with --mixed
    ("git clean -i", "ask"),
    ("git clean --interactive -d", "ask"),
    ("git clean -id", "ask"),
    ("git clean -n", "allow"),
    ("git -c clean.requireForce=false clean -d", "ask"),
    ("git -c clean.requireForce=false clean", "ask"),
    ("git -c clean.requireForce=false clean -n", "allow"),
    ("git -c clean.requireForce=true clean -n", "allow"),
    (f"git push {MIRROR} origin", "ask"),
    ("git push --mirror", "ask"),
    ("git -c remote.origin.push=+refs/heads/main:refs/heads/main push origin", "ask"),
    ("git -c remote.origin.push=+refs/heads/main:refs/heads/main push", "ask"),
    ("git -c remote.other.push=+refs/heads/main:refs/heads/main push origin", "allow"),
    ("git -c remote.origin.push=refs/heads/main:refs/heads/main push origin", "allow"),
])
def test_destructive_additions(mod, cmd, expected):
    """`git reset --merge` (4-character prefix), interactive clean,
    clean with requireForce set false and no dry run, `push --mirror`, and a
    configured `remote.<name>.push` refspec with a leading `+` for the remote
    being pushed to."""
    assert mod.classify(cmd)[0] == expected, cmd


@pytest.mark.parametrize("cmd,expected", [
    ("/usr/lib/git-core/git-reset " + "--hard", "ask"),
    ("git-clean -fd", "ask"),
    ('"C:\\Program Files\\Git\\mingw64\\libexec\\git-core\\git-reset.exe" ' + "--h", "ask"),
    ("/usr/lib/git-core/git-status", "allow"),
])
def test_dashed_git_programs_are_judged_as_their_subcommand(mod, cmd, expected):
    """A program named `git-<sub>`, with or without a path, is
    judged as `git <sub>`."""
    assert mod.classify(cmd)[0] == expected, cmd


# --- env aliases, pre-failure lines, checkout restore, gh text ---------------------
UNREAD = 'echo "oops'  # an unterminated quote on the failing line


@pytest.mark.parametrize("cmd,message", [
    ("GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=alias.ci GIT_CONFIG_VALUE_0='commit -n' "
     "git ci -m x", NV),
    ('GIT_CONFIG_PARAMETERS="\'alias.ci=commit -n\'" git ci -m x', NV),
    ("GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=alias.r GIT_CONFIG_VALUE_0='reset --h' "
     "git r", DE),
])
def test_environment_defined_aliases_are_judged_as_what_they_run(mod, cmd, message):
    """An alias defined by leading GIT_CONFIG_COUNT/KEY_<n>/
    VALUE_<n> assignments or GIT_CONFIG_PARAMETERS resolves with the same rules
    as a `-c` alias."""
    permission, agent_msg, _ = mod.classify(cmd)
    assert permission == "ask" and message in agent_msg, cmd


@pytest.mark.parametrize("cmd", [
    "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=alias.st GIT_CONFIG_VALUE_0=status git st",
    'GIT_CONFIG_PARAMETERS="\'alias.st=status\'" git st',
])
def test_benign_environment_defined_aliases_stay_allowed(mod, cmd):
    """Neighbours: an env-defined alias to a benign
    command."""
    assert mod.classify(cmd)[0] == "allow", cmd


@pytest.mark.parametrize("cmd,message", [
    (f"git commit -n -m x\n{UNREAD}", NV),
    (f"git reset --har\n{UNREAD}", DE),
    (f"git -C . reset {'--h'}ard\necho 'oops", DE),
])
def test_complete_lines_before_a_syntax_error_still_ask(mod, cmd, message):
    """Bash runs every complete line before the one it cannot
    parse, so that line is judged the normal way; the whole command keeps its
    raw-string reading. The cuts honour quotes: the failure is on the last line."""
    permission, agent_msg, _ = mod.classify(cmd)
    assert permission == "ask" and message in agent_msg, cmd


@pytest.mark.parametrize("cmd,expected", [
    (f'echo "unterminated; {RMRF} d', "ask"),   # no complete line before it
    ("echo ok\necho 'unterminated", "allow"),   # a benign complete line, nothing to ask
    (f"cat <<'EOF'\nnothing here\nEOF\necho 'unterminated", "allow"),
    (f"cat <<'EOF'\nmsg\nEOF\n{RMRF} d\necho 'oops", "ask"),  # the cut skips the heredoc
])
def test_unreadable_commands_with_or_without_asking_lines(mod, cmd, expected):
    """Neighbours: a failing first line leaves the raw-string
    reading to decide, a benign complete prefix asks nothing,
    and the line cuts never split a heredoc body — the command after it is
    still judged. The whole command keeps its unblanked raw reading."""
    assert mod.classify(cmd)[0] == expected, cmd


@pytest.mark.parametrize("cmd,expected", [
    ("git checkout .", "ask"),
    ("git checkout HEAD f.txt", "ask"),
    ("git checkout main -- src", "ask"),          # already through `--`, kept
    ("git checkout --pathspec-from-file=list.txt", "ask"),
    ("git checkout --pathspec-from-file list.txt", "ask"),
    ("git checkout feature/x", "allow"),
    ("git checkout -b fix origin/main", "allow"),
])
def test_checkout_restoring_files_asks(mod, cmd, expected):
    """Without -b/-B/--orphan/--detach, checkout restores files —
    and discards their work-tree changes — when its only operand is `.`, it has
    two or more operands, or the paths come from --pathspec-from-file. A single
    other operand is a branch switch.

    `git checkout --detach HEAD~1` also asks: the raw
    `git\\s+checkout\\s+--` regex matches `--detach`, and the guard keeps the
    raw reading (fail toward asking)."""
    assert mod.classify(cmd)[0] == expected, cmd


@pytest.mark.parametrize("cmd,expected", [
    ("git checkout file.py", "ask"),              # an existing file: restored
    ("git checkout src", "ask"),                  # an existing directory
    ("git -C sub checkout inner.py", "ask"),      # the path is under -C
    ("git -C sub -C deeper checkout x.txt", "ask"),
    ("git checkout main", "allow"),               # no such path: a branch
    ("git checkout feature/x", "allow"),
    ("git checkout HEAD~1", "allow"),
    ("git checkout -", "allow"),                  # the previous branch
    ("git checkout inner.py", "allow"),           # exists only under sub/
    ("git checkout -b file.py", "allow"),         # creates a branch
])
def test_checkout_sole_operand_naming_a_path_asks(mod, tmp_path, cmd, expected):
    """Codex review of PR 2 (P2): `git checkout file.py` restores the file
    from the index and discards its changes. git reads a sole operand as a
    branch only when one exists; the guard cannot list refs, so an operand
    naming an existing path in the directory git runs in asks."""
    (tmp_path / "file.py").write_text("x")
    (tmp_path / "src").mkdir()
    (tmp_path / "sub" / "deeper").mkdir(parents=True)
    (tmp_path / "sub" / "inner.py").write_text("x")
    (tmp_path / "sub" / "deeper" / "x.txt").write_text("x")
    assert mod.classify(cmd, str(tmp_path))[0] == expected, cmd


@pytest.mark.parametrize("cmd", [
    "git checkout '*.py'",      # a glob: no ref name has one
    "git checkout :/",          # pathspec magic: the whole tree
    "git checkout docs/",       # no ref ends with /
    "git checkout ./file.py",   # no ref component starts with .
    "git checkout ../up.txt",
    "git checkout .github",
    "git checkout '/abs/path'",
    "git checkout 'my file.txt'",
])
def test_checkout_sole_operand_that_cannot_be_a_ref_asks(mod, cmd):
    """An operand `git check-ref-format` rejects is a pathspec whatever the
    working directory holds, so it asks with no `cwd` at all."""
    assert mod.classify(cmd)[0] == "ask", cmd


@pytest.mark.parametrize("cmd,expected", [
    ("git checkout $F", "ask"),                       # computed at run time
    ('git checkout "$(git rev-parse HEAD)"', "ask"),
    ("git checkout `git rev-parse HEAD~1`", "ask"),
    ("git checkout ~/file.py", "ask"),                # no ref starts with ~
    ("git -C $D checkout main", "ask"),               # unknown directory
    ('git -C "$PWD/sub" checkout inner.py', "ask"),
    ("git checkout HEAD~1", "allow"),                 # ~ inside a revision
])
def test_checkout_operand_or_directory_the_shell_computes_asks(mod, cmd, expected):
    """A review of this fix found `$F`, `~` and computed `-C` values read as
    branch names: the guard cannot see what the shell computes, so a sole
    operand with `$`, a backquote or a leading `~`, or a computed `-C`, asks."""
    assert mod.classify(cmd, ".")[0] == expected, cmd


def test_checkout_follows_tilde_in_c_option(mod, tmp_path, monkeypatch):
    """`git -C ~/repo checkout file.py` checks the expanded directory."""
    (tmp_path / "repo").mkdir()
    (tmp_path / "repo" / "file.py").write_text("x")
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    assert mod.classify("git -C ~/repo checkout file.py", ".")[0] == "ask"
    assert mod.classify("git -C ~/repo checkout main", ".")[0] == "allow"


@pytest.mark.skipif(sys.platform != "win32", reason="MSYS drive paths are Windows-only")
def test_checkout_reads_msys_drive_path_in_c_option(mod, tmp_path):
    """Git Bash passes `-C /c/Users/…` to git as `C:/Users/…`; joined onto the
    hook's cwd unconverted it named no file, and the restore was allowed."""
    (tmp_path / "file.py").write_text("x")
    drive, rest = os.path.splitdrive(str(tmp_path))
    msys = "/" + drive[0].lower() + rest.replace("\\", "/")
    assert mod.classify(f"git -C {msys} checkout file.py", str(tmp_path))[0] == "ask"


@pytest.mark.parametrize("cmd,expected", [
    # git uses the last definition: GIT_CONFIG_COUNT, then GIT_CONFIG_PARAMETERS,
    # then -c (git 2.50)
    ("E='reset --hard' git -c alias.x=status --config-env=alias.x=E x", "ask"),
    ("git -c alias.x=status -c alias.x='reset --hard' x", "ask"),
    ("git -c alias.x='reset --hard' -c alias.x=status x", "allow"),
    ("GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=alias.x GIT_CONFIG_VALUE_0=status "
     "git -c alias.x='reset --hard' x", "ask"),
    ("GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=alias.x GIT_CONFIG_VALUE_0='reset --hard' "
     "git -c alias.x=status x", "allow"),
])
def test_alias_is_judged_by_its_last_definition(mod, cmd, expected):
    """A review of this fix found the guard reading the first `alias.<name>`
    definition, so an earlier harmless one hid the destructive one git runs."""
    assert mod.classify(cmd)[0] == expected, cmd


def test_long_command_with_a_broken_last_line_reads_in_linear_time(mod):
    """The lines before a syntax error are read in one pass: re-reading every
    prefix from the start took 24 s for 1000 lines."""
    import time
    cmd = "git reset --hard\n" + "echo hello world\n" * 3000 + "'"
    started = time.perf_counter()
    assert mod.classify(cmd)[0] == "ask"
    assert time.perf_counter() - started < 10


@pytest.mark.parametrize("inner", [62, 63, 100])
def test_lines_past_a_long_multiline_substitution_still_ask(mod, inner):
    """A review of this fix found the prefix scan's attempt cap leaving the
    lines after a 63-line `$(…)` unread, so a reset there was allowed: an
    unfinished scan now asks."""
    cmd = ("out=$(\n" + "  echo line\n" * inner + ")\ngit -C . reset --hard\n"
           'echo "$(case a in a) echo hi;; esac)"')
    assert mod.classify(cmd)[0] == "ask", inner


def test_config_alias_lines_with_a_broken_last_line_read_in_linear_time(mod):
    """The prefix scan reads chunks with the same parse `classify` runs, so
    an unreadable `!` alias value does not recurse one line per level."""
    import time
    line = "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=alias.q 'GIT_CONFIG_VALUE_0=!echo \"' git q"
    cmd = "\n".join([line] * 400) + '\necho "unterm'
    started = time.perf_counter()
    mod.classify(cmd)
    assert time.perf_counter() - started < 10


@pytest.mark.parametrize("cmd", ["git checkout file.py{,}", "git checkout {HEAD,file.py}",
                                 "git checkout f{1..3}.py"])
def test_checkout_operand_with_brace_expansion_asks(mod, cmd):
    """Brace expansion makes one word several operands (a tree-ish and paths)."""
    assert mod.classify(cmd, ".")[0] == "ask", cmd


@pytest.mark.parametrize("cmd", ["git checkout @{-1}", "git checkout main@{1}"])
def test_checkout_reflog_braces_stay_allowed(mod, cmd):
    """Neighbours: `@{…}` revisions are not brace expansion."""
    assert mod.classify(cmd, ".")[0] == "allow", cmd


@pytest.mark.parametrize("cmd", [
    "git -c alias.reset=status reset --hard",
    "git -c alias.commit=status commit -n -m x",
    "E=status git --config-env=alias.reset=E reset --hard",
])
def test_alias_named_after_a_guarded_builtin_is_ignored_like_git_does(mod, cmd):
    """git ignores an alias that hides a builtin, so the builtin is judged."""
    assert mod.classify(cmd)[0] == "ask", cmd


@pytest.mark.skipif(sys.platform != "win32", reason="MSYS mounts are Windows-only")
def test_checkout_under_an_unmapped_msys_mount_asks(mod):
    """`/tmp` in Git Bash is a mount the guard cannot map, so the directory is
    unknown and a sole operand asks."""
    assert mod.classify("git -C /tmp/repo checkout file.py", ".")[0] == "ask"


def test_hook_passes_payload_cwd_to_checkout_check(tmp_path):
    """main() reads the payload's `cwd`, so the hook asks on a file restore
    run from that directory."""
    (tmp_path / "file.py").write_text("x")
    payload = {"tool_name": "Bash", "cwd": str(tmp_path),
               "tool_input": {"command": "git checkout file.py"}}
    out = subprocess.run([sys.executable, str(GUARD)], input=json.dumps(payload),
                         capture_output=True, text=True, check=True).stdout
    assert json.loads(out)["hookSpecificOutput"]["permissionDecision"] == "ask"


GH_TITLE_BODY ="gh pr create --title t --body 'never use " + NOV + " '"
GH_COMMENT = f'gh issue comment 5 -b "avoid {HARD} "'
GH_SUBSTITUTION = 'gh pr create --body "$(stdbuf -oL ' + HARD + ' )"'


@pytest.mark.parametrize("cmd,expected", [
    (GH_TITLE_BODY, "allow"),
    (GH_COMMENT, "allow"),
    ("gh release create v1 -t t --notes 'never " + NOV + " '", "allow"),
    ("gh pr merge 5 --subject 'avoid " + NOV + " '", "allow"),
    (GH_SUBSTITUTION, "ask"),
])
def test_gh_text_arguments_are_data(mod, cmd, expected):
    """The --title/-t, --body/-b, --notes/-n, --message/-m and
    --subject values of pr/issue/release create/edit/comment/review/merge are
    data; a $(…) inside one stays code and still asks."""
    assert mod.classify(cmd)[0] == expected, cmd
