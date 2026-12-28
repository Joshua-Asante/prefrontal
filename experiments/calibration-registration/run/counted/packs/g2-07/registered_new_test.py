from __future__ import annotations

from pathlib import Path

import pytest

from platformdirs.unix import Unix


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    # XDG variables only take POSIX absolute paths, so drive the Unix defaults through the home directory instead.
    for var in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME", "XDG_STATE_HOME"):
        monkeypatch.delenv(var, raising=False)
    for var in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(var, str(tmp_path / "home"))
    # The runtime directory has no home default, and a missing XDG_RUNTIME_DIR is accepted as is. On Windows the
    # drive-less POSIX path resolves against the current drive.
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("XDG_RUNTIME_DIR", (tmp_path / "home" / "run").as_posix().removeprefix(tmp_path.drive))
    return tmp_path / "home"


@pytest.mark.usefixtures("home")
def test_place_file_creates_nested_parents() -> None:
    dirs = Unix("app")
    name = Path(*["nested"] * 12, "app.toml")
    path = dirs.place_config_file(name)
    assert path == dirs.user_config_path / name
    assert path.parent.is_dir()
