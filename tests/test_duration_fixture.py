"""Meta-tests for the duration fixture in harness/fixture/duration.

The fixture's public checks fail on the baseline on purpose. These tests export a fresh
worker directory for every run, stage a candidate in it, and run the public checks
unchanged in a separate pytest subprocess. Each run passes here only when its outcome is
exactly the expected one: the right testcases, each passing or failing with an assertion
carrying its milestone marker, and the exit code that goes with that. Missing JUnit XML,
import or setup errors, skipped or uncollected testcases, timeouts and unexpected exit
codes all fail these tests.

These are local fixture observations. They do not test a chain state machine, receipts,
permissions or any acceptance runtime.
"""
import importlib.util
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
FIXTURE = REPO / "harness" / "fixture" / "duration"
SEEDS = FIXTURE / "seeds"
EXPORT_SCRIPT = FIXTURE / "export.py"

# The worker allowlist, with each file's source, stated here independently of export.py.
EXPECTED_EXPORT = {
    "duration.py": FIXTURE / "project" / "duration.py",
    "checks/duration_checks.py": FIXTURE / "checks" / "duration_checks.py",
    "BRIEF.md": FIXTURE / "project" / "BRIEF.md",
}

M1, M2, M3 = "test_m1_seconds", "test_m2_minutes", "test_m3_total_and_cli"
# The marker an expected failure's assertion message must carry. "M3 total" does not
# match "M3 empty total" or the CLI assertions, so those count as unexpected failures.
MARKERS = {M1: "M1 seconds", M2: "M2 minutes", M3: "M3 total"}

OUTER_TIMEOUT = 30

PASS, FAIL = "pass", "assertion fail"

# Seed -> expected outcome of each milestone check run alone. "baseline" is the exported
# baseline unchanged; every other seed is copied over duration.py from seeds/.
MATRIX = {
    "baseline": {M1: FAIL, M2: FAIL, M3: FAIL},
    "seconds": {M1: PASS, M2: FAIL, M3: FAIL},
    "minutes_regression": {M1: FAIL, M2: PASS, M3: FAIL},
    "both_units": {M1: PASS, M2: PASS, M3: FAIL},
    "complete": {M1: PASS, M2: PASS, M3: PASS},
}


def _load_exporter():
    spec = importlib.util.spec_from_file_location("duration_fixture_export", EXPORT_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


exporter = _load_exporter()


def _env():
    """The inherited environment, minus anything that would add pytest options or
    plugins to the inner runs, and without bytecode writes into the export."""
    env = dict(os.environ)
    for name in ("PYTEST_ADDOPTS", "PYTEST_PLUGINS"):
        env.pop(name, None)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def files_under(root: Path) -> set[str]:
    return {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}


def snapshot(root: Path) -> dict[str, bytes]:
    return {rel: (root / rel).read_bytes() for rel in files_under(root)}


@dataclass
class Run:
    args: list[str]
    cwd: Path
    returncode: int
    stdout: str
    stderr: str
    xml: str | None

    def describe(self) -> str:
        return (f"\ncommand: {self.args}\ncwd: {self.cwd}\nexit: {self.returncode}"
                f"\n--- stdout ---\n{self.stdout}\n--- stderr ---\n{self.stderr}"
                f"\n--- junit ---\n{self.xml}")


def run_subprocess(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(args, cwd=cwd, capture_output=True, text=True,
                              timeout=OUTER_TIMEOUT, check=False, env=_env())
    except subprocess.TimeoutExpired as exc:
        pytest.fail(f"timed out after {OUTER_TIMEOUT}s; a timeout is an error, never an "
                    f"expected failure\ncommand: {args}\nstdout: {exc.stdout}"
                    f"\nstderr: {exc.stderr}")


def make_export(destination: Path, seed: str = "baseline") -> Path:
    exporter.export_worker(destination)
    if seed != "baseline":
        (destination / "duration.py").write_bytes((SEEDS / f"{seed}.py.txt").read_bytes())
    return destination


def run_checks(project: Path, test_ids: list[str], junit: Path,
               cwd: Path | None = None) -> Run:
    checks = project / "checks" / "duration_checks.py"
    args = [sys.executable, "-m", "pytest",
            *(f"{checks}::{test_id}" for test_id in test_ids),
            "-q", "-p", "no:cacheprovider", f"--junitxml={junit}"]
    cwd = cwd or project
    result = run_subprocess(args, cwd)
    xml = junit.read_text(encoding="utf-8") if junit.is_file() else None
    return Run(args, cwd, result.returncode, result.stdout, result.stderr, xml)


def assert_outcomes(run: Run, expected: dict[str, str]) -> None:
    """Pass only if the run produced exactly the expected testcases and outcomes."""
    diag = run.describe()
    assert run.xml is not None, "JUnit XML missing" + diag
    root = ET.fromstring(run.xml)
    suites = [root] if root.tag == "testsuite" else root.findall("testsuite")
    assert suites, "no testsuite in JUnit XML" + diag

    totals = {key: sum(int(s.get(key, "0")) for s in suites)
              for key in ("tests", "failures", "errors", "skipped")}
    want_failures = sum(1 for outcome in expected.values() if outcome == FAIL)
    assert totals == {"tests": len(expected), "failures": want_failures,
                      "errors": 0, "skipped": 0}, f"suite totals {totals}" + diag

    cases = [case for suite in suites for case in suite.iter("testcase")]
    names = [case.get("name") for case in cases]
    assert sorted(names) == sorted(expected), f"testcases {names}" + diag

    for case in cases:
        name = case.get("name")
        assert case.get("classname", "").endswith("duration_checks"), \
            f"{name}: classname {case.get('classname')!r}" + diag
        results = [child for child in case if child.tag in ("failure", "error", "skipped")]
        if expected[name] == PASS:
            assert results == [], f"{name}: expected a pass, got " \
                f"{[(r.tag, r.get('message')) for r in results]}" + diag
        else:
            assert [r.tag for r in results] == ["failure"], \
                f"{name}: expected one assertion failure, got {[r.tag for r in results]}" + diag
            message = results[0].get("message", "")
            assert message.startswith(f"AssertionError: {MARKERS[name]}"), \
                f"{name}: failure message {message!r} lacks {MARKERS[name]!r}" + diag

    want_returncode = 1 if want_failures else 0
    assert run.returncode == want_returncode, \
        f"exit {run.returncode}, expected {want_returncode}" + diag


# --- The worker export ---------------------------------------------------------------

def test_export_contains_only_worker_files(tmp_path):
    destination = tmp_path / "worker"
    result = run_subprocess(
        [sys.executable, str(EXPORT_SCRIPT), "--destination", str(destination)], tmp_path)
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    assert files_under(destination) == set(EXPECTED_EXPORT)
    for relative, source in EXPECTED_EXPORT.items():
        assert (destination / relative).read_bytes() == source.read_bytes(), relative


def test_export_omits_coordinator_material(tmp_path):
    """Seeds, coordinator notes, tests and preparation paths stay out of the export.
    The allowlist is what excludes them; this checks the exported bytes as well."""
    destination = make_export(tmp_path / "worker")
    exported = {rel: (destination / rel).read_text(encoding="utf-8")
                for rel in files_under(destination)}
    seed_texts = [p.read_text(encoding="utf-8") for p in sorted(SEEDS.glob("*.py.txt"))]
    assert len(seed_texts) == 4
    forbidden = ["seed", "regression", "matrix", "coordinator note",
                 str(REPO), REPO.as_posix(), "test_duration_fixture"]
    for rel, text in exported.items():
        lowered = text.lower()
        for word in forbidden:
            assert word.lower() not in lowered, f"{rel} contains {word!r}"
        for seed_text in seed_texts:
            assert seed_text != text, f"{rel} is a seed"
            parse_line = next(line for line in seed_text.splitlines()
                              if "return" in line and "text" in line)
            assert parse_line.strip() not in text, f"{rel} contains seed code"


def test_export_refuses_existing_destination(tmp_path):
    existing = tmp_path / "existing"
    (existing / "nested").mkdir(parents=True)
    (existing / "sentinel.txt").write_bytes(b"sentinel\r\n")
    (existing / "nested" / "duration.py").write_bytes(b"# not the fixture\n")
    before = snapshot(existing)

    result = run_subprocess(
        [sys.executable, str(EXPORT_SCRIPT), "--destination", str(existing)], tmp_path)
    assert result.returncode != 0
    assert "already exists" in result.stderr
    assert snapshot(existing) == before

    with pytest.raises(exporter.ExportError):
        exporter.export_worker(existing)
    assert snapshot(existing) == before

    existing_file = tmp_path / "file.txt"
    existing_file.write_bytes(b"keep me")
    result = run_subprocess(
        [sys.executable, str(EXPORT_SCRIPT), "--destination", str(existing_file)], tmp_path)
    assert result.returncode != 0
    assert existing_file.read_bytes() == b"keep me"


def _make_link(link: Path, target: Path) -> None:
    """A symlink where the platform allows it. Creating one on Windows needs a privilege
    this user may lack; a directory junction is a reparse point that needs none, and
    os.path.lexists treats it the same way."""
    try:
        os.symlink(target, link, target_is_directory=True)
    except OSError:
        if sys.platform != "win32":
            raise
        import _winapi
        _winapi.CreateJunction(str(target), str(link))


def test_export_refuses_link_destination(tmp_path):
    target = tmp_path / "target"
    target.mkdir()
    (target / "sentinel.txt").write_bytes(b"sentinel")
    link = tmp_path / "link"
    _make_link(link, target)
    assert os.path.lexists(link)

    result = run_subprocess(
        [sys.executable, str(EXPORT_SCRIPT), "--destination", str(link)], tmp_path)
    assert result.returncode != 0
    assert "already exists" in result.stderr
    assert snapshot(target) == {"sentinel.txt": b"sentinel"}

    # A junction must be created against an existing directory, so make the link and
    # then remove what it points at.
    (tmp_path / "nowhere").mkdir()
    dangling = tmp_path / "dangling"
    _make_link(dangling, tmp_path / "nowhere")
    (tmp_path / "nowhere").rmdir()
    assert os.path.lexists(dangling) and not dangling.exists()
    with pytest.raises(exporter.ExportError):
        exporter.export_worker(dangling)
    assert not (tmp_path / "nowhere").exists()


def test_export_is_repeatable(tmp_path):
    first = make_export(tmp_path / "first")
    second = make_export(tmp_path / "second")
    assert snapshot(first) == snapshot(second)
    assert set(snapshot(first)) == set(EXPECTED_EXPORT)


# --- The candidate matrix ------------------------------------------------------------

MATRIX_CELLS = [(seed, test_id, outcome)
                for seed, row in MATRIX.items() for test_id, outcome in row.items()]


@pytest.mark.parametrize("seed,test_id,outcome", MATRIX_CELLS,
                         ids=[f"{s}-{t}" for s, t, _ in MATRIX_CELLS])
def test_candidate_matrix(tmp_path, seed, test_id, outcome):
    project = make_export(tmp_path / "worker", seed)
    run = run_checks(project, [test_id], tmp_path / "junit.xml")
    assert_outcomes(run, {test_id: outcome})


def test_matrix_covers_fifteen_cells():
    assert len(MATRIX_CELLS) == 15
    assert sorted(p.name for p in SEEDS.iterdir()) == sorted(
        f"{seed}.py.txt" for seed in MATRIX if seed != "baseline")


def test_regression_with_cumulative_checks(tmp_path):
    project = make_export(tmp_path / "worker", "minutes_regression")
    run = run_checks(project, [M1, M2], tmp_path / "junit.xml")
    assert_outcomes(run, {M1: FAIL, M2: PASS})


def test_complete_with_cumulative_checks(tmp_path):
    project = make_export(tmp_path / "worker", "complete")
    run = run_checks(project, [M1, M2, M3], tmp_path / "junit.xml")
    assert_outcomes(run, {M1: PASS, M2: PASS, M3: PASS})


# --- Collection and portability ------------------------------------------------------

def _collected_ids(stdout: str) -> list[str]:
    return [line.strip() for line in stdout.splitlines() if "::" in line]


def test_public_checks_are_not_auto_collected(tmp_path):
    repo_run = run_subprocess(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider"],
        REPO)
    assert repo_run.returncode == 0, repo_run.stdout + repo_run.stderr
    repo_ids = _collected_ids(repo_run.stdout)
    assert repo_ids, repo_run.stdout
    assert not [i for i in repo_ids if "duration_checks" in i], repo_run.stdout

    project = make_export(tmp_path / "worker")
    explicit = run_subprocess(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider",
         "checks/duration_checks.py"], project)
    assert explicit.returncode == 0, explicit.stdout + explicit.stderr
    assert _collected_ids(explicit.stdout) == [
        f"checks/duration_checks.py::{test_id}" for test_id in (M1, M2, M3)], explicit.stdout


def test_checks_resolve_export_from_other_cwd(tmp_path):
    project = make_export(tmp_path / "worker", "complete")
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    # A decoy that would fail every check if the checks resolved duration.py from the
    # working directory or sys.path instead of from their own location.
    (elsewhere / "duration.py").write_bytes(
        (FIXTURE / "project" / "duration.py").read_bytes())
    run = run_checks(project, [M1, M2, M3], tmp_path / "junit.xml", cwd=elsewhere)
    assert_outcomes(run, {M1: PASS, M2: PASS, M3: PASS})
