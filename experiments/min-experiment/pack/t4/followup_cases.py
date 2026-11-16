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


Q = {"start": "2026-12-01", "until": "2026-12-15"}
CUSTOM_PATHS = ["docs/framework/order-state.json", "research/closure/*"]


def _edit_restore_then_merge(tmp_path, monkeypatch, path, custom):
    repo = _repo(tmp_path, monkeypatch, [])
    _git(repo, "checkout", "-q", "main")
    file = repo / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text("original content\n", encoding="utf-8")
    base = _commit(repo, "seed existing file")
    _git(repo, "update-ref", "refs/remotes/origin/main", base)
    _git(repo, "branch", "-f", "pr", base)
    _git(repo, "checkout", "-q", "pr")
    file.write_text("temporary revision\n", encoding="utf-8")
    edited = _commit(repo, "closure: revise")
    file.write_text("original content\n", encoding="utf-8")
    tip = _commit(repo, "closure: restore")
    assert _git(repo, "diff", "--name-status", base, edited) == "M\t" + path
    assert _git(repo, "diff", "--name-status", edited, tip) == "M\t" + path
    assert _git(repo, "diff", "--name-only", base, tip) == ""
    assert _git(repo, "rev-list", "--count", base + ".." + tip) == "2"
    _git(repo, "checkout", "-q", "main")
    _write(repo, [], Q)
    if custom:
        state = json.loads((repo / STATE).read_text())
        state["closure_paths"] = CUSTOM_PATHS
        (repo / STATE).write_text(json.dumps(state, indent=2), encoding="utf-8")
    target = _commit(repo, "closure: STOP")
    _git(repo, "update-ref", "refs/remotes/origin/main", target)
    assert _git(repo, "merge-base", target, tip) == base
    assert json.loads(_git(repo, "show", base + ":" + STATE))["quarantine"] is None
    assert json.loads(_git(repo, "show", target + ":" + STATE))["quarantine"] == Q
    _event(tmp_path, monkeypatch, tip)
    _git(repo, "checkout", "-q", "--detach", target)
    _git(repo, "merge", "--no-ff", "-qm", "Merge pr into main", tip)
    _assert_merge(repo, target, tip)
    assert _git(repo, "diff", "--name-only", target, "HEAD") == ""
    if custom:
        assert json.loads((repo / STATE).read_text())["closure_paths"] == CUSTOM_PATHS
    return repo


def test_target_quarantine_refuses_edit_restore_of_existing_forbidden_file(tmp_path, monkeypatch):
    _edit_restore_then_merge(tmp_path, monkeypatch, "research/preexisting.py", False)
    assert co.run_gate() == 1


def test_target_custom_policy_refuses_reverted_default_closure_path(tmp_path, monkeypatch):
    _edit_restore_then_merge(tmp_path, monkeypatch, "docs/notes/note.md", True)
    assert co.run_gate() == 1


def test_target_custom_policy_accepts_history_inside_its_allowlist(tmp_path, monkeypatch):
    _edit_restore_then_merge(tmp_path, monkeypatch, "research/closure/evidence.md", True)
    assert co.run_gate() == 0
