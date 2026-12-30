"""Exercise dispatch scope, process lifecycle and the two-stage Observation protocol."""

import importlib.util
import json
import subprocess
import sys
import time
from pathlib import Path
from unittest.mock import patch

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / ".claude/skills/inqhiori-handoff/scripts"


def module(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / (name + ".py"))
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


with patch.dict(sys.modules, handoff=module("handoff")):
    channel = module("channel")


def test_role_scope(tmp_path):
    assert all(len(channel.INPUTS[r]) == 1 for r in
               ("notice", "hypothesize", "plan-check", "observation", "integrate", "gate"))
    record = channel.handoff.record
    record(tmp_path, "start", None, tier="light")
    grants = {"identify": ["discovery"]}
    with pytest.raises(ValueError, match="source grant"):
        channel.dispatch(tmp_path, {}, {"discovery":"d", "results":"r"}, grants, print)
    with pytest.raises(ValueError, match="source grant"):
        channel.dispatch(tmp_path, {}, {}, grants, print)


@pytest.mark.parametrize("exit_condition", ["ok", "worker crash", "timeout", "wrong policy"])
def test_automatic_cleanup_and_isolation(monkeypatch, exit_condition):
    calls = []
    uid = ""
    cid = "d" * 64
    def fake(*args):
        nonlocal uid
        calls.append(args)
        if args[0] == "image":
            return "runtime"
        if args[0] == "create":
            for flag in ("--network=none", "--read-only", "--cap-drop=ALL", "--security-opt=no-new-privileges",
                         "--pull=never", "--log-driver=none", "--ipc=private"):
                assert flag in args
            uid = args[args.index("--user") + 1]
            assert int(uid.split(":")[0]) >= 10000
            assert "private-record" not in repr(args)
            return cid
        if args[0] == "inspect":
            if exit_condition == "wrong policy":
                return "missing"
            return f"{cid} none true {uid} 134217728 1000000000 16 [ALL] [no-new-privileges] none 0 false private private"
        assert args == ("rm", "--force", cid)
    monkeypatch.setattr(channel, "docker", fake)
    payload = {"originals": {"source": "private-record"}, "targets": ["source"]}
    order = []
    def communicate(proc, data, deadline):
        order.append(data)
        if data == payload:
            return b'{"ready":true}'
        if data == "go":
            if exit_condition == "timeout":
                raise TimeoutError()
            if exit_condition == "worker crash":
                raise EOFError()
            return b'{"count":1}'
        if data == {"E": "checked"}:
            return b'{"loaded":true}'
        assert data == "compare"
        return b'{"ok":true}'
    monkeypatch.setattr(channel, "exchange", communicate)
    def unlock(raw):
        assert json.loads(raw) == {"count":1}
        order.append("committed")
        return {"E":"checked"}
    def run():
        return channel.isolated("def run(data): pass", payload, lambda x: None, lambda: None,
                                unlock, lambda raw,end:json.loads(raw))
    with patch.object(channel.subprocess, "Popen") as create:
        create.return_value.wait.return_value = 0
        create.return_value.stdout.read.return_value = b""
        if exit_condition == "ok":
            assert run() == {"ok":True}
            assert order == [payload, "go", "committed", {"E":"checked"}, "compare"]
        else:
            with pytest.raises({"worker crash": EOFError, "timeout": TimeoutError,
                                "wrong policy":ValueError}[exit_condition]):
                run()
            assert "committed" not in order
            if exit_condition == "wrong policy":
                create.assert_not_called()
    assert calls[-1] == ("rm", "--force", cid)


@pytest.mark.skipif(sys.platform != "linux", reason="production launcher uses Linux anonymous pipes")
@pytest.mark.parametrize("behavior", ["reply", "exit", "timeout"])
def test_anonymous_pipe_delivery_and_early_exit(behavior):
    command = {"reply":"print(input())", "exit":"input()",
               "timeout":"input(); import time; time.sleep(5)"}[behavior]
    with subprocess.Popen([sys.executable, "-I", "-B", "-c", command],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=0) as proc:
        try:
            data = {"example": "X" * 20000}
            deadline = time.monotonic() + (.2 if behavior == "timeout" else 3)
            if behavior == "reply":
                assert json.loads(channel.exchange(proc, data, deadline)) == data
            else:
                with pytest.raises(EOFError if behavior == "exit" else TimeoutError):
                    channel.exchange(proc, data, deadline)
        finally:
            if proc.poll() is None:
                proc.kill()


@pytest.mark.skipif(sys.platform != "linux", reason="requires Linux process protection")
def test_coordinator_can_keep_case_off_shared_filesystem(tmp_path):
    # Confine the supervisor process only. Never alter the pytest process.
    code = """
import runpy, sys, json
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).parent))
archive = {}
case = runpy.run_path(sys.argv[1])['PrivateCase']('audit', archive.__setitem__)
record = runpy.run_path(sys.argv[2])['record']
record(case, 'start', None)
record(case, 'close', json.dumps({'reason':'Stop.'}))
assert set(archive) == {'case.json', 'closed.txt'}
assert (case / 'case.json').read_text('utf-8') == archive['case.json'].decode()
try:
    record(case, 'close', json.dumps({'reason':'Rewrite.'}))
except ValueError:
    pass
else:
    raise AssertionError('duplicate closure')
"""
    subprocess.run([sys.executable, "-I", "-B", "-c", code, str(SCRIPTS / "channel.py"),
                    str(SCRIPTS / "handoff.py")], cwd=tmp_path, check=True)
    assert not list(tmp_path.iterdir())
