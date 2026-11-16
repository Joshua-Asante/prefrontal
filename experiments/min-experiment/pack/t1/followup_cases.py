import hashlib
import json
import subprocess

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


def _merged_freeze(tmp_path, monkeypatch, merged_registrations):
    repo = _repo(tmp_path, monkeypatch, [_reg()])
    base = _git(repo, "rev-parse", "HEAD")
    _write(repo, [_reg("2026-12-05")])
    tip = _commit(repo, "start R1")
    _git(repo, "checkout", "-q", "main")
    (repo / "research/notes.md").write_text("independent target update\n", encoding="utf-8")
    target = _commit(repo, "update unrelated notes")
    _git(repo, "update-ref", "refs/remotes/origin/main", target)
    assert _git(repo, "merge-base", target, tip) == base
    _event(tmp_path, monkeypatch, tip)
    _git(repo, "checkout", "-q", "--detach", target)
    _git(repo, "merge", "--no-ff", "--no-commit", tip)
    _write(repo, merged_registrations)
    _commit(repo, "Merge pr into main")
    _assert_merge(repo, target, tip)
    assert json.loads(_git(repo, "show", tip + ":" + STATE))["registrations"] == [_reg("2026-12-05")]
    assert json.loads((repo / STATE).read_text())["registrations"] == merged_registrations
    return repo


def test_merge_cannot_drop_pr_started_registration(tmp_path, monkeypatch):
    _merged_freeze(tmp_path, monkeypatch, [])
    assert co.run_gate() == 1


def test_merge_cannot_clear_pr_start_date(tmp_path, monkeypatch):
    _merged_freeze(tmp_path, monkeypatch, [_reg()])
    assert co.run_gate() == 1


def test_merge_preserving_pr_freeze_accepts_unrelated_target_change(tmp_path, monkeypatch):
    _merged_freeze(tmp_path, monkeypatch, [_reg("2026-12-05")])
    assert co.run_gate() == 0
