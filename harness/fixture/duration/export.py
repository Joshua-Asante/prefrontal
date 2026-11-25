"""Export the duration fixture's baseline worker directory.

The export holds exactly three files, copied byte for byte from explicit source paths:

    duration.py               the runnable incorrect baseline
    checks/duration_checks.py the public milestone checks
    BRIEF.md                  the worker brief

Nothing else is copied: no seeds, coordinator notes, tests or Git history. There is no
option to export a seed; a coordinator stages a candidate by copying it over duration.py
in an export it made itself (see README.md).

The destination must not exist. An existing path, including a symlink, is refused before
anything is written, and is never deleted or overwritten.

    python harness/fixture/duration/export.py --destination PATH
"""
import argparse
import os
import sys
from pathlib import Path

FIXTURE = Path(__file__).resolve().parent

# Relative path in the export -> source path in this repository. This is the allowlist.
WORKER_FILES = {
    "duration.py": FIXTURE / "project" / "duration.py",
    "checks/duration_checks.py": FIXTURE / "checks" / "duration_checks.py",
    "BRIEF.md": FIXTURE / "project" / "BRIEF.md",
}


class ExportError(Exception):
    """The export was refused or could not be completed."""


def export_worker(destination: Path) -> None:
    destination = Path(destination)
    if os.path.lexists(destination):
        raise ExportError(f"destination already exists: {destination}")
    missing = [str(src) for src in WORKER_FILES.values() if not src.is_file()]
    if missing:
        raise ExportError(f"fixture source missing: {', '.join(missing)}")
    # exist_ok=False: if something appears at the destination after the check above,
    # mkdir raises instead of writing into it.
    destination.mkdir(parents=True, exist_ok=False)
    for relative, source in WORKER_FILES.items():
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source.read_bytes())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Export the duration fixture's baseline worker directory.")
    parser.add_argument("--destination", required=True, type=Path,
                        help="a path that does not exist yet")
    args = parser.parse_args(argv)
    try:
        export_worker(args.destination)
    except (ExportError, OSError) as exc:
        print(f"export.py: error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
