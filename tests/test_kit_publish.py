"""The kit's published tree stands alone.

The kit is published as its own repository from `kit/` without `build_kit.py`, which reads
Prefrontal's `scripts/` and means nothing outside this repository (see
`experiments/user-search/J2-PUBLISH.md`). These tests fail if a published file links to a path
outside that tree, such as `../README.md` in this private repository, or to the build script.
"""
from __future__ import annotations

import re
from pathlib import Path

KIT = Path(__file__).resolve().parents[1] / "kit"
NOT_PUBLISHED = {"build_kit.py"}
LINK = re.compile(r"\]\(([^)\s]+)\)")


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
