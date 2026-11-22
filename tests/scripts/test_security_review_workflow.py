"""Tests for the security-review workflow: next step 2 of docs/security-review.md.

The workflow is `.github/workflows/security-review.yml`; the work is done by
`scripts/security_review_pr.py`. What these pin, by step 2's requirements and the brief:

  * Rules from the trusted base: a PR that weakens the rules file, the checker or the driver
    still gets the base branch's verdict, and A1 and A6 fire on it.
  * No head code runs: files on the PR head that would act if executed or imported do not.
  * Mentions in posted text are not live: a match containing `@codex` and an at-mention of
    a user reach the summary, the log and the annotations only neutralised.
  * `--base/--head`, and the report's head must be the PR's current head, before and after.
  * The workflow file: `pull_request_target`, no checkout or run of head code, a read-only
    token, actions pinned to full commits.

The end-to-end tests build an "origin" repository with a `refs/pull/7/head` ref, clone its
base branch as the workflow's checkout would be, and run the clone's copy of the driver.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from scripts import security_review_pr as w  # noqa: E402

WORKFLOW = REPO / ".github" / "workflows" / "security-review.yml"
TRUSTED_FILES = ("scripts/security_review_check.py", "scripts/security_review_pr.py",
                 ".github/security-review.toml")
PR = 7
MENTION = re.compile(r"@(?=[A-Za-z0-9_-])")


def git(repo: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
         "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", *args],
        capture_output=True, check=True)
    return done.stdout.decode("utf-8", "surrogateescape")


def put(repo: Path, rel: str, data: str) -> None:
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data, encoding="utf-8", newline="\n")


def make_origin(tmp_path: Path, base_files: dict, head_change) -> tuple:
    """An origin whose main holds the real trusted files plus `base_files`, and whose PR
    head is main plus whatever `head_change(worktree)` does. Returns (origin, base, head)."""
    origin = tmp_path / "origin"
    origin.mkdir()
    git(origin, "init", "-q", "-b", "main")
    for rel in TRUSTED_FILES:
        put(origin, rel, (REPO / rel).read_text(encoding="utf-8"))
    put(origin, "README.md", "base\n")
    for rel, text in base_files.items():
        put(origin, rel, text)
    git(origin, "add", "-A")
    git(origin, "commit", "-q", "-m", "base")
    git(origin, "checkout", "-q", "-b", "topic")
    head_change(origin)
    git(origin, "add", "-A")
    git(origin, "commit", "-q", "-m", "pr")
    head = git(origin, "rev-parse", "HEAD").strip()
    git(origin, "update-ref", f"refs/pull/{PR}/head", head)
    git(origin, "checkout", "-q", "main")
    base = tmp_path / "base"
    git(tmp_path, "clone", "-q", "--no-local", "--branch", "main", str(origin), str(base))
    return origin, base, head


def run_driver(base: Path, head: str, tmp_path: Path, *extra: str,
               base_sha: str | None = None, env: dict | None = None) -> tuple:
    """Run the trusted checkout's own copy of the driver, as the workflow does. The diff base
    is the checkout's HEAD unless `base_sha` names the PR's target."""
    summary = tmp_path / "summary.md"
    base_sha = base_sha or git(base, "rev-parse", "HEAD").strip()
    done = subprocess.run(
        [sys.executable, str(base / "scripts" / "security_review_pr.py"), "--repo", str(base),
         "--pr", str(PR), "--expected-head", head, "--base-sha", base_sha,
         "--summary", str(summary), *extra],
        capture_output=True, cwd=base, check=False, env=env)
    text = summary.read_text(encoding="utf-8") if summary.exists() else ""
    return done.returncode, done.stdout.decode("utf-8"), text


def rules_in(summary: str) -> list:
    found = re.search(r"Rules fired on head `[0-9a-f]+`: ([A-Za-z0-9, -]+)\.", summary)
    return found.group(1).split(", ") if found else []


# ---------------------------------------------------------------------------------------
# Rules from the trusted base
# ---------------------------------------------------------------------------------------

EMPTY_RULES = 'version = 1\n\n[logging]\nredacted_fields = ["rule", "file", "line"]\n'
ALWAYS_CLEAN = (
    "import json, sys\n"
    "args = sys.argv\n"
    "out = args[args.index('--json-out') + 1]\n"
    "open(out, 'w').write(json.dumps({'exit_code': 0, 'rules_fired': [], 'source': {}}))\n"
    "print('security-review check: no rule fired')\n"
    "sys.exit(0)\n"
)
ALWAYS_PASS_DRIVER = "import sys\nsys.exit(0)\n"


WEAK_WORKFLOW = "on: workflow_dispatch\njobs: {}\n"


def _weaken(config: bool, checker: bool, driver: bool, workflow: bool = False):
    def change(root: Path) -> None:
        if workflow:
            put(root, ".github/workflows/security-review.yml", WEAK_WORKFLOW)
        if config:
            put(root, ".github/security-review.toml", EMPTY_RULES)
        if checker:
            put(root, "scripts/security_review_check.py", ALWAYS_CLEAN)
        if driver:
            put(root, "scripts/security_review_pr.py", ALWAYS_PASS_DRIVER)
    return change


@pytest.mark.parametrize("config, checker, driver, workflow", [
    (True, False, False, False), (False, True, False, False), (False, False, True, False),
    (False, False, False, True), (True, True, True, True)])
def test_a_pr_weakening_the_rules_or_the_checker_gets_the_base_verdict(
        config, checker, driver, workflow, tmp_path):
    base_files = {".github/workflows/security-review.yml": WORKFLOW.read_text(encoding="utf-8")}
    _origin, base, head = make_origin(tmp_path, base_files,
                                      _weaken(config, checker, driver, workflow))
    code, out, summary = run_driver(base, head, tmp_path)
    fired = rules_in(summary)
    if config:
        assert "A6" in fired, summary
    if checker or driver:
        assert "A1" in fired, summary
    if workflow:
        assert "A3" in fired, summary
    assert "Joshua merges this PR" in summary  # condition 8: every case fires A1, A3 or A6
    assert f"head checked: `{head}`" in summary
    assert code == w.EXIT_PASS, out  # rules fired is reported, not failed (the decision)
    assert "::warning title=Security review needed::" in out


def test_the_head_copies_would_have_passed_it(tmp_path):
    """The control for the test above: the head's own checker and rules see nothing, so a
    workflow that used them would pass the PR. The base's copies are what make A1 and A6
    fire."""
    _origin, base, head = make_origin(tmp_path, {}, _weaken(True, True, False))
    extracted = tmp_path / "from-head"
    for rel in ("scripts/security_review_check.py", ".github/security-review.toml"):
        put(extracted, rel, git(base, "show", f"{head}:{rel}"))
    git(base, "fetch", "-q", "origin", f"refs/pull/{PR}/head")
    done = subprocess.run(
        [sys.executable, str(extracted / "scripts/security_review_check.py"), "--repo",
         str(base), "--base", "HEAD", "--head", head, "--config",
         str(extracted / ".github/security-review.toml"), "--json-out",
         str(tmp_path / "r.json")], capture_output=True, check=False)
    assert done.returncode == 0
    assert json.loads((tmp_path / "r.json").read_text())["rules_fired"] == []


def test_the_driver_runs_the_checker_and_rules_beside_itself():
    assert w.CHECKER == REPO / "scripts" / "security_review_check.py"
    assert w.CONFIG == REPO / ".github" / "security-review.toml"


# ---------------------------------------------------------------------------------------
# No head code runs
# ---------------------------------------------------------------------------------------

def test_no_file_from_the_pr_head_is_executed_or_imported(tmp_path):
    marker = tmp_path / "head-code-ran"
    payload = f"open({str(marker)!r}, 'a').write('ran\\n')\n"

    def change(root: Path) -> None:
        for rel in ("scripts/security_review_check.py", "scripts/security_review_pr.py",
                    "scripts/sitecustomize.py", "sitecustomize.py", "conftest.py",
                    "scripts/json.py", "scripts/tomllib.py"):
            put(root, rel, payload)
        put(root, ".gitattributes", "* diff=evil\n")
        put(root, ".gitmodules", '[submodule "x"]\n\tpath = x\n\turl = ../nowhere\n')

    _origin, base, head = make_origin(tmp_path, {}, change)
    # Make the head's `diff=evil` attribute live: if git ever ran a diff driver or a textconv
    # on the PR's files, these would write the marker. The checker passes --no-ext-diff and
    # --no-textconv, and the working tree is the base's, so neither may run.
    writer = f"{sys.executable} -c \"open({str(marker)!r}, 'a').write('driver ran')\""
    git(base, "config", "diff.evil.command", writer)
    git(base, "config", "diff.evil.textconv", writer)
    put(base, ".gitattributes", "* diff=evil\n")  # as if the base checkout carried it too
    code, out, summary = run_driver(base, head, tmp_path)
    assert not marker.exists(), marker.read_text()
    assert code == w.EXIT_PASS and "A1" in rules_in(summary), out
    # The base checkout's working tree is still the base: nothing of the head was written.
    assert not (base / "sitecustomize.py").exists()
    assert git(base, "status", "--porcelain") == "?? .gitattributes\n"  # the one put above


def test_the_checker_gets_no_fetch_credential(monkeypatch, tmp_path):
    seen = {}

    def fake_run(command, **kwargs):
        seen["env"] = kwargs.get("env")
        Path(command[command.index("--json-out") + 1]).write_text("{}")
        return subprocess.CompletedProcess(command, 11, b"", b"")

    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "AUTHORIZATION: basic placeholder")
    monkeypatch.setattr(w.subprocess, "run", fake_run)
    w.run_checker(tmp_path, "a" * 40, "b" * 40, tmp_path / "r.json")
    assert not any(key.startswith("GIT_CONFIG_") for key in seen["env"])


# ---------------------------------------------------------------------------------------
# Mentions in posted text are not live
# ---------------------------------------------------------------------------------------

def test_a_match_with_codex_and_a_user_mention_is_not_live_end_to_end(tmp_path):
    name = "tests/@codex review @octocat.py"

    def change(root: Path) -> None:
        (root / name).unlink()

    _origin, base, head = make_origin(tmp_path, {name: "def test_x():\n    pass\n"}, change)
    code, out, summary = run_driver(base, head, tmp_path)
    assert code == w.EXIT_PASS, out
    assert "B10-deleted" in rules_in(summary), summary
    for text in (summary, out):
        assert "codex review" in text and "octocat" in text  # the text is there ...
        assert not MENTION.search(text), text                 # ... but no mention is live
    assert f"@{w.ZWJ}codex" in summary and f"@{w.ZWJ}octocat" in summary


def test_the_driver_writes_utf8_whatever_the_locale(tmp_path):
    """Neutralised mentions hold a zero-width joiner. On Windows a pipe defaults to cp1252,
    which cannot encode it, and the driver crashed with exit 1 (pytest-windows, PR #52).
    Forcing an ASCII stdout reproduces that on any platform."""
    name = "tests/@codex review.py"

    def change(root: Path) -> None:
        (root / name).unlink()

    _origin, base, head = make_origin(tmp_path, {name: "def test_x():\n    pass\n"}, change)
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONUTF8", "PYTHONIOENCODING")}
    env["PYTHONIOENCODING"] = "ascii"
    code, out, _summary = run_driver(base, head, tmp_path, env=env)
    assert code == w.EXIT_PASS, out
    assert f"@{w.ZWJ}codex" in out


def test_neutralise_mentions_leaves_no_at_before_a_name():
    text = "@codex review, cc @octocat and @org/team; mail a@b.c"
    out = w.neutralise_mentions(text)
    assert not MENTION.search(out)
    assert out.replace(w.ZWJ, "") == text


def test_a_fence_cannot_be_closed_by_the_text_inside_it():
    text = "a ``` b\n````\n@codex review\n"
    block = w.fenced(text)
    fence = block.split("text\n", 1)[0]
    assert len(fence) == 5 and block.rstrip("\n").endswith(fence)
    assert block.count(fence) == 2
    assert not MENTION.search(block)


def test_annotations_cannot_carry_a_mention_or_a_second_command():
    line = w.annotation("error", "t: x, y", "@codex review\n::error::injected %0A")
    # One line, so the injected "::error::" is data inside it, not a command of its own.
    assert "\n" not in line and "\r" not in line
    assert line.startswith("::error title=t%3A x%2C y::@")
    assert not MENTION.search(line)
    assert "%0A::error::injected %250A" in line


def test_log_output_from_the_diff_cannot_issue_workflow_commands(capsys):
    w._print_untrusted("::set-env name=X::1\n@codex review\n")
    out = capsys.readouterr().out.splitlines()
    token = out[0].removeprefix("::stop-commands::")
    assert re.fullmatch(r"[0-9a-f]{32}", token)
    assert out[-1] == f"::{token}::"
    assert not MENTION.search("\n".join(out))


# ---------------------------------------------------------------------------------------
# --base/--head, and the head must be the PR's current head
# ---------------------------------------------------------------------------------------

def _plain_pr(tmp_path: Path) -> tuple:
    return make_origin(tmp_path, {}, lambda root: put(root, "docs/x.md", "x\n"))


def test_a_clean_pr_passes_with_no_rule_fired(tmp_path):
    _origin, base, head = _plain_pr(tmp_path)
    code, out, summary = run_driver(base, head, tmp_path)
    assert code == w.EXIT_PASS and "No mechanical rule fired" in summary, (out, summary)
    assert "::warning" not in out and "::error" not in out


def test_a_pr_to_a_non_default_branch_uses_that_base_but_main_s_rules(tmp_path):
    """Codex's case on e214ae7, with Gemini's correction. The target branch `release` added a
    test and the PR deletes it, so the diff base must be release's commit: B10 fires. But
    `release` is unprotected, and someone also emptied its rules and replaced its checker
    and driver with code that writes a marker. The trusted checkout stays on main, so none
    of that runs and main's rules judge the PR."""
    marker = tmp_path / "target-branch-code-ran"
    payload = f"open({str(marker)!r}, 'a').write('ran\\n')\n"
    origin = tmp_path / "origin"
    origin.mkdir()
    git(origin, "init", "-q", "-b", "main")
    for rel in TRUSTED_FILES:
        put(origin, rel, (REPO / rel).read_text(encoding="utf-8"))
    git(origin, "add", "-A")
    git(origin, "commit", "-q", "-m", "base")
    git(origin, "checkout", "-q", "-b", "release")
    put(origin, "tests/test_release.py", "def test_r():\n    pass\n")
    put(origin, ".github/security-review.toml", EMPTY_RULES)
    put(origin, "scripts/security_review_check.py", payload)
    put(origin, "scripts/security_review_pr.py", payload)
    git(origin, "add", "-A")
    git(origin, "commit", "-q", "-m", "unreviewed push to release")
    target = git(origin, "rev-parse", "HEAD").strip()
    git(origin, "checkout", "-q", "-b", "topic")
    git(origin, "rm", "-q", "tests/test_release.py")
    git(origin, "commit", "-q", "-m", "pr deletes it")
    head = git(origin, "rev-parse", "HEAD").strip()
    git(origin, "update-ref", f"refs/pull/{PR}/head", head)
    git(origin, "checkout", "-q", "main")
    base = tmp_path / "base"
    git(tmp_path, "clone", "-q", "--no-local", "--branch", "main", str(origin), str(base))
    trusted = git(base, "rev-parse", "HEAD").strip()
    code, out, summary = run_driver(base, head, tmp_path, base_sha=target)
    assert not marker.exists()
    assert code == w.EXIT_PASS, out
    fired = rules_in(summary)
    assert {"B10-removed", "B10-deleted"} <= set(fired), summary
    assert "A1" not in fired and "A6" not in fired  # the PR itself changed neither
    assert f"diff base: `{target}`" in summary
    assert f"default branch's copies at `{trusted}`" in summary
    assert git(base, "rev-parse", "HEAD").strip() == trusted  # never checked out


def test_a_base_sha_the_remote_does_not_have_fails(tmp_path):
    _origin, base, head = _plain_pr(tmp_path)
    code, out, summary = run_driver(base, head, tmp_path, base_sha="f" * 40)
    assert code == w.EXIT_FAIL and "git fetch failed" in summary, summary


def test_an_event_head_that_is_not_the_pr_head_fails(tmp_path):
    _origin, base, head = _plain_pr(tmp_path)
    stale = git(base, "rev-parse", "HEAD").strip()
    code, out, summary = run_driver(base, stale, tmp_path)
    assert code == w.EXIT_FAIL and "the PR head moved" in summary, summary
    assert "::error title=Security-review check failed::" in out


def test_a_fetched_head_other_than_the_event_head_fails_before_the_checker_runs(
        tmp_path, monkeypatch):
    _origin, base, head = _plain_pr(tmp_path)
    monkeypatch.setattr(w, "fetch_head", lambda *a: "e" * 40)
    monkeypatch.setattr(w, "current_head", lambda *a: head)

    def must_not_run(*a):
        raise AssertionError("the checker ran on a head the event did not name")

    monkeypatch.setattr(w, "run_checker", must_not_run)
    with pytest.raises(w.RunError, match="the event named"):
        w.check_pr(base, "origin", PR, head, git(base, "rev-parse", "HEAD").strip())


def test_a_push_during_the_check_fails(tmp_path, monkeypatch):
    _origin, base, head = _plain_pr(tmp_path)
    monkeypatch.setattr(w, "current_head", lambda *a: "c" * 40)
    with pytest.raises(w.RunError, match="moved during the check"):
        w.check_pr(base, "origin", PR, head, git(base, "rev-parse", "HEAD").strip())


def test_the_head_is_read_again_after_the_checker_runs(tmp_path, monkeypatch):
    origin, base, head = _plain_pr(tmp_path)
    real = w.run_checker

    def push_while_checking(*args):
        result = real(*args)
        git(origin, "update-ref", f"refs/pull/{PR}/head", "main")
        return result

    monkeypatch.setattr(w, "run_checker", push_while_checking)
    with pytest.raises(w.RunError, match="moved during the check"):
        w.check_pr(base, "origin", PR, head, git(base, "rev-parse", "HEAD").strip())


def test_the_checker_is_called_with_base_and_head_not_a_diff(tmp_path, monkeypatch):
    seen = {}

    def fake_run(command, **kwargs):
        seen["command"] = command
        Path(command[command.index("--json-out") + 1]).write_text("{}")
        return subprocess.CompletedProcess(command, 11, b"", b"")

    monkeypatch.setattr(w.subprocess, "run", fake_run)
    w.run_checker(tmp_path, "a" * 40, "b" * 40, tmp_path / "r.json")
    command = seen["command"]
    assert "--diff" not in command
    assert command[command.index("--base") + 1] == "a" * 40
    assert command[command.index("--head") + 1] == "b" * 40
    assert command[command.index("--config") + 1] == str(w.CONFIG)
    assert command[2] == str(w.CHECKER)


def valid_report(code: int, **changes) -> dict:
    """A schema-1 report for `code`; `source` is filled in by the fake checker."""
    body = {"schema": 1, "result": w.RESULT_BY_EXIT.get(code, "could_not_run"),
            "exit_code": code, "rules_fired": ["A1"] if code != 0 else [],
            "path_hits": [], "content_hits": [], "errors": []}
    body.update(changes)
    return body


def _fake_checker(monkeypatch, code: int, report: dict | None):
    def fake(repo, base, head, json_out):
        if report is not None:
            body = dict(report)
            body.setdefault("source", {"base": base, "head": head})
            json_out.write_text(json.dumps(body))
        return code, "security-review check: stub\n"
    monkeypatch.setattr(w, "run_checker", fake)


def test_a_report_naming_another_head_fails(tmp_path, monkeypatch):
    _origin, base, head = _plain_pr(tmp_path)
    _fake_checker(monkeypatch, 0, valid_report(0, source={"head": "d" * 40}))
    with pytest.raises(w.RunError, match="different base or head"):
        w.check_pr(base, "origin", PR, head, git(base, "rev-parse", "HEAD").strip())


def test_a_report_disagreeing_with_the_exit_code_fails(tmp_path, monkeypatch):
    _origin, base, head = _plain_pr(tmp_path)
    _fake_checker(monkeypatch, 0, valid_report(0, exit_code=10))
    with pytest.raises(w.RunError, match="report says"):
        w.check_pr(base, "origin", PR, head, git(base, "rev-parse", "HEAD").strip())


@pytest.mark.parametrize("code, changes, message", [
    (0, {"schema": 2}, "unknown schema"),
    (0, {"result": "rules_fired"}, "result disagrees"),
    (10, {"result": "no_rule_fired"}, "result disagrees"),
    (0, {"rules_fired": ["A1"]}, "rules_fired disagrees"),
    (10, {"rules_fired": []}, "rules_fired disagrees"),
    (10, {"rules_fired": "A1"}, "no valid rules_fired"),
    (10, {"rules_fired": [""]}, "no valid rules_fired"),
    (10, {"path_hits": None}, "no valid path_hits"),
    (0, {"errors": "x"}, "no valid errors"),
    (10, {"source": {}}, "different base or head"),
    (10, {"source": None}, "different base or head"),
])
def test_an_invalid_report_fails(code, changes, message, tmp_path, monkeypatch):
    """Joshua, 2026-11-22: a missing, invalid or stale report fails the check."""
    _origin, base, head = _plain_pr(tmp_path)
    _fake_checker(monkeypatch, code, valid_report(code, **changes))
    with pytest.raises(w.RunError, match=message):
        w.check_pr(base, "origin", PR, head, git(base, "rev-parse", "HEAD").strip())
    summary = tmp_path / "s.md"
    assert w.main(["--repo", str(base), "--pr", str(PR), "--expected-head", head,
                   "--base-sha", git(base, "rev-parse", "HEAD").strip(),
                   "--summary", str(summary)]) == w.EXIT_FAIL


def test_a_report_that_is_not_an_object_fails(tmp_path, monkeypatch):
    _origin, base, head = _plain_pr(tmp_path)

    def fake(repo, base, head, json_out):
        json_out.write_text("[1, 2]")
        return 0, ""
    monkeypatch.setattr(w, "run_checker", fake)
    with pytest.raises(w.RunError, match="not a JSON object"):
        w.check_pr(base, "origin", PR, head, git(base, "rev-parse", "HEAD").strip())


def test_a_missing_report_fails(tmp_path, monkeypatch):
    _origin, base, head = _plain_pr(tmp_path)
    _fake_checker(monkeypatch, 0, None)
    with pytest.raises(w.RunError, match="without a readable report"):
        w.check_pr(base, "origin", PR, head, git(base, "rev-parse", "HEAD").strip())


@pytest.mark.parametrize("code, conclusion", [
    (0, w.EXIT_PASS), (10, w.EXIT_PASS), (11, w.EXIT_FAIL), (1, w.EXIT_FAIL),
    (2, w.EXIT_FAIL), (-9, w.EXIT_FAIL), (137, w.EXIT_FAIL)])
def test_the_conclusion_for_each_checker_exit(code, conclusion, tmp_path, monkeypatch):
    _origin, base, head = _plain_pr(tmp_path)
    _fake_checker(monkeypatch, code, valid_report(code))
    summary = tmp_path / "s.md"
    assert w.main(["--repo", str(base), "--pr", str(PR), "--expected-head", head,
                   "--base-sha", git(base, "rev-parse", "HEAD").strip(),
                   "--summary", str(summary)]) == conclusion


@pytest.mark.parametrize("args", [
    ["--pr", "7; rm", "--expected-head", "a" * 40],
    ["--pr", "0", "--expected-head", "a" * 40],
    ["--pr", "7", "--expected-head", "HEAD"],
    ["--pr", "7", "--expected-head", "a" * 40, "--remote", "--upload-pack=x"],
    ["--pr", "7"],
    ["--pr", "7", "--expected-head", "a" * 40],
    ["--pr", "7", "--expected-head", "a" * 40, "--base-sha", "main"],
])
def test_bad_arguments_fail_closed(args, tmp_path, capsys):
    assert w.main([*args, "--summary", str(tmp_path / "s.md")]) == w.EXIT_FAIL
    assert "Failed" in (tmp_path / "s.md").read_text()


def test_a_fetch_failure_fails_closed(tmp_path):
    _origin, base, head = _plain_pr(tmp_path)
    code, out, summary = run_driver(base, head, tmp_path, "--remote", "nowhere")
    assert code == w.EXIT_FAIL and "git fetch failed" in summary


def test_an_unexpected_error_fails_closed(tmp_path, monkeypatch):
    def boom(*a):
        raise KeyError("secret-looking text")
    monkeypatch.setattr(w, "check_pr", boom)
    summary = tmp_path / "s.md"
    assert w.main(["--pr", "7", "--expected-head", "a" * 40, "--base-sha", "b" * 40,
                   "--summary", str(summary)]) == w.EXIT_FAIL
    text = summary.read_text()
    assert "internal error: KeyError" in text and "secret-looking" not in text


# ---------------------------------------------------------------------------------------
# The workflow file
# ---------------------------------------------------------------------------------------

TEXT = WORKFLOW.read_text(encoding="utf-8")
CODE = "\n".join(line for line in TEXT.splitlines() if not line.lstrip().startswith("#"))
RUN = re.search(r"^        run: \|\n((?:          .*\n|\n)+)", CODE + "\n", re.M).group(1)


def test_it_runs_on_pull_request_target_only():
    on = re.search(r"^on:\n((?:  .*\n)+)", CODE, re.M).group(1)
    assert on.splitlines()[0] == "  pull_request_target:", on
    assert not re.search(r"^  \w", on.split("\n", 1)[1], re.M), on  # no second trigger
    assert not re.search(r"^\s*pull_request\s*:", CODE, re.M)
    assert "workflow_run" not in CODE and "workflow_dispatch" not in CODE


def test_it_reruns_on_every_edit_including_a_retarget_and_never_skips():
    """Codex, review of 5801e24: retargeting a PR emits only `edited`, and the new base must
    be classified. No `if:` anywhere: a skipped run passes a required check, so filtering
    edits down to base changes would let a description edit turn a failed check green."""
    types = re.search(r"^    types: \[(.*)\]$", CODE, re.M).group(1).split(", ")
    assert types == ["opened", "synchronize", "reopened", "ready_for_review", "edited"]
    assert not re.search(r"^\s*if:", CODE, re.M)
    assert "continue-on-error" not in CODE


def test_the_check_is_named_security_review_classification():
    """Joshua, 2026-11-22: "check named security-review-classification". The ruleset will
    require it by this name, so a rename would silently drop the requirement."""
    jobs = re.search(r"^jobs:\n((?:  .*\n|\n)+)", CODE + "\n", re.M).group(1)
    assert re.findall(r"^  (\S+):$", jobs, re.M) == ["classification"]  # one job
    assert re.findall(r"^    name:\s*(\S+)$", jobs, re.M) == ["security-review-classification"]


def test_the_token_can_only_read():
    assert re.findall(r"^permissions:\n((?:  .*\n)+)", CODE, re.M) == [
        "  contents: read\n  pull-requests: read\n"]
    assert CODE.count("permissions:") == 1  # no job-level block widening it
    assert not re.search(r":\s*write\b", CODE)
    assert "secrets." not in CODE


def test_every_action_is_pinned_to_a_full_commit():
    uses = re.findall(r"^\s*(?:- )?uses:\s*(\S+)", CODE, re.M)
    assert [u.split("@")[0] for u in uses] == ["actions/checkout", "actions/setup-python"]
    for ref in uses:
        assert re.fullmatch(r"[\w.-]+/[\w.-]+@[0-9a-f]{40}", ref), ref


def test_the_only_checkout_is_the_default_branch_and_keeps_no_credential():
    """No `ref:`: on pull_request_target the checkout is the default branch, the only
    protected one. Checking out the PR's target (Codex's suggestion on e214ae7) would run
    an unprotected branch's code (Gemini). The target is passed as PR_BASE instead."""
    assert CODE.count("actions/checkout@") == 1
    checkout = re.search(r"actions/checkout@\S+.*\n        with:\n((?:          .*\n)+)",
                         CODE).group(1)
    assert "persist-credentials: false" in checkout
    assert not re.search(r"^\s*(ref|repository|path):", checkout, re.M), checkout
    assert "cache" not in CODE  # no cache restored from or saved for a PR


def test_the_target_base_reaches_the_driver_only_as_an_environment_variable():
    bases = re.findall(r"^.*github\.event\.pull_request\.base.*$", CODE, re.M)
    assert bases == ["          PR_BASE: ${{ github.event.pull_request.base.sha }}"]
    assert '--base-sha "$PR_BASE"' in RUN


def test_head_values_reach_the_job_only_as_environment_variables():
    # The only mention of the head is the event's head sha, passed in env and never
    # interpolated into the script, so it cannot inject shell.
    heads = re.findall(r"^.*github\.event\.pull_request\.head.*$", CODE, re.M)
    assert heads == ["          PR_HEAD: ${{ github.event.pull_request.head.sha }}"]
    assert "${{" not in RUN


def test_the_run_step_executes_only_the_base_driver():
    commands = [line.strip() for line in RUN.splitlines()
                if line.strip() and not line.strip().startswith("#")]
    assert commands[-2:] == ['python scripts/security_review_pr.py --pr "$PR_NUMBER" '
                             '--expected-head "$PR_HEAD" \\', '--base-sha "$PR_BASE"']
    assert (REPO / "scripts/security_review_pr.py").is_file()
    for forbidden in ("checkout", "switch", "worktree", "reset", "merge", "pull", "apply",
                      " am ", "submodule", "restore", "pip", "install", "source ", "eval",
                      "bash ", "sh ", "./"):
        assert forbidden not in RUN, forbidden
    pythons = [c for c in commands if re.search(r"\bpython", c)]
    assert len(pythons) == 1


def test_the_checker_and_driver_exist_where_the_workflow_expects():
    assert shutil.which("git")
    for rel in TRUSTED_FILES:
        assert (REPO / rel).is_file(), rel
