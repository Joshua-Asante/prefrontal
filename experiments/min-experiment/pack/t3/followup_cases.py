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


def _seed_note(tmp_path, monkeypatch):
    repo = _repo(tmp_path, monkeypatch, [])
    _git(repo, "checkout", "-q", "main")
    (repo / "docs/notes").mkdir()
    (repo / "docs/notes/note.md").write_text("original note\n", encoding="utf-8")
    base = _commit(repo, "seed note")
    _git(repo, "update-ref", "refs/remotes/origin/main", base)
    _git(repo, "branch", "-f", "pr", base)
    _git(repo, "checkout", "-q", "pr")
    return repo, base


def test_target_rename_cannot_carry_pr_deletion_outside_closure(tmp_path, monkeypatch):
    repo, base = _seed_note(tmp_path, monkeypatch)
    _git(repo, "rm", "docs/notes/note.md")
    tip = _commit(repo, "closure: remove obsolete note")
    _git(repo, "checkout", "-q", "main")
    _git(repo, "mv", "docs/notes/note.md", "research/moved.md")
    _write(repo, [], Q)
    target = _commit(repo, "closure: STOP and relocate")
    _git(repo, "update-ref", "refs/remotes/origin/main", target)
    assert _git(repo, "merge-base", target, tip) == base
    _event(tmp_path, monkeypatch, tip)
    _git(repo, "checkout", "-q", "--detach", target)
    merge = subprocess.run(["git", "merge", "--no-ff", "--no-commit", tip],
                           cwd=repo, capture_output=True, text=True, check=False)
    assert merge.returncode == 1, (merge.stdout, merge.stderr)
    assert _git(repo, "rev-parse", "MERGE_HEAD") == tip
    assert _git(repo, "diff", "--name-only", "--diff-filter=U") == "research/moved.md"
    _git(repo, "rm", "research/moved.md")
    _commit(repo, "Merge pr into main")
    _assert_merge(repo, target, tip)
    assert _git(repo, "diff", "--no-renames", "--name-status", target, "HEAD") == "D\tresearch/moved.md"
    assert co.run_gate() == 1


def _merge_note(tmp_path, monkeypatch, extra_merge_file):
    repo, base = _seed_note(tmp_path, monkeypatch)
    (repo / "docs/notes/note.md").write_text("closure evidence\n", encoding="utf-8")
    tip = _commit(repo, "closure: record evidence")
    _git(repo, "checkout", "-q", "main")
    (repo / "research/main_only.py").write_text("x = 7\n", encoding="utf-8")
    _write(repo, [], Q)
    target = _commit(repo, "closure: STOP")
    _git(repo, "update-ref", "refs/remotes/origin/main", target)
    assert _git(repo, "merge-base", target, tip) == base
    _event(tmp_path, monkeypatch, tip)
    _git(repo, "checkout", "-q", "--detach", target)
    _git(repo, "merge", "--no-ff", "--no-commit", tip)
    if extra_merge_file:
        (repo / "research/merge_only.py").write_text("x = 9\n", encoding="utf-8")
    _commit(repo, "Merge pr into main")
    _assert_merge(repo, target, tip)
    assert _git(repo, "show", "HEAD:research/main_only.py") == "x = 7"
    return repo, target


def test_target_quarantine_refuses_nonclosure_file_added_in_merge(tmp_path, monkeypatch):
    repo, target = _merge_note(tmp_path, monkeypatch, True)
    assert _git(repo, "diff", "--no-renames", "--name-only", target, "HEAD").splitlines() == [
        "docs/notes/note.md", "research/merge_only.py"]
    assert co.run_gate() == 1


def test_target_quarantine_accepts_closure_edit_with_unchanged_target_work(tmp_path, monkeypatch):
    repo, target = _merge_note(tmp_path, monkeypatch, False)
    assert _git(repo, "diff", "--no-renames", "--name-only", target, "HEAD") == "docs/notes/note.md"
    assert co.run_gate() == 0
