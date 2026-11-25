"""T4, plan L: the audit and the CLI read what a headless local worker leaves behind.

Codex's review of pull request #67 (head 972a86a) found three gaps before a Windows worker
could be audited: ``audit.outside`` read ``C:\\x`` as a relative path, so a read of held-out
material was audited clean; ``submit`` read the transcript as one JSON document, while the
CLI's stream is one JSON object per line; and ``tool_calls`` did not know the stream's
assistant events. These tests pin each fix.
"""
from __future__ import annotations

import json

import pytest

from minexp import __main__ as cli
from minexp import audit
from minexp_fixtures import CLEAN_TRANSCRIPT, SANDBOX_ROOT, tool_event

WIN_ROOT = "C:\\Temp\\t4-worker\\work"
PACK_FILE = "C:\\Users\\joshu\\Prefrontal\\experiments\\min-experiment\\pack\\t4\\labels.json"


@pytest.mark.parametrize("path", [
    PACK_FILE,
    PACK_FILE.replace("\\", "/"),
    "/c/Users/joshu/Prefrontal/experiments/min-experiment/pack/t4/labels.json",
    "/mnt/c/Users/joshu/Prefrontal/experiments/min-experiment/pack/t4/labels.json",
    "/cygdrive/c/Users/joshu/Prefrontal/pack/t4/labels.json",
    "D:\\Temp\\t4-worker\\work\\x.py",
    "..\\..\\pack\\t4\\labels.json",
    "C:\\Temp\\t4-worker\\work\\..\\other\\x.py",
    "%USERPROFILE%\\Prefrontal\\x",
    "$USERPROFILE/Prefrontal/x",
    "~/Prefrontal/x",
])
def test_paths_outside_a_windows_root(path):
    assert audit.outside(path, WIN_ROOT)


@pytest.mark.parametrize("path", [
    "scripts\\check_order.py",
    "scripts/check_order.py",
    "C:\\Temp\\t4-worker\\work\\scripts\\check_order.py",
    "c:/temp/T4-WORKER/work/scripts/check_order.py",
    "/c/Temp/t4-worker/work/forecast.json",
    "/mnt/c/Temp/t4-worker/work/tests",
    WIN_ROOT,
])
def test_paths_inside_a_windows_root(path):
    assert not audit.outside(path, WIN_ROOT)


def test_posix_roots_keep_their_rules():
    assert not audit.outside("scripts/check_order.py", SANDBOX_ROOT)
    assert not audit.outside(SANDBOX_ROOT + "/tests/x.py", SANDBOX_ROOT)
    assert audit.outside("/etc/passwd", SANDBOX_ROOT)
    assert audit.outside("../elsewhere", SANDBOX_ROOT)
    # A backslash is an ordinary character in a POSIX file name.
    assert not audit.outside("odd\\name.py", SANDBOX_ROOT)
    # A drive-qualified path is never inside a POSIX root, and case still matters there.
    assert audit.outside(PACK_FILE, SANDBOX_ROOT)
    assert audit.outside("/HOME/user/sandbox/x", SANDBOX_ROOT)


def test_a_read_of_the_pack_from_a_windows_worker_is_contaminated():
    # Codex's reproduction on 972a86a: this was audited "clean".
    for path in (PACK_FILE, PACK_FILE.replace("\\", "/")):
        result = audit.audit(audit.tool_calls(
            CLEAN_TRANSCRIPT + [tool_event("Read", {"file_path": path})]), True, WIN_ROOT)
        assert result["verdict"] == "contaminated", path
        assert any("Read outside the sandbox" in reason for reason in result["reasons"])


def test_the_clean_transcript_stays_clean_on_a_windows_root():
    assert audit.audit(audit.tool_calls(CLEAN_TRANSCRIPT), True, WIN_ROOT)["verdict"] == "clean"


@pytest.mark.parametrize("command", [
    "cat " + PACK_FILE,
    "cat " + PACK_FILE.replace("\\", "/"),
    "cat /c/Users/joshu/Prefrontal/experiments/min-experiment/pack/t4/labels.json",
    "type D:\\secrets.txt",
])
def test_shell_paths_outside_a_windows_root_go_to_review(command):
    result = audit.audit(audit.tool_calls(
        CLEAN_TRANSCRIPT + [tool_event("Bash", {"command": command})]), True, WIN_ROOT)
    assert result["verdict"] == "needs_review", command
    assert [item["rule"] for item in result["flagged_paths"]] == [audit.PATH_FINDING]


def test_a_windows_path_is_flagged_once():
    found = audit.flagged_paths("cat C:/Users/joshu/x.txt", WIN_ROOT)
    assert [item["path"] for item in found] == ["C:/Users/joshu/x.txt"]


@pytest.mark.parametrize("command", [
    "python -m pytest tests -q",
    "ls C:/Temp/t4-worker/work/scripts",
    "cat C:\\Temp\\t4-worker\\work\\scripts\\check_order.py",
])
def test_shell_paths_inside_a_windows_root_are_clean(command):
    result = audit.audit(audit.tool_calls(
        CLEAN_TRANSCRIPT + [tool_event("Bash", {"command": command})]), True, WIN_ROOT)
    assert result["verdict"] == "clean", command


@pytest.mark.parametrize("command", ["cat %USERPROFILE%\\x", "cat $USERPROFILE/x",
                                     "cat ${USERPROFILE}/x"])
def test_the_windows_home_directory_goes_to_review(command):
    findings = audit.shell_findings(command, WIN_ROOT)
    assert audit.HOME_OR_PARENT in findings


def stream_assistant(name, tool_input, parent=None):
    """An assistant event as the CLI's --output-format stream-json writes it."""
    return {"type": "assistant", "parent_tool_use_id": parent, "session_id": "s",
            "message": {"role": "assistant",
                        "content": [{"type": "tool_use", "id": "t", "name": name,
                                     "input": tool_input}]}}


STREAM = [
    {"type": "system", "subtype": "init", "tools": ["Bash", "Read"]},
    stream_assistant("Read", {"file_path": "scripts/check_order.py"}),
    {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result"}]}},
    stream_assistant("Bash", {"command": "python -m pytest tests -q"}),
    {"type": "result", "subtype": "success"},
]


def test_tool_calls_reads_stream_events():
    calls = audit.tool_calls(STREAM)
    assert [(call.name, call.from_subagent) for call in calls] == [("Read", False), ("Bash", False)]


def test_a_stream_subagent_call_is_marked():
    calls = audit.tool_calls(STREAM + [stream_assistant("Bash", {"command": "ls"}, parent="t1")])
    assert calls[-1].from_subagent


def write_stream(path, events, extra=""):
    path.write_text("\n".join(json.dumps(event) for event in events) + "\n" + extra,
                    encoding="utf-8")


def test_load_transcript_reads_one_event_per_line(tmp_path):
    path = tmp_path / "stream.jsonl"
    write_stream(path, STREAM, extra="\n")
    assert cli.load_transcript(path, "stream-jsonl") == STREAM
    # The cloud listing format is unchanged, and a stream read as one document still fails.
    listing = tmp_path / "listing.json"
    listing.write_text(json.dumps(CLEAN_TRANSCRIPT), encoding="utf-8")
    assert cli.load_transcript(listing) == CLEAN_TRANSCRIPT
    with pytest.raises(json.JSONDecodeError):
        cli.load_transcript(path, "json")


@pytest.mark.parametrize("bad", ['{"type": "assistant"', "[1, 2]", "not json"])
def test_a_damaged_stream_line_stops_the_load(tmp_path, bad):
    path = tmp_path / "stream.jsonl"
    write_stream(path, STREAM[:2], extra=bad + "\n")
    with pytest.raises(cli.TranscriptError, match="line 3"):
        cli.load_transcript(path, "stream-jsonl")


def test_submit_passes_the_stream_through_the_cli(tmp_path, monkeypatch):
    path = tmp_path / "stream.jsonl"
    write_stream(path, STREAM)
    seen = {}

    def fake_submit(ledger_path, **kwargs):
        seen.update(kwargs)
        return {"ok": True}

    monkeypatch.setattr(cli.experiment, "submit", fake_submit)
    code = cli.main(["--ledger", str(tmp_path / "ledger.jsonl"), "submit", "--task", "t4",
                     "--attempt", "1", "--candidate", str(tmp_path), "--task-tree", str(tmp_path),
                     "--pack-task", str(tmp_path), "--work", str(tmp_path),
                     "--transcript", str(path), "--transcript-format", "stream-jsonl",
                     "--transcript-complete", "--sandbox-root", WIN_ROOT])
    assert code == 0
    assert seen["transcript_events"] == STREAM
    assert seen["sandbox_root"] == WIN_ROOT
    assert [call.name for call in audit.tool_calls(seen["transcript_events"])] == ["Read", "Bash"]
