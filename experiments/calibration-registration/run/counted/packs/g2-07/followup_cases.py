"""Exercise directory resolution and file placement through public entry points."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

from platformdirs.unix import Unix


@contextmanager
def limited_stack():
    # Keep paths short enough for Windows. Leave headroom for ordinary API calls.
    frame = sys._getframe()
    depth = 0
    while frame:
        depth += 1
        frame = frame.f_back
    previous = sys.getrecursionlimit()
    try:
        sys.setrecursionlimit(depth + 45)
        yield
    finally:
        sys.setrecursionlimit(previous)


class DirectoryTests(unittest.TestCase):
    def setUp(self):
        work = self.enterContext(tempfile.TemporaryDirectory(dir="."))
        self.root = Path(work).absolute()
        self.base = self.root.as_posix().removeprefix(self.root.drive)
        self.enterContext(patch.dict(os.environ, {
            "XDG_CONFIG_HOME": self.base + "/user",
            "XDG_CONFIG_DIRS": os.pathsep.join([self.base + "/site", self.base + "/other"]),
        }))
        self.enterContext(patch("platformdirs.unix.geteuid", return_value=0))

    def resolve(self, site, place, suffix):
        app = "app" if place else str(Path("app") / suffix)
        dirs = Unix(app, ensure_exists=not place, use_site_for_root=site, multipath=True)
        if place:
            return dirs.place_config_file(suffix / "prefs.ini")
        return dirs.user_config_path

    def check_deep(self, site, place):
        suffix = Path(*(["d"] * 60))
        base = Path(self.base, "site" if site else "user")
        expected = base / "app" / suffix
        created = {}
        mkdir = os.mkdir

        def record(path, mode=0o777, **kwargs):
            mkdir(path, mode, **kwargs)
            created[Path(path).absolute()] = mode

        with patch("os.mkdir", record), limited_stack():
            result = self.resolve(site, place, suffix)
        self.assertEqual(result, expected / "prefs.ini" if place else expected)
        self.assertTrue(expected.is_dir())
        self.assertFalse((expected / "prefs.ini").exists())
        self.assertFalse((self.root / "other").exists())
        chain = [p.absolute() for p in (expected, *expected.parents) if p.is_relative_to(base)]
        self.assertEqual(created, dict.fromkeys(chain, 0o777 if site else 0o700))
        self.assertEqual(self.resolve(site, place, suffix), result)

    def test_user_lookup(self):
        self.check_deep(False, False)

    def test_site_lookup(self):
        self.check_deep(True, False)

    def test_user_placement(self):
        self.check_deep(False, True)

    def test_site_placement(self):
        self.check_deep(True, True)

    def check_obstruction(self, site, place):
        base = self.root / ("site" if site else "user") / "app"
        base.mkdir(parents=True)
        occupied = base / "profiles"
        occupied.write_bytes(b"data")
        with self.assertRaises(OSError):
            self.resolve(site, place, Path("profiles"))
        self.assertEqual(occupied.read_bytes(), b"data")

    def test_user_lookup_obstructed(self):
        self.check_obstruction(False, False)

    def test_site_lookup_obstructed(self):
        self.check_obstruction(True, False)

    def test_user_placement_obstructed(self):
        self.check_obstruction(False, True)

    def test_site_placement_obstructed(self):
        self.check_obstruction(True, True)
