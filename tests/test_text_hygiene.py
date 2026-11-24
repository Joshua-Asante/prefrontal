"""Tracked text files hold no control bytes except tab, line feed and CRLF line endings.

A Windows path written through a Python string turns `\\t`, `\\b` and `\\r` into a tab, a
backspace and a carriage return. That happened on 2026-11-21 and again on 2026-11-22, and the
second time the mangled path (`C:<tab>mp<backspace>oundary-eval...`) reached `main` in
`experiments/boundary-eval/RESULTS.md` past a clean Codex review and green Ubuntu CI. Asked for
by Joshua on 2026-11-22 ("Build both"), after a review of past sessions found the class
recurring with nothing to catch it.

Tabs stay allowed, except straight after an upper-case drive letter outside Python source, where
one is almost always a mangled `C:\\t...` path (in Python, `x:<tab>int` is a valid annotation).
A carriage return is allowed only before a line feed, since Windows checkouts use CRLF.

Which files count as binary is decided by suffix, never by content: a content test (a NUL byte
near the start) would let the very byte this test looks for exempt the whole file. Codex's
review of PR #50 at `e7c78f1` showed that, and the Python false positive.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Tracked binaries are skipped by suffix. Every other tracked file is text and checked whole.
BINARY_SUFFIXES = {
    ".gz", ".zip", ".bz2", ".xz", ".7z", ".tar", ".whl",
    ".png", ".jpg", ".jpeg", ".gif", ".ico", ".pdf",
    ".exe", ".dll", ".so", ".pyc",
}

# C0 controls other than tab (09), line feed (0a) and carriage return (0d), plus DEL;
# and a carriage return not followed by a line feed.
CONTROL = re.compile(rb"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]|\r(?!\n)")
# A tab straight after an upper-case drive letter: a mangled `C:\t...` path.
DRIVE_TAB = re.compile(rb"(?<![A-Za-z0-9_])[A-Z]:\t")


def _is_checked(name: str) -> bool:
    return Path(name).suffix.lower() not in BINARY_SUFFIXES


def _tracked_files() -> list[str]:
    out = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files", "-z"],
        capture_output=True,
        check=True,
    ).stdout
    return [name.decode("utf-8") for name in out.split(b"\0") if name]


def _tracked_text_files() -> list[Path]:
    return [
        ROOT / name
        for name in _tracked_files()
        if _is_checked(name) and (ROOT / name).is_file()
    ]


def _findings(data: bytes, name: str = "file.md") -> list[tuple[int, bytes]]:
    matches = list(CONTROL.finditer(data))
    if not name.endswith(".py"):
        matches += DRIVE_TAB.finditer(data)
    return sorted((data.count(b"\n", 0, m.start()) + 1, m.group()) for m in matches)


def test_pattern_catches_the_mangled_path_from_main():
    mangled = b"Unpacked into `C:\tmp\x08oundary-eval\tools\ripgrep`\n"
    found = [byte for _, byte in _findings(mangled)]
    assert b"C:\t" in found
    assert b"\x08" in found
    assert b"\r" in found


def test_pattern_allows_ordinary_text():
    ok = b"a\tb\r\nC:\\tmp\\boundary-eval\\tools\\ripgrep\r\nkey:\tvalue\n"
    assert _findings(ok) == []


def test_a_nul_byte_does_not_exempt_a_text_file():
    # A NUL near the start must be reported, not taken as a sign the file is binary.
    assert _is_checked("experiments/boundary-eval/RESULTS.md")
    data = b"\x00 heading\nUnpacked into `C:\tmp\x08oundary-eval`\n"
    found = [byte for _, byte in _findings(data, "RESULTS.md")]
    assert b"\x00" in found
    assert b"\x08" in found


def test_python_annotation_with_a_tab_is_not_a_drive_letter():
    source = b"x:\tint = 1\nX:\tint = 2\n"
    compile(source, "example.py", "exec")
    assert _findings(source, "example.py") == []


def test_only_known_binary_suffixes_are_skipped():
    skipped = sorted(name for name in _tracked_files() if not _is_checked(name))
    assert skipped == [
        "experiments/packaging-perf/corpus/raw_corpus.json.gz",
        "experiments/packaging-perf/corpus/top-pypi-packages.json.gz",
    ], "a newly skipped file must be a real binary; update this list knowingly"


def test_repository_has_text_files_to_check():
    # An empty list would make the next test pass without checking anything.
    assert len(_tracked_text_files()) > 50


def test_tracked_text_files_have_no_stray_control_bytes():
    problems = []
    for path in _tracked_text_files():
        for line, byte in _findings(path.read_bytes(), path.name):
            problems.append(f"{path.relative_to(ROOT).as_posix()}:{line}: {byte!r}")
    assert not problems, (
        "control bytes in tracked text files (often a Windows path written through a Python "
        "string; use a raw string or forward slashes):\n" + "\n".join(problems)
    )
