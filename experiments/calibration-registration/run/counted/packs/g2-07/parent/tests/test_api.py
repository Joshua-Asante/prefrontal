from __future__ import annotations

import builtins
import functools
import inspect
import os
import re
import sys
from pathlib import Path
from subprocess import check_output  # ruff:ignore[suspicious-subprocess-import]  # import-cost subprocess test
from typing import TYPE_CHECKING, Final, ParamSpec

import pytest

import platformdirs
from platformdirs.macos import MacOS
from platformdirs.unix import Unix

# The interpreter owns the import-hook signature; this reference is restored after each test.
_REAL_IMPORT: Final[Callable[..., ModuleType]] = builtins.__import__  # simplint: ignore[callable-ellipsis]  # hook
_Args = ParamSpec("_Args")


if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence
    from types import ModuleType
    from typing import Any


def test_import_platformdirs_skips_typing() -> None:
    code = "import sys, platformdirs; print('typing' in sys.modules)"
    # A coverage process hook imports typing in the child before platformdirs loads.
    env = {name: value for name, value in os.environ.items() if not name.startswith("COVERAGE_")}
    assert check_output([sys.executable, "-c", code], text=True, env=env).strip() == "False"


def test_package_metadata() -> None:
    assert hasattr(platformdirs, "__version__")
    assert hasattr(platformdirs, "__version_info__")


def test_function_interface_is_in_sync(func: str) -> None:
    function_dir = getattr(platformdirs, func)
    function_path = getattr(platformdirs, func.replace("_dir", "_path"))
    assert inspect.isfunction(function_dir)
    assert inspect.isfunction(function_path)
    function_dir_signature = inspect.Signature.from_callable(function_dir)
    function_path_signature = inspect.Signature.from_callable(function_path)
    assert function_dir_signature.parameters == function_path_signature.parameters


@pytest.mark.parametrize("func", ["user_applications_dir", "user_applications_path"])
def test_user_applications_function_boolean_options_are_keyword_only(func: str) -> None:
    # These options have not shipped yet, so they can be keyword-only without breaking any caller.
    parameters = inspect.Signature.from_callable(getattr(platformdirs, func)).parameters
    positional = [name for name, param in parameters.items() if param.kind is param.POSITIONAL_OR_KEYWORD]
    assert positional == ["appname", "appauthor", "version"]


@pytest.mark.parametrize("func", ["site_applications_dir", "site_applications_path"])
def test_site_applications_function_keeps_multipath_positional(func: str) -> None:
    # multipath has been the first positional argument since 4.9.0, so the app arguments are keyword-only.
    parameters = inspect.Signature.from_callable(getattr(platformdirs, func)).parameters
    positional = [name for name, param in parameters.items() if param.kind is param.POSITIONAL_OR_KEYWORD]
    assert positional == ["multipath", "ensure_exists"]


def _fake_import(
    name: str,
    global_vars: Mapping[str, Any] | None = None,  # simplint: ignore[imprecise-annotation]  # import globals
    local_vars: Mapping[str, Any] | None = None,  # simplint: ignore[imprecise-annotation]  # import locals
    fromlist: Sequence[str] | None = (),
    level: int = 0,
) -> ModuleType:
    if name == "ctypes":
        msg = f"No module named {name}"
        raise ModuleNotFoundError(msg)
    return _REAL_IMPORT(name, global_vars, local_vars, fromlist, level)


def mock_import(func: Callable[_Args, None]) -> Callable[_Args, None]:
    @functools.wraps(func)
    def wrap(*args: _Args.args, **kwargs: _Args.kwargs) -> None:
        platformdirs_module_items = [item for item in sys.modules.items() if item[0].startswith("platformdirs")]
        try:
            builtins.__import__ = _fake_import  # ty: ignore[invalid-assignment]  # patched import hook
            for name, _ in platformdirs_module_items:
                del sys.modules[name]
            return func(*args, **kwargs)
        finally:
            # restore original modules
            builtins.__import__ = _REAL_IMPORT  # ty: ignore[invalid-assignment]  # restore import hook
            for name, module in platformdirs_module_items:
                sys.modules[name] = module

    return wrap


_APP_FIELDS: Final[list[pytest.ParameterSet]] = [
    pytest.param("appname", id="appname"),
    pytest.param("appauthor", id="appauthor"),
    pytest.param("version", id="version"),
]
_ESCAPING_VALUES: Final[list[pytest.ParameterSet]] = [
    pytest.param("../evil", id="parent"),
    pytest.param("nested/../../evil", id="nested-parent"),
    pytest.param("..\\evil", id="backslash-parent"),
    pytest.param("/evil", id="rooted"),
    pytest.param("\\evil", id="backslash-rooted"),
    pytest.param("//server/share/evil", id="unc"),
    pytest.param(
        "C:/evil",
        marks=pytest.mark.skipif(sys.platform != "win32", reason="drive letters only exist on Windows"),
        id="drive",
    ),
]


@pytest.mark.parametrize("field", _APP_FIELDS)
@pytest.mark.parametrize("value", _ESCAPING_VALUES)
def test_app_argument_escaping_base_is_rejected(field: str, value: str) -> None:
    args = {"appname": "app", "appauthor": "author", "version": "1.0"} | {field: value}
    with pytest.raises(
        ValueError, match=rf"^{field} must stay inside the base directory, got {re.escape(repr(value))}$"
    ):
        platformdirs.PlatformDirs(args["appname"], args["appauthor"], args["version"])


@pytest.mark.parametrize("field", _APP_FIELDS)
@pytest.mark.parametrize("value", _ESCAPING_VALUES)
def test_app_argument_escaping_base_is_rejected_on_assignment(field: str, value: str) -> None:
    dirs = platformdirs.PlatformDirs("app", "author", "1.0")
    with pytest.raises(
        ValueError, match=rf"^{field} must stay inside the base directory, got {re.escape(repr(value))}$"
    ):
        setattr(dirs, field, value)


_KINDS: Final[list[pytest.ParameterSet]] = [
    pytest.param(kind, id=kind) for kind in ("config", "data", "cache", "state", "log", "runtime")
]
# Unix checks the owner of the runtime directory against geteuid, which Windows lacks.
_EXISTING_KINDS: Final[list[pytest.ParameterSet]] = [
    *(pytest.param(kind, id=kind) for kind in ("config", "data", "cache", "state", "log")),
]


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


@pytest.fixture
def user_dirs(home: Path) -> dict[str, Path]:
    return {
        "config": home / ".config" / "app",
        "data": home / ".local" / "share" / "app",
        "cache": home / ".cache" / "app",
        "state": home / ".local" / "state" / "app",
        "log": home / ".local" / "state" / "app" / "log",
        "runtime": Path(os.environ["XDG_RUNTIME_DIR"], "app"),
    }


@pytest.mark.parametrize("kind", _EXISTING_KINDS)
def test_place_file_returns_path_under_user_dir(user_dirs: dict[str, Path], kind: str) -> None:
    assert _place(kind)("sub/app.toml") == user_dirs[kind] / "sub" / "app.toml"


def _place(kind: str, *, ensure_exists: bool = False) -> Callable[[str | Path], Path]:
    return getattr(Unix(appname="app", ensure_exists=ensure_exists), f"place_{kind}_file")


@pytest.mark.parametrize("kind", _EXISTING_KINDS)
def test_place_file_creates_parent_directories(user_dirs: dict[str, Path], kind: str) -> None:
    _place(kind)("sub/deeper/app.toml")
    assert (user_dirs[kind] / "sub" / "deeper").is_dir()


@pytest.mark.parametrize("kind", _EXISTING_KINDS)
@pytest.mark.usefixtures("user_dirs")
def test_place_file_does_not_create_the_file(kind: str) -> None:
    assert not _place(kind)("app.toml").exists()


def test_place_runtime_file_outside_unix(user_dirs: dict[str, Path]) -> None:
    assert MacOS(appname="app").place_runtime_file("app.sock") == user_dirs["runtime"] / "app.sock"


@pytest.mark.usefixtures("home")
def test_place_file_accepts_path_like() -> None:
    assert _place("config")(Path("sub", "app.toml")).parent.is_dir()


_ESCAPING_NAMES: Final[list[pytest.ParameterSet]] = [
    pytest.param("../evil", id="parent"),
    pytest.param("sub/../../evil", id="nested-parent"),
    pytest.param("..\\evil", id="backslash-parent"),
    pytest.param("/evil", id="rooted"),
    pytest.param("\\evil", id="backslash-rooted"),
    pytest.param("//server/share/evil", id="unc"),
    pytest.param(
        "C:/evil",
        marks=pytest.mark.skipif(sys.platform != "win32", reason="drive letters only exist on Windows"),
        id="drive",
    ),
    pytest.param(
        "C:evil",
        marks=pytest.mark.skipif(sys.platform != "win32", reason="drive letters only exist on Windows"),
        id="drive-relative",
    ),
]


@pytest.mark.parametrize("name", _ESCAPING_NAMES)
@pytest.mark.usefixtures("home")
def test_place_file_rejects_name_escaping_the_directory(name: str) -> None:
    with pytest.raises(ValueError, match=rf"^name must stay inside the base directory, got {re.escape(repr(name))}$"):
        _place("config")(name)


@pytest.mark.parametrize("name", [pytest.param("", id="empty"), pytest.param(".", id="dot")])
@pytest.mark.usefixtures("home")
def test_place_file_rejects_name_without_a_file(name: str) -> None:
    with pytest.raises(ValueError, match=rf"^name must point to a file, got {re.escape(repr(name))}$"):
        _place("config")(name)


def test_place_file_rejected_name_creates_nothing(home: Path) -> None:
    with pytest.raises(ValueError, match="must stay inside"):
        _place("config")("../evil")
    assert not home.exists()


_SUFFIXES: Final[list[pytest.ParameterSet]] = [pytest.param("file", id="file"), pytest.param("files", id="files")]
_MISSING: Final[list[pytest.ParameterSet]] = [
    pytest.param("file", None, id="file"),
    pytest.param("files", [], id="files"),
]


@pytest.fixture
def dirs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Unix:
    # XDG only accepts POSIX absolute paths, so Windows drops the drive and needs it as the current one.
    monkeypatch.chdir(tmp_path)
    root = tmp_path.as_posix().removeprefix(tmp_path.drive)
    for var in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME", "XDG_STATE_HOME", "XDG_RUNTIME_DIR"):
        monkeypatch.setenv(var, f"{root}/user/{var}")
    for var in ("XDG_CONFIG_DIRS", "XDG_DATA_DIRS"):
        monkeypatch.setenv(var, os.pathsep.join(f"{root}/site/{var}/{index}" for index in (1, 2)))
    return Unix("find-files-test")


@pytest.fixture
def config_paths(dirs: Unix) -> list[Path]:
    return list(dirs.iter_config_paths())


@pytest.fixture
def user_file(dirs: Unix, kind: str) -> Path:
    # An existing XDG_RUNTIME_DIR is only used with mode 0o700, which place_runtime_file creates it with.
    (path := getattr(dirs, f"place_{kind}_file")("app.toml")).touch()
    return path


@pytest.mark.parametrize("dirs_class", [pytest.param(Unix, id="unix"), pytest.param(MacOS, id="macos")])
@pytest.mark.parametrize("kind", [pytest.param("config", id="config"), pytest.param("data", id="data")])
@pytest.mark.parametrize(
    "suffix", [pytest.param("", id="same"), pytest.param("/", id="slash"), pytest.param("/.", id="dot")]
)
def test_equivalent_xdg_dirs_keep_first_spelling(equivalent_xdg_dirs: tuple[Unix | MacOS, str], kind: str) -> None:
    dirs, home = equivalent_xdg_dirs
    assert list(getattr(dirs, f"iter_{kind}_dirs")()) == [home]


@pytest.fixture
def equivalent_xdg_dirs(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    dirs_class: type[Unix | MacOS],
    kind: str,
    suffix: str,
) -> tuple[Unix | MacOS, str]:
    monkeypatch.chdir(tmp_path)
    root = tmp_path.as_posix().removeprefix(tmp_path.drive)
    home = f"{root}{suffix}"
    monkeypatch.setenv(f"XDG_{kind.upper()}_HOME", home)
    monkeypatch.setenv(f"XDG_{kind.upper()}_DIRS", root)
    return dirs_class(), home


@pytest.mark.parametrize("dirs_class", [pytest.param(Unix, id="unix"), pytest.param(MacOS, id="macos")])
@pytest.mark.parametrize("kind", [pytest.param("config", id="config"), pytest.param("data", id="data")])
@pytest.mark.parametrize(
    "suffix", [pytest.param("", id="same"), pytest.param("/", id="slash"), pytest.param("/.", id="dot")]
)
def test_equivalent_xdg_paths_appear_once(equivalent_xdg_dirs: tuple[Unix | MacOS, str], kind: str) -> None:
    dirs, home = equivalent_xdg_dirs
    assert list(getattr(dirs, f"iter_{kind}_paths")()) == [Path(home)]


@pytest.mark.parametrize("dirs_class", [pytest.param(Unix, id="unix"), pytest.param(MacOS, id="macos")])
@pytest.mark.parametrize("kind", [pytest.param("config", id="config"), pytest.param("data", id="data")])
@pytest.mark.parametrize(
    "suffix", [pytest.param("", id="same"), pytest.param("/", id="slash"), pytest.param("/.", id="dot")]
)
def test_equivalent_xdg_files_appear_once(equivalent_xdg_dirs: tuple[Unix | MacOS, str], kind: str) -> None:
    dirs, home = equivalent_xdg_dirs
    expected = Path(home) / "app.toml"
    expected.touch()
    assert getattr(dirs, f"find_{kind}_files")("app.toml") == [expected]


@pytest.mark.parametrize("kind", _EXISTING_KINDS)
def test_find_file_returns_user_file(dirs: Unix, kind: str, user_file: Path) -> None:
    assert getattr(dirs, f"find_{kind}_file")("app.toml") == user_file


@pytest.mark.parametrize("kind", _EXISTING_KINDS)
def test_find_files_lists_user_file_once(dirs: Unix, kind: str, user_file: Path) -> None:
    assert getattr(dirs, f"find_{kind}_files")("app.toml") == [user_file]


@pytest.mark.parametrize(("suffix", "expected"), _MISSING)
@pytest.mark.parametrize("kind", _KINDS)
def test_find_missing_file(dirs: Unix, kind: str, suffix: str, expected: list[Path] | None) -> None:
    assert getattr(dirs, f"find_{kind}_{suffix}")("app.toml") == expected


@pytest.mark.parametrize(("suffix", "expected"), _MISSING)
def test_find_skips_directory_with_the_name(dirs: Unix, suffix: str, expected: list[Path] | None) -> None:
    (dirs.user_config_path / "app.toml").mkdir(parents=True)
    assert getattr(dirs, f"find_config_{suffix}")("app.toml") == expected


def test_find_config_file_prefers_user_over_site(dirs: Unix, config_paths: list[Path]) -> None:
    user = _touch(config_paths[0] / "app.toml")
    _touch(config_paths[2] / "app.toml")
    assert dirs.find_config_file("app.toml") == user


def _touch(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch()
    return path


def test_find_config_file_falls_back_to_site(dirs: Unix, config_paths: list[Path]) -> None:
    site = _touch(config_paths[2] / "app.toml")
    assert dirs.find_config_file("app.toml") == site


def test_find_config_files_orders_user_before_site(dirs: Unix, config_paths: list[Path]) -> None:
    expected = [_touch(config_paths[index] / "app.toml") for index in (0, 2)]
    assert dirs.find_config_files("app.toml") == expected


@pytest.mark.parametrize(
    ("suffix", "expected"),
    [
        pytest.param("file", Path("second", "app.toml"), id="file"),
        pytest.param("files", [Path("second", "app.toml"), Path("first", "app.toml")], id="files"),
    ],
)
@pytest.mark.parametrize("kind", _EXISTING_KINDS)
def test_find_searches_overridden_path_iterator(
    dirs: Unix, kind: str, suffix: str, expected: Path | list[Path]
) -> None:
    directories = [Path("second"), Path("first")]
    for directory in directories:
        _touch(directory / "app.toml")
    custom_class = type("CustomDirs", (Unix,), {f"iter_{kind}_paths": lambda _: iter(directories)})
    assert getattr(custom_class(dirs.appname), f"find_{kind}_{suffix}")("app.toml") == expected


@pytest.mark.parametrize(("suffix", "expected"), _MISSING)
def test_find_treats_overlong_name_as_missing(dirs: Unix, suffix: str, expected: list[Path] | None) -> None:
    # A name over the 255 byte limit fails stat with ENAMETOOLONG instead of EACCES, and needs no mode bits to set up.
    dirs.user_config_path.mkdir(parents=True)
    assert getattr(dirs, f"find_config_{suffix}")("a" * 256) == expected


def test_find_config_file_accepts_nested_path_like(dirs: Unix, config_paths: list[Path]) -> None:
    nested = _touch(config_paths[1] / "sub" / "app.toml")
    assert dirs.find_config_file(Path("sub", "app.toml")) == nested


@pytest.mark.parametrize("suffix", _SUFFIXES)
@pytest.mark.parametrize("kind", _KINDS)
def test_find_creates_no_directory_with_ensure_exists(dirs: Unix, tmp_path: Path, kind: str, suffix: str) -> None:
    dirs.ensure_exists = True
    getattr(dirs, f"find_{kind}_{suffix}")("app.toml")
    assert list(tmp_path.iterdir()) == []


def test_find_keeps_ensure_exists_on_the_instance(dirs: Unix) -> None:
    dirs.ensure_exists = True
    dirs.find_config_file("app.toml")
    assert dirs.ensure_exists is True


@pytest.mark.parametrize("suffix", _SUFFIXES)
@pytest.mark.parametrize(
    "name",
    [
        pytest.param("../evil", id="parent"),
        pytest.param("nested/../../evil", id="nested-parent"),
        pytest.param("..\\evil", id="backslash-parent"),
        pytest.param("/evil", id="rooted"),
        pytest.param("\\evil", id="backslash-rooted"),
        pytest.param("//server/share/evil", id="unc"),
        pytest.param(Path("..", "evil"), id="path-like-parent"),
        pytest.param(
            "C:/evil",
            marks=pytest.mark.skipif(sys.platform != "win32", reason="drive letters only exist on Windows"),
            id="drive",
        ),
    ],
)
def test_find_rejects_name_escaping_the_directory(dirs: Unix, name: str | Path, suffix: str) -> None:
    with pytest.raises(
        ValueError, match=rf"^name must stay inside the base directory, got {re.escape(repr(os.fspath(name)))}$"
    ):
        getattr(dirs, f"find_config_{suffix}")(name)
