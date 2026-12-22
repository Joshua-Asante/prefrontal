"""Rebuild the evidence and check structural claims. Read the prose and test separately."""
import argparse
import csv
from hashlib import sha256
from itertools import zip_longest
import json
from pathlib import Path

from .packets import LOCAL, TASKS, kit_files, manifest, packet

INPUTS = "18128773b36f32495554991c1e8cdb38ad5a9bf69f02406b58b423d0cfdcc4a9"
RETURNS = "ca6950f245d55d71c26f2694d4a30b4c7ec33d426ac88cc7ee0372003604549e"


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def methods(files):
    for previous, current, expected in (
        ("sources/The-Order-v8-draft.md", "the-order-v8-2026-12-18.md", [1, 3]),
        ("inqhiori-general-edition-2026-12-01.html", "inqhiori-general-edition-2026-12-18.html", [15, 18]),
    ):
        a, b = [files["docs/methods/" + path] for path in (previous, current)]
        digest = sha256(b).hexdigest().encode()
        require(digest in files["review.md"] and digest in files["docs/methods/README.md"], current)
        lines = zip_longest(a.splitlines(True), b.splitlines(True))
        changed = [n for n, (left, right) in enumerate(lines, 1) if left != right]
        require(changed == expected, current)
        print(current, "source lines changed", changed)


def kit(files):
    contents = {k[6:]: v for k, v in files.items() if k.startswith("stage/")}
    actual = list(csv.reader(files["inventory.csv"].decode("utf-8-sig").splitlines()))
    expected = [[k, str(len(v)), sha256(v).hexdigest()] for k, v in contents.items()]
    require(actual[0] == ["path", "bytes", "sha256"] and sorted(actual[1:]) == sorted(expected),
            "Inventory differs from staged files")
    print("Staged files and CSV rows", len(expected), "bytes", sum(map(len, contents.values())))


def ruling(before, after):
    def rows(files):
        lines = files["docs/rulings.md"].decode().splitlines()
        return [line[2:-2].split(" | ") for line in lines if line.startswith("| ")
                and not line.startswith(("| Ruling |", "| ---"))]
    previous, = rows(before)
    recent, retained = rows(after)
    approval, = [line[2:] for line in before["docs/methods/README.md"].decode().splitlines()
                 if line.startswith("> ")]
    require(recent[1:] == [f'"{approval}"', "`docs/methods/README.md` (v8 approval)", "—"],
            "Approval or reference changed")
    require(retained == previous[:3] + [recent[2]], "Old row or successor differs")
    print("Two rows, original words and successor link agree")


def run(local):
    raw = Path(__file__).with_name("observations.json").read_bytes()
    require(sha256(raw).hexdigest() == RETURNS, "Return record changed")
    records = json.loads(raw)
    require(tuple(records) == TASKS, "Roster changed")
    initial = {k: {field: r[field] for field in ("prompt", "inputs")} for k, r in records.items()}
    # The frozen input file was emitted by Path.write_text on Windows.
    packed = (json.dumps(initial, indent=2) + "\n").replace("\n", "\r\n").encode()
    require(sha256(packed).hexdigest() == INPUTS, "Pre-dispatch material changed")
    if local:
        for name, public, digest in (
            ("inputs.json", packed, "0e91ffd3b97b1d85c31eb23bb212ea85f390af35f3f7ee8addf82aa8984c433b"),
            ("observations.json", raw, "4d5769fde2973a06c35c56832d121e00d60e8738a4c05d755d45f540750f5d41"),
        ):
            original = (LOCAL / name).read_bytes()
            require(sha256(original).hexdigest() == digest, name)
            require(original.replace(LOCAL.as_posix().encode(), b"{workspace}") == public, name)
    for task, record in records.items():
        start = packet(task)
        require(manifest(start) == record["inputs"], task)
        final = {**start, **{name: data.encode() for name, data in record["files"].items()}}
        if task == "kit":
            final.update(kit_files())
        require(manifest(final) == record["outputs"], task + " final file set or bytes")
        if local:
            folder = LOCAL / task
            actual = {p.relative_to(folder).as_posix(): p.read_bytes()
                      for p in folder.rglob("*") if p.is_file()}
            require(actual == final, task + " physical file discrepancy")
        print(task, len(start), "initial files,", len(final), "returned files")
        if task == "ruling":
            ruling(start, final)
        elif task == "methods":
            methods(final)
        elif task == "kit":
            kit(final)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", action="store_true", help="also check saved working directories")
    run(parser.parse_args().local)
