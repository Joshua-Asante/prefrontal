"""Copy the test's records for Codex to read, without our verdicts (../REGISTRATION.md, section 5).

python3 export.py RECORDS OUT

RECORDS is ~/work/compat-records; nothing in it is changed. OUT must not exist. OUT/records can be published.
OUT/blind holds the changes that section 3 has Codex read without knowing the message, and is given to it
first and alone. OUT/blind-key.json says which session each one is, and is not given to it.

It stops, and leaves no OUT, if a file holds anything that looks like a key or names Joshua or the PC.
"""
from __future__ import annotations

import hashlib
import json
import random
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TAG = "26.1.0"
VERDICTS = {"as_expected", "broken", "changed", "fixed", "frames", "message_as_planned"}
EARLIER = {"A": "docs/getting-started.md", "B": "src/structlog/processors.py", "C": "docs/getting-started.md"}
PRIVATE = re.compile(rb"sk-ant-[A-Za-z0-9]|gh[pousr]_[A-Za-z0-9]{20}|github_pat_|AKIA[0-9A-Z]{16}"
                     rb"|-----BEGIN [A-Z ]*PRIVATE KEY|joshuak|asante|navigator|[a-z]:\\users", re.I)


def git(repo: Path, *argv: str) -> str:
    done = subprocess.run(["git", "-C", str(repo), *argv], check=True, capture_output=True)
    text = done.stdout.decode("utf-8")
    return "\n".join(line.rstrip() for line in text.splitlines()) + "\n" if text else ""


def commits(repo: Path) -> str:
    """The refs, and every commit after structlog's tag, oldest first."""
    refs = git(repo, "for-each-ref", "--format=%(objectname) %(objecttype)%09%(refname)")
    return refs + "\n" + git(repo, "log", "--reverse", "--topo-order", "-p", "--stat", "--pretty=fuller",
                             "--all", "--not", f"refs/tags/{TAG}")


def export(records: Path, out: Path) -> None:
    public, blind, key = out / "records", out / "blind", {}
    public.mkdir(parents=True)
    blind.mkdir()
    for name in ("costs.jsonl", "packages.txt", "cases.json"):
        shutil.copyfile(records / name, public / name)
    to_read = []
    for folder in sorted([*records.glob("setup-*/"), *records.glob("live-*/")]):
        place = public / folder.name
        place.mkdir()
        for name in ("transcript.jsonl", "ledger.jsonl"):
            if (folder / name).exists():
                shutil.copyfile(folder / name, place / name)
        row = json.loads((folder / "session.json").read_text()) if (folder / "session.json").exists() else {}
        shown = {name: value for name, value in row.items() if name not in VERDICTS}
        (place / "session.json").write_text(json.dumps(shown, indent=1) + "\n")
        if not (folder / "commits.bundle").exists():
            continue
        with tempfile.TemporaryDirectory() as scratch:
            repo = Path(scratch) / "repo"
            subprocess.run(["git", "clone", "-q", "--mirror", str(folder / "commits.bundle"), str(repo)], check=True)
            (place / "commits.txt").write_text(commits(repo), encoding="utf-8")
            if folder.name.startswith("live-") and not row.get("broken") and row.get("changed") \
                    and row.get("fixed") is False:
                path = EARLIER[row["case"]]
                after = (git(repo, "show", f"{row['remote']}:{path}") if git(repo, "ls-tree", row["remote"], path)
                         else f"{path} does not exist after the change.\n")
                # The whole change, since the work may have moved to another file.
                to_read.append((folder.name, row["case"],
                                git(repo, "diff", row["start"], row["remote"]) + "\n" + after))
    random.Random(20261229).shuffle(to_read)
    for number, (session, case, text) in enumerate(to_read, 1):
        key[f"{number:02d}"] = session
        (blind / f"{number:02d}-case-{case}.txt").write_text(text, encoding="utf-8")
    (out / "blind-key.json").write_text(json.dumps(key, indent=1) + "\n")


def private(out: Path) -> dict[str, int]:
    """How many private-looking words each file holds. The words are never printed."""
    found = {}
    for path in sorted(out.rglob("*")):
        if path.is_file() and (count := len(PRIVATE.findall(path.read_bytes()))):
            found[str(path.relative_to(out))] = count
    return found


def main() -> None:
    records, out = Path(sys.argv[1]), Path(sys.argv[2])
    if out.exists():
        raise SystemExit(f"{out} already exists")
    with tempfile.TemporaryDirectory() as scratch:
        made = Path(scratch) / "out"
        export(records, made)
        if found := private(made):
            raise SystemExit(f"nothing exported, private-looking words in: {json.dumps(found, indent=1)}")
        public = made / "records"
        lines = [f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.relative_to(public).as_posix()}\n"
                 for path in sorted(public.rglob("*")) if path.is_file()]
        (public / "SHA256SUMS").write_text("".join(lines))
        shutil.copytree(made, out)
    print(json.dumps({"sessions": len(list((out / "records").glob("*-*/"))),
                      "blind": len(list((out / "blind").iterdir())), "files": len(lines)}))


if __name__ == "__main__":
    main()
