"""Check the manifest contract across independent vendor directories."""
import hashlib
import sys

from scripts import check_data_manifests as cdm


def _directory(root, name, listed, files):
    directory = root / name
    directory.mkdir(parents=True)
    body = "".join(
        f"{hashlib.sha256(data).hexdigest()} *{filename}\n"
        for filename, data in listed.items()
    )
    (directory / "SHA256SUMS").write_text(body, encoding="utf-8")
    for filename, data in files.items():
        target = directory / filename
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    return directory


def _run(monkeypatch, root, directories, *args):
    monkeypatch.setattr(cdm, "REPO_ROOT", root)
    monkeypatch.setattr(cdm, "MANIFEST_DIRS", directories)
    monkeypatch.setattr(sys, "argv", ["check_data_manifests.py", *args])
    return cdm.main()


def test_check_reports_each_replacement_and_continues(tmp_path, monkeypatch, capsys):
    first = _directory(tmp_path, "exports", {"a.csv": b"a", "b.csv": b"b"},
                       {"c.Csv": b"a", "d.CSV": b"d"})
    second = _directory(tmp_path, "bars", {"bar.csv": b"bar"}, {})
    third = _directory(tmp_path, "external", {"x.csv": b"x", "y.csv": b"y"},
                       {"x.csv": b"changed", "z.csv": b"z"})
    assert _run(monkeypatch, tmp_path, [first, second, third], "--check") == 1
    lines = capsys.readouterr().err.splitlines()
    assert sorted(" ".join(line.split()[:2]) for line in lines
                  if line.startswith(("EXTRA ", "MISSING ", "MISMATCH "))) == sorted([
        "EXTRA exports/c.Csv", "EXTRA exports/d.CSV",
        "MISSING exports/a.csv", "MISSING exports/b.csv",
        "MISMATCH external/x.csv", "MISSING external/y.csv", "EXTRA external/z.csv",
    ])
    assert [line.split()[3] for line in lines if line.startswith("WARN absent-tree skip ")] == ["bars"]


def test_default_check_with_only_out_of_scope_files(tmp_path, monkeypatch, capsys):
    directory = _directory(tmp_path, "bars", {"a.csv": b"data"}, {
        "README.txt": b"notes", ".staging.csv": b"pending", "archive/a.csv": b"old",
    })
    assert _run(monkeypatch, tmp_path, [directory]) == 0
    err = capsys.readouterr().err
    assert "WARN absent-tree skip bars" in err
    assert not any(kind in err for kind in ("MISSING ", "MISMATCH ", "EXTRA "))


def test_empty_manifest_and_matching_directory_pass(tmp_path, monkeypatch, capsys):
    empty = _directory(tmp_path, "empty", {}, {})
    files = {"a.csv": b"a,b\r\n", "b.Csv": b"a,b\n"}
    matching = _directory(tmp_path, "bars", files, files)
    assert _run(monkeypatch, tmp_path, [empty, matching]) == 0
    assert not capsys.readouterr().err


def test_empty_manifest_with_export_reports_extra(tmp_path, monkeypatch, capsys):
    directory = _directory(tmp_path, "exports", {}, {"new.csv": b"new"})
    assert _run(monkeypatch, tmp_path, [directory]) == 1
    err = capsys.readouterr().err
    assert "EXTRA exports/new.csv" in err
    assert "WARN absent-tree skip" not in err


def test_invalid_manifest_and_absent_dataset(tmp_path, monkeypatch, capsys):
    invalid = _directory(tmp_path, "external", {}, {})
    (invalid / "SHA256SUMS").write_text("broken\n", encoding="utf-8")
    absent = _directory(tmp_path, "exports", {"old.csv": b"old"}, {})
    assert _run(monkeypatch, tmp_path, [invalid, absent]) == 1
    err = capsys.readouterr().err
    assert "BAD_LINE external/SHA256SUMS:1" in err
    assert "WARN absent-tree skip exports" in err


def test_regenerate_preview_and_write_replacements(tmp_path, monkeypatch, capsys):
    directory = _directory(tmp_path, "bars", {"old.csv": b"old"},
                           {"new.csv": b"new", ".temp.csv": b"pending"})
    manifest = directory / "SHA256SUMS"
    before = manifest.read_bytes()
    body = f"{hashlib.sha256(b'new').hexdigest()} *new.csv\n"
    assert _run(monkeypatch, tmp_path, [directory], "--regenerate", "--dry-run") == 0
    assert body in capsys.readouterr().out
    assert manifest.read_bytes() == before
    assert _run(monkeypatch, tmp_path, [directory], "--regenerate") == 0
    assert manifest.read_bytes() == body.encode()
