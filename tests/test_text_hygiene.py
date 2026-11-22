"""Tracked text files hold no control bytes except tab, line feed and CRLF line endings.

A Windows path written through a Python string turns `\\t`, `\\b` and `\\r` into a tab, a
backspace and a carriage return. That happened on 2026-11-21 and again on 2026-11-22, and the
second time the mangled path (`C:<tab>mp<backspace>oundary-eval...`) reached `main` in
`experiments/boundary-eval/RESULTS.md` past a clean Codex review and green Ubuntu CI. Asked for
by Joshua on 2026-11-22 ("Build both"), after a review of past sessions found the class
recurring with nothing to catch it.

Tabs stay allowed, except straight after a drive letter, where one is almost always a mangled
`C:\\t...` path. A carriage return is allowed only before a line feed, since Windows checkouts
use CRLF.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# C0 controls other than tab (09), line feed (0a) and carriage return (0d), plus DEL;
# a carriage return not followed by a line feed; a tab straight after a drive letter.
BAD = re.compile(rb"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]|\r(?!\n)|(?<![A-Za-z])[A-Za-z]:\t")


def _tracked_text_files() -> list[Path]:
    out = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files", "-z"],
        capture_output=True,
        check=True,
    ).stdout
    files = []
    for name in out.split(b"\0"):
        if not name:
            continue
        path = ROOT / name.decode("utf-8")
        if not path.is_file():
            continue
        if b"\0" in path.read_bytes()[:8000]:
            continue  # binary
        files.append(path)
    return files


def _findings(data: bytes) -> list[tuple[int, bytes]]:
    return [(data.count(b"\n", 0, m.start()) + 1, m.group()) for m in BAD.finditer(data)]


def test_pattern_catches_the_mangled_path_from_main():
    mangled = b"Unpacked into `C:\tmp\x08oundary-eval\tools\ripgrep`\n"
    found = [byte for _, byte in _findings(mangled)]
    assert b"C:\t" in found
    assert b"\x08" in found
    assert b"\r" in found


def test_pattern_allows_ordinary_text():
    ok = b"a\tb\r\nC:\\tmp\\boundary-eval\\tools\\ripgrep\r\nkey:\tvalue\n"
    assert _findings(ok) == []


def test_repository_has_text_files_to_check():
    # An empty list would make the next test pass without checking anything.
    assert len(_tracked_text_files()) > 50


def test_tracked_text_files_have_no_stray_control_bytes():
    problems = []
    for path in _tracked_text_files():
        for line, byte in _findings(path.read_bytes()):
            problems.append(f"{path.relative_to(ROOT).as_posix()}:{line}: {byte!r}")
    assert not problems, (
        "control bytes in tracked text files (often a Windows path written through a Python "
        "string; use a raw string or forward slashes):\n" + "\n".join(problems)
    )
