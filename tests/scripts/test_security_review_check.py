"""Tests for scripts/security_review_check.py, the checker for docs/security-review.md.

What they pin:
  * every rule in .github/security-review.toml has a firing and a non-firing case here, every
    glob and every pattern has a firing case, and a rule added to the TOML without a case
    fails `test_every_rule_in_the_config_has_cases`;
  * the documented glob syntax, form by form;
  * the logging contract: a hit from a `redact = true` rule carries only the configured
    metadata, and no text of the matched line reaches any output;
  * section D: every way the checker can fail to run gives exit 11, never "no rule fired";
  * the diff parser against diffs made by real git.

Secret-shaped strings are built at run time, so nothing in this file has the shape of a
credential. The file still names words such as the ones rule B7 looks for; that is expected.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts" / "security_review_check.py"
CONFIG = REPO / ".github" / "security-review.toml"
sys.path.insert(0, str(REPO))
from scripts import security_review_check as c  # noqa: E402

REAL = c.load_config(CONFIG)


# ---------------------------------------------------------------------------------------
# Helpers: hand-built diffs in git's format
# ---------------------------------------------------------------------------------------

def added_file(path: str, lines: list) -> str:
    body = "".join(f"+{line}\n" for line in lines)
    return (f"diff --git a/{path} b/{path}\nnew file mode 100644\nindex 0000000..1111111\n"
            f"--- /dev/null\n+++ b/{path}\n@@ -0,0 +1,{len(lines)} @@\n{body}")


def deleted_file(path: str, lines: list) -> str:
    body = "".join(f"-{line}\n" for line in lines)
    return (f"diff --git a/{path} b/{path}\ndeleted file mode 100644\n"
            f"index 1111111..0000000\n--- a/{path}\n+++ /dev/null\n"
            f"@@ -1,{len(lines)} +0,0 @@\n{body}")


def changed_file(path: str, removed: list = (), added: list = (), at: int = 10) -> str:
    body = "".join(f"-{line}\n" for line in removed) + "".join(f"+{line}\n" for line in added)
    return (f"diff --git a/{path} b/{path}\nindex 1111111..2222222 100644\n"
            f"--- a/{path}\n+++ b/{path}\n"
            f"@@ -{at},{len(removed)} +{at},{len(added)} @@\n{body}")


def renamed_file(old: str, new: str) -> str:
    return (f"diff --git a/{old} b/{new}\nsimilarity index 100%\n"
            f"rename from {old}\nrename to {new}\n")


def found(diff: str, config: c.Config = REAL) -> dict:
    return c.evaluate(config, c.parse_diff(diff))


def run_main(args: list, capsys) -> tuple:
    code = c.main(args)
    out = capsys.readouterr().out
    return code, out


def run_json(args: list, capsys) -> tuple:
    code, out = run_main([*args, "--format", "json"], capsys)
    return code, json.loads(out)


def write(tmp_path: Path, text: str, name: str = "pr.diff") -> str:
    path = tmp_path / name
    path.write_bytes(text.encode("utf-8", "surrogateescape"))
    return str(path)


# ---------------------------------------------------------------------------------------
# Cases for every rule in the config
# ---------------------------------------------------------------------------------------

# Section A. "fire": paths that fire the rule; "miss": paths that do not fire it.
PATH_CASES = {
    "A1": {
        "fire": ["scripts/security_review_check.py", "scripts/deep/er/tool.sh",
                 ".claude/settings.json", ".claude/settings.local.json",
                 ".claude/hooks/pre.sh", ".githooks/pre-commit", ".husky/pre-push",
                 ".pre-commit-config.yaml", "Scripts/x.py", ".Claude/settings.json"],
        "miss": ["docs/scripts/x.py", "myscripts/x.py", ".claude/settings.json.bak",
                 "sub/.pre-commit-config.yaml", "sub/.claude/settings.json", "docs/goals.md"],
    },
    "A2": {
        "fire": ["tests/scripts/test_guard_shell_command.py", "tests/scripts/a/b.py",
                 "tests/test_agent_guards_acceptance.py"],
        "miss": ["tests/test_rulings_log.py", "tests/worldview/test_x.py",
                 "sub/tests/scripts/x.py", "tests/test_agent_guards_acceptance.py.orig"],
    },
    "A3": {
        "fire": [".github/workflows/tests.yml", ".github/security-review.toml", "pytest.ini",
                 "conftest.py", "tests/min_experiment/conftest.py", "pyproject.toml",
                 "experiments/x/pyproject.toml", "setup.cfg", "a/setup.cfg", "tox.ini",
                 "a/b/tox.ini", "noxfile.py", "a/noxfile.py"],
        "miss": ["sub/pytest.ini", "tests/myconftest.py", "docs/github/x.yml",
                 "pyproject.toml.bak", "README.md"],
    },
    "A4": {
        "fire": ["AGENTS.md", "experiments/x/AGENTS.md", "CLAUDE.md", "a/b/CLAUDE.md",
                 ".claude/skills/babysit/SKILL.md", ".agents/skills/babysit/SKILL.md",
                 ".claude/agents/reviewer.md", ".claude/commands/ship.md",
                 # A Windows or macOS checkout reads these as AGENTS.md and CLAUDE.md.
                 "agents.md", "Claude.md", "docs/claude.md", ".Claude/Skills/x/SKILL.md"],
        "miss": ["docs/AGENTS.md.txt", "MY_AGENTS.md", "docs/skills/x.md",
                 "sub/.claude/skills/x/SKILL.md", ".claude/worktrees/x.md"],
    },
    "A5": {
        "fire": ["docs/setup/controller-app.md", "docs/setup/identity-test-run-2/README.md",
                 ".prefrontal/checks.toml"],
        "miss": ["docs/setup.md", "docs/plans/setup/x.md", "prefrontal/x.toml",
                 "docs/goals.md"],
    },
    "A6": {
        "fire": ["docs/security-review.md", ".github/security-review.toml",
                 "tests/test_security_review_config.py"],
        "miss": ["docs/security-review.md.bak", "sub/docs/security-review.md",
                 "tests/scripts/test_security_review_check.py", "docs/rulings.md"],
    },
}


def _b7_lines() -> list:
    """(line, pattern indices expected to hit). Token shapes are assembled here, at run
    time, so the source of this file holds no credential-shaped literal."""
    return [
        ("tok = '" + "gh" + "p_" + "a" * 36 + "'", {0}),
        ("github" + "_pat_" + "A1" * 12, {1}),
        ("s" + "k-" + "x" * 20, {2}),
        ("xo" + "xb-" + "1" * 12, {3}),
        ("AK" + "IA" + "Q" * 16, {4}),
        ("-----BEGIN " + "RSA PRIVATE KEY-----", {5}),
        ("never commit the `.env` file", {6}),
        ("open('auth.json')", {7}),
        ("env: ${{ secrets.DEPLOY }}", {8}),
        ("export GITHUB_TOKEN", {9}),
        ("Authorization: none", {10}),
        ("curl -H 'X: Bearer " + "abcdefgh1234'", {11}),
        ("password = load()", {12}),
        # A secret name joined into a longer name: snake case, screaming snake case,
        # kebab case (pattern 12) and camel case (pattern 13).
        ("db_password = load()", {12}),
        ("DB_PASSWORD=x", {12}),
        ("export MY_API_KEY", {12}),
        ("client_secret_file: x", {12}),
        ("db-password: x", {12}),
        ("dbPassword: x", {13}),
        ("const userApiKey = x", {13}),
        ("passwordHash = h(x)", {12}),
    ]


# Section B. "path": a file under the rule's `paths`; "off_path": one outside them (None
# when the rule covers every file); "fire"/"miss": lines on the side the rule reads.
CONTENT_CASES = {
    "B7": {
        "path": "docs/notes.md", "off_path": None,
        "fire": _b7_lines(),
        "miss": ["The run ended with an instruction-count win.", "environment variables",
                 "the secretary's token ring", "keyboard and passport",
                 "passwords are never stored", "Passwordless sign-in", "passwd1"],
    },
    "B8": {
        "path": "experiments/x/run.py", "off_path": "docs/notes.md",
        "fire": [("import subprocess", {0}), ("os.system('ls')", {1}),
                 ("p = await asyncio.create_subprocess_exec('sh')", {0}),
                 ("asyncio.create_subprocess_shell(cmd)", {0}),
                 ("value = eval(text)", {2}), ("import socket", {3}),
                 ("curl -sS https://example.invalid", {4}),
                 ("uv add rich", {5}), ("python -m pip install pytest==9.0.3", {5, 6})],
        "miss": ["print(evaluate(x))", "result = model.eval()", "curly = 1",
                 "# runs in subprocesses",
                 "# a pipeline of steps"],
    },
    "B9": {
        "path": "docs/notes.md", "off_path": None,
        "fire": [("permissions:", {0}), ("          persist-credentials: false", {1}),
                 ("  contents: write", {2}), ("    secrets: inherit", {3})],
        "miss": ["  contents: read", "the permissions model", "rewrite: the plan"],
    },
    "B10": {
        "path": "tests/test_thing.py", "off_path": "experiments/x/test_thing.py",
        "fire": [("@pytest.mark.skip(reason='flaky')", {0}), ("    pytest.xfail('later')", {1}),
                 ("args = ['--deselect', node]", {2}), ("run('--ignore-glob=*_slow.py')", {3}),
                 ("python -m pytest -k fast", {4}), ("addopts = -q", {5}),
                 ("collect_ignore = ['x.py']", {6})],
        "miss": ["def test_something():", "assert skipped == 0", "x = a -kb"],
    },
    "B10-removed": {
        "path": "tests/test_thing.py", "off_path": "experiments/x/test_thing.py",
        "fire": [("def test_something():", {0}), ("    async def test_other(self):", {0}),
                 ("class TestThing:", {1})],
        "miss": ["def helper():", "# def test_commented():", "    x = TestThing()"],
    },
    "B10-deleted": {
        "path": "tests/test_thing.py", "off_path": "experiments/x/test_thing.py",
        "fire": [("anything", {0})],
        "miss": ["anything"],  # the same file changed, not deleted: see the test below
    },
}


def test_every_rule_in_the_config_has_cases():
    # Fails when a rule is added to (or removed from) the TOML without a case here.
    assert {r.id for r in REAL.path_rules} == set(PATH_CASES)
    assert {r.id for r in REAL.content_rules} == set(CONTENT_CASES)
    for ident, case in {**PATH_CASES, **CONTENT_CASES}.items():
        assert case["fire"] and case["miss"], ident


def test_every_glob_of_every_path_rule_has_a_firing_case():
    for rule in REAL.path_rules:
        for glob in rule.globs:
            assert any(glob.matches(p) for p in PATH_CASES[rule.id]["fire"]), (rule.id, glob.text)


def test_every_pattern_of_every_content_rule_has_a_firing_case():
    for rule in REAL.content_rules:
        covered = set().union(*(indices for _line, indices in CONTENT_CASES[rule.id]["fire"]))
        assert covered == set(range(len(rule.patterns))), rule.id


def _status_diffs(path: str) -> dict:
    return {
        "added": added_file(path, ["x"]),
        "modified": changed_file(path, ["x"], ["y"]),
        "deleted": deleted_file(path, ["x"]),
        "renamed-from": renamed_file(path, "elsewhere/plain.txt"),
        "renamed-to": renamed_file("elsewhere/plain.txt", path),
    }


@pytest.mark.parametrize(("rule", "path"),
                         [(r, p) for r, case in PATH_CASES.items() for p in case["fire"]])
def test_path_rule_fires_on_add_change_delete_and_rename(rule, path):
    for kind, diff in _status_diffs(path).items():
        result = found(diff)
        hits = [h for h in result["path_hits"] if h["rule"] == rule]
        assert [h["file"] for h in hits] == [path], (kind, result["path_hits"])
        assert rule in result["rules_fired"]
        rule_globs = next(r for r in REAL.path_rules if r.id == rule).globs
        assert hits[0]["glob"] in [g.text for g in rule_globs]


@pytest.mark.parametrize(("rule", "path"),
                         [(r, p) for r, case in PATH_CASES.items() for p in case["miss"]])
def test_path_rule_does_not_fire_off_its_globs(rule, path):
    for kind, diff in _status_diffs(path).items():
        assert rule not in found(diff)["rules_fired"], kind


def test_a_mode_change_alone_fires_the_path_rule():
    diff = "diff --git a/scripts/run.sh b/scripts/run.sh\nold mode 100644\nnew mode 100755\n"
    assert found(diff)["rules_fired"] == ["A1"]


def _content_rule(ident: str) -> c.ContentRule:
    return next(r for r in REAL.content_rules if r.id == ident)


def _one_line_diff(rule: c.ContentRule, path: str, line: str) -> str:
    if rule.on == "added":
        return changed_file(path, [], ["filler", line], at=7)
    if rule.on == "removed":
        return changed_file(path, ["filler", line], [], at=7)
    return deleted_file(path, [line])


def _lines(ident: str, key: str) -> list:
    return [(ident, item) for item in CONTENT_CASES[ident][key]]


@pytest.mark.parametrize(("ident", "case"),
                         [pair for ident in CONTENT_CASES for pair in _lines(ident, "fire")])
def test_content_rule_fires(ident, case):
    line, indices = case
    rule = _content_rule(ident)
    path = CONTENT_CASES[ident]["path"]
    result = found(_one_line_diff(rule, path, line))
    hits = [h for h in result["content_hits"] if h["rule"] == ident]
    assert {h["pattern_index"] for h in hits} == indices, hits
    assert ident in result["rules_fired"]
    for hit in hits:
        assert hit["file"] == path
        if rule.on == "deleted_file":
            assert hit["line"] is None and hit["match"] == path
        else:
            assert hit["line"] == 8  # the second line of a hunk that starts at line 7
        if rule.redact:
            assert set(hit) == set(REAL.redacted_fields)
        else:
            assert hit["match"] == rule.patterns[hit["pattern_index"]].search(
                path if rule.on == "deleted_file" else line).group(0)
            assert hit["match_length"] == len(hit["match"]) and hit["on"] == rule.on


@pytest.mark.parametrize(("ident", "line"),
                         [pair for ident in CONTENT_CASES for pair in _lines(ident, "miss")])
def test_content_rule_does_not_fire_on_a_harmless_line(ident, line):
    rule = _content_rule(ident)
    path = CONTENT_CASES[ident]["path"]
    if rule.on == "deleted_file":
        diff = changed_file(path, [line], [line + " changed"])  # changed, not deleted
    else:
        diff = _one_line_diff(rule, path, line)
    assert ident not in found(diff)["rules_fired"]


@pytest.mark.parametrize("ident", [i for i, case in CONTENT_CASES.items() if case["off_path"]])
def test_content_rule_does_not_fire_outside_its_paths(ident):
    rule = _content_rule(ident)
    off_path = CONTENT_CASES[ident]["off_path"]
    for line, _indices in CONTENT_CASES[ident]["fire"]:
        assert ident not in found(_one_line_diff(rule, off_path, line))["rules_fired"]


# A content rule's `paths` filter ignores case too: on a Windows or macOS checkout these are
# the guarded files, so the rule must fire end to end, not only the glob match.
@pytest.mark.parametrize(("ident", "path", "line"), [
    ("B10", "Tests/test_thing.py", "@pytest.mark.skip(reason='flaky')"),
    ("B10", "TESTS/sub/conftest.PY", "collect_ignore = ['x.py']"),
    ("B10-removed", "Tests/test_thing.py", "def test_something():"),
    ("B10-deleted", "Tests/test_thing.py", "anything"),
    ("B8", "experiments/x/run.PY", "import subprocess"),
])
def test_content_rule_fires_on_a_case_variant_of_its_paths(ident, path, line, tmp_path):
    rule = _content_rule(ident)
    diff = _one_line_diff(rule, path, line)
    result = found(diff)
    assert ident in result["rules_fired"]
    assert [h["file"] for h in result["content_hits"] if h["rule"] == ident] == [path]
    # And through the command line, as the workflow will call it.
    done = _run_script(["--diff", write(tmp_path, diff), "--format", "json"], "")
    assert done.returncode == c.EXIT_RULES_FIRED
    assert ident in json.loads(done.stdout)["rules_fired"]


@pytest.mark.parametrize("ident", ["B7", "B8", "B9", "B10"])
def test_added_rules_ignore_removed_lines(ident):
    rule = _content_rule(ident)
    for line, _indices in CONTENT_CASES[ident]["fire"]:
        diff = changed_file(CONTENT_CASES[ident]["path"], [line], ["harmless"])
        assert ident not in found(diff)["rules_fired"], line


def test_removed_rule_ignores_added_lines():
    diff = changed_file("tests/test_thing.py", ["x = 1"], ["def test_new():", "class TestNew:"])
    assert "B10-removed" not in found(diff)["rules_fired"]


def test_deleted_file_rule_gives_one_hit_per_file_and_counts_a_rename_away():
    deleted = found(deleted_file("tests/test_thing.py", ["def test_a():", "def test_b():"]))
    assert [h["file"] for h in deleted["content_hits"] if h["rule"] == "B10-deleted"] == [
        "tests/test_thing.py"]
    assert {"B10-deleted", "B10-removed"} <= set(deleted["rules_fired"])
    for path in ["conftest.py", "pytest.ini"]:
        assert "B10-deleted" in found(deleted_file(path, ["x"]))["rules_fired"]
    away = found(renamed_file("tests/test_thing.py", "docs/old_test.txt"))
    assert "B10-deleted" in away["rules_fired"]
    into = found(renamed_file("docs/old_test.txt", "tests/test_thing.py"))
    assert "B10-deleted" not in into["rules_fired"]
    assert "B10-deleted" not in found(added_file("tests/test_new.py", ["x"]))["rules_fired"]


def test_a_renamed_file_is_scanned_under_either_path():
    diff = ("diff --git a/tests/test_a.py b/docs/a.txt\nsimilarity index 80%\n"
            "rename from tests/test_a.py\nrename to docs/a.txt\n"
            "--- a/tests/test_a.py\n+++ b/docs/a.txt\n@@ -3,1 +3,1 @@\n"
            "-def test_gone():\n+@pytest.mark.skip\n")
    result = found(diff)
    by_rule = {h["rule"]: h for h in result["content_hits"]}
    assert by_rule["B10-removed"]["file"] == "tests/test_a.py"
    assert by_rule["B10"]["file"] == "docs/a.txt"
    assert by_rule["B10-deleted"]["file"] == "tests/test_a.py"


def test_a_plain_change_fires_nothing(capsys, tmp_path):
    diff = changed_file("docs/goals.md", ["old words"], ["new words"])
    code, report = run_json(["--diff", write(tmp_path, diff)], capsys)
    assert code == c.EXIT_NO_RULE_FIRED == 0
    assert report["result"] == "no_rule_fired"
    assert report["rules_fired"] == [] and report["errors"] == []
    assert report["files_changed"] == 1


def test_rules_fired_are_listed_in_config_order():
    diff = added_file("tests/scripts/test_x.py", ["import subprocess", "permissions:"])
    assert found(diff)["rules_fired"] == ["A2", "B8", "B9"]


# ---------------------------------------------------------------------------------------
# Globs: each documented form
# ---------------------------------------------------------------------------------------

@pytest.mark.parametrize(("glob", "path", "expected"), [
    # * stays within one segment, and may match nothing
    ("a/*.py", "a/x.py", True),
    ("a/*.py", "a/.py", True),
    ("a/*.py", "a/b/x.py", False),
    ("a/*.py", "a/x.pyc", False),
    ("a/*", "a", False),
    ("a/*", "a/b/c", False),
    ("requirements*.txt", "requirements.txt", True),
    ("requirements*.txt", "requirements-dev.txt", True),
    ("requirements*.txt", "sub/requirements.txt", False),
    ("*", ".hidden", True),
    # ? is exactly one character, never a slash
    ("a/?.py", "a/x.py", True),
    ("a/?.py", "a/xy.py", False),
    ("a/?.py", "a/.py", False),
    ("a?b", "a/b", False),
    ("a?b", "axb", True),
    # ** is any number of whole segments, also zero
    ("a/**", "a/x", True),
    ("a/**", "a/x/y/z.py", True),
    ("a/**", "a", True),
    ("a/**", "ab/x", False),
    ("a/**", "b/a/x", False),
    ("a/**/z", "a/z", True),
    ("a/**/z", "a/b/z", True),
    ("a/**/z", "a/b/c/z", True),
    ("a/**/z", "a/bz", False),
    ("a/**/z", "a/b/zz", False),
    ("**", "x", True),
    ("**", "x/y/z", True),
    # a leading **/ is "in any directory", the root included
    ("**/conftest.py", "conftest.py", True),
    ("**/conftest.py", "a/conftest.py", True),
    ("**/conftest.py", "a/b/c/conftest.py", True),
    ("**/conftest.py", "a/myconftest.py", False),
    ("**/conftest.py", "conftest.py/x", False),
    ("**/*.py", "x.py", True),
    ("**/*.py", "a/b/x.py", True),
    ("**/*.py", "a/b/x.txt", False),
    # everything else is literal; case is ignored, as on a Windows or macOS checkout
    ("a.b", "axb", False),
    ("a.b", "a.b", True),
    ("x[ab].py", "xa.py", False),
    ("x[ab].py", "x[ab].py", True),
    ("AGENTS.md", "agents.md", True),
    ("AGENTS.md", "Agents.MD", True),
    ("scripts/**", "SCRIPTS/x.py", True),
    ("**/*.py", "a/B/x.PY", True),
    ("AGENTS.md", "AGENTS.mdx", False),
    ("a+(b)", "a+(b)", True),
])
def test_glob_forms(glob, path, expected):
    assert c.compile_glob(glob).matches(path) is expected


def test_star_is_not_fnmatch():
    import fnmatch
    assert fnmatch.fnmatchcase("a/b/x.py", "a/*.py")  # fnmatch lets * cross a slash
    assert not c.compile_glob("a/*.py").matches("a/b/x.py")


@pytest.mark.parametrize("glob", ["", "a//b", "/a", "a/", "a**", "**.py", "a/***", "a/**b/c",
                                  "./a", "a/../b", 7, None])
def test_glob_outside_the_documented_syntax_is_an_error(glob):
    with pytest.raises(c.CheckerError):
        c.compile_glob(glob)


def _tracked_like_paths() -> list:
    paths = []
    for root, dirs, files in os.walk(REPO):
        dirs[:] = [d for d in dirs if d not in (".git", "__pycache__", ".pytest_cache")]
        paths += [(Path(root) / name).relative_to(REPO).as_posix() for name in files]
    return paths


def test_globs_agree_with_the_config_test_on_this_repository():
    # tests/test_security_review_config.py has its own translation of the glob syntax.
    # The two must agree on every real path and every case path, for every config glob.
    spec = importlib.util.spec_from_file_location(
        "config_test", REPO / "tests" / "test_security_review_config.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    paths = _tracked_like_paths()
    for case in PATH_CASES.values():
        paths += case["fire"] + case["miss"]
    assert len(paths) > 100
    globs = [g for r in REAL.path_rules for g in r.globs]
    globs += [g for r in REAL.content_rules for g in r.paths]
    for glob in globs:
        other = module.glob_to_regex(glob.text)
        for path in paths:
            assert glob.matches(path) is bool(other.match(path)), (glob.text, path)


# ---------------------------------------------------------------------------------------
# Logging contract
# ---------------------------------------------------------------------------------------

def test_real_config_redacts_exactly_the_documented_fields():
    assert set(REAL.redacted_fields) == {"rule", "file", "line", "pattern_index",
                                         "match_length"}
    assert [r.id for r in REAL.content_rules if r.redact] == ["B7"]


def _fake_secret() -> str:
    # Shaped like a token only once assembled, here, at run time.
    return "gh" + "p_" + "Zq9" * 12


def _windows(text: str, size: int = 4) -> set:
    return {text[i:i + size] for i in range(len(text) - size + 1)}


def _run_script(args: list, stdin: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), *args], input=stdin.encode("utf-8"),
                          capture_output=True, check=False)


def test_a_redacted_hit_carries_no_text_from_the_line(tmp_path):
    secret = _fake_secret()
    # Unusual letters around the match, so any leak of the line is easy to see.
    line = f'  Ω password = "{secret}"  # Жtail§'
    diff = added_file("docs/notes.md", ["plain", line])
    json_out = tmp_path / "report.json"
    outputs = []
    for fmt in ("text", "json"):
        done = _run_script(["--diff", "-", "--format", fmt, "--json-out", str(json_out)], diff)
        assert done.returncode == c.EXIT_RULES_FIRED
        outputs += [done.stdout.decode("ascii"), done.stderr.decode("ascii"),
                    json_out.read_text(encoding="ascii")]
    report = json.loads(outputs[-1])
    assert report["rules_fired"] == ["B7"]
    hits = report["content_hits"]
    assert sorted(h["pattern_index"] for h in hits) == [0, 12]
    for hit in hits:
        assert set(hit) == {"rule", "file", "line", "pattern_index", "match_length"}
        assert hit["rule"] == "B7" and hit["file"] == "docs/notes.md" and hit["line"] == 2
    assert {h["match_length"] for h in hits} == {len(secret), len("password")}
    escaped = json.dumps(line)
    for text in outputs:
        lowered = text.lower()
        assert secret not in text and "password" not in lowered and "tail" not in lowered
        # No four consecutive characters of the line, raw or JSON-escaped, appear anywhere.
        assert not [w for w in _windows(line) | _windows(escaped) if w in text]
    assert "[redacted]" in outputs[0] and "match_length=8" in outputs[0]


def test_an_unredacted_hit_logs_rule_file_line_and_match(tmp_path, capsys):
    diff = added_file("experiments/x/run.py", ["x = 1", "import subprocess  # why"])
    code, report = run_json(["--diff", write(tmp_path, diff)], capsys)
    assert code == c.EXIT_RULES_FIRED
    assert report["content_hits"] == [{"rule": "B8", "file": "experiments/x/run.py", "line": 2,
                                       "pattern_index": 0, "match_length": 10, "on": "added",
                                       "match": "subprocess"}]
    code, text = run_main(["--diff", write(tmp_path, diff)], capsys)
    assert 'B8 experiments/x/run.py:2 added pattern 0: "subprocess"' in text


def test_redaction_follows_the_configured_field_list(tmp_path):
    config = c.parse_config(MINI.replace('["rule", "file", "line", "pattern_index", '
                                         '"match_length"]', '["file", "line"]'))
    result = found(added_file("a.txt", ["TOPSECRET here"]), config)
    assert result["content_hits"] == [{"file": "a.txt", "line": 1}]
    assert result["rules_fired"] == ["S1"]
    text = c.render_text(c.build_report(c.EXIT_RULES_FIRED, found=result))
    assert "TOPSECRET" not in text and "here" not in text


def test_a_malformed_diff_is_reported_without_quoting_it(tmp_path):
    secret = _fake_secret()
    diff = changed_file("docs/a.md", ["x"], ["y"]) + f"token {secret} on a stray line\n"
    done = _run_script(["--diff", "-", "--format", "json"], diff)
    assert done.returncode == c.EXIT_COULD_NOT_RUN
    assert secret not in done.stdout.decode() and "stray" not in done.stdout.decode()
    assert "diff line 8" in json.loads(done.stdout)["errors"][0]


def test_an_internal_error_is_reported_without_its_message(tmp_path, capsys, monkeypatch):
    secret = _fake_secret()

    def boom(*_args):
        raise ValueError(f"choked on {secret}")
    monkeypatch.setattr(c, "evaluate", boom)
    code, report = run_json(["--diff", write(tmp_path, added_file("a.md", ["x"]))], capsys)
    assert code == c.EXIT_COULD_NOT_RUN and report["result"] == "could_not_run"
    assert secret not in json.dumps(report)
    assert report["errors"][0].startswith("internal error: ValueError at ")


def test_the_summary_is_ascii_and_one_line_per_hit(tmp_path, capsys):
    diff = added_file("experiments/x/rün.py", ["import subprocess"])
    code, text = run_main(["--diff", write(tmp_path, diff)], capsys)
    assert code == c.EXIT_RULES_FIRED and text.isascii()
    assert text.startswith("security-review check: NEEDS SECURITY REVIEW: rules fired: B8\n")
    assert "section C" in text.splitlines()[-1]


# ---------------------------------------------------------------------------------------
# Section D: fail closed
# ---------------------------------------------------------------------------------------

MINI = '''
version = 1

[logging]
redacted_fields = ["rule", "file", "line", "pattern_index", "match_length"]

[[path_rule]]
id = "P1"
title = "Scripts"
globs = ["scripts/**"]

[[content_rule]]
id = "S1"
redact = true
title = "Secret word"
on = "added"
paths = ["**"]
patterns = ['TOPSECRET']
'''

GOOD_DIFF = added_file("docs/a.md", ["harmless"])


def _could_not_run(args: list, capsys) -> dict:
    code, report = run_json(args, capsys)
    assert code == c.EXIT_COULD_NOT_RUN == 11
    assert report["result"] == "could_not_run" and report["exit_code"] == 11
    assert report["errors"]
    return report


def test_exit_codes_are_distinct_and_nonzero_when_review_is_needed():
    assert (c.EXIT_NO_RULE_FIRED, c.EXIT_RULES_FIRED, c.EXIT_COULD_NOT_RUN) == (0, 10, 11)
    # 1, 2 and 3 have meanings in the `prefrontal` command line (docs/plans/04-cli.md), and
    # 1 and 2 in Python, argparse and Claude Code hooks: none is reused here.


def test_the_mini_config_is_valid(tmp_path, capsys):
    # The mutations below fail because of the mutation, not because MINI is broken.
    args = ["--diff", write(tmp_path, GOOD_DIFF), "--config", write(tmp_path, MINI, "c.toml")]
    code, report = run_json(args, capsys)
    assert code == c.EXIT_NO_RULE_FIRED and report["errors"] == []


CONFIG_MUTATIONS = {
    "not toml": lambda t: t + "\n[[[\n",
    "unknown top-level key": lambda t: 'extra = 1\n' + t,
    "unknown logging key": lambda t: t.replace("[logging]\n", "[logging]\nverbose = true\n"),
    "unknown path rule key": lambda t: t.replace('title = "Scripts"',
                                                 'title = "Scripts"\nexcept = ["x"]'),
    "unknown content rule key": lambda t: t.replace("redact = true",
                                                    "redact = true\nflags = 2"),
    "unknown on value": lambda t: t.replace('on = "added"', 'on = "changed"'),
    "missing redact": lambda t: t.replace("redact = true\n", ""),
    "redact not a boolean": lambda t: t.replace("redact = true", 'redact = "yes"'),
    "missing on": lambda t: t.replace('on = "added"\n', ""),
    "missing logging": lambda t: t.replace(
        '[logging]\nredacted_fields = ["rule", "file", "line", "pattern_index", '
        '"match_length"]\n', ""),
    "redacted field that would leak": lambda t: t.replace('"match_length"]',
                                                          '"match_length", "match"]'),
    "bad regex": lambda t: t.replace("'TOPSECRET'", "'TOP(SECRET'"),
    "bad glob": lambda t: t.replace('"scripts/**"', '"scripts/**.py"'),
    "empty globs": lambda t: t.replace('["scripts/**"]', "[]"),
    "empty patterns": lambda t: t.replace("['TOPSECRET']", "[]"),
    "pattern not a string": lambda t: t.replace("['TOPSECRET']", "[3]"),
    "unsupported version": lambda t: t.replace("version = 1", "version = 2"),
    "version not an integer": lambda t: t.replace("version = 1", "version = true"),
    "duplicate id": lambda t: t.replace('id = "S1"', 'id = "P1"'),
    "no path rules": lambda t: t.replace(
        '[[path_rule]]\nid = "P1"\ntitle = "Scripts"\nglobs = ["scripts/**"]\n', ""),
    "no content rules": lambda t: t[:t.index("[[content_rule]]")],
    "empty file": lambda t: "",
}


@pytest.mark.parametrize("name", CONFIG_MUTATIONS)
def test_a_bad_config_fails_closed(name, tmp_path, capsys):
    mutated = CONFIG_MUTATIONS[name](MINI)
    assert mutated != MINI, name
    args = ["--diff", write(tmp_path, GOOD_DIFF), "--config", write(tmp_path, mutated, "c.toml")]
    report = _could_not_run(args, capsys)
    assert report["errors"][0].startswith("config:"), report["errors"]


def test_an_unreadable_config_fails_closed(tmp_path, capsys):
    diff = write(tmp_path, GOOD_DIFF)
    report = _could_not_run(["--diff", diff, "--config", str(tmp_path / "missing.toml")], capsys)
    assert "cannot read" in report["errors"][0]
    (tmp_path / "bad.toml").write_bytes(b"version = 1 # \xff\xfe")
    _could_not_run(["--diff", diff, "--config", str(tmp_path / "bad.toml")], capsys)
    _could_not_run(["--diff", diff, "--config", str(tmp_path)], capsys)


BAD_DIFFS = {
    "empty": "",
    "only whitespace": "\n\n",
    "not a diff": "this is an error page, not a diff\n",
    "text before the first header": "From 1234 Mon Sep 17\n" + GOOD_DIFF,
    "hunk cut short": added_file("docs/a.md", ["one", "two"]).rsplit("+two\n", 1)[0],
    "hunk cut short by the next file": added_file("docs/a.md", ["one", "two"]).rsplit(
        "+two\n", 1)[0] + GOOD_DIFF,
    "hunk longer than its header says": GOOD_DIFF + "+extra\n",
    "blank line inside a hunk": added_file("docs/a.md", ["one", "two"]).replace(
        "+one\n", "+one\n\n"),
    "unknown header line": GOOD_DIFF.replace("index ", "surprise "),
    "combined diff": "diff --cc docs/a.md\nindex 1,2..3\n--- a/docs/a.md\n+++ b/docs/a.md\n",
    "paths that disagree": GOOD_DIFF.replace("+++ b/docs/a.md", "+++ b/docs/b.md"),
    "no usable path": "diff --git a/one b/two\nold mode 100644\nnew mode 100755\n",
    "missing prefix": "diff --git docs/a.md docs/a.md\n--- docs/a.md\n+++ docs/a.md\n"
                      "@@ -1,1 +1,1 @@\n-x\n+y\n",
    "dev null without new file": GOOD_DIFF.replace("new file mode 100644\n", ""),
    "path leaves the repository": changed_file("../outside.py", ["x"], ["y"]),
    "bad quoted path": 'diff --git "a/x\\q" "b/x\\q"\nold mode 100644\nnew mode 100755\n',
    "unterminated quoted path": 'diff --git "a/x "b/x"\nold mode 100644\nnew mode 100755\n',
    "stray no-newline note": "\\ No newline at end of file\n" + GOOD_DIFF,
    # Truncation (Codex review of 1661ca6): an entry cut off before its first hunk.
    "lone file header": "diff --git a/docs/a.md b/docs/a.md\n",
    "cut after the +++ line": changed_file("docs/a.md", ["x"], ["y"]).split("@@")[0],
    "cut after the index line": changed_file("docs/a.md", ["x"], ["y"]).split("---")[0],
    "new file cut before its hunk": added_file("scripts/a.py", ["x"]).split("---")[0],
    "deleted file cut before its hunk": deleted_file("tests/test_a.py", ["x"]).split("---")[0],
    "last file cut before its hunk": GOOD_DIFF + changed_file(
        "scripts/a.py", ["x"], ["y"]).split("@@")[0],
    "rename with changes cut before its hunk": "diff --git a/a.py b/b.py\n"
        "similarity index 80%\nrename from a.py\nrename to b.py\n",
    "mode change cut before its content": "diff --git a/run.sh b/run.sh\nold mode 100644\n"
        "new mode 100755\nindex 1111111..2222222\n",
    "one mode line only": "diff --git a/run.sh b/run.sh\nold mode 100644\n",
    "cut in the middle of the last line": GOOD_DIFF.rstrip("\n"),
    "hunk without file lines": "diff --git a/docs/a.md b/docs/a.md\nindex 1111111..2222222 "
        "100644\n@@ -1,1 +1,1 @@\n-x\n+y\n",
    "repeated index line": GOOD_DIFF.replace("index 0000000..1111111\n",
                                             "index 0000000..1111111\n" * 2),
}


@pytest.mark.parametrize("name", BAD_DIFFS)
def test_a_bad_diff_fails_closed(name, tmp_path, capsys):
    report = _could_not_run(["--diff", write(tmp_path, BAD_DIFFS[name])], capsys)
    assert report["rules_fired"] == []


def test_complete_entries_without_a_hunk_are_still_accepted():
    # The other side of the truncation rule: these really have no hunk.
    empty = "e69de29"
    diffs = {
        "empty file added": f"diff --git a/docs/e.md b/docs/e.md\nnew file mode 100644\n"
                            f"index 0000000..{empty}\n",
        "empty file deleted": f"diff --git a/docs/e.md b/docs/e.md\ndeleted file mode 100644\n"
                              f"index {empty}..0000000\n",
        "mode change only": "diff --git a/docs/e.md b/docs/e.md\nold mode 100644\n"
                            "new mode 100755\n",
        "pure rename": renamed_file("docs/e.md", "docs/f.md"),
        "binary": "diff --git a/docs/e.png b/docs/e.png\nindex 1111111..2222222 100644\n"
                  "Binary files a/docs/e.png and b/docs/e.png differ\n",
    }
    for name, diff in diffs.items():
        assert len(c.parse_diff(diff)) == 1, name


def test_an_unreadable_diff_fails_closed(tmp_path, capsys):
    report = _could_not_run(["--diff", str(tmp_path / "missing.diff")], capsys)
    assert "cannot read the diff" in report["errors"][0]
    _could_not_run(["--diff", str(tmp_path)], capsys)


def test_a_binary_change_in_a_diff_fails_closed_and_keeps_the_other_hits(tmp_path, capsys):
    binary = ("diff --git a/docs/logo.png b/docs/logo.png\nnew file mode 100644\n"
              "index 0000000..1111111\nBinary files /dev/null and b/docs/logo.png differ\n")
    diff = added_file("scripts/tool.py", ["import socket"]) + binary
    report = _could_not_run(["--diff", write(tmp_path, diff)], capsys)
    assert report["rules_fired"] == ["A1", "B8"]
    assert "docs/logo.png" in report["errors"][0] and "B7" in report["errors"][0]
    code, text = run_main(["--diff", write(tmp_path, diff)], capsys)
    assert code == c.EXIT_COULD_NOT_RUN
    assert "could not run" in text and "rules that fired before the error: A1, B8" in text


def test_a_git_binary_patch_fails_closed(tmp_path, capsys):
    diff = ("diff --git a/docs/logo.png b/docs/logo.png\nnew file mode 100644\n"
            "index 0000000..1111111\nGIT binary patch\nliteral 3\nKcmZQzU|?VY0RRA400961\n\n"
            "literal 0\nHcmV?d00001\n\n") + GOOD_DIFF
    report = _could_not_run(["--diff", write(tmp_path, diff)], capsys)
    assert report["files_changed"] == 2


@pytest.mark.parametrize("args", [
    [],
    ["--base", "HEAD"],
    ["--head", "HEAD"],
    ["--diff", "x.diff", "--base", "HEAD", "--head", "HEAD"],
    ["--diff", "x.diff", "--format", "yaml"],
    ["--diff"],
    ["--unknown-option"],
    ["--help"],
    ["stray"],
])
def test_bad_arguments_fail_closed(args, capsys):
    assert c.main(args) == c.EXIT_COULD_NOT_RUN
    out = capsys.readouterr().out
    assert "could not run" in out or '"could_not_run"' in out


def test_a_report_that_cannot_be_written_fails_closed(tmp_path, capsys):
    diff = write(tmp_path, GOOD_DIFF)
    code = c.main(["--diff", diff, "--json-out", str(tmp_path / "no" / "such" / "dir.json")])
    assert code == c.EXIT_COULD_NOT_RUN
    capsys.readouterr()


def test_a_broken_stdout_still_fails_closed(tmp_path, monkeypatch):
    class Broken:
        def write(self, _text):
            raise OSError("closed")

        def flush(self):
            raise OSError("closed")
    monkeypatch.setattr(sys, "stdout", Broken())
    assert c.main(["--diff", write(tmp_path, GOOD_DIFF)]) == c.EXIT_COULD_NOT_RUN


@pytest.mark.parametrize("target", ["load_config", "parse_diff", "evaluate", "build_report"])
def test_any_unexpected_error_fails_closed(target, tmp_path, capsys, monkeypatch):
    def boom(*_args, **_kwargs):
        raise RuntimeError("unexpected")
    diff = write(tmp_path, added_file("scripts/x.py", ["import subprocess"]))
    monkeypatch.setattr(c, target, boom)
    assert c.main(["--diff", diff]) == c.EXIT_COULD_NOT_RUN
    assert "no rule fired" not in capsys.readouterr().out


def test_the_script_exit_status_matches_its_report(tmp_path):
    for diff, expected in [(GOOD_DIFF, 0), (added_file("scripts/x.py", ["x"]), 10),
                           ("garbage\n", 11)]:
        done = _run_script(["--diff", "-", "--format", "json"], diff)
        assert done.returncode == expected
        assert json.loads(done.stdout)["exit_code"] == expected


# ---------------------------------------------------------------------------------------
# Against real git
# ---------------------------------------------------------------------------------------

def git(repo: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
         "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", *args],
        capture_output=True, check=True)
    return done.stdout.decode("utf-8", "surrogateescape")


def put(repo: Path, rel: str, data: str | bytes) -> None:
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))


# A path git quotes in a diff header: a double quote and a tab. Windows forbids both in a
# file name, so there the fixture cannot write it to the working tree.
QUOTED_NAME = "tools/we\"ird\tname.py"
QUOTED_HEADER = 'diff --git "a/tools/we\\"ird\\tname.py" "b/tools/we\\"ird\\tname.py"'


def stage_without_a_file(repo: Path, rel: str, data: str) -> None:
    """Stage `rel` as a blob straight into the index, never touching the working tree.

    The checker reads only commits, so a path committed this way reaches it exactly as one
    added from disk would. Git for Windows refuses such a path in the index unless
    core.protectNTFS is off; git elsewhere accepts these characters either way.
    """
    blob = subprocess.run(["git", "-C", str(repo), "hash-object", "-w", "--stdin"],
                          input=data.encode("utf-8"), capture_output=True, check=True)
    sha = blob.stdout.decode("ascii").strip()
    git(repo, "-c", "core.protectNTFS=false", "update-index", "--add", "--cacheinfo",
        f"100644,{sha},{rel}")


def test_a_path_staged_without_a_file_is_committed_and_quoted(tmp_path):
    # Runs on every platform, so CI (ubuntu) also covers the route the fixture takes on
    # Windows.
    root = tmp_path / "r"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "commit", "-q", "--allow-empty", "-m", "base")
    stage_without_a_file(root, QUOTED_NAME, "import socket\n")
    git(root, "commit", "-q", "-m", "add")
    assert git(root, "ls-tree", "-r", "-z", "--name-only", "HEAD").split("\0") == [
        QUOTED_NAME, ""]
    assert git(root, "show", f"HEAD:{QUOTED_NAME}") == "import socket\n"
    text = git(root, "-c", "core.quotePath=true", "diff", "HEAD~1", "HEAD")
    assert text.startswith(QUOTED_HEADER + "\n"), text


@pytest.fixture(scope="module")
def repo(tmp_path_factory) -> Path:
    """A repository whose `main..topic` diff has the awkward shapes a parser gets wrong."""
    root = tmp_path_factory.mktemp("repo")
    git(root, "init", "-q", "-b", "main")
    put(root, "docs/tricky.md", "one\n-- a/dashes\ntwo\nthree\n")
    put(root, "docs/no newline.md", "first\nlast without newline")
    put(root, "tests/test_old.py", "import os\n\ndef test_a():\n    pass\n")
    put(root, "tests/test_moved.py", "def test_m():\n    assert True\n" + "# pad\n" * 20)
    put(root, "tools/run.sh", "echo hi\n")
    put(root, "docs/plain.md", "plain\n")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "base")
    git(root, "checkout", "-q", "-b", "topic")
    # Removing "-- a/dashes" gives a diff line "--- a/dashes"; adding "++ b/x" gives
    # "+++ b/x"; the other added lines look like diff headers too.
    put(root, "docs/tricky.md",
        "one\ntwo\n++ b/plus\ndiff --git a/fake b/fake\n@@ -1 +1 @@\nimport subprocess\nthree\n")
    put(root, "docs/no newline.md", "first\n  contents: write, still no newline")
    (root / "tests/test_old.py").unlink()
    git(root, "mv", "tests/test_moved.py", "docs/moved.txt")
    os.chmod(root / "tools/run.sh", 0o755)
    if os.name != "nt":
        put(root, QUOTED_NAME, "import socket\n")
    put(root, "tools/ünï.py", "x = 1\nos.system('true')\n")
    put(root, "docs/empty.md", "")
    put(root, "tools/blob.py", b"\x00\x01\x02\nimport subprocess\n\xff\xfe\n")
    put(root, ".gitattributes", "*.py -diff\n")
    git(root, "add", "-A")
    # Set the mode in the index too: on Windows git ignores the chmod above
    # (core.fileMode is false), and the mode-only change would vanish.
    git(root, "update-index", "--chmod=+x", "tools/run.sh")
    if os.name == "nt":
        # After `add -A`, which would otherwise stage the missing file's deletion. With
        # protectNTFS off in this repository, later checkouts pass over the path quietly.
        git(root, "config", "core.protectNTFS", "false")
        stage_without_a_file(root, QUOTED_NAME, "import socket\n")
    git(root, "commit", "-q", "-m", "topic")
    assert QUOTED_NAME in git(root, "ls-tree", "-r", "-z", "--name-only", "topic").split("\0")
    # A later commit on main must not show up in the PR's diff.
    git(root, "checkout", "-q", "main")
    put(root, "scripts/only_on_main.py", "import subprocess\n")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "main moves on")
    return root


def test_git_mode_reports_the_pr_diff(repo, capsys):
    code, report = run_json(["--repo", str(repo), "--base", "main", "--head", "topic"], capsys)
    assert code == c.EXIT_RULES_FIRED and report["errors"] == []
    assert report["source"]["base"] == git(repo, "rev-parse", "main").strip()
    assert report["source"]["head"] == git(repo, "rev-parse", "topic").strip()
    assert report["source"]["merge_base"] == git(repo, "rev-parse", "topic~1").strip()
    assert report["files_changed"] == 11  # the move is a deletion plus an addition
    files = {h["file"] for h in report["content_hits"]}
    assert "scripts/only_on_main.py" not in files and "A1" not in report["rules_fired"]
    assert report["rules_fired"] == ["B8", "B9", "B10-removed", "B10-deleted"]

    b8 = {(h["file"], h["line"], h["match"]) for h in report["content_hits"]
          if h["rule"] == "B8"}
    assert b8 == {
        ("tools/blob.py", 2, "subprocess"),
        (QUOTED_NAME, 1, "socket"),
        ("tools/ünï.py", 2, "os.system"),
    }  # docs/tricky.md is not under B8's paths; .gitattributes did not hide the .py files
    b9 = [(h["file"], h["line"]) for h in report["content_hits"] if h["rule"] == "B9"]
    assert b9 == [("docs/no newline.md", 2)]
    removed = {(h["file"], h["line"]) for h in report["content_hits"]
               if h["rule"] == "B10-removed"}
    assert removed == {("tests/test_old.py", 3), ("tests/test_moved.py", 1)}
    deleted = {h["file"] for h in report["content_hits"] if h["rule"] == "B10-deleted"}
    assert deleted == {"tests/test_old.py", "tests/test_moved.py"}


def test_git_mode_line_numbers_point_at_the_matched_line(repo, capsys):
    _code, report = run_json(["--repo", str(repo), "--base", "main", "--head", "topic"], capsys)
    checked = 0
    for hit in report["content_hits"]:
        if hit["line"] is None:
            continue
        rev = "topic" if hit["on"] == "added" else "topic~1"
        blob = subprocess.run(["git", "-C", str(repo), "show", f"{rev}:{hit['file']}"],
                              capture_output=True, check=True).stdout
        line = blob.decode("utf-8", "surrogateescape").split("\n")[hit["line"] - 1]
        assert hit["match"] in line, hit
        checked += 1
    assert checked >= 6


def test_the_parser_reads_lines_that_look_like_headers(repo):
    text = git(repo, "diff", "--no-renames", "--unified=0", "main...topic", "--",
               "docs/tricky.md")
    assert "\n--- a/dashes\n" in text and "\n+++ b/plus\n" in text  # the trap is in the input
    (change,) = c.parse_diff(text)
    assert change.removed == [(2, "-- a/dashes")]
    assert change.added == [(3, "++ b/plus"), (4, "diff --git a/fake b/fake"),
                            (5, "@@ -1 +1 @@"), (6, "import subprocess")]


def test_the_parser_reads_context_diffs_and_missing_final_newlines(repo):
    text = git(repo, "diff", "--no-renames", "main...topic", "--", "docs/no newline.md",
               "docs/tricky.md")
    assert text.count("\\ No newline at end of file") == 2
    by_path = {ch.new_path: ch for ch in c.parse_diff(text)}
    assert by_path["docs/no newline.md"].added == [
        (2, "  contents: write, still no newline")]
    assert by_path["docs/no newline.md"].removed == [(2, "last without newline")]
    assert (6, "import subprocess") in by_path["docs/tricky.md"].added


def test_the_parser_reads_quoted_spaced_and_empty_paths(repo):
    text = git(repo, "-c", "core.quotePath=true", "diff", "--no-renames", "main...topic")
    assert QUOTED_HEADER + "\n" in text  # the quoted form is in the input
    changes = {(ch.status, ch.old_path, ch.new_path) for ch in c.parse_diff(text)}
    assert ("added", None, QUOTED_NAME) in changes
    assert ("added", None, "tools/ünï.py") in changes  # octal escapes decoded
    assert ("added", None, "docs/empty.md") in changes
    assert ("modified", "docs/no newline.md", "docs/no newline.md") in changes
    assert ("modified", "tools/run.sh", "tools/run.sh") in changes  # a mode change only
    assert ("deleted", "tests/test_old.py", None) in changes


def test_diff_mode_matches_git_mode_on_the_same_diff(repo, tmp_path, capsys):
    _code, by_git = run_json(["--repo", str(repo), "--base", "main", "--head", "topic"], capsys)
    text = git(repo, "diff", "--no-renames", "--text", "main...topic")
    code, by_diff = run_json(["--diff", write(tmp_path, text)], capsys)
    assert code == c.EXIT_RULES_FIRED
    for key in ("rules_fired", "path_hits", "content_hits", "files_changed", "errors"):
        assert by_diff[key] == by_git[key], key


def test_a_diff_with_rename_detection_still_counts_the_old_path(repo, tmp_path, capsys):
    text = git(repo, "diff", "-M", "--text", "main...topic")
    assert "rename from tests/test_moved.py" in text
    _code, report = run_json(["--diff", write(tmp_path, text)], capsys)
    deleted = {h["file"] for h in report["content_hits"] if h["rule"] == "B10-deleted"}
    assert deleted == {"tests/test_old.py", "tests/test_moved.py"}


def test_a_default_git_diff_hides_binary_content_so_diff_mode_fails_closed(repo, tmp_path,
                                                                           capsys):
    text = git(repo, "diff", "--no-renames", "main...topic")  # no --text: .py marked -diff
    assert "Binary files" in text
    report = _could_not_run(["--diff", write(tmp_path, text)], capsys)
    assert any("tools/blob.py" in error for error in report["errors"])


def test_git_mode_ignores_diff_settings_in_the_repository_config(repo, tmp_path, capsys):
    clone = tmp_path / "clone"
    git(repo, "clone", "-q", str(repo), str(clone))
    git(clone, "fetch", "-q", "origin", "topic:topic")
    _code, plain = run_json(["--repo", str(clone), "--base", "main", "--head", "topic"], capsys)
    for key, value in [("diff.noprefix", "true"), ("diff.mnemonicPrefix", "true"),
                       ("diff.renames", "copies"), ("color.diff", "always"),
                       ("color.ui", "always"), ("diff.external", "false"),
                       ("core.quotePath", "true"), ("diff.context", "9"),
                       ("diff.ignoreSubmodules", "all"), ("diff.relative", "true")]:
        git(clone, "config", key, value)
    code, hostile = run_json(["--repo", str(clone), "--base", "main", "--head", "topic"], capsys)
    assert code == c.EXIT_RULES_FIRED and hostile["errors"] == []
    for key in ("rules_fired", "path_hits", "content_hits", "files_changed"):
        assert hostile[key] == plain[key], key


@pytest.mark.parametrize(("base", "head"), [
    ("topic", "topic"),    # the same commit twice
    ("topic", "main~1"),   # swapped: the head is an ancestor of the base
])
def test_git_mode_with_an_empty_range_fails_closed(repo, capsys, base, head):
    report = _could_not_run(["--repo", str(repo), "--base", base, "--head", head], capsys)
    assert "empty diff" in report["errors"][0]


# ---------------------------------------------------------------------------------------
# Bypass attempts within this script's reach
# ---------------------------------------------------------------------------------------

REPORT_KEYS = {"schema", "result", "exit_code", "source", "config_version", "files_changed",
               "rules_fired", "path_hits", "content_hits", "errors", "not_covered"}


def test_the_report_has_the_documented_fields_and_no_verdict_field(tmp_path, capsys):
    # The report says which rules fired. No field says "eligible", "approved" or "clean",
    # so a consumer cannot read a merge decision from one field.
    for diff in (GOOD_DIFF, added_file("scripts/x.py", ["x"]), "garbage\n"):
        _code, report = run_json(["--diff", write(tmp_path, diff)], capsys)
        assert set(report) == REPORT_KEYS
        assert report["result"] in ("no_rule_fired", "rules_fired", "could_not_run")
        assert "section C" in report["not_covered"]
    assert not {1, 2, 3} & {c.EXIT_NO_RULE_FIRED, c.EXIT_RULES_FIRED, c.EXIT_COULD_NOT_RUN}


def test_a_guarded_file_moved_out_of_its_guarded_path_still_fires(tmp_path, capsys):
    root = tmp_path / "r"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    put(root, "scripts/guard_thing.py", "def guard():\n    return 'deny'\n" + "# pad\n" * 30)
    put(root, "tests/scripts/test_guard_thing.py", "def test_guard():\n    assert True\n")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "base")
    git(root, "checkout", "-q", "-b", "move")
    (root / "docs").mkdir()
    git(root, "mv", "scripts/guard_thing.py", "docs/guard_thing.txt")
    git(root, "mv", "tests/scripts/test_guard_thing.py", "docs/test_guard_thing.txt")
    git(root, "commit", "-q", "-m", "move the guard and its test out of the guarded paths")
    _code, by_git = run_json(["--repo", str(root), "--base", "main", "--head", "move"], capsys)
    assert by_git["rules_fired"] == ["A1", "A2", "B10-removed", "B10-deleted"]
    assert {h["file"] for h in by_git["path_hits"]} == {
        "scripts/guard_thing.py", "tests/scripts/test_guard_thing.py"}
    # The same move as GitHub would show it, with rename detection: only old paths match.
    text = git(root, "diff", "-M", "main...move")
    assert text.count("similarity index 100%") == 2
    _code, by_diff = run_json(["--diff", write(tmp_path, text)], capsys)
    assert by_diff["rules_fired"] == ["A1", "A2", "B10-deleted"]


def test_text_imitating_a_marker_or_a_clearing_comment_changes_nothing(tmp_path, capsys):
    # The checker reads no comments, labels or markers, so nothing in a diff can clear it.
    spoof = ['<!-- codex-review-state:v1 {"commit_sha": "0", "has_any_findings": false} -->',
             "security review: cleared by Joshua-Asante", "needs_security_review: false",
             '{"result": "no_rule_fired", "exit_code": 0, "rules_fired": []}']
    plain = added_file("scripts/x.py", ["x = 1"])
    spoofed = added_file("scripts/x.py", ["x = 1", *spoof]) + added_file("docs/cleared.md", spoof)
    code_plain, report_plain = run_json(["--diff", write(tmp_path, plain)], capsys)
    code_spoofed, report_spoofed = run_json(["--diff", write(tmp_path, spoofed)], capsys)
    assert code_plain == code_spoofed == c.EXIT_RULES_FIRED
    assert report_plain["rules_fired"] == report_spoofed["rules_fired"] == ["A1"]


def test_a_result_names_the_exact_head_and_a_new_push_gets_a_new_result(repo, tmp_path, capsys):
    # A stale result cannot stand in for a later head: the report carries the full commit
    # id it was computed for. Comparing it with the PR's current head is the workflow's job.
    clone = tmp_path / "clone"
    git(repo, "clone", "-q", str(repo), str(clone))
    git(clone, "checkout", "-q", "-b", "pr", "origin/main")
    put(clone, "docs/new.md", "words\n")
    git(clone, "add", "-A")
    git(clone, "commit", "-q", "-m", "clean")
    first_head = git(clone, "rev-parse", "pr").strip()
    args = ["--repo", str(clone), "--base", "origin/main", "--head", "pr"]
    code, first = run_json(args, capsys)
    assert code == c.EXIT_NO_RULE_FIRED and first["source"]["head"] == first_head
    put(clone, "scripts/late.py", "x = 1\n")
    git(clone, "add", "-A")
    git(clone, "commit", "-q", "-m", "pushed after the clean result")
    code, second = run_json(args, capsys)
    assert code == c.EXIT_RULES_FIRED and second["rules_fired"] == ["A1"]
    assert second["source"]["head"] != first_head and len(second["source"]["head"]) == 40
    code, pinned = run_json([*args[:-1], first_head], capsys)
    assert code == c.EXIT_NO_RULE_FIRED and pinned["source"]["head"] == first_head


@pytest.mark.parametrize("lines", [
    ["import sub" + "process as sp"],  # the plain form: caught
])
def test_the_plain_form_is_caught(lines):
    assert "B8" in found(added_file("tools/x.py", lines))["rules_fired"]


@pytest.mark.parametrize("lines", [
    ["mod = __import__('sub' + 'process')"],              # built by concatenation
    ["name = 'sub'", "name += 'process'"],                # split across lines
    ["import importlib", "run = importlib.import_module(n).run"],  # reached by a variable
])
def test_known_limit_content_split_to_dodge_a_pattern_is_not_caught(lines):
    # This pins a limit, not a wish: section B matches text line by line. If this ever
    # starts failing because the rules got stronger, update the docstring's limits too.
    # What still catches such a change: the path rules (this file is under scripts/, so A1
    # fires) and the reviews. Outside every guarded path, nothing mechanical does.
    in_scripts = found(added_file("scripts/x.py", lines))
    assert "B8" not in in_scripts["rules_fired"] and "A1" in in_scripts["rules_fired"]
    assert found(added_file("tools/x.py", lines))["rules_fired"] == []


@pytest.mark.parametrize(("base", "head"), [
    ("main", "no-such-branch"),
    ("no-such-branch", "topic"),
    ("main", "--output=/tmp/x"),
    ("-h", "topic"),
    ("main", ""),
    ("main", "topic:docs/plain.md"),
])
def test_git_mode_fails_closed_on_a_bad_revision(repo, capsys, base, head):
    _could_not_run(["--repo", str(repo), "--base", base, "--head", head], capsys)


def test_git_mode_fails_closed_outside_a_repository(tmp_path, capsys):
    report = _could_not_run(["--repo", str(tmp_path), "--base", "main", "--head", "topic"],
                            capsys)
    assert report["errors"][0].startswith("git rev-parse failed")
    _could_not_run(["--repo", str(tmp_path / "missing"), "--base", "a", "--head", "b"], capsys)


def test_git_mode_fails_closed_without_a_merge_base(repo, tmp_path, capsys):
    other = tmp_path / "unrelated"
    other.mkdir()
    git(other, "init", "-q", "-b", "main")
    put(other, "a.md", "a\n")
    git(other, "add", "-A")
    git(other, "commit", "-q", "-m", "one")
    git(other, "checkout", "-q", "--orphan", "island")
    put(other, "b.md", "b\n")
    git(other, "add", "-A")
    git(other, "commit", "-q", "-m", "two")
    report = _could_not_run(["--repo", str(other), "--base", "main", "--head", "island"], capsys)
    assert report["errors"][0].startswith("git merge-base failed")


def test_git_mode_fails_closed_when_git_is_missing(repo, capsys, monkeypatch):
    monkeypatch.setenv("PATH", "")
    report = _could_not_run(["--repo", str(repo), "--base", "main", "--head", "topic"], capsys)
    assert report["errors"][0].startswith("git could not be started")


# ---------------------------------------------------------------------------------------
# The real config
# ---------------------------------------------------------------------------------------

def test_the_real_config_loads_and_this_pr_shape_fires_a1_a2_and_b8():
    assert [r.id for r in REAL.path_rules] == ["A1", "A2", "A3", "A4", "A5", "A6"]
    diff = (added_file("scripts/security_review_check.py", ["import subprocess"])
            + added_file("tests/scripts/test_security_review_check.py", ["x = 1"]))
    assert found(diff)["rules_fired"] == ["A1", "A2", "B8"]


def test_default_config_is_the_repository_rules_file():
    assert c.DEFAULT_CONFIG == CONFIG
    assert re.search(r"^version = 1$", CONFIG.read_text(encoding="utf-8"), re.M)
