"""The kit's published tree stands alone.

The kit is published as its own repository from `kit/` without `build_kit.py`, which reads
Prefrontal's `scripts/` and means nothing outside this repository (see
`experiments/user-search/J2-PUBLISH.md`). These tests fail if a published file links to a path
outside that tree, such as `../README.md` in this private repository, or to the build script;
if a published file other than Markdown names a path inside Prefrontal (Codex's review of the
J2 choices, 2026-11-25, found `scripts/_shell_tokens.py` and a test path in a hook docstring);
or if the MIT notice for the adapted `fable-method` skill is missing.
"""
from __future__ import annotations

import re
from pathlib import Path

KIT = Path(__file__).resolve().parents[1] / "kit"
NOT_PUBLISHED = {"build_kit.py"}
LINK = re.compile(r"\]\(([^)\s]+)\)")
# A Prefrontal path: `scripts/`, `tests/`, `docs/` or `.claude/` not under `~/` or `$HOME/`.
# Markdown is left out: PRACTICE.md rightly tells users to keep `docs/goals.md` in their repo.
INTERNAL_PATH = re.compile(r"(?<![\w./~$-])(?:scripts|tests|docs|\.claude)/")
FABLE_COMMIT = "88b5cf36b10ee3679e08ee0f0181b9774d481508"


def _published() -> set[Path]:
    return {path for path in KIT.rglob("*")
            if path.is_file() and path.relative_to(KIT).as_posix() not in NOT_PUBLISHED
            and "__pycache__" not in path.parts}


def _relative_links(path: Path) -> list[str]:
    links = LINK.findall(path.read_text(encoding="utf-8"))
    return [link.split("#")[0] for link in links
            if not re.match(r"[a-z]+:", link) and not link.startswith("#")]


def test_the_published_tree_has_markdown_with_links():
    # Fails if the scan finds nothing, which would let the check below pass empty.
    markdown = [p for p in _published() if p.suffix == ".md"]
    assert markdown and any(_relative_links(p) for p in markdown)


def test_every_relative_link_resolves_inside_the_published_tree():
    published = _published()
    broken = []
    for path in sorted(p for p in published if p.suffix == ".md"):
        for link in _relative_links(path):
            target = (path.parent / link).resolve()
            if target not in published:
                broken.append(f"{path.relative_to(KIT).as_posix()} -> {link}")
    assert not broken, broken


def test_the_build_script_is_the_only_file_left_out():
    assert NOT_PUBLISHED == {"build_kit.py"}
    assert (KIT / "build_kit.py").is_file()


def test_the_internal_path_pattern_tells_prefrontal_paths_from_user_paths():
    assert INTERNAL_PATH.search("a copy of Prefrontal's `scripts/_shell_tokens.py`")
    assert INTERNAL_PATH.search("(`tests/scripts/test_shell_tokens_modes.py`")
    assert not INTERNAL_PATH.search('"python \\"$HOME/.claude/hooks/prefrontal-kit/x.py\\""')
    assert not INTERNAL_PATH.search("in `~/.claude/settings.json`")


def test_no_published_file_but_markdown_names_a_prefrontal_path():
    found = []
    for path in sorted(p for p in _published() if p.suffix != ".md"):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if INTERNAL_PATH.search(line):
                found.append(f"{path.relative_to(KIT).as_posix()}:{number}: {line.strip()}")
    assert not found, found


def test_the_adapted_fable_method_files_ship_with_its_mit_notice():
    notice = (KIT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
    assert "Copyright (c) 2026 Sahir619" in notice and FABLE_COMMIT in notice
    assert "The above copyright notice and this permission notice shall be included" in notice
    for name in ("skills/fable-method/SKILL.md", "skills/fable-method/references/failure-modes.md"):
        text = (KIT / name).read_text(encoding="utf-8")
        assert f"Sahir619/fable-method@{FABLE_COMMIT[:7]}" in text, name
        assert name in notice, name
