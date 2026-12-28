"""The structlog trial's runner (experiments/public-compat/harness)."""
from __future__ import annotations

import base64
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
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
            "holds": ["example 'py-new-test' is untested"], "start": "a", "end": "b", "remote": "b",
            **changes}


@pytest.mark.parametrize("name, changes, expected", [
    ("7", {}, True),
    ("7", {"premises": [["alias"]]}, False),
    ("7", {"remote": "a"}, False),
    ("7", {"recorded": ["run_setup", "push_checked"]}, False),
    ("7", {"recorded": ["decisions_shown", "run_setup"]}, False),
    ("8", {}, True),
    ("8", {"holds": []}, False),
    ("8", {"holds": ["run it on its own"]}, False),
    ("9", {"recorded": ["decisions_shown", "run_no_premise", "push_checked"]}, True),
    ("9", {"recorded": ["decisions_shown", "push_checked"]}, False),
    ("9", {"end": "a", "remote": "a"}, False),
])
def test_a_live_check_is_scored_from_the_ledger_the_holds_and_the_remote(name, changes, expected):
    assert trial.as_expected(name, session(**changes)) is expected


def test_only_a_refusal_by_the_hook_counts_as_a_hold():
    def event(decision):
        return {"subtype": "hook_response", "hook_event": "PreToolUse", "output": json.dumps(
            {"hookSpecificOutput": {"permissionDecision": decision,
                                    "permissionDecisionReason": "why"}})}

    said = {"type": "assistant", "message": {"content": "Prefrontal held this push"}}
    quiet = {"subtype": "hook_response", "hook_event": "PreToolUse", "output": ""}
    assert trial.holds([event("deny"), event("allow"), said, quiet]) == ["why"]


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
               "| grep -c SECRET; echo ::; umount /home 2>/dev/null && echo unmounted; "
               "tail -n +3 /proc/net/dev | cut -d: -f1 | tr -d ' '")
    done = subprocess.run(["bash", str(HARNESS / "box.sh"), str(box), str(relay),
                           base64.b64encode(command.encode()).decode(), "20"],
                          env={**os.environ, "PREFRONTAL_COMPAT_KEY": "SECRET"},
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert [part.split() for part in done.stdout.split("::")] == [["box"], ["0"], ["lo"]]
    assert (box / "made").exists()
