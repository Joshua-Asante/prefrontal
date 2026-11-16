from __future__ import annotations


import copy


import datetime as dt


import hashlib


import json


import subprocess


import pytest


from scripts import check_order as co


D = dt.date.fromisoformat


REG_BYTES = b"H: one falsifiable sentence\n"


REG_SHA = hashlib.sha256(REG_BYTES).hexdigest()


def state(**kw):
    s = copy.deepcopy(co.EMPTY_STATE)
    s.update(kw)
    return s


def reg(started=None, sha=REG_SHA, rid="R1", path="research/R1.md"):
    return {"id": rid, "path": path, "sha256": sha, "started": started}


Q = {"start": "2026-12-01", "until": "2026-12-15"}


def _git(repo, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
                   cwd=repo, check=True, capture_output=True)


def _repo(tmp_path, monkeypatch, registrations, quarantine=None):
    repo = tmp_path
    _git(repo, "init", "-q", "-b", "main")
    (repo / "docs/framework").mkdir(parents=True)
    (repo / "research").mkdir()
    (repo / "research/R1.md").write_bytes(REG_BYTES)
    (repo / co.STATE_PATH).write_text(json.dumps(state(registrations=registrations, quarantine=quarantine), indent=2))
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "base")
    _git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    _git(repo, "checkout", "-qb", "pr")
    monkeypatch.setattr(co, "REPO_ROOT", repo)
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
    monkeypatch.setenv("GITHUB_BASE_REF", "main")
    monkeypatch.setenv("ORDER_TODAY", "2026-12-05")
    return repo


def _write_state(repo, **kw):
    (repo / co.STATE_PATH).write_text(json.dumps(state(**kw), indent=2))


def test_pr_head_freeze_binds_a_merge_with_rewritten_main(tmp_path, monkeypatch):
    repo = _repo(tmp_path, monkeypatch, [reg()])
    _write_state(repo, registrations=[reg(started="2026-12-05")])
    _git(repo, "commit", "-qam", "start R1")
    _git(repo, "checkout", "-q", "main")
    new = b"H: moved the threshold\n"
    (repo / "research/R1.md").write_bytes(new)
    _write_state(repo, registrations=[reg(sha=hashlib.sha256(new).hexdigest())])
    _git(repo, "commit", "-qam", "rewrite unstarted R1 on main")
    _git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    head_sha = subprocess.run(["git", "rev-parse", "pr"], cwd=repo, capture_output=True, text=True).stdout.strip()
    event = tmp_path / "event.json"
    event.write_text(json.dumps({"pull_request": {"head": {"sha": head_sha}}}))
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(event))
    _git(repo, "checkout", "-q", "--detach", "main")
    subprocess.run(["git", "merge", "--no-ff", "--no-commit", head_sha], cwd=repo, capture_output=True)
    # The merge Codex described: the PR's start date with main's rewritten document and hash.
    _write_state(repo, registrations=[reg(started="2026-12-05", sha=hashlib.sha256(new).hexdigest())])
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "Merge pr into main")
    assert co.run_gate() == 1
