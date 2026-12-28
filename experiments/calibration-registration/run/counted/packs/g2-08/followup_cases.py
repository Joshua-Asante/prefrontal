"""Tests for scripts/evidence_archive.py — the second copy of every pinned private file.

M-41 records three losses of private evidence whose only copy sat in a disposable
worktree or VM. These tests pin the archive's safety properties: `put` never
stages into anything but a first-passage-archive clone and verifies every copy;
`audit` tells pushed from unpushed from missing and never fails the run.
"""
from __future__ import annotations

import hashlib
import importlib.util
import io
import shlex
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE if (HERE / "scripts/evidence_archive.py").is_file() else HERE.parents[1]
_spec = importlib.util.spec_from_file_location("evidence_archive", REPO / "scripts" / "evidence_archive.py")
ea = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = ea
_spec.loader.exec_module(ea)

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="git not on PATH")


def git(cwd: Path, *args: str) -> None:
    env = dict(os.environ, GIT_AUTHOR_NAME="T", GIT_AUTHOR_EMAIL="t@example.com",
               GIT_COMMITTER_NAME="T", GIT_COMMITTER_EMAIL="t@example.com")
    subprocess.run(["git", *args], cwd=cwd, check=True, env=env,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


PRIVATE = b"private evidence bytes\n"
LOST = sha(b"bytes nobody kept\n")
CRLF = b"a,b\r\nc,d\r\n"


@pytest.fixture
def public(tmp_path):
    """A checkout pinning one present file (manifest) and one lost file (registry)."""
    root = tmp_path / "public"
    (root / "data").mkdir(parents=True)
    git(root, "init", "-q", "-b", "main")
    (root / "data" / "a.csv").write_bytes(PRIVATE)
    (root / "data" / "SHA256SUMS").write_text(f"# comment\n{sha(PRIVATE)} *a.csv\n", encoding="utf-8")
    registry = root / ea.REGISTRY
    registry.parent.mkdir(parents=True)
    registry.write_text(f"# header\n\n{LOST}  somewhere/receipt.json\n", encoding="utf-8")
    git(root, "add", "data/SHA256SUMS", str(ea.REGISTRY))
    git(root, "commit", "-q", "-m", "seed")
    return root


def make_clone(tmp_path: Path, name: str) -> Path:
    bare = tmp_path / "remote" / f"{name}.git"
    bare.mkdir(parents=True)
    git(bare, "init", "-q", "--bare", "-b", "main")
    clone = tmp_path / f"{name}-clone"
    git(tmp_path, "clone", "-q", str(bare), str(clone))
    (clone / "README.md").write_text("archive\n", encoding="utf-8")
    git(clone, "add", "README.md")
    git(clone, "commit", "-q", "-m", "seed")
    git(clone, "push", "-q", "-u", "origin", "main")
    return clone


def make_archive(tmp_path: Path, monkeypatch) -> Path:
    """A clone of a local bare remote, admitted as the archive the only supported
    way: by monkeypatching the module's accepted identities."""
    clone = make_clone(tmp_path, "first-passage-archive")
    local = ea.remote_identity(str(tmp_path / "remote" / "first-passage-archive.git"))
    monkeypatch.setattr(ea, "ARCHIVE_REMOTES", frozenset({ea.ARCHIVE_IDENTITY, local}))
    return clone


def run_audit(public, archive, **kw):
    out = io.StringIO()
    counts = ea.audit(public, archive, out=out, **kw)
    return counts, out.getvalue()


assert Path(ea.__file__).resolve() == (Path.cwd() / "scripts/evidence_archive.py").resolve()


APPROVED_URLS = [
    "https://github.com/Joshua-Asante/first-passage-archive.git",
    "https://github.com/joshua-asante/first-passage-archive",
    "https://github.com/Joshua-Asante/first-passage-archive/",
    "https://token-user@github.com/Joshua-Asante/first-passage-archive.git",
    "git@github.com:Joshua-Asante/first-passage-archive.git",
    "git@github.com:joshua-asante/first-passage-archive",
    "ssh://git@github.com/Joshua-Asante/first-passage-archive.git",
    "ssh://git@github.com:22/joshua-asante/first-passage-archive/",
]
FOREIGN_URLS = [
    "https://github.com/another-owner/first-passage-archive.git",
    "git@github.com:another-owner/first-passage-archive.git",
    "https://example.invalid/team/first-passage-archive.git",
    "https://example.invalid/joshua-asante/first-passage-archive.git",
    "git@example.invalid:Joshua-Asante/first-passage-archive.git",
    "http://github.com/Joshua-Asante/first-passage-archive.git",
    "file:///srv/github.com/joshua-asante/first-passage-archive.git",
    "/srv/git/first-passage-archive.git",
    "C:\\repos\\first-passage-archive.git",
    "https://github.com/Joshua-Asante/first-passage-archive/extra.git",
    "github.com/joshua-asante/first-passage-archive",
    "GitHub.com/Joshua-Asante/first-passage-archive.git/",
]


def clone_with_origin(tmp_path: Path, url: str) -> Path:
    """A same-named clone whose origin is then pointed at url (no override)."""
    clone = make_clone(tmp_path, "first-passage-archive")
    git(clone, "remote", "set-url", "origin", url)
    return clone


def test_relative_local_path_spelling_the_identity_is_refused(public, tmp_path):
    """A repository at ./github.com/joshua-asante/first-passage-archive is a local
    path to git, not the GitHub archive."""
    clone = make_clone(tmp_path, "first-passage-archive")
    bare = clone / "github.com" / "joshua-asante" / "first-passage-archive"
    bare.mkdir(parents=True)
    git(bare, "init", "-q", "--bare", "-b", "main")
    git(clone, "remote", "set-url", "origin", "github.com/joshua-asante/first-passage-archive")
    git(clone, "ls-remote", "origin")  # git resolves it as a reachable local repository
    assert not ea.is_archive_clone(clone)
    assert ea.put([public / "data" / "a.csv"], clone, public) == 2
    assert not (clone / "evidence").exists()
    counts, out = run_audit(public, clone)
    assert out.startswith("UNVERIFIED") and sum(counts.values()) == 0


def test_any_foreign_url_among_several_is_refused(tmp_path):
    clone = clone_with_origin(tmp_path, APPROVED_URLS[0])
    git(clone, "remote", "set-url", "--add", "origin", FOREIGN_URLS[0])
    assert not ea.is_archive_clone(clone)


def test_printed_commands_quote_paths_and_refs_as_data(public, tmp_path, monkeypatch):
    # Codex security review on #1160: a path or ref holding shell syntax must
    # come back from the shell as the same single argument, never run. The
    # names avoid characters Windows filenames forbid (git stores loose refs
    # as files), so the suite runs there too.
    base = tmp_path / "odd dir $(touch pwned); `id`"
    base.mkdir()
    archive = make_archive(base, monkeypatch)
    branch = "x$(touch${IFS}pwned);y&z"
    git(archive, "checkout", "-q", "-b", branch)
    git(archive, "push", "-q", "-u", "origin", branch)
    out = io.StringIO()
    assert ea.put([public / "data" / "a.csv"], archive, public, out=out) == 0
    lines = [line.strip() for line in
             out.getvalue().split("Not safe until pushed:\n", 1)[1].strip().splitlines()]
    expected = [["git", "-C", str(archive), "-c", "core.autocrlf=false", "add", "evidence"],
                ["git", "-C", str(archive), "-c", "core.autocrlf=false", "commit", "-m",
                 "evidence: archive 1 file(s)"],
                ["git", "-C", str(archive), "push", "origin",
                 f"refs/heads/{branch}:refs/heads/{branch}"]]
    # POSIX tokenization of each printed line gives back exactly the argv.
    assert [shlex.split(line) for line in lines] == expected
    sh = shutil.which("sh")
    if sh is None:  # e.g. Windows without Git Bash on PATH: tokenization check only
        return
    for line, argv in zip(lines, expected):  # what a real POSIX shell passes to git
        res = subprocess.run([sh, "-c", "printf '%s\\0' " + line[len("git "):]],
                             cwd=tmp_path, capture_output=True, text=True, check=True)
        assert ["git"] + res.stdout.split("\0")[:-1] == argv
    assert not (tmp_path / "pwned").exists()


def test_upstream_is_found_when_a_tag_shares_the_branch_name(public, tmp_path, monkeypatch):
    # Codex review on #1160: `symbolic-ref --short` gives "heads/main" here.
    archive = make_archive(tmp_path, monkeypatch)
    git(archive, "tag", "main")
    out = io.StringIO()
    assert ea.put([public / "data" / "a.csv"], archive, public, out=out) == 0
    assert out.getvalue().rstrip().endswith("push origin refs/heads/main:refs/heads/main")


REPLACED = b"newer bytes at the same path\n"


def test_pinned_put_with_two_pins_on_one_path_archives_the_match(public, tmp_path, monkeypatch,
                                                                  capsys):
    archive = make_archive(tmp_path, monkeypatch)
    sums = public / "data" / "SHA256SUMS"
    sums.write_text(sums.read_text(encoding="utf-8") + f"{sha(REPLACED)} *a.csv\n",
                    encoding="utf-8")
    (public / "data" / "a.csv").write_bytes(REPLACED)
    pinned = ea.pinned_sources(public)
    assert pinned == {public / "data" / "a.csv": {sha(PRIVATE), sha(REPLACED)}}
    out = io.StringIO()
    assert ea.put([], archive, public, pinned=pinned, out=out) == 1
    assert (archive / ea.blob_path(sha(REPLACED))).read_bytes() == REPLACED
    assert not (archive / ea.blob_path(sha(PRIVATE))).exists()
    assert "Not safe until pushed" in out.getvalue()
    err = capsys.readouterr().err
    assert f"have {sha(REPLACED)[:12]}, pins {sha(PRIVATE)[:12]})" in err


def test_explicit_and_pinned_lists_stay_separate(public, tmp_path, monkeypatch):
    archive = make_archive(tmp_path, monkeypatch)
    (public / "data" / "a.csv").write_bytes(REPLACED)
    pinned = ea.pinned_sources(public)
    assert ea.put([public / "data" / "a.csv"], archive, public, pinned=pinned,
                  out=io.StringIO()) == 1
    # The explicit file is archived under its current hash; the pin stays unmatched.
    assert (archive / ea.blob_path(sha(REPLACED))).read_bytes() == REPLACED
    assert not (archive / ea.blob_path(sha(PRIVATE))).exists()


def test_main_put_pinned_passes_expected_digests(public, tmp_path, monkeypatch):
    archive = make_archive(tmp_path, monkeypatch)
    (public / "data" / "a.csv").write_bytes(REPLACED)
    monkeypatch.setattr(ea, "REPO_ROOT", public)
    assert ea.main(["--archive", str(archive), "put", "--pinned"]) == 1
    assert not (archive / "evidence" / "sha256").exists()
