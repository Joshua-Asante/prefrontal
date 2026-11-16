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


def test_symlinked_state_file_is_rejected(tmp_path, monkeypatch):
    repo = _repo(tmp_path, monkeypatch, [])
    # A target file name that is itself valid empty-state JSON would parse as the link's blob.
    name = json.dumps(co.EMPTY_STATE, separators=(",", ":"))
    real = repo / "docs/framework/real-state.json"
    real.write_text(json.dumps(state(registrations=[reg(started="2026-12-05")])))
    (repo / co.STATE_PATH).unlink()
    try:
        (repo / co.STATE_PATH).symlink_to(name)
    except OSError:
        pytest.skip("cannot create a symlink with that name here")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "link the state file")
    assert co.run_gate() == 1
    with pytest.raises(Exception):
        co._working_state()
