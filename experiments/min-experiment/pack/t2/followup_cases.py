import hashlib
import json
import subprocess

import pytest

from scripts import check_order as co

REG_BYTES = b"H: one falsifiable sentence\n"
REG_SHA = hashlib.sha256(REG_BYTES).hexdigest()
STATE = "docs/framework/order-state.json"


def _git(repo, *args):
    return subprocess.run(
        ["git", "-c", "user.name=pack fixture", "-c", "user.email=pack@example.invalid", *args],
        cwd=repo, check=True, capture_output=True, text=True,
    ).stdout.strip()


def _reg(started=None):
    return {"id": "R1", "path": "research/R1.md", "sha256": REG_SHA, "started": started}


def _write(repo, registrations, quarantine=None):
    state = {"version": 1, "mode": "witness", "step": "aim", "contract": None,
             "quarantine": quarantine, "registrations": registrations}
    (repo / STATE).write_text(json.dumps(state, indent=2), encoding="utf-8")


def _commit(repo, subject):
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", subject)
    return _git(repo, "rev-parse", "HEAD")


def _repo(tmp_path, monkeypatch, registrations, quarantine=None):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "config", "user.name", "pack fixture")
    _git(repo, "config", "user.email", "pack@example.invalid")
    (repo / "docs/framework").mkdir(parents=True)
    (repo / "research").mkdir()
    (repo / "research/R1.md").write_bytes(REG_BYTES)
    _write(repo, registrations, quarantine)
    _commit(repo, "base")
    _git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    _git(repo, "checkout", "-qb", "pr")
    monkeypatch.setattr(co, "REPO_ROOT", repo)
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
    monkeypatch.setenv("GITHUB_BASE_REF", "main")
    monkeypatch.setenv("ORDER_TODAY", "2026-12-05")
    monkeypatch.delenv("GITHUB_EVENT_PATH", raising=False)
    return repo


def _event(tmp_path, monkeypatch, tip):
    event = tmp_path / "event.json"
    event.write_text(json.dumps({"pull_request": {"head": {"sha": tip}}}), encoding="utf-8")
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(event))


def _assert_merge(repo, target, tip):
    assert _git(repo, "rev-list", "--parents", "-n", "1", "HEAD").split()[1:] == [target, tip]


def _empty_state():
    return {"version": 1, "mode": "witness", "step": "aim", "contract": None,
            "quarantine": None, "registrations": []}


def _link_with_json_target(repo):
    path = repo / STATE
    path.unlink()
    path.symlink_to(json.dumps(_empty_state(), separators=(",", ":")))
    assert path.is_symlink()
    assert not path.exists()


def test_working_reader_refuses_link_to_existing_valid_state(tmp_path, monkeypatch):
    repo = _repo(tmp_path, monkeypatch, [])
    real = repo / "docs/framework/real-state.json"
    real.write_text(json.dumps(_empty_state()), encoding="utf-8")
    path = repo / STATE
    path.unlink()
    path.symlink_to("real-state.json")
    assert path.is_symlink() and path.exists()
    assert json.loads(path.read_text()) == _empty_state()
    with pytest.raises(Exception):
        co._working_state()


def test_gate_refuses_intermediate_link_after_regular_state_restored(tmp_path, monkeypatch):
    repo = _repo(tmp_path, monkeypatch, [])
    base = _git(repo, "rev-parse", "HEAD")
    _link_with_json_target(repo)
    bad = _commit(repo, "link state temporarily")
    (repo / STATE).unlink()
    _write(repo, [])
    tip = _commit(repo, "restore regular state")
    assert _git(repo, "rev-list", "--count", base + ".." + tip) == "2"
    assert _git(repo, "ls-tree", bad, "--", STATE).startswith("120000 ")
    assert _git(repo, "ls-tree", tip, "--", STATE).startswith("100644 ")
    assert not (repo / STATE).is_symlink()
    assert co.run_gate() == 1


def test_gate_refuses_staged_link_despite_regular_working_copy(tmp_path, monkeypatch):
    repo = _repo(tmp_path, monkeypatch, [])
    monkeypatch.delenv("GITHUB_EVENT_NAME")
    _link_with_json_target(repo)
    _git(repo, "add", "--", STATE)
    (repo / STATE).unlink()
    _write(repo, [])
    assert _git(repo, "ls-files", "-s", "--", STATE).startswith("120000 ")
    assert _git(repo, "ls-tree", "HEAD", "--", STATE).startswith("100644 ")
    assert not (repo / STATE).is_symlink()
    assert json.loads((repo / STATE).read_text()) == _empty_state()
    assert co.run_gate() == 1
