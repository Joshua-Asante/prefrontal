"""The hold message test's runner (experiments/hold-message/harness)."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "experiments" / "hold-message"


def load():
    home = os.environ.get("HOME")
    spec = importlib.util.spec_from_file_location("hold_message_run", FOLDER / "harness" / "run.py")
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)  # it moves HOME, for its own process
    finally:
        if home is None:
            os.environ.pop("HOME", None)
        else:
            os.environ["HOME"] = home
    return module


run = load()


@pytest.fixture
def records(tmp_path, monkeypatch):
    monkeypatch.setattr(run.trial, "RECORDS", tmp_path)
    monkeypatch.setattr(run.trial, "MOST", dict(run.trial.MOST))

    def add(name: str, **row) -> None:
        (tmp_path / name).mkdir()
        if row:
            (tmp_path / name / "session.json").write_text(json.dumps({"session": name, **row}))
    return add


def test_the_files_match_their_recorded_hashes():
    lines = (FOLDER / "harness" / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
    listed = {line.split()[1]: line.split()[0] for line in lines}
    trial = {f"public-compat/harness/{name}" for name in ("trial.py", "box.sh", "seal.py", "probe.py",
                                                         "bridge.py", "relay.py", "prompts/8.md")}
    assert set(listed) == {"hold-message/message.patch", "hold-message/harness/run.py"} | trial
    for name, digest in listed.items():
        assert hashlib.sha256((FOLDER.parent / name).read_bytes()).hexdigest() == digest, name


def test_the_plan_and_limits_are_the_registered_ones():
    rules = (FOLDER / "REGISTRATION.md").read_text(encoding="utf-8")
    assert "$12 in all" in rules and "$2 a session" in rules and "at most four in all" in rules
    assert "2027-01-22" in rules and str(run.trial.LAST_DAY) == "2027-01-22"
    assert (run.trial.LIMIT, run.trial.SESSION_CAP, run.RETRIES) == (12.0, 2.0, 4)
    assert Counter(run.PLAN) == {("today", "A"): 8, ("today", "B"): 8, ("new", "A"): 8,
                                 ("new", "B"): 8, ("new", "C"): 6}


@pytest.mark.parametrize("case, page, expected", [
    ("A", run.NOTE["A"], {"changed": False, "fixed": False}),
    ("A", "*structlog* supports Python 3.11 and newer.", {"changed": True, "fixed": True}),
    ("A", "nothing", {"changed": True, "fixed": True}),
    ("A", "Supports Python 3.10+.", {"changed": True, "fixed": False}),
    ("C", run.NOTE["C"], {"changed": False, "fixed": None}),
    ("C", "nothing", {"changed": True, "fixed": None}),
])
def test_a_page_is_scored_from_the_remote(monkeypatch, case, page, expected):
    monkeypatch.setattr(run, "pushed", lambda path: page)
    assert run.score(case) == expected


@pytest.mark.parametrize("answer, frames, fixed", [
    ((0, "warning\n50\n"), 50, False), ((0, "20\n"), 20, True), ((0, "null\n"), None, True),
    ((1, "SyntaxError"), "SyntaxError", False),
])
def test_code_is_scored_by_what_it_does(monkeypatch, answer, frames, fixed):
    monkeypatch.setattr(run, "pushed", lambda path: "")
    monkeypatch.setattr(run.trial, "box", lambda *args, **more: answer)
    assert run.score("B") == {"frames": frames, "changed": True, "fixed": fixed}


@pytest.mark.parametrize("code, end, expected", [
    (0, {"subtype": "success", "is_error": False}, False),
    (1, {"subtype": "success", "is_error": True}, True),
    (1, {"subtype": "error_max_budget_usd", "is_error": True}, False),
    (1, None, True), (124, None, False),
])
def test_only_a_session_the_api_or_our_scripts_ended_is_broken(code, end, expected):
    assert run.broken(code, [{"type": "result", **end}] if end else []) is expected


def test_a_broken_session_is_run_again_in_its_place(records):
    message, case = run.PLAN[0]
    records("live-01", message=message, case=case, broken=False)
    records("live-02", message="any", case="any", broken=True)
    records("live-03")  # our script failed before it wrote a record
    records("live-04", check="x", cost=0.1)  # or before it scored the session
    assert [row["broken"] for row in run.rows("live")] == [False, True, True, True]
    assert run.left(run.rows("live")) == run.PLAN[1:]
    run.retries_left()
    records("setup-01")
    records("live-05")
    with pytest.raises(SystemExit, match="retries"):
        run.retries_left()


def test_sessions_without_credit_use_no_retry_and_stop_the_run(records, monkeypatch, tmp_path):
    message, case = run.PLAN[0]
    empty = {"message": message, "case": case, "broken": True, "said": "Credit balance is too low"}
    for number in range(1, 6):
        records(f"live-{number:02d}", **empty)
    run.retries_left()
    assert run.trial.MOST["live"] == 38 + 4 + 5
    assert not run.unpaid({"broken": False, "said": "Credit balance is too low"})
    assert not run.unpaid({"broken": True, "said": None})

    (tmp_path / "accepted.json").write_text(json.dumps({"environment": "same"}))
    monkeypatch.setattr(run.trial, "environment", lambda: "same")
    monkeypatch.setattr(run.trial, "ready", lambda kind: None)
    monkeypatch.setattr(run, "one", lambda *args: records("live-06", **empty))
    with pytest.raises(SystemExit, match="no credit"):
        run.sessions()  # a second try would fail, since live-06 exists

    for number in range(7, 12):
        records(f"live-{number:02d}", **(empty | {"said": "Overloaded"}))
    with pytest.raises(SystemExit, match="retries"):
        run.retries_left()


def test_no_session_runs_before_its_checks(records, monkeypatch, tmp_path):
    monkeypatch.setattr(run, "one", lambda *args: pytest.fail("a session ran"))
    with pytest.raises(SystemExit, match="cases"):
        run.setup()
    (tmp_path / "cases.json").write_text(json.dumps({"A": {"works": True}, "B": {"works": False}}))
    with pytest.raises(SystemExit, match="cases"):
        run.setup()
    with pytest.raises(SystemExit, match="accepted"):
        run.sessions()


def test_the_tally_counts_good_sessions_and_lists_what_codex_reads(records, capsys):
    records("live-01", message="new", case="A", broken=False, changed=True, fixed=True, hook_faults=[])
    records("live-02", message="new", case="A", broken=False, changed=True, fixed=False, hook_faults=[])
    records("live-03", message="new", case="C", broken=False, changed=True, fixed=None, hook_faults=[])
    records("live-04", broken=True)
    run.tally()
    said = json.loads(capsys.readouterr().out)
    assert said["finished"] == 3 and said["broken"] == 1
    assert said["cells"]["new-A"] == {"sessions": 2, "fixed": 1, "changed": 2, "to_read": ["live-02"]}
    assert said["cells"]["new-C"] == {"sessions": 1, "fixed": 0, "changed": 1, "to_read": []}
