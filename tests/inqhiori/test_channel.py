"""Exercise the actual one-shot transport, including the Linux denial controls."""

import ctypes.util
import json
import runpy
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

CHANNEL = Path(__file__).resolve().parents[2] / ".claude/skills/inqhiori-handoff/scripts/channel.py"
serve = runpy.run_path(str(CHANNEL))["serve"]


def test_checker_cannot_receive_extra_packet(tmp_path):
    with pytest.raises(ValueError, match="wrong role inputs"):
        serve(tmp_path, "notice", "role", {"identify": {}, "history": {}}, {}, print)
    assert not list(tmp_path.iterdir())


@pytest.mark.skipif(sys.platform != "linux" or not ctypes.util.find_library("seccomp"),
                    reason="requires Linux libseccomp")
def test_one_use_blind_tally_and_automatic_transfer(tmp_path):
    events = []
    def call(action, raw=b"", success=True):
        if success:
            deadline = time.monotonic() + 3
            while not (tmp_path / (action + ".out")).exists() and time.monotonic() < deadline:
                time.sleep(.01)
        proc = subprocess.run([sys.executable, "-I", "-B", str(CHANNEL), str(tmp_path), action],
                              input=raw, capture_output=True, timeout=4)
        assert (proc.returncode == 0) == success, proc.stderr
        return proc.stdout
    data = {"run": "a" * 20000}
    with ThreadPoolExecutor() as pool:
        job = pool.submit(serve, tmp_path, "observation", "role", {"investigation": {"execution": "COMPLETE"}},
                          data, lambda *args: events.append(args), 8)
        assert json.loads(call("read")) == {"role.md": "role", "originals": data}
        assert all(p.is_fifo() for p in tmp_path.iterdir())
        call("read", success=False)
        call("packet", success=False)
        call("reply", b"{}", success=False)
        call("tally", b'{"count":1}')
        assert json.loads(call("packet")) == {"investigation": {"execution": "COMPLETE"}}
        raw = b'{"verdict": "DISMISS"}\n'
        call("reply", raw)
        assert job.result() == raw
        call("reply", raw, success=False)
    assert [row[0] for row in events] == ["read", "tally", "packet", "reply"]
    assert not list(tmp_path.iterdir())


@pytest.mark.skipif(sys.platform != "linux", reason="requires Linux process protection")
def test_coordinator_can_keep_case_off_shared_filesystem(tmp_path):
    # Confine the supervisor process only. Never alter the pytest process.
    code = """
import runpy, sys, json
from pathlib import Path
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
    subprocess.run([sys.executable, "-I", "-B", "-c", code, str(CHANNEL),
                    str(CHANNEL.with_name("handoff.py"))], cwd=tmp_path, check=True)
    assert not list(tmp_path.iterdir())
