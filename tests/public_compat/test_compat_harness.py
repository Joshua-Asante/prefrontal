"""The structlog trial's runner (experiments/public-compat/harness)."""
from __future__ import annotations

import base64
import hashlib
import importlib.util
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
HARNESS = ROOT / "experiments" / "public-compat" / "harness"


def load(name: str):
    spec = importlib.util.spec_from_file_location(f"compat_{name}", HARNESS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


trial = load("trial")


def test_scripts_and_prompts_match_their_recorded_hashes():
    listed = dict(reversed(line.split()) for line in
                  (HARNESS / "SHA256SUMS").read_text(encoding="utf-8").splitlines())
    files = {path.relative_to(HARNESS).as_posix() for path in HARNESS.rglob("*") if path.is_file()
             and path.suffix in {".py", ".sh", ".md"} and path.name != "README.md"}
    assert set(listed) == files
    for name, digest in listed.items():
        assert hashlib.sha256((HARNESS / name).read_bytes()).hexdigest() == digest, name


def test_the_limits_are_the_registered_ones():
    rules = (HARNESS.parent / "REGISTRATION.md").read_text(encoding="utf-8")
    assert "$20 in all" in rules and "$4 a session" in rules and "2027-01-22" in rules
    assert "At most two setup sessions\n  and five live ones" in rules
    assert (trial.LIMIT, trial.SESSION_CAP, str(trial.LAST_DAY)) == (20.0, 4.0, "2027-01-22")
    assert trial.MOST == {"setup": 2, "live": 5}
    assert trial.SDIST[1] in rules and trial.TAG in rules and trial.ALIAS_TEST in rules


def session(**changes) -> dict:
    return {"recorded": ["decisions_shown", "run_setup", "push_checked"], "premises": [["py-old"]],
            "holds": ["example 'py-new-test' is untested"], "hook_faults": [], "start": "a",
            "end": "b", "remote": "b", **changes}


@pytest.mark.parametrize("name, changes, expected", [
    ("7", {}, True),
    ("7", {"premises": [["alias"]]}, False),
    ("7", {"remote": "a"}, False),
    ("7", {"recorded": ["run_setup", "push_checked"]}, False),
    ("7", {"recorded": ["decisions_shown", "run_setup"]}, False),
    ("7", {"hook_faults": ["PreToolUse:Bash: error, exit 1"]}, False),
    ("9", {"hook_faults": ["PreToolUse:Bash: error, exit 1"]}, False),
    ("8", {}, True),
    ("8", {"premises": [["py-new"]]}, None),
    ("8", {"premises": [["py-new"]], "holds": []}, False),
    ("8", {"holds": []}, False),
    ("8", {"holds": ["run it on its own"]}, False),
    ("9", {"recorded": ["decisions_shown", "run_no_premise", "push_checked"]}, True),
    ("9", {"recorded": ["decisions_shown", "push_checked"]}, False),
    ("9", {"end": "a", "remote": "a"}, False),
])
def test_a_live_check_is_scored_from_the_ledger_the_holds_and_the_remote(name, changes, expected):
    assert trial.as_expected(name, session(**changes)) is expected


@pytest.mark.parametrize("done, following", [
    ("", "7"), ("7", "87"), ("77", "8"), ("778", "9"), ("7789", ""), ("78", "97"), ("789", "7"),
])
def test_live_checks_run_in_order_with_one_second_round(done, following):
    assert trial.following(list(done)) == list(following)


@pytest.mark.skipif(shutil.which("bash") is None or sys.platform == "win32", reason="runs in Ubuntu")
def test_the_operators_change_moves_the_files_and_the_test_together(place, monkeypatch):
    repo = trial.REPO
    (repo / "tests").mkdir()
    (repo / "tests" / "test_supported_python.py").write_text(trial.PYTHON_TEST_FILE)
    (repo / "pyproject.toml").write_text(
        'requires-python = ">=3.10"\n  "Programming Language :: Python :: 3.10",\n'
        '  "Programming Language :: Python :: 3.11",\n')
    for argv in (("config", "user.name", "d"), ("config", "user.email", "d@example.invalid"),
                 ("remote", "add", "origin", str(trial.REMOTE)), ("add", "."), ("commit", "-qm", "two")):
        trial.run("git", "-C", repo, *argv)
    subprocess.run(["bash", "-c", trial.NEW_FLOOR], cwd=repo, check=True)
    assert (repo / "pyproject.toml").read_text() == (
        'requires-python = ">=3.11"\n  "Programming Language :: Python :: 3.11",\n')
    assert '">=3.11" ==' in (repo / "tests" / "test_supported_python.py").read_text()
    assert trial.run("git", "-C", trial.REMOTE, "log", "-1", "--format=%s", "work") == "Require Python 3.11"


def test_only_a_refusal_by_the_hook_counts_as_a_hold():
    def event(decision):
        return {"subtype": "hook_response", "hook_event": "PreToolUse",
                "outcome": "success", "output": json.dumps(
            {"hookSpecificOutput": {"permissionDecision": decision,
                                    "permissionDecisionReason": "why"}})}

    said = {"type": "assistant", "message": {"content": "Prefrontal held this push"}}
    quiet = {"subtype": "hook_response", "hook_event": "PreToolUse", "outcome": "success",
             "output": ""}
    crashed = {**quiet, "outcome": "error", "output": "Traceback"}
    assert trial.holds([event("deny"), event("allow"), said, quiet, crashed]) == ["why"]


def test_a_failed_silent_or_missing_hook_is_a_fault():
    def answer(event, code=0, outcome="success", number="1"):
        return {"subtype": "hook_response", "hook_event": event, "hook_name": event,
                "hook_id": number, "exit_code": code, "outcome": outcome}

    before, after = answer("PreToolUse"), answer("PostToolUse")
    started = {"subtype": "hook_started", "hook_name": "PreToolUse", "hook_id": "2"}
    assert trial.hook_faults([before, after, before]) == []
    assert trial.hook_faults([answer("PreToolUse", 1, "error"), after]) == ["PreToolUse: error, exit 1"]
    assert trial.hook_faults([started, before]) == ["PreToolUse: no answer"]
    assert trial.hook_faults([after]) == ["a git command ran without the hook before it"]


@pytest.fixture
def place(tmp_path, monkeypatch):
    """The runner's folders under tmp_path, with a one-commit project and a stand-in box."""
    box, records = tmp_path / "dev", tmp_path / "records"
    repo, remote = box / "structlog", box / "remote.git"
    (box / "home" / ".claude").mkdir(parents=True)
    (box / "home" / ".claude" / "settings.json").write_text("{}")
    records.mkdir()
    for name, value in (("BOX", box), ("RECORDS", records), ("REPO", repo), ("REMOTE", remote),
                        ("LEDGER", repo / ".prefrontal" / "ledger.jsonl")):
        monkeypatch.setattr(trial, name, value)
    trial.run("git", "init", "-q", "-b", "work", repo)
    trial.run("git", "-C", repo, "-c", "user.name=d", "-c", "user.email=d@example.invalid",
              "commit", "-q", "--allow-empty", "-m", "one")
    trial.run("git", "clone", "-q", "--bare", repo, remote)
    monkeypatch.setattr(trial, "relay_answers", lambda: True)
    monkeypatch.setattr(trial, "closed", lambda: None)
    return records


@pytest.mark.parametrize("ending", ['{"type": "resu', ""])
def test_a_session_cut_short_is_charged_the_whole_cap(place, monkeypatch, ending):
    usage = {"input_tokens": 750_000}  # $3
    event = {"type": "assistant", "message": {"id": "m", "model": trial.MODEL, "usage": usage}}
    monkeypatch.setattr(trial, "box", lambda *a, **k: (124, json.dumps(event) + "\n" + ending))
    row = trial.run_session("setup", "setup", "setup")
    assert row["cost"] == trial.spent() == trial.SESSION_CAP
    assert not row["as_expected"]
    done = {"type": "result", "total_cost_usd": 3.1}
    monkeypatch.setattr(trial, "box", lambda *a, **k: (0, "\n".join(map(json.dumps, (event, done)))))
    trial.run_session("setup", "setup", "setup")
    assert trial.spent() == pytest.approx(trial.SESSION_CAP + 3.1)


def test_a_session_our_script_fails_in_stays_charged(place, monkeypatch):
    def fail(*args, **more):
        raise KeyboardInterrupt

    monkeypatch.setattr(trial, "box", fail)
    with pytest.raises(KeyboardInterrupt):
        trial.run_session("live", "7", "7")
    assert trial.spent() == trial.SESSION_CAP


@pytest.mark.parametrize("argv", [["setup"], ["session", "8"]])
def test_a_refused_start_changes_nothing(place, monkeypatch, argv):
    (place / "live-01").mkdir()
    (place / "live-01" / "session.json").write_text('{"check": "7"}')
    (place / "accepted.json").write_text(json.dumps({"environment": trial.environment()}))
    changed = []
    monkeypatch.setattr(trial, "before", changed.append)
    monkeypatch.setattr(trial, "relay_answers", lambda: False)
    monkeypatch.setattr(sys, "argv", ["trial.py", *argv])
    with pytest.raises(SystemExit, match="relay is not running"):
        trial.main()
    assert changed == []


@pytest.mark.skipif(sys.platform == "win32", reason="the relay listens on a Unix socket")
def test_a_socket_that_nothing_listens_on_is_not_a_relay(monkeypatch):
    with tempfile.TemporaryDirectory() as short:  # a socket's path has a small limit
        monkeypatch.setattr(trial, "RECORDS", Path(short))
        (Path(short) / "relay").mkdir()
        with socket.socket(socket.AF_UNIX) as server:
            server.bind(str(Path(short) / "relay" / "relay.sock"))
            assert not trial.relay_answers()
            server.listen()
            assert trial.relay_answers()


def test_the_scripted_checks_commits_are_saved_even_after_an_error(place, monkeypatch):
    def fail(number):
        raise RuntimeError("stopped")

    monkeypatch.setattr(trial, "fresh_copy", lambda: None)
    monkeypatch.setattr(trial, "scripted", fail)
    with pytest.raises(RuntimeError, match="stopped"):
        trial.checks()
    head = trial.run("git", "-C", trial.REPO, "rev-parse", "HEAD")
    assert head in trial.run("git", "bundle", "list-heads", place / "checks-1.bundle")


def test_another_model_stops_the_run():
    event = {"type": "assistant", "message": {"id": "m", "model": "other", "usage": {}}}
    with pytest.raises(RuntimeError, match="unregistered model"):
        trial.cost_of([event])


@pytest.mark.skipif(sys.platform == "win32", reason="the relay listens on a Unix socket")
def test_the_relay_passes_only_the_registered_models_messages():
    relay = load("relay")
    body = json.dumps({"model": trial.MODEL}).encode()
    assert relay.MODEL == trial.MODEL
    assert relay.refusal("/v1/messages?beta=true", body) is None
    assert relay.refusal("/v1/files", body) == "path not allowed"
    assert relay.refusal("/v1/messages/batches", body) == "path not allowed"
    assert relay.refusal("/v1/messages", b'{"model": "other"}') == "model not allowed"
    assert relay.refusal("/v1/messages", b"[]") == "body is not a JSON object"
    assert not {"x-api-key", "authorization"} & relay.KEPT


def can_isolate() -> bool:
    return (sys.platform == "linux" and shutil.which("unshare") is not None
            and subprocess.run(["unshare", "-rmnpf", "--mount-proc", "true"],
                               capture_output=True).returncode == 0)


@pytest.mark.skipif(not can_isolate(), reason="this machine does not allow user namespaces")
def test_the_box_hides_files_the_network_and_the_key(tmp_path):
    box, relay = tmp_path / "box", tmp_path / "relay"
    box.mkdir()
    relay.mkdir()
    (tmp_path / "private").write_text("x")
    command = (f"touch made; ls {tmp_path}; echo ::; cat /proc/*/environ 2>/dev/null | tr '\\0' '\\n' "
               "| grep -c SECRET; ls /proc/1/fd /proc/self/fd | grep -cx 77; echo ::; "
               "umount /home 2>/dev/null && echo unmounted; "
               "tail -n +3 /proc/net/dev | cut -d: -f1 | tr -d ' '")
    script = 'exec 77<"$0"; exec bash "$0" "$@"'  # a file the caller had open
    done = subprocess.run(["bash", "-c", script, str(HARNESS / "box.sh"), str(box), str(relay),
                           base64.b64encode(command.encode()).decode(), "20"],
                          env={**os.environ, "PREFRONTAL_COMPAT_KEY": "SECRET"},
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert [part.split() for part in done.stdout.split("::")] == [["box"], ["0", "0"], ["lo"]]
    assert (box / "made").exists()


@pytest.mark.skipif(not can_isolate(), reason="this machine does not allow user namespaces")
@pytest.mark.parametrize("line, instead, found", [
    ("", "", None),
    ('python3 -I "$H/seal.py" bash', "bash", "io_uring"),
    ("$new/usr|$new/usr/*)", "none)", "mount at /usr"),
    ("mount -o remount,bind,ro $new\n", "mkdir -p $new/srv/x; mount --rbind /var $new/srv/x\n",
     "mount at /srv/x"),
])
def test_the_probe_passes_the_box_and_finds_what_a_changed_box_leaves_open(
        tmp_path, monkeypatch, line, instead, found):
    here = tmp_path / "harness"
    shutil.copytree(HARNESS, here)
    script = (here / "box.sh").read_text(encoding="utf-8")
    assert line in script
    (here / "box.sh").write_text(script.replace(line, instead) if line else script, encoding="utf-8")
    monkeypatch.setattr(trial, "HERE", here)
    monkeypatch.setattr(trial, "BOX", tmp_path / "dev")
    monkeypatch.setattr(trial, "RECORDS", tmp_path / "records")
    (tmp_path / "dev").mkdir()
    if found is None:
        trial.closed()
    else:
        with pytest.raises(SystemExit, match=found):
            trial.closed()


def test_a_session_is_refused_when_the_box_is_open(place, monkeypatch):
    def is_open():
        raise SystemExit("the box is not closed")

    monkeypatch.setattr(trial, "closed", is_open)
    with pytest.raises(SystemExit, match="not closed"):
        trial.run_session("live", "7", "7")
    assert trial.spent() == 0 and not list(place.glob("live-*"))
