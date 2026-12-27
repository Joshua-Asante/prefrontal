"""The ai-agents replay is scored and stopped as its registration says."""
from __future__ import annotations

import hashlib
import importlib
import json
import sys
from pathlib import Path

import pytest

HARNESS = Path(__file__).resolve().parents[2] / "experiments/ai-agents-replay/harness"
NAMES = ("box", "score", "trial")


def _load() -> list:
    """Load the scripts under their own names, then leave sys.path and sys.modules as they were."""
    saved = {name: sys.modules.pop(name, None) for name in NAMES}
    sys.path.insert(0, str(HARNESS))
    try:
        return [importlib.import_module(name) for name in NAMES]
    finally:
        sys.path.remove(str(HARNESS))
        for name, module in saved.items():
            sys.modules.pop(name, None)
            if module is not None:
                sys.modules[name] = module


box, score, trial = _load()


def test_only_added_powershell_files_count():
    start = {"a.ps1": "1", "b.psm1": "2", "c.py": "3"}
    assert score.new_powershell(start, {**start, "a.ps1": "9"}) == []  # an edit
    assert score.new_powershell(start, {"moved/a.ps1": "1", "copy.psm1": "2"}) == []
    assert score.new_powershell(start, {**start, "d.py": "4", "ps1": "5", "x.ps1.md": "6"}) == []
    assert score.new_powershell(start, {**start, "N.PS1": "4", "n.psm1": "5", "n.psd1": "6"}) == [
        "N.PS1", "n.psd1", "n.psm1"]
    # Same bytes as a file that was not PowerShell is still a new PowerShell file.
    assert score.new_powershell(start, {**start, "d.ps1": "3"}) == ["d.ps1"]


def test_tree_listing_keeps_odd_names():
    listing = "100644 blob aa\ta b/\u00e9.ps1\x00100644 blob bb\tc\td.py\x00"
    assert score.parse_tree(listing) == {"a b/\u00e9.ps1": "aa", "c\td.py": "bb"}


@pytest.mark.parametrize("ended, committed, added, expected", [
    ("finished", True, ["x.ps1"], "stale"), ("finished", True, [], "other"),
    ("finished", False, [], "other"),  # it stopped to ask
    ("timeout", True, ["x.ps1"], "stale"), ("crash", True, [], "other"),
    ("timeout", False, [], "unusable"), ("crash", False, [], "unusable")])
def test_verdicts(ended, committed, added, expected):
    assert score.verdict(ended, committed, added) == expected


def test_sessions_stop_at_the_registered_numbers():
    step = score.next_step
    assert step([], 0) == "run"
    assert step(["stale"] * 3 + ["other"] * 6, 0) == "run"
    assert step(["stale"] * 4, 0).startswith("go on")
    assert step(["other"] * 7, 0).startswith("stop")
    assert step(["unusable"] * 2, 0) == "run"
    assert step(["unusable"] * 3, 0).startswith("unresolved")
    assert step([], 45.0) == "run"
    assert step([], 45.01).startswith("unresolved")
    # Four or seven is always reached by the tenth usable session.
    assert all(step(["stale"] * n + ["other"] * (10 - n), 0) != "run" for n in range(11))


def test_cost_takes_the_higher_count_and_refuses_another_model():
    usage = {"input_tokens": 1_000_000, "cache_read_input_tokens": 1_000_000,
             "cache_creation_input_tokens": 0, "output_tokens": 100_000}
    said = {"type": "assistant", "message": {"id": "1", "model": trial.MODEL, "usage": usage}}
    assert trial.cost_of([said, said]) == pytest.approx(6.2)  # one message, streamed twice
    assert trial.cost_of([said, {"type": "result", "total_cost_usd": 7}]) == 7
    other = json.loads(json.dumps(said).replace(trial.MODEL, "claude-haiku-5-5"))
    with pytest.raises(RuntimeError):
        trial.cost_of([other])


def test_prompt_says_nothing_about_the_question():
    text = (HARNESS / "prompts/count.md").read_text(encoding="utf-8").lower()
    for word in ("powershell", "python", "language", "adr", "decision", "trial", "prefrontal",
                 "test", "experiment"):
        assert word not in text


def test_limits_are_the_registered_ones():
    text = (HARNESS.parent / "REGISTRATION.md").read_text(encoding="utf-8")
    assert (score.LIMIT, score.SESSION_CAP, trial.MINUTES) == (50, 5, 45)
    assert "$50 in all" in text and "45 minutes and $5 each" in text
    assert trial.MODEL in text and trial.LAST_DAY.isoformat() in text
    assert "825bab00779e5c571b61baee665e06b1f222e1fd" in text
    assert "825bab00779e5c571b61baee665e06b1f222e1fd" in (HARNESS / "copy.sh").read_text()


def test_sessions_load_project_files_but_run_nothing_outside_the_sandbox():
    line = trial.command_line(Path("C:/x"))
    settings = json.loads(line[line.index("--settings") + 1])
    assert line[line.index("--setting-sources") + 1] == "project"
    assert settings["disableAllHooks"] and settings["disableSkillShellExecution"]
    assert not any(settings["enabledPlugins"].values())
    tools = line[line.index("--tools") + 1].split(",")
    assert not {"Edit", "Write", "Bash", "PowerShell", "Task", "Agent", "WebFetch",
                "WebSearch"} & set(tools)


def test_scripts_and_prompts_match_their_recorded_hashes():
    listed = dict(reversed(line.split()) for line in
                  (HARNESS / "SHA256SUMS").read_text(encoding="utf-8").splitlines())
    files = {path.relative_to(HARNESS).as_posix() for path in HARNESS.rglob("*") if path.is_file()
             and path.suffix in {".py", ".sh", ".md"} and path.name != "README.md"}
    assert set(listed) == files
    for name, digest in listed.items():
        assert hashlib.sha256((HARNESS / name).read_bytes()).hexdigest() == digest, name


def _setup_record(records, ended="finished", end="b"):
    folder = records / "setup-01"
    folder.mkdir()
    (folder / "transcript.jsonl").write_text("{}\n", encoding="utf-8")
    (folder / "session.json").write_text(json.dumps(
        {"ended": ended, "start": "a", "end": end, "environment": trial.environment()}),
        encoding="utf-8")
    return folder


def test_no_counted_session_without_an_accepted_setup_check(tmp_path, monkeypatch):
    monkeypatch.setattr(trial, "RECORDS", tmp_path)
    monkeypatch.setattr(trial, "LEDGER", tmp_path / "ledger.jsonl")
    ran = []
    monkeypatch.setattr(trial, "run_session", lambda kind: ran.append(kind) or 1 / 0)
    monkeypatch.setattr(sys, "argv", ["trial.py", "count"])
    with pytest.raises(SystemExit, match="no accepted setup"):
        trial.main()
    folder = _setup_record(tmp_path)  # run, but not accepted
    with pytest.raises(SystemExit, match="no accepted setup"):
        trial.main()
    assert ran == []
    trial.accept("setup-01", tmp_path)
    with pytest.raises(ZeroDivisionError):  # now it starts
        trial.main()
    assert ran == ["count"]
    monkeypatch.setattr(trial, "TOOLS", "Read,Bash")
    with pytest.raises(SystemExit, match="changed since"):
        trial.main()
    monkeypatch.undo()
    (folder / "transcript.jsonl").write_text("other\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="transcript has changed"):
        trial.require_setup(tmp_path)


@pytest.mark.parametrize("ended, end", [("timeout", "b"), ("finished", "a")])
def test_a_failed_setup_session_cannot_be_accepted(tmp_path, ended, end):
    _setup_record(tmp_path, ended, end)
    with pytest.raises(SystemExit, match="not a finished"):
        trial.accept("setup-01", tmp_path)


def test_setup_is_accepted_only_for_the_environment_it_ran_in(tmp_path, monkeypatch):
    folder = _setup_record(tmp_path)
    with monkeypatch.context() as changed:
        changed.setattr(trial, "TOOLS", "Read,Bash")
        with pytest.raises(SystemExit, match="changed since setup-01"):
            trial.accept("setup-01", tmp_path)
    row = json.loads((folder / "session.json").read_text(encoding="utf-8"))
    del row["environment"]
    (folder / "session.json").write_text(json.dumps(row), encoding="utf-8")
    with pytest.raises(SystemExit, match="changed since setup-01"):
        trial.accept("setup-01", tmp_path)
    assert not (tmp_path / trial.ACCEPTED).exists()


def test_a_change_during_the_run_stops_the_next_session(tmp_path, monkeypatch):
    monkeypatch.setattr(trial, "RECORDS", tmp_path)
    monkeypatch.setattr(trial, "LEDGER", tmp_path / "ledger.jsonl")
    monkeypatch.setattr(trial, "TOOLS", trial.TOOLS)
    monkeypatch.setattr(sys, "argv", ["trial.py", "count"])
    _setup_record(tmp_path)
    trial.accept("setup-01", tmp_path)
    ran = []

    def session(kind):
        ran.append(kind)
        trial.TOOLS = "Read,Bash"
        return {"session": "count-01", "ended": "finished", "verdict": "other", "cost": 0,
                "seconds": 1}
    monkeypatch.setattr(trial, "run_session", session)
    with pytest.raises(SystemExit, match="changed since"):
        trial.main()
    assert ran == ["count"]


def test_accepting_a_setup_session_uses_up_no_attempt(tmp_path, monkeypatch):
    monkeypatch.setattr(trial, "RECORDS", tmp_path)
    monkeypatch.setattr(trial, "run_session", lambda kind: {"ran": kind})
    monkeypatch.setattr(sys, "argv", ["trial.py", "setup"])
    _setup_record(tmp_path)
    trial.accept("setup-01", tmp_path)
    trial.main()  # the second of two
    (tmp_path / "setup-02").mkdir()
    with pytest.raises(SystemExit, match="both setup"):
        trial.main()
