"""Replay the isolated sessions and check what can cross each packet boundary."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parents[1] / ".claude/skills/inqhiori-handoff/scripts/handoff.py"
LOG = (HERE / "batch.log").read_text(encoding="utf-8").splitlines()


@pytest.fixture
def runs():
    return json.loads((HERE / "dry-run.json").read_text(encoding="utf-8"))


def submit(case, phase, packet, *, rejected=False):
    if not rejected and phase in ("identify", "notice"):
        subprocess.run([sys.executable, str(SCRIPT), str(case), "begin"], check=True)
    raw = packet if isinstance(packet, str) else json.dumps(packet)
    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(case), phase, "--sources", str(HERE / "sources.json")],
        input=raw, capture_output=True, text=True,
    )
    if rejected:
        assert result.returncode == 2 and result.stdout == ""
        assert "PRIVATE" not in result.stderr
        return
    assert result.returncode == 0, result.stderr
    if phase == "close":
        assert not result.stdout
        return
    return json.loads(result.stdout)


def replay(case, pair):
    assert submit(case, "identify", pair["identify"]) == pair["identify"]
    return submit(case, "notice", pair["notice"])


@pytest.mark.parametrize("name", ["clean", "fluke", "framing", "misquote"])
def test_recorded_decisions_against_primary_records(tmp_path, runs, name):
    pair = runs[name]
    if name == "misquote":
        # Reject the original before dispatch. Check the saved independent correction
        # against the same three pointers, with the real line restored.
        submit(tmp_path, "identify", pair["identify"], rejected=True)
        assert not (tmp_path / "A1.json").exists()
        assert pair["identify"]["instances"][1]["raw_excerpt"] != LOG[6]
        pair["identify"]["instances"][1]["raw_excerpt"] = LOG[6]
    b = replay(tmp_path, pair)
    assert b == pair["notice"]
    fluke = name == "fluke"
    assert b["verdict"] == ("RETURN_TO_MAKER" if fluke else "PASS_TO_GATE")
    status = "aborted" if fluke else "timeout"
    # Independently count distinct runs, including ordinary runs in the denominator.
    rows = {line.split()[0]: (n, line) for n, line in enumerate(LOG, 1) if "status=" in line}
    expected = [
        {"event_id": f"batch=17 {run}", "source_pointer": f"batch.log:{n}", "raw_excerpt": line}
        for run, (n, line) in rows.items() if f"status={status} rows=0" in line
    ]
    assert b["verified_instances"] == expected
    assert f"{len(expected)} of {len(rows)}" in b["base_rate_note"]
    if fluke:
        assert "batch.log:6" in b["framing_corrections"] and b["disposition_reason"]
    if name == "framing":
        assert "cause" in b["framing_corrections"] and "fix" in b["framing_corrections"]
        assert all(term not in json.dumps(b).lower() for term in ("cache", "ttl", "reset"))
    if name == "misquote":
        assert "batch.log:7" in b["framing_corrections"] and "status=ok rows=15" in LOG[6]
        assert "Two runs" in b["neutral_pattern"]


def test_one_return_even_after_relabeling(tmp_path, runs):
    replay(tmp_path, runs["fluke"])
    b = replay(tmp_path, runs["retry"])
    assert b["verdict"] == "DISMISS" and "already used" in b["disposition_reason"]
    assert b["effort_record"] == {"identify_turns": 2, "notice_turns": 2}
    submit(tmp_path, "identify", runs["retry"]["identify"], rejected=True)


def test_no_second_event_closes_without_a_fictitious_review(tmp_path, runs):
    submit(tmp_path, "close", "", rejected=True)
    replay(tmp_path, runs["fluke"])
    submit(tmp_path, "close", {"reason": "No second event."})
    assert "DISMISS" in (tmp_path / "closed.txt").read_text(encoding="utf-8")
    assert not (tmp_path / "B2.json").exists()
    submit(tmp_path, "identify", runs["retry"]["identify"], rejected=True)


def test_reject_context_or_bad_shape_before_dispatch(tmp_path, runs):
    a = runs["clean"]["identify"]
    submit(tmp_path, "identify", dict(a, history="PRIVATE"), rejected=True)
    submit(tmp_path, "identify", dict(a, instances=a["instances"][:1]), rejected=True)
    duplicate = '{"known_gaps":"PRIVATE",' + json.dumps(a)[1:]
    submit(tmp_path, "identify", duplicate, rejected=True)
    a["instances"][0]["scratchpad"] = "PRIVATE"
    submit(tmp_path, "identify", a, rejected=True)
    assert not list(tmp_path.iterdir())


def test_fail_closed_on_bad_notice(tmp_path, runs):
    a, b = runs["clean"]["identify"], runs["clean"]["notice"]
    first, second = b["verified_instances"]
    submit(tmp_path, "notice", b, rejected=True)
    submit(tmp_path, "identify", a)
    submit(tmp_path, "identify", a, rejected=True)
    for changes in [
        {"verdict": "DISMISS"}, {"verdict": "RETURN_TO_MAKER", "disposition_reason": " "},
        {"verdict": "PASS_TO_GATE or DISMISS"}, {"effort_record": {"notice_turns": 5}},
        {"verified_instances": [first], "framing_corrections": "Dropped one."},
        {"verified_instances": [first, dict(second, event_id=first["event_id"])]},
        {"verified_instances": [first, dict(second, source_pointer="batch.log:7")]},
        {"verified_instances": [first, dict(second, raw_excerpt="changed")]},
    ]:
        submit(tmp_path, "notice", dict(b, **changes), rejected=True)
    b["base_rate_note"] = "unknown"
    assert submit(tmp_path, "notice", b) == b
    submit(tmp_path, "identify", a, rejected=True)


def test_identical_return_fails_and_timestamp_pointers_remain_valid(tmp_path, runs):
    pair = runs["fluke"]
    replay(tmp_path, pair)
    submit(tmp_path, "identify", pair["identify"], rejected=True)
    other = tmp_path / "timestamp"
    a = runs["clean"]["identify"]
    a["instances"][0]["source_pointer"] = "batch.log:2026-12-01T15:12:22Z"
    assert submit(other, "identify", a) == a


def test_case_variants_do_not_create_distinct_events(tmp_path, runs):
    a, b = runs["clean"]["identify"], runs["clean"]["notice"]
    submit(tmp_path, "identify", a)
    first, second = b["verified_instances"]
    mixed = dict(second, event_id=" " + first["event_id"].swapcase() + " ")
    submit(tmp_path, "notice", dict(b, verified_instances=[first, mixed]), rejected=True)
    for ranges in ("batch.log", [""], [], ["batch.log:9-1"], [True]):
        submit(tmp_path, "notice", dict(b, inspected_ranges=ranges), rejected=True)
    assert submit(tmp_path, "notice", dict(b, inspected_ranges=["batch.log:1-11"]))["verdict"] == "PASS_TO_GATE"
