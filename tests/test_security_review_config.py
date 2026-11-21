""".github/security-review.toml is well formed and covers the paths docs/security-review.md names.

The security-review gate (Joshua, 2026-11-19, docs/security-review.md) is only as good as its
rules file: a typo in a glob silently exempts a guard, a skill or a CI file from review, and
a regex that does not compile would make the checker fail closed on every PR. The checker
(scripts/security_review_check.py) has its own tests in tests/scripts/; this test pins the
rules file, and the checker's tests check that the two glob translations agree.
"""
from __future__ import annotations

import re
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / ".github/security-review.toml"
ON_VALUES = {"added", "removed", "deleted_file"}


def glob_to_regex(glob: str) -> re.Pattern[str]:
    """Translate the config's glob syntax (documented in the file) to an anchored regex."""
    out, i = [], 0
    while i < len(glob):
        if glob.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif glob.startswith("**", i):
            out.append(".*")
            i += 2
        elif glob[i] == "*":
            out.append("[^/]*")
            i += 1
        elif glob[i] == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(glob[i]))
            i += 1
    return re.compile("".join(out) + r"\Z", re.IGNORECASE)


def load() -> dict:
    return tomllib.loads(CONFIG.read_text(encoding="utf-8"))


def path_rules_for(path: str, config: dict) -> set[str]:
    return {rule["id"] for rule in config["path_rule"]
            if any(glob_to_regex(g).match(path) for g in rule["globs"])}


def content_rules_for(path: str, config: dict) -> set[str]:
    return {rule["id"] for rule in config["content_rule"]
            if any(glob_to_regex(g).match(path) for g in rule["paths"])}


def test_config_is_well_formed():
    config = load()
    assert config["version"] == 1
    ids = [r["id"] for r in config["path_rule"]] + [r["id"] for r in config["content_rule"]]
    assert len(ids) == len(set(ids)), ids
    assert {"A1", "A2", "A3", "A4", "A5", "A6", "B7", "B8", "B9", "B10"} <= set(ids)
    for rule in config["path_rule"]:
        assert rule["title"] and rule["globs"], rule["id"]
    for rule in config["content_rule"]:
        assert rule["title"] and rule["paths"] and rule["patterns"], rule["id"]
        assert rule["on"] in ON_VALUES, rule["id"]
        assert isinstance(rule.get("redact"), bool), f"{rule['id']} must set redact explicitly"
        for pattern in rule["patterns"]:
            re.compile(pattern)


@pytest.mark.parametrize(("path", "rule"), [
    ("scripts/guard_operator_acts.py", "A1"),
    ("scripts/guard_shell_command.py", "A1"),
    ("scripts/_shell_tokens.py", "A1"),
    (".claude/settings.json", "A1"),
    ("tests/scripts/test_guard_operator_acts.py", "A2"),
    ("tests/test_agent_guards_acceptance.py", "A2"),
    (".github/workflows/tests.yml", "A3"),
    ("pytest.ini", "A3"),
    ("tests/min_experiment/conftest.py", "A3"),
    ("conftest.py", "A3"),
    ("AGENTS.md", "A4"),
    ("CLAUDE.md", "A4"),
    (".claude/skills/babysit/SKILL.md", "A4"),
    (".agents/skills/babysit/SKILL.md", "A4"),
    ("docs/setup/controller-app.md", "A5"),
    ("docs/security-review.md", "A6"),
    (".github/security-review.toml", "A6"),
    ("tests/test_security_review_config.py", "A6"),
])
def test_named_paths_fire_their_rule(path, rule):
    assert rule in path_rules_for(path, load())


def test_paths_named_by_rule_exist_where_they_should():
    # Guard against a rename leaving a rule pointing at nothing: these files exist today.
    for rel in ["scripts/guard_operator_acts.py", ".claude/settings.json", "pytest.ini",
                "tests/test_agent_guards_acceptance.py", "AGENTS.md", "docs/security-review.md"]:
        assert (ROOT / rel).is_file(), rel


@pytest.mark.parametrize(("path", "rule"), [
    # A Windows or macOS checkout reads each of these as the guarded file or directory.
    ("agents.md", "A4"),
    ("Claude.md", "A4"),
    ("docs/claude.md", "A4"),
    (".Claude/skills/babysit/SKILL.md", "A4"),
    ("Scripts/guard_new.py", "A1"),
    (".CLAUDE/settings.json", "A1"),
    ("Tests/Scripts/test_x.py", "A2"),
    (".GitHub/workflows/x.yml", "A3"),
    ("docs/Setup/x.md", "A5"),
    ("Docs/Security-Review.md", "A6"),
])
def test_path_rules_ignore_case(path, rule):
    assert rule in path_rules_for(path, load())


@pytest.mark.parametrize("path", ["docs/goals.md", "README.md", "experiments/perf-run-2/SCOPING.md"])
def test_plain_docs_fire_no_path_rule(path):
    assert path_rules_for(path, load()) == set()


@pytest.mark.parametrize(("path", "rule"), [
    ("experiments/packaging-perf/harness/bench.py", "B8"),
    ("experiments/packaging-perf/harness/run_icount_jobs.sh", "B8"),
    ("scripts/guard_operator_acts.py", "B8"),
    (".github/workflows/tests.yml", "B8"),
    ("tests/test_rulings_log.py", "B10"),
    ("README.md", "B7"),
])
def test_content_rules_cover_their_paths(path, rule):
    assert rule in content_rules_for(path, load())


def test_secret_rule_redacts_its_matches():
    # A real credential matches B7's patterns in full; logging the match would copy the
    # secret into CI logs and PR comments (Codex review of 4e7b2a6).
    (b7,) = [r for r in load()["content_rule"] if r["id"] == "B7"]
    assert b7["redact"] is True


def test_redacted_hits_log_only_metadata():
    # A redacted hit may carry no text from the line: B7's `password` pattern matches the
    # word, not the value beside it, so logging the line with the match replaced would
    # still leak the value (Codex review of 5101a08).
    fields = load()["logging"]["redacted_fields"]
    assert set(fields) == {"rule", "file", "line", "pattern_index", "match_length"}, fields


def test_b8_does_not_scan_plain_docs():
    assert "B8" not in content_rules_for("docs/goals.md", load())


@pytest.mark.parametrize(("rule", "line", "fires"), [
    ("B7", "token = 'ghp_" + "a" * 36 + "'", True),
    ("B7", "export GITHUB_TOKEN=...", True),
    ("B7", "-----BEGIN OPENSSH PRIVATE KEY-----", True),
    ("B7", "Never launch an agent in a directory containing `.env`", True),
    ("B7", "The run ended with an instruction-count win.", False),
    # Secret names joined into a longer name (session 4's finding on PR #29).
    ("B7", "db_password = load()", True),
    ("B7", "DB_PASSWORD=x", True),
    ("B7", "export MY_API_KEY", True),
    ("B7", "dbPassword: x", True),
    ("B7", "passwords are never stored", False),
    ("B7", "keyboard and passport", False),
    ("B8", "import subprocess", True),
    ("B8", "await asyncio.create_subprocess_exec('sh')", True),
    ("B8", "    data = requests.get(url)", True),
    ("B8", "run: python -m pip install pytest==9.0.3", True),
    ("B8", "print(evaluate(x))", False),
    ("B9", "permissions:", True),
    ("B9", "  contents: write", True),
    ("B9", "  contents: read", False),
    ("B10", "@pytest.mark.skip(reason='flaky')", True),
    ("B10", "addopts = -q", True),
    ("B10", "def test_something():", False),
    ("B10-removed", "def test_something():", True),
])
def test_patterns_fire_as_documented(rule, line, fires):
    (spec,) = [r for r in load()["content_rule"] if r["id"] == rule]
    hit = any(re.search(p, line) for p in spec["patterns"])
    assert hit is fires, (rule, line)
