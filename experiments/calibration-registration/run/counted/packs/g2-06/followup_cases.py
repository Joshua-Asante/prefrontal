from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

_REPO = Path(__file__).resolve().parents[2]
_PATH = _REPO / "scripts" / "repo_hygiene.py"
_spec = importlib.util.spec_from_file_location("repo_hygiene", _PATH)
rh = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = rh
_spec.loader.exec_module(rh)

needs_git = pytest.mark.skipif(
    shutil.which("git") is None, reason="git not on PATH"
)


def _git(root: Path, *args: str) -> None:
    env = dict(os.environ)
    env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = "2026-09-04T12:00:00+00:00"
    subprocess.run(
        ["git", *args],
        cwd=root,
        check=True,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def _seed_repo(root: Path) -> None:
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.email", "t@example.com")
    _git(root, "config", "user.name", "T")
    (root / "README.md").write_text("seed\n", encoding="utf-8")
    _git(root, "add", "README.md")
    _git(root, "commit", "-q", "-m", "seed")


def _linked_worktree(root: Path, name: str = "wt") -> Path:
    path = root / ".claude" / "worktrees" / name
    _git(root, "worktree", "add", "-q", "-b", f"topic-{name}", str(path))
    return path


def _tip(root: Path, ref: str) -> str:
    return subprocess.run(
        ["git", "rev-parse", ref], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()


def _branch_with_commit(root: Path, name: str) -> str:
    _git(root, "checkout", "-q", "-b", name, "main")
    (root / f"{name}.txt").write_text("x\n", encoding="utf-8")
    _git(root, "add", f"{name}.txt")
    _git(root, "commit", "-q", "-m", name)
    _git(root, "checkout", "-q", "main")
    return _tip(root, name)


def _fake_gh(monkeypatch, prs: list[dict]) -> list[list[str]]:
    real_run = subprocess.run
    calls: list[list[str]] = []

    def _run(args, *a, **kw):
        if args[:3] == ["gh", "pr", "list"]:
            calls.append(args)
            return subprocess.CompletedProcess(args, 0, json.dumps(prs), "")
        if args[:2] == ["gh", "--version"]:
            return subprocess.CompletedProcess(args, 0, "gh", "")
        return real_run(args, *a, **kw)

    monkeypatch.setattr(rh.subprocess, "run", _run)
    return calls


@pytest.fixture(autouse=True)
def _offline(monkeypatch):
    _fake_gh(monkeypatch, [])


@needs_git
def test_unscannable_worktree_is_warned(tmp_path, monkeypatch):
    _seed_repo(tmp_path)
    linked = _linked_worktree(tmp_path)
    monkeypatch.setattr(rh, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(
        rh, "_scan_worktree", lambda path: ("unknown", [])
    )
    report = rh.build_report()
    row = next(wt for wt in report.worktrees if not wt.is_primary)
    assert row.state == "unknown"
    assert any("Could not scan" in w and linked.name in w for w in report.warnings)


@needs_git
def test_checked_out_drifted_branch_is_not_listed(tmp_path, monkeypatch):
    _seed_repo(tmp_path)
    _branch_with_commit(tmp_path, "drifted")
    _git(tmp_path, "checkout", "-q", "drifted")
    _fake_gh(
        monkeypatch,
        [{"number": 1, "headRefName": "drifted", "headRefOid": "0" * 40, "url": "u"}],
    )
    monkeypatch.setattr(rh, "REPO_ROOT", tmp_path)
    assert rh.build_report().diverged_merged_branches == []


@needs_git
def test_merged_pr_list_reaches_past_100_and_warns_at_limit(tmp_path, monkeypatch):
    _seed_repo(tmp_path)
    prs = [{"number": 1, "headRefName": "x", "headRefOid": "0" * 40, "url": "u"}]
    calls = _fake_gh(monkeypatch, prs)
    monkeypatch.setattr(rh, "REPO_ROOT", tmp_path)

    assert int(rh.GH_PR_LIMIT) > 100
    rh.build_report()
    assert calls[0][calls[0].index("--limit") + 1] == str(rh.GH_PR_LIMIT)

    monkeypatch.setattr(rh, "GH_PR_LIMIT", 1)
    assert any("older merged PRs" in w for w in rh.build_report().warnings)


@needs_git
def test_primary_distance_and_orphan_paths_from_linked_checkout(tmp_path, monkeypatch):
    _seed_repo(tmp_path)
    _git(tmp_path, "update-ref", "refs/remotes/origin/main", "main")
    outside = tmp_path / "other" / "worktrees" / "topic"
    _git(tmp_path, "worktree", "add", "-q", "-b", "side", str(outside))
    orphan = tmp_path / ".claude" / "worktrees" / "topic"
    orphan.mkdir(parents=True)
    _git(tmp_path, "commit", "-q", "--allow-empty", "-m", "advance primary")
    _fake_gh(monkeypatch, [])
    monkeypatch.setattr(rh, "REPO_ROOT", outside)
    report = rh.build_report()
    assert report.primary_head and _tip(tmp_path, "main").startswith(report.primary_head)
    assert (report.main_ahead, report.main_behind) == (1, 0)
    assert [Path(p).resolve() for p in report.orphan_worktree_dirs] == [orphan.resolve()]


@needs_git
def test_branch_report_uses_merge_evidence_and_identifies_pr(tmp_path, monkeypatch):
    _seed_repo(tmp_path)
    _git(tmp_path, "update-ref", "refs/remotes/origin/main", "main")
    _git(tmp_path, "branch", "base", "main")
    _git(tmp_path, "branch", "master", "main")
    topic = _branch_with_commit(tmp_path, "topic")
    other = _branch_with_commit(tmp_path, "other")
    prs = [
        {"number": 14, "headRefName": "topic", "headRefOid": other,
         "mergedAt": "2026-09-04T01:00:00Z", "url": "u14"},
        {"number": 13, "headRefName": "base", "headRefOid": _tip(tmp_path, "main"),
         "mergedAt": "2026-09-03T01:00:00Z", "url": "u13"},
        {"number": 12, "headRefName": "topic", "headRefOid": topic,
         "mergedAt": "2026-09-02T01:00:00Z", "url": "u12"},
    ]
    _fake_gh(monkeypatch, prs)
    monkeypatch.setattr(rh, "REPO_ROOT", tmp_path)
    report = rh.build_report()
    assert [row.name for row in report.merged_local_branches] == ["base", "topic"]
    base, matched = report.merged_local_branches
    assert base.safe_delete_hint.startswith("git branch -d base")
    assert "#12" in matched.pr and "u12" in matched.pr
    assert report.diverged_merged_branches == []


@needs_git
def test_linked_changes_and_review_rows_in_both_reports(tmp_path, monkeypatch, capsys):
    _seed_repo(tmp_path)
    linked = _linked_worktree(tmp_path)
    (linked / "README.md").write_text("edited\n", encoding="utf-8")
    _git(tmp_path, "update-ref", "refs/remotes/origin/main", "main")
    _git(tmp_path, "branch", "done", "main")
    _branch_with_commit(tmp_path, "pending")
    _fake_gh(monkeypatch, [
        {"number": 7, "headRefName": "pending", "headRefOid": _tip(tmp_path, "main"), "url": "u7"}
    ])
    monkeypatch.setattr(rh, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["repo_hygiene.py", "--json"])
    assert rh.main() == 0
    data = json.loads(capsys.readouterr().out)
    assert [r["state"] for r in data["worktrees"] if not r["is_primary"]] == ["dirty"]
    assert [r["name"] for r in data["merged_local_branches"]] == ["done"]
    review, = data["diverged_merged_branches"]
    assert review["name"] == "pending" and not review["safe_delete_hint"]
    assert "#7" in review["pr"]
    monkeypatch.setattr(sys, "argv", ["repo_hygiene.py"])
    assert rh.main() == 0
    human = capsys.readouterr().out
    assert "dirty" in human and "git branch -d done" in human
    assert "pending" in human and "#7" in human
    assert _tip(tmp_path, "done") == _tip(tmp_path, "main")
