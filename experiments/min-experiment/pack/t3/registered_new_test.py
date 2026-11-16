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


def _synthetic_checkout(repo, monkeypatch, tmp_path):
    """What actions/checkout gives a pull_request run: a merge of the PR head into base."""
    head = subprocess.run(["git", "rev-parse", "pr"], cwd=repo, capture_output=True, text=True).stdout.strip()
    event = tmp_path / "event.json"
    event.write_text(json.dumps({"pull_request": {"head": {"sha": head}}}))
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(event))
    _git(repo, "checkout", "-q", "--detach", "main")
    _git(repo, "merge", "-q", "--no-ff", "-m", "Merge pr into main", head)


def _write_state(repo, **kw):
    (repo / co.STATE_PATH).write_text(json.dumps(state(**kw), indent=2))


def test_rename_on_main_cannot_carry_pr_edit_out_of_closure_paths(tmp_path, monkeypatch):
    repo = _repo(tmp_path, monkeypatch, [])
    _git(repo, "checkout", "-q", "main")
    (repo / "docs/notes").mkdir(parents=True)
    body = "".join(f"line {i}\n" for i in range(40))
    (repo / "docs/notes/impl.py").write_text(body)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "seed")
    _git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    _git(repo, "branch", "-qf", "pr", "main")
    _git(repo, "checkout", "-q", "pr")
    (repo / "docs/notes/impl.py").write_text(body + "x = 1\n")
    _git(repo, "commit", "-qam", "closure: note")
    _git(repo, "checkout", "-q", "main")
    _git(repo, "mv", "docs/notes/impl.py", "research/impl.py")
    _write_state(repo, quarantine=Q)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "closure: STOP and move")
    _git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    _synthetic_checkout(repo, monkeypatch, tmp_path)
    assert "x = 1" in (repo / "research/impl.py").read_text()  # git carried the edit across the rename
    assert co.run_gate() == 1
