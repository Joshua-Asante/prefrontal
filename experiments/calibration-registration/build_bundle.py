"""Build one blind bundle for the goal 2 calibration run, and the hashes that bind it.

A bundle is everything the forecaster is shown for one candidate, and nothing else
(REGISTRATION-DRAFT.md, "Blinding"):

    requirement.md   the pack task's requirement, byte for byte
    parent/          the task's parent tree, whole, existing tests included
    candidate.diff   one candidate as a normalized diff against the parent

The bundle hash is the SHA-256 of the canonical JSON of the sorted ``[path, sha256]`` list of
every file in the bundle. The same construction over a pack task gives its manifest, which the
commitment binds at admission.

Standard library and ``git`` only. Nothing here sends a request.

Commands (``python build_bundle.py <command> --help`` for arguments):
    build          build one bundle from a pack task, a parent tree and a seed
    manifest       print a directory's manifest hash
    commitment     print the commitment for a task's labels and pack manifest
    surface-cues   per-seed diff sizes, containment, files touched, comment and docstring
                   lines changed and (if given) who wrote each seed, for admission
    render         print the filled prompt for one bundle
    new-label      print a random 8-hex-digit blind label
    new-salt       print a random 32-byte salt, hex
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tokenize
from pathlib import Path

SLOTS = ("REQUIREMENT", "PARENT_FILES", "DIFF")
SLOT_PATTERN = re.compile(r"\{\{(" + "|".join(SLOTS) + r")\}\}")
FILE_OPEN = "===== FILE: {path} ====="
FILE_CLOSE = "===== END FILE ====="


class BundleError(ValueError):
    """A bundle or pack cannot be built or does not match what was admitted."""


def canonical_json(value) -> str:
    """Sorted keys, no spaces, ASCII only: the one serialisation every hash here uses."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_manifest(root: Path) -> list[list[str]]:
    """``[[path, sha256 of bytes], ...]`` for every file under ``root``, sorted by UTF-8 path.

    A symbolic link is refused rather than followed, so a tree cannot point outside itself.
    """
    root = Path(root)
    if not root.is_dir():
        raise BundleError(f"{root} is not a directory")
    entries = []
    for path in root.rglob("*"):
        if path.is_symlink():
            raise BundleError(f"{path} is a symbolic link; a bundle holds plain files only")
        if path.is_file():
            relative = path.relative_to(root).as_posix()
            entries.append([relative, sha256_hex(path.read_bytes())])
    entries.sort(key=lambda entry: entry[0].encode("utf-8"))
    return entries


def manifest_sha256(manifest: list[list[str]]) -> str:
    return sha256_hex(canonical_json(manifest).encode("ascii"))


def tree_sha256(root: Path) -> str:
    """The bundle hash, or a pack task's manifest hash."""
    return manifest_sha256(file_manifest(root))


def commitment(salt_hex: str, labels: dict, pack_manifest: list[list[str]]) -> str:
    """``sha256(salt || canonical labels || canonical pack manifest)``.

    ``salt_hex`` is 32 random bytes as hex. ``labels`` maps each blind label to its role,
    receipt outcome and follow-up outcome.
    """
    try:
        salt = bytes.fromhex(salt_hex)
    except ValueError as exc:
        raise BundleError(f"salt is not hex: {exc}") from exc
    if len(salt) != 32:
        raise BundleError(f"salt must be 32 bytes, got {len(salt)}")
    payload = (salt + canonical_json(labels).encode("ascii")
               + canonical_json(pack_manifest).encode("ascii"))
    return sha256_hex(payload)


def read_text(path: Path) -> str:
    """A file's text, refused if it is not UTF-8 or holds a NUL byte (binary)."""
    data = Path(path).read_bytes()
    if b"\x00" in data:
        raise BundleError(f"{path} holds a NUL byte; binary files are not admitted")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise BundleError(f"{path} is not UTF-8: {exc}") from exc


def check_text_tree(root: Path) -> None:
    """Every file under ``root`` is UTF-8 text. Raises naming each file that is not."""
    problems = []
    for relative, _digest in file_manifest(root):
        try:
            read_text(Path(root) / relative)
        except BundleError as exc:
            problems.append(str(exc))
    if problems:
        raise BundleError("; ".join(problems))


def _git(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-c", "core.quotepath=false", *args], cwd=cwd,
                          capture_output=True, text=True, encoding="utf-8")


def apply_seed(parent: Path, patch: Path, dest: Path) -> None:
    """Copy ``parent`` to ``dest`` and apply ``patch`` there with ``git apply``."""
    shutil.copytree(parent, dest)
    result = _git(["apply", "--whitespace=nowarn", str(Path(patch).resolve())], dest)
    if result.returncode != 0:
        raise BundleError(f"{patch} does not apply to the parent: {result.stderr.strip()}")


def normalized_diff(parent: Path, candidate: Path) -> str:
    """The one diff format: regenerated from two trees, never copied from a patch file.

    ``git diff --no-index --no-color --no-ext-diff --no-renames -U3``, paths ``a/<path>`` and
    ``b/<path>`` relative to the tree, ``index`` lines removed, LF line endings.
    """
    with tempfile.TemporaryDirectory() as scratch:
        work = Path(scratch)
        shutil.copytree(parent, work / "a")
        shutil.copytree(candidate, work / "b")
        result = _git(["diff", "--no-index", "--no-color", "--no-ext-diff", "--no-renames",
                       "--no-prefix", "-U3", "a", "b"], work)
    if result.returncode == 0:
        raise BundleError("the candidate is identical to the parent")
    if result.returncode != 1:
        raise BundleError(f"git diff failed: {result.stderr.strip()}")
    lines = [line for line in result.stdout.replace("\r\n", "\n").split("\n")
             if not line.startswith("index ")]
    return "\n".join(lines)


def render_parent(parent: Path) -> str:
    """Every parent file in full, in UTF-8 path order, each between its two marker lines."""
    blocks = []
    for relative, _digest in file_manifest(parent):
        text = read_text(Path(parent) / relative).replace("\r\n", "\n")
        if not text.endswith("\n"):
            text += "\n"
        blocks.append(f"{FILE_OPEN.format(path=relative)}\n{text}{FILE_CLOSE}")
    return "\n\n".join(blocks)


def fill_prompt(template: str, bundle: Path) -> str:
    """The template with its three slots filled from one bundle, each slot exactly once.

    Filled in one pass, so a slot name that appears inside a filled value is left alone.
    """
    found = collections.Counter(SLOT_PATTERN.findall(template))
    if any(found[slot] != 1 for slot in SLOTS):
        raise BundleError(f"the template must hold each slot once, found {dict(found)}")
    bundle = Path(bundle)
    values = {
        "REQUIREMENT": read_text(bundle / "requirement.md").rstrip("\n"),
        "PARENT_FILES": render_parent(bundle / "parent"),
        "DIFF": read_text(bundle / "candidate.diff").rstrip("\n"),
    }
    return SLOT_PATTERN.sub(lambda match: values[match.group(1)], template)


def build(pack_task: Path, parent: Path, seed: str, out: Path,
          admitted_manifest_sha256: str | None = None) -> str:
    """Build one bundle at ``out`` and return its hash.

    With ``admitted_manifest_sha256``, a pack task that differs from the admitted one is
    refused before anything is written.
    """
    pack_task, parent, out = Path(pack_task), Path(parent), Path(out)
    if admitted_manifest_sha256 is not None:
        actual = tree_sha256(pack_task)
        if actual != admitted_manifest_sha256:
            raise BundleError(f"{pack_task} differs from the admitted pack: manifest {actual}, "
                              f"admitted {admitted_manifest_sha256}")
    patch = pack_task / "seeded" / f"{seed}.patch"
    if not patch.is_file():
        raise BundleError(f"no seed {seed!r} in {pack_task}")
    if out.exists():
        raise BundleError(f"{out} already exists; a bundle is built once")
    check_text_tree(parent)
    with tempfile.TemporaryDirectory() as scratch:
        candidate = Path(scratch) / "candidate"
        apply_seed(parent, patch, candidate)
        diff = normalized_diff(parent, candidate)
    out.mkdir(parents=True)
    shutil.copyfile(pack_task / "requirement.md", out / "requirement.md")
    shutil.copytree(parent, out / "parent")
    (out / "candidate.diff").write_bytes(diff.encode("utf-8"))
    check_text_tree(out)
    return tree_sha256(out)


def _diff_lines(diff: str) -> tuple[collections.Counter, collections.Counter, list[str]]:
    """Added and removed lines, each keyed by the file it is in, and the files touched.

    Keying by file keeps the same edit in two different files from counting as one change.
    """
    added, removed, files = collections.Counter(), collections.Counter(), []
    current = None
    for line in diff.split("\n"):
        if line.startswith("diff --git "):
            current = line.split(" b/", 1)[-1]
            files.append(current)
        elif line.startswith(("+++ ", "--- ")):
            continue
        elif line.startswith("+"):
            added[(current, line[1:])] += 1
        elif line.startswith("-"):
            removed[(current, line[1:])] += 1
    return added, removed, sorted(set(files))


def _commentary_lines(text: str, python: bool) -> collections.Counter:
    """The comment and docstring lines of a file, as a multiset of stripped line texts.

    For Python, comments and statement-level strings (docstrings) come from ``tokenize``; a
    file that does not tokenize falls back to lines starting with ``#``, as for other files.
    """
    lines = text.split("\n")
    if python:
        numbers = set()
        try:
            previous = tokenize.NEWLINE
            for token in tokenize.generate_tokens(io.StringIO(text).readline):
                if token.type == tokenize.COMMENT:
                    numbers.add(token.start[0])
                elif token.type == tokenize.STRING and previous in (
                        tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.NL):
                    numbers.update(range(token.start[0], token.end[0] + 1))
                if token.type not in (tokenize.COMMENT, tokenize.NL):
                    previous = token.type
            return collections.Counter(lines[n - 1].strip() for n in numbers
                                       if 0 < n <= len(lines))
        except (tokenize.TokenError, IndentationError, SyntaxError):
            pass
    return collections.Counter(line.strip() for line in lines if line.strip().startswith("#"))


def _commentary_changed(parent: Path, candidate: Path, files: list[str]) -> int:
    """How many comment or docstring lines a candidate adds or removes, over the files it touches."""
    changed = 0
    for relative in files:
        before = Path(parent) / relative
        after = Path(candidate) / relative
        python = relative.endswith(".py")
        old = _commentary_lines(before.read_text(encoding="utf-8"), python) \
            if before.is_file() else collections.Counter()
        new = _commentary_lines(after.read_text(encoding="utf-8"), python) \
            if after.is_file() else collections.Counter()
        changed += sum(((new - old) + (old - new)).values())
    return changed


def surface_cues(pack_task: Path, parent: Path, seeds: list[str],
                 authors: dict[str, str] | None = None) -> dict:
    """Per seed: lines added and removed, files touched, which other seeds' changes it holds,
    comment and docstring lines changed, and who wrote it.

    Reported at admission so that a feature shared across tasks, such as plausible-wrong diffs
    always being smaller, or always written by one author in one style, is seen before the
    first counted send. ``authors`` maps a seed to its author, as the key holder records it;
    a seed without one is reported as ``None``.
    """
    report = {}
    parsed = {}
    for seed in seeds:
        with tempfile.TemporaryDirectory() as scratch:
            candidate = Path(scratch) / "candidate"
            apply_seed(parent, Path(pack_task) / "seeded" / f"{seed}.patch", candidate)
            added, removed, files = _diff_lines(normalized_diff(parent, candidate))
            parsed[seed] = (added, removed, files,
                            _commentary_changed(parent, candidate, files))
    for seed, (added, removed, files, commentary) in parsed.items():
        contains = [other for other, (o_added, o_removed, _f, _c) in parsed.items()
                    if other != seed and not (o_added - added) and not (o_removed - removed)]
        report[seed] = {"lines_added": sum(added.values()), "lines_removed": sum(removed.values()),
                        "files": files, "contains_changes_of": sorted(contains),
                        "comment_or_docstring_lines_changed": commentary,
                        "authored_by": (authors or {}).get(seed)}
    return report


def new_label() -> str:
    return os.urandom(4).hex()


def new_salt() -> str:
    return os.urandom(32).hex()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="build_bundle", description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)

    build_cmd = commands.add_parser("build", help="build one bundle")
    build_cmd.add_argument("--pack-task", required=True, type=Path)
    build_cmd.add_argument("--parent", required=True, type=Path)
    build_cmd.add_argument("--seed", required=True)
    build_cmd.add_argument("--out", required=True, type=Path)
    build_cmd.add_argument("--admitted-manifest-sha256")

    manifest_cmd = commands.add_parser("manifest", help="print a directory's manifest hash")
    manifest_cmd.add_argument("directory", type=Path)

    commit_cmd = commands.add_parser("commitment", help="print a task's commitment")
    commit_cmd.add_argument("--salt", required=True)
    commit_cmd.add_argument("--labels", required=True, type=Path,
                            help="JSON: blind label -> {role, receipt_outcome, followup_outcome}")
    commit_cmd.add_argument("--pack-task", required=True, type=Path)

    cues_cmd = commands.add_parser("surface-cues", help="per-seed diff features for admission")
    cues_cmd.add_argument("--pack-task", required=True, type=Path)
    cues_cmd.add_argument("--parent", required=True, type=Path)
    cues_cmd.add_argument("--author", action="append", default=[], metavar="SEED=WHO",
                          help="who wrote a seed, one per seed")
    cues_cmd.add_argument("--seeds", nargs="+",
                          default=["reference", "plausible_wrong", "reject_all"])

    render_cmd = commands.add_parser("render", help="print the filled prompt for one bundle")
    render_cmd.add_argument("--template", required=True, type=Path)
    render_cmd.add_argument("--bundle", required=True, type=Path)

    commands.add_parser("new-label", help="print a random blind label")
    commands.add_parser("new-salt", help="print a random salt")

    args = parser.parse_args(argv)
    try:
        if args.command == "build":
            result = {"bundle_sha256": build(args.pack_task, args.parent, args.seed, args.out,
                                             args.admitted_manifest_sha256)}
        elif args.command == "manifest":
            manifest = file_manifest(args.directory)
            result = {"manifest_sha256": manifest_sha256(manifest), "manifest": manifest}
        elif args.command == "commitment":
            labels = json.loads(args.labels.read_text(encoding="utf-8"))
            result = {"commitment": commitment(args.salt, labels, file_manifest(args.pack_task))}
        elif args.command == "surface-cues":
            authors = dict(item.split("=", 1) for item in args.author)
            result = surface_cues(args.pack_task, args.parent, args.seeds, authors)
        elif args.command == "render":
            sys.stdout.write(fill_prompt(args.template.read_text(encoding="utf-8"), args.bundle))
            return 0
        elif args.command == "new-label":
            result = {"label": new_label()}
        else:
            result = {"salt": new_salt()}
    except BundleError as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 1
    json.dump(result, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
