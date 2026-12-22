"""Reconcile actual ledger files and process boundaries. All repositories are disposable."""
from __future__ import annotations

import io
import json
import subprocess
import sys
from contextlib import redirect_stdout
from datetime import datetime
from itertools import product
from pathlib import Path

import pytest

from attention import __main__ as attention
from judgment import __main__ as cli
from judgment import history
from worldview import ledger

ROOT = Path(__file__).resolve().parents[2]
SCOPE = "compatibility"
TIME = "2026-12-21T01:00:00Z"
LATER = "2026-12-21T02:00:00Z"
LATEST = "2026-12-21T03:00:00Z"


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=fixture",
                           "-c", "user.email=test@example.invalid", *args],
                          text=True, capture_output=True, check=True).stdout.strip()


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "-q")
    (tmp_path / "sample.py").write_bytes(b"def test_clock(): pass\n")
    git(tmp_path, "add", "sample.py")
    git(tmp_path, "commit", "-qm", "fixture")
    return tmp_path


def invoke(repo, command, event=None, *, scope=SCOPE, status=0, fresh=False, plain=False):
    args = [command, "--repo", str(repo)]
    if command == "brief":
        args.extend(["--scope", scope])
    else:
        args.extend(["--input", "-"])
    if not plain:
        args.append("--json")
    data = json.dumps(event)
    if fresh:
        proc = subprocess.run([sys.executable, "-m", "judgment", *args],
                              cwd=ROOT, input=data, encoding="utf-8", capture_output=True)
        code, out = proc.returncode, proc.stdout
        assert code == status, (out, proc.stderr)
    else:
        old = sys.stdin
        sys.stdin = io.StringIO(data)
        try:
            with redirect_stdout(io.StringIO()) as capture:
                code = cli.main(args)
            out = capture.getvalue()
        finally:
            sys.stdin = old
        assert code == status, out
    return out if plain else json.loads(out)


def direction(version=1, direction="work", scope=SCOPE):
    return {"scope": scope, "version": version, "direction": direction,
            "source": f"operator/message/{version}"}


def plan(repo, scope=SCOPE, version=1, mode="work", run=None, budget="project",
         limit=3, **changes):
    instruction = direction(version, mode, scope)
    instruction.pop("scope")
    return {
        "type": "plan", "scope": scope, "instruction": instruction,
        "run": run, "budget": {"id": budget, "limit": limit},
        "facts": {
            "goal": "Deliver the matrix", "step": "Write the report", "authorized": True,
            "owed": ["matrix.csv"], "revision": git(repo, "rev-parse", "HEAD"),
            "decision": "settled", **changes,
        },
    }


def record(repo, kind, scope=SCOPE, **data):
    return invoke(repo, "record", {"scope": scope, "type": kind, **data})


def attempt(repo, identity="attempt-1", outcome="failed", scope=SCOPE, **changes):
    event = {"id": identity, "variant": "fix", "outcome": outcome, "ref": "agent/log",
             **changes}
    return record(repo, "attempt", scope, **event)


def observation(repo, identity="obs-1", outcome="usable", origin="snapshot",
                scope=SCOPE, **changes):
    event = {"id": identity, "outcome": outcome, "origin": origin, "ref": "fixture/1",
             "observed_at": TIME, "received_at": LATER,
             "revision": git(repo, "rev-parse", "HEAD"), **changes}
    return record(repo, "observation", scope, **event)


def log(repo):
    return repo / ".prefrontal" / "ledger.jsonl"


def test_fresh_process_recovers_partial_delivery_and_never_reissues_it(repo):
    event = plan(repo)
    assert invoke(repo, "record", event, fresh=True)["recorded"]
    attempt(repo)
    observation(repo)
    record(repo, "request", id="save", deliverable="matrix.csv")
    assert invoke(repo, "brief")["action"] == "confirm"  # Request alone proves no effect.
    record(repo, "taken", id="save", ref="agent/wrote-file", at=TIME)
    record(repo, "effect", id="save", outcome="partial", ref="check/3-rows", at=LATER)
    before = invoke(repo, "brief")
    assert before["action"] == "confirm" and before["owed"] == ["matrix.csv"]
    assert not before["instruction_checked"] and before["remaining"] == 2
    assert before["pending"] == ["save"]
    assert before["observations"][0]["id"] == "obs-1"
    assert before["actions"][0]["effect"]["outcome"] == "partial"
    original = log(repo).read_bytes()
    resumed = invoke(repo, "resume", direction(), fresh=True)
    for key in ("scope", "goal", "step", "instruction", "observations", "remaining", "pending",
                "trigger", "action", "actions", "revision", "owed", "seq"):
        assert resumed[key] == before[key], key
    assert resumed["instruction_checked"]
    assert log(repo).read_bytes() == original
    assert len(ledger.read(log(repo))) == 6
    record(repo, "effect", id="save", outcome="delivered", ref="check/8-rows", at=LATEST)
    again = record(repo, "effect", id="save", outcome="delivered", ref="check/copy", at=LATEST)
    assert again["duplicate"]
    done = invoke(repo, "resume", direction(), fresh=True)
    assert done["action"] == "finish" and not done["pending"] and not done["owed"]
    assert len(done["actions"]) == 1 and done["actions"][0]["effect"]["ref"] == "check/copy"
    assert done["remaining"] == 2 and done["seq"] == 8


def test_evidence_of_nonexecution_releases_only_the_request_and_retains_the_debt(repo):
    invoke(repo, "record", plan(repo))
    attempt(repo, outcome="abandoned")
    record(repo, "request", id="save", deliverable="matrix.csv")
    assert invoke(repo, "resume", direction(), fresh=True)["action"] == "confirm"
    evidence = {"id": "save", "at": LATER, "ref": "check/never-started"}
    record(repo, "not_taken", **evidence)
    assert record(repo, "not_taken", **evidence)["duplicate"]
    state = invoke(repo, "resume", direction(), fresh=True)
    assert state["action"] == "proceed" and not state["pending"]
    assert state["owed"] == ["matrix.csv"] and state["remaining"] == 2
    assert state["actions"][0]["taken"] is None and state["actions"][0]["effect"] is None
    assert evidence["ref"] in invoke(repo, "brief", plain=True)
    assert record(repo, "taken", id="save", ref="agent/conflict", at=TIME)["conflicts"]
    assert invoke(repo, "brief")["action"] == "hold"


def test_nonexecution_cannot_substitute_for_stop_evidence(repo):
    invoke(repo, "record", plan(repo))
    invoke(repo, "resume", direction(2, "stop"))
    event = {"scope": SCOPE, "type": "not_taken", "id": "stop/2", "at": LATER, "ref": "request"}
    assert invoke(repo, "record", event, status=2)["error"]
    state = invoke(repo, "brief")
    assert state["pending"] == ["stop/2"] and not state["shutdown_confirmed"]


@pytest.mark.parametrize("limits", [{"limit": 1}, {"deadline": "2001-01-01T00:00:00Z"}])
def test_limit_does_not_erase_an_in_flight_attempt_or_a_completed_delivery(repo, limits):
    invoke(repo, "record", plan(repo, **limits))
    attempt(repo, outcome="started")
    during = invoke(repo, "resume", direction(), fresh=True)
    assert during["action"] == "confirm" and during["missing"] == ["attempt-1"]
    record(repo, "request", id="export", deliverable="matrix.csv")
    record(repo, "taken", id="export", ref="writer/log", at=TIME)
    attempt(repo, outcome="completed")
    pending = invoke(repo, "brief")
    assert pending["action"] == "confirm" and pending["pending"] == ["export"]
    record(repo, "effect", id="export", ref="reader/all", at=LATER, outcome="delivered")
    closed = invoke(repo, "resume", direction(), fresh=True)
    assert not closed["owed"] and not closed["pending"] and closed["action"] == "finish"
    assert closed["remaining"] == during["remaining"]
    assert "finish" in invoke(repo, "brief", plain=True)
    assert invoke(repo, "resume", direction(2, "stop"))["action"] == "stop"


@pytest.mark.parametrize("outcome, expected", [("usable", "finish"), ("unusable", "park")])
def test_conclusive_prefix_survives_a_later_measurement_error(repo, outcome, expected):
    invoke(repo, "record", plan(repo, decision="open", owed=[],
                                batch={"rule": "count", "needed": 2, "total": 3}))
    for i in (1, 2):
        observation(repo, identity=f"reading-{i}", outcome=outcome)
    assert invoke(repo, "brief")["action"] == expected
    observation(repo, identity="late-error", outcome="error", observed_at=LATER)
    state = invoke(repo, "resume", direction(), fresh=True)
    assert state["action"] == expected
    assert any("late-error" in warning for warning in state["warnings"])
    assert state["latest_observation"]["outcome"] == "error"


@pytest.mark.parametrize("kind", ["source", "cohort"])
def test_candidate_arrival_calls_for_assessment_instead_of_another_source(repo, kind):
    candidate = {"kind": kind, "origin": "source-B"}
    event = plan(repo, decision="open", owed=[], candidate=candidate)
    invoke(repo, "record", event)
    observation(repo, origin="source-A")
    assert invoke(repo, "brief")["action"] == "proceed"
    observation(repo, identity="arrival", origin="source-B")
    state = invoke(repo, "resume", direction(), fresh=True)
    assert state["action"] == "check" and "source-B" in state["reason"]
    assert "arrival" in state["reason"] and not state["pending"]
    assert "source-B" in invoke(repo, "brief", plain=True)
    assert observation(repo, identity="arrival", origin="source-B", ref="mirror")["duplicate"]
    assert invoke(repo, "record", event)["duplicate"]
    assert invoke(repo, "brief")["action"] == "check"
    # A new request for the same underlying origin would be a repeat.
    updated = plan(repo, step="Try a third endpoint", owed=[], decision="open", candidate=candidate)
    invoke(repo, "record", updated)
    assert invoke(repo, "brief")["action"] == "redirect"


def test_candidate_already_in_history_cannot_be_made_independent_by_a_copy(repo):
    invoke(repo, "record", plan(repo, decision="open", owed=[]))
    observation(repo, origin="source-A")
    observation(repo, identity="existing", origin="source-B")
    invoke(repo, "record", plan(repo, decision="open", owed=[],
                                candidate={"kind": "source", "origin": "source-B"}))
    observation(repo, identity="copy", origin="source-B", ref="mirror")
    assert invoke(repo, "resume", direction())["action"] == "redirect"


@pytest.mark.parametrize("kind", ["source", "cohort"])
@pytest.mark.parametrize("version", [1, 2])
def test_arrival_survives_new_instruction_and_revision_until_proposal_changes(repo, kind, version):
    candidate = {"kind": kind, "origin": "source-B"}
    facts = {"candidate": candidate, "owed": [], "decision": "open"}
    invoke(repo, "record", plan(repo, **facts))
    observation(repo, origin="source-A")
    observation(repo, identity="arrival", origin="source-B")
    assert "arrival" in invoke(repo, "brief")["reason"]
    if version == 2:
        assert not invoke(repo, "resume", direction(2))["instruction_checked"]
        invoke(repo, "record", plan(repo, version=version, **facts))
        refreshed = invoke(repo, "resume", direction(version), fresh=True)
        assert refreshed["action"] == "check" and "arrival" in refreshed["reason"]
    git(repo, "commit", "-q", "--allow-empty", "-m", "changed")
    assert invoke(repo, "brief")["action"] == "recheck"
    invoke(repo, "record", plan(repo, version=version, **facts))
    updated = invoke(repo, "resume", direction(version), fresh=True)
    assert updated["action"] == "check" and "arrival" in updated["reason"]
    assert updated["latest_observation"] is None  # Neither old observation belongs to HEAD.
    assert "revision" in updated["trigger"].lower()
    note = "Original observation may be stale"
    invoke(repo, "record", plan(repo, version=version, assessment=note, **facts))
    assert invoke(repo, "brief")["action"] == "check"
    # Withdraw the retrieval proposal explicitly. A note alone is not an outcome.
    invoke(repo, "record", plan(repo, version=version, owed=[], decision="open", assessment=note,
                                step="Compare the changed code with the original observation"))
    next_step = invoke(repo, "resume", direction(version))
    assert next_step["action"] == "proceed" and next_step["assessment"] == note
    assert len(next_step["observations"]) == 2


def test_distinct_origin_at_an_older_revision_still_informs_provenance(repo):
    invoke(repo, "record", plan(repo, decision="open", owed=[]))
    observation(repo, origin="source-A")
    git(repo, "commit", "-q", "--allow-empty", "-m", "updated")
    invoke(repo, "record", plan(repo, decision="open", owed=[],
                                candidate={"kind": "source", "origin": "source-B"}))
    assert invoke(repo, "brief")["action"] == "proceed"
    observation(repo, identity="arrival", origin="source-B")
    state = invoke(repo, "resume", direction(), fresh=True)
    assert state["action"] == "check" and "arrival" in state["reason"]
    assert state["latest_observation"]["id"] == "arrival"


def test_arrival_survives_an_authorized_reopen_until_the_candidate_changes(repo):
    def proposal(origin, kind="source", version=3):
        return plan(repo, version=version, mode="work" if version == 1 else "reopen",
                    decision="open", owed=[], candidate={"kind": kind, "origin": origin})

    invoke(repo, "record", proposal("B", version=1))
    observation(repo, origin="A")
    observation(repo, origin="B", identity="arrival")
    invoke(repo, "resume", direction(2, "stop"))
    record(repo, "taken", id="stop/2", at=TIME, ref="agent/stop")
    record(repo, "effect", id="stop/2", at=LATER, outcome="stopped", ref="check/exit")
    invoke(repo, "record", proposal("B"))
    state = invoke(repo, "resume", direction(3, "reopen"), fresh=True)
    assert state["action"] == "check" and "arrival" in state["reason"]
    for origin, kind, expected in [("B", "cohort", "redirect"), ("A", "source", "redirect"),
                                   ("C", "source", "proceed")]:
        invoke(repo, "record", proposal(origin, kind))
        assert invoke(repo, "brief")["action"] == expected


def test_failed_comparator_does_not_count_as_a_second_origin(repo):
    invoke(repo, "record", plan(repo, decision="open", owed=[],
                                candidate={"kind": "source", "origin": "B"}))
    observation(repo, origin="A", outcome="error")
    observation(repo, origin="B", identity="only-valid", observed_at=LATER)
    state = invoke(repo, "resume", direction())
    assert state["action"] == "redirect"
    assert any("obs-1" in warning for warning in state["warnings"])


def test_saved_stop_is_reported_even_if_there_is_no_head_yet(repo, tmp_path_factory):
    target = tmp_path_factory.mktemp("unborn")
    git(target, "init", "-q")
    invoke(target, "record", plan(repo))
    stop = direction(2, "stop")
    state = invoke(target, "resume", stop, status=2, fresh=True)
    saved = ledger.read(log(target))
    assert [row["body"]["type"] for row in saved] == ["plan", "stop"]
    assert state["action"] == "stop" and state["recorded"] is True and state["error"]
    message = invoke(target, "resume", stop, status=2, plain=True, fresh=True)
    assert "stop is recorded" in message.lower() and "immediately" in message.lower()
    for read in (invoke(target, "brief", status=2), invoke(target, "resume", direction(), status=2)):
        assert read["action"] == "stop" and read["recorded"] is True and read["scope"] == SCOPE
    assert ledger.read(log(target)) == saved
    git(target, "commit", "--allow-empty", "-qm", "first")
    resumed = invoke(target, "resume", direction(), fresh=True)
    assert resumed["action"] == "stop" and resumed["pending"] == ["stop/2"]
    assert not resumed["shutdown_confirmed"]


def test_direct_stop_via_record_survives_failure_to_store_it(repo):
    instruction = direction(2, "stop")
    scope = instruction.pop("scope")
    event = {"type": "stop", "scope": scope, "instruction": instruction}
    state = invoke(repo, "record", event, status=2, fresh=True)
    assert state["action"] == "stop" and state["recorded"] is False
    assert "missing plan" in state["error"]
    assert not log(repo).exists()


def test_stop_write_error_before_first_byte_also_means_unknown(repo, monkeypatch):
    invoke(repo, "record", plan(repo))
    path = log(repo)
    original = path.read_bytes()
    open_file = Path.open

    def fail_append(file, mode="r", *args, **kwargs):
        if file == path and mode == "a":
            raise PermissionError("test append denied")
        return open_file(file, mode, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "open", fail_append)
        state = invoke(repo, "resume", direction(2, "stop"), status=2)
    assert state["action"] == "stop" and state["recorded"] is None
    assert "test append denied" in state["error"]
    assert path.read_bytes() == original and len(ledger.read(path)) == 1


def test_rejected_events_do_not_change_an_existing_stop(repo):
    invoke(repo, "record", plan(repo))
    invoke(repo, "resume", direction(2, "stop"))
    record(repo, "taken", id="stop/2", at=LATER, ref="agent/stop")
    original = log(repo).read_bytes()
    stale = invoke(repo, "resume", direction(1, "stop"), status=2)
    assert stale["action"] == "stop" and stale["recorded"] is False
    invalid = {"type": "effect", "scope": SCOPE, "id": "stop/2", "at": TIME,
               "ref": "check/before-stop", "outcome": "stopped"}
    assert "preceding action" in invoke(repo, "record", invalid, status=2)["error"]
    state = invoke(repo, "brief")
    assert state["action"] == "stop" and not state["shutdown_confirmed"]
    assert state["pending"] == ["stop/2"] and log(repo).read_bytes() == original


@pytest.mark.parametrize("command", ["resume", "record"])
def test_interrupted_stop_anchor_update_reports_unknown_persistence(repo, monkeypatch, command):
    invoke(repo, "record", plan(repo))
    path = log(repo)
    anchor = path.with_name("ledger.jsonl.head")
    original = anchor.read_bytes()
    replace = ledger.os.replace

    def interrupt(source, destination):
        if Path(destination) == anchor:
            raise OSError("interrupted anchor replacement")
        return replace(source, destination)

    stop = direction(2, "stop")
    if command == "record":
        scope = stop.pop("scope")
        stop = {"type": "stop", "scope": scope, "instruction": stop}
    with monkeypatch.context() as patch:
        patch.setattr(ledger.os, "replace", interrupt)
        result = invoke(repo, command, stop, status=2)
    assert json.loads(path.read_text(encoding="utf-8").splitlines()[-1])["body"]["type"] == "stop"
    assert anchor.read_bytes() == original
    assert result["action"] == "stop" and result["recorded"] is None
    assert "interrupted anchor" in result["error"]
    assert "unconfirmed" in cli.render(result).lower()
    with pytest.raises(ledger.LedgerError):
        ledger.read(path)
    before = path.read_bytes()
    assert invoke(repo, "resume", direction(2, "stop"), status=2)["action"] == "stop"
    assert path.read_bytes() == before


def test_newer_stop_for_same_work_needs_one_confirmed_exit_and_keeps_history(repo):
    invoke(repo, "record", plan(repo))
    invoke(repo, "resume", direction(2, "stop"))
    record(repo, "taken", id="stop/2", ref="agent/first", at=TIME)
    record(repo, "effect", id="stop/2", ref="check/still-running", at=LATER, outcome="failed")
    again = invoke(repo, "resume", direction(3, "stop"))
    assert again["pending"] == ["stop/3"] and not again["shutdown_confirmed"]
    assert "confirm" in invoke(repo, "record", plan(repo, version=4, mode="reopen"), status=2)["error"]
    record(repo, "taken", id="stop/3", ref="agent/second", at=LATER)
    record(repo, "effect", id="stop/3", ref="check/exited", at=LATEST, outcome="stopped")
    stopped = invoke(repo, "resume", direction(3, "stop"), fresh=True)
    assert stopped["shutdown_confirmed"] and not stopped["pending"]
    assert [a["effect"]["outcome"] for a in stopped["actions"]] == ["failed", "stopped"]
    invoke(repo, "record", plan(repo, version=4, mode="reopen"))
    reopened = invoke(repo, "resume", direction(4, "reopen"), fresh=True)
    assert reopened["action"] == "proceed" and reopened["owed"] == ["matrix.csv"]


def test_confirmed_old_stop_cannot_satisfy_a_newer_stop(repo):
    invoke(repo, "record", plan(repo, limit=0))
    mismatch = invoke(repo, "resume", direction(2))
    assert mismatch["action"] == "check" and not mismatch["instruction_checked"]
    assert any("no new" in warning.lower() for warning in mismatch["warnings"])
    invoke(repo, "resume", direction(2, "stop"))
    record(repo, "taken", id="stop/2", ref="agent/stopped", at=TIME)
    record(repo, "effect", id="stop/2", ref="check/stopped", at=LATER, outcome="stopped")
    again = invoke(repo, "resume", direction(3, "stop"), fresh=True)
    assert again["pending"] == ["stop/3"] and not again["shutdown_confirmed"]
    reopen = plan(repo, version=4, mode="reopen", limit=0)
    assert "confirm" in invoke(repo, "record", reopen, status=2)["error"]


@pytest.mark.parametrize("kind", ["source", "cohort"])
def test_common_origin_cannot_supply_independent_evidence(repo, kind):
    for origin, expected in [("source-A", "redirect"), ("source-B", "proceed")]:
        scope = "independence-" + origin
        event = plan(repo, scope, owed=[], decision="open",
                     candidate={"kind": kind, "origin": origin})
        invoke(repo, "record", event)
        observation(repo, scope=scope, origin="source-A")
        result = invoke(repo, "resume", direction(scope=scope))
        assert result["action"] == expected
        if expected == "redirect":
            assert "source-A" in result["reason"]


def test_wait_until_release_except_for_an_explicit_poll(repo):
    for scope, date, poll, expected in [
        ("unreleased", "2099-01-02T12:30:00Z", False, "wait"),
        ("cadence", "2099-01-02T12:30:00Z", True, "proceed"),
        ("released", "2001-01-02T12:30:00Z", False, "proceed"),
    ]:
        event = plan(repo, scope, owed=["poll"] if poll else [], decision="open",
                     quiet={"until": date, "poll_owed": poll})
        invoke(repo, "record", event)
        result = invoke(repo, "resume", direction(scope=scope))
        assert result["action"] == expected
        if expected == "wait":
            assert date in result["trigger"]


def test_attempts_share_one_allowance_across_variants_threads_and_scopes(repo):
    for scope in [SCOPE, "variant"]:
        invoke(repo, "record", plan(repo, scope, limit=2))
    invoke(repo, "record", plan(repo, "unrelated", budget="other"))
    attempt(repo, outcome="started")
    attempt(repo, outcome="failed")
    assert attempt(repo)["duplicate"]
    assert invoke(repo, "resume", direction(), fresh=True)["remaining"] == 1
    assert invoke(repo, "brief", scope="variant")["action"] == "proceed"
    attempt(repo, "attempt-2", "abandoned", scope="variant", variant="parallel")
    for scope in [SCOPE, "variant"]:
        state = invoke(repo, "resume", direction(scope=scope))
        assert state["action"] == "stop" and state["remaining"] == 0
        assert len(state["attempts"]) == 2
        assert state["last_change_seq"] == state["seq"]
    assert invoke(repo, "brief", scope="unrelated")["remaining"] == 3
    assert invoke(repo, "brief", scope="unrelated")["action"] == "proceed"
    assert "budget" in invoke(repo, "record", plan(repo, version=2, budget="fresh"),
                              status=2)["error"]


def test_stop_precedes_old_plan_and_survives_restart_until_new_authority(repo):
    invoke(repo, "record", plan(repo))
    invoke(repo, "record", plan(repo, "separate", budget="other"))
    attempt(repo)
    assert invoke(repo, "resume", direction())["action"] == "proceed"
    stopped = invoke(repo, "resume", direction(2, "stop"), fresh=True)
    assert stopped["action"] == "stop" and stopped["pending"] == ["stop/2"]
    assert not stopped["shutdown_confirmed"]
    assert invoke(repo, "resume", direction(2, "stop"))["seq"] == stopped["seq"]
    assert invoke(repo, "resume", direction(), fresh=True)["action"] == "stop"
    assert invoke(repo, "brief", scope="separate")["action"] == "proceed"
    assert "stop" in invoke(repo, "record", plan(repo, version=3), status=2)["error"]
    record(repo, "taken", id="stop/2", ref="agent/stop", at=TIME)
    assert not invoke(repo, "brief")["shutdown_confirmed"]
    record(repo, "effect", id="stop/2", outcome="stopped", ref="check/exited", at=LATER)
    confirmed = invoke(repo, "brief", fresh=True)
    assert confirmed["shutdown_confirmed"] and confirmed["action"] == "stop"
    assert confirmed["owed"] == ["matrix.csv"]
    invoke(repo, "record", plan(repo, version=3, mode="reopen"))
    reopened = invoke(repo, "resume", direction(3, "reopen"))
    assert reopened["action"] == "proceed" and reopened["remaining"] == 2


def test_changed_direction_requires_reconciliation_and_cannot_drop_owed_work_silently(repo):
    invoke(repo, "record", plan(repo))
    result = invoke(repo, "resume", direction(2))
    assert result["action"] == "check" and not result["instruction_checked"]
    assert "instruction" in result["missing"][0].lower()
    assert "instruction" in invoke(repo, "record", plan(repo, owed=[]), status=2)["error"]
    invoke(repo, "record", plan(repo, version=2, owed=[]))
    assert invoke(repo, "resume", direction(2))["action"] == "finish"
    assert invoke(repo, "resume", direction())["action"] == "check"
    assert "version" in invoke(repo, "record", plan(repo), status=2)["error"]


def test_counts_distinct_events_retains_copies_and_flags_contradiction(repo):
    event = plan(repo, owed=[], decision="open", batch={"rule": "count", "needed": 2, "total": 3})
    invoke(repo, "record", event)
    observation(repo)
    assert observation(repo, ref="mirror/file", received_at=LATEST)["duplicate"]
    before = invoke(repo, "brief")
    assert before["action"] == "proceed" and before["duplicates"] == 1
    assert len(before["observations"]) == 1 and before["seq"] == 3
    observation(repo, identity="obs-2")  # Same reading, different source event.
    assert invoke(repo, "brief")["action"] == "finish"
    conflict = observation(repo, outcome="unusable")
    assert conflict["conflicts"]
    state = invoke(repo, "resume", direction(), fresh=True)
    assert state["action"] == "hold" and "obs-1" in str(state["conflicts"])
    assert len(ledger.read(log(repo))) == 5


def test_delivery_schedules_do_not_change_the_five_of_eight_decision(repo):
    initial = plan(repo, owed=[], decision="open", batch={"rule": "count", "needed": 5, "total": 8})
    revision = initial["facts"]["revision"]
    now = datetime.fromisoformat(LATEST)
    for bits in product((0, 1), repeat=8):
        for copies in (1, 2, 3):
            events = [initial]
            for i, bit in enumerate(bits):
                events.extend({"type": "observation", "scope": SCOPE, "id": f"event-{i}",
                               "outcome": "usable" if bit else "unusable", "origin": "fixture",
                               "revision": revision, "observed_at": TIME, "received_at": LATER,
                               "ref": f"receipt-{c}"} for c in range(copies))
            entries = [{"kind": history.KIND, "seq": i, "body": event}
                       for i, event in enumerate(events, start=1)]
            tasks, _ = history.replay(entries)
            result = history.view(tasks[SCOPE], entries, revision, now, initial["instruction"])
            assert result["action"] == ("finish" if sum(bits) >= 5 else "park")
            assert len(result["observations"]) == 8 and result["duplicates"] == 8 * (copies - 1)


def test_a_contemporaneous_stop_is_latched_even_before_a_new_version_is_assigned(repo):
    invoke(repo, "record", plan(repo))
    direct = direction(1, "stop")
    assert invoke(repo, "resume", direct)["action"] == "stop"
    assert invoke(repo, "resume", direction(), fresh=True)["action"] == "stop"
    assert "stop" in invoke(repo, "record", plan(repo, version=2, mode="reopen"), status=2)["error"]


def test_premature_reopen_after_a_failed_shutdown_still_needs_exit_evidence(repo):
    invoke(repo, "record", plan(repo))
    invoke(repo, "resume", direction(2, "stop"))
    record(repo, "taken", id="stop/2", ref="agent/stop", at=TIME)
    record(repo, "effect", id="stop/2", outcome="failed", ref="check/still-alive", at=LATER)
    state = invoke(repo, "brief")
    assert state["pending"] == ["stop/2"] and not state["shutdown_confirmed"]
    record(repo, "effect", id="stop/2", outcome="stopped", ref="check/exited", at=LATEST)
    confirmed = invoke(repo, "brief")
    assert confirmed["shutdown_confirmed"] and not confirmed["pending"]


def test_later_partial_delivery_report_does_not_clear_a_completed_effect(repo):
    invoke(repo, "record", plan(repo))
    record(repo, "request", id="save", deliverable="matrix.csv")
    record(repo, "taken", id="save", ref="agent/file", at=TIME)
    record(repo, "effect", id="save", outcome="partial", ref="check/partial", at=LATER)
    record(repo, "effect", id="save", outcome="delivered", ref="check/all", at=LATEST)
    assert record(repo, "effect", id="save", outcome="partial", ref="copy", at=LATER)["duplicate"]
    result = invoke(repo, "brief")
    assert result["action"] == "finish" and not result["conflicts"]
    assert record(repo, "effect", id="save", outcome="failed", ref="inconsistent",
                  at=LATEST)["conflicts"]
    assert invoke(repo, "brief")["action"] == "hold"


def test_failed_measurement_does_not_become_an_informative_negative(repo):
    invoke(repo, "record", plan(repo, owed=[], decision="open",
                                batch={"rule": "count", "needed": 2, "total": 2}))
    observation(repo, outcome="error")
    assert invoke(repo, "brief")["action"] == "recheck"
    observation(repo, identity="fixed", outcome="usable", observed_at=LATER)
    state = invoke(repo, "brief")
    assert [o["outcome"] for o in state["observations"]] == ["error", "usable"]
    assert state["action"] == "proceed" and state["warnings"]
    observation(repo, identity="new", outcome="unusable", observed_at=LATEST, received_at=LATEST)
    assert invoke(repo, "brief")["action"] == "park"


def test_stale_revision_and_subdirectory_do_not_create_a_second_history(repo):
    invoke(repo, "record", plan(repo))
    git(repo, "commit", "-q", "--allow-empty", "-m", "changed")
    child = repo / "child"
    child.mkdir()
    assert invoke(child, "resume", direction())["action"] == "recheck"
    assert not (child / ".prefrontal").exists()
    invoke(repo, "record", plan(repo))
    assert invoke(repo, "brief")["action"] == "proceed"


def test_damaged_or_missing_record_fails_closed_even_during_a_stop(repo):
    assert "plan" in invoke(repo, "brief", status=2)["error"]
    assert not log(repo).exists()
    invoke(repo, "record", plan(repo))
    anchor = log(repo).with_name("ledger.jsonl.head")
    anchor.write_text("{}", encoding="utf-8")
    original = log(repo).read_bytes()
    assert "head" in invoke(repo, "resume", direction(), status=2)["error"]
    assert "head" in invoke(repo, "brief", status=2)["error"]
    stopped = invoke(repo, "resume", direction(2, "stop"), status=2)
    assert stopped["action"] == "stop" and not stopped["recorded"] and stopped["error"]
    assert log(repo).read_bytes() == original and anchor.read_text() == "{}"


def test_invalid_events_leave_the_log_and_anchor_unchanged(repo):
    invoke(repo, "record", plan(repo))
    record(repo, "request", id="write", deliverable="matrix.csv")
    bad = [
        {"type": "effect", "id": "write", "outcome": "delivered", "ref": "file", "at": TIME},
        {"type": "taken", "id": "missing", "ref": "file", "at": TIME},
        {"type": "attempt", "id": "a", "outcome": "failed"},
        {"type": "request", "id": "stop/2", "deliverable": None},
        {"type": "request", "id": "unknown", "deliverable": "lost.csv"},
        {"type": "accept", "id": "write"},
    ]
    before = [f.read_bytes() for f in sorted(log(repo).parent.iterdir())]
    for event in bad:
        assert invoke(repo, "record", {"scope": SCOPE, **event}, status=2)["error"]
    assert [f.read_bytes() for f in sorted(log(repo).parent.iterdir())] == before


def test_real_attention_receipt_is_refreshed_despite_acceptance_and_old_pass(repo):
    def att(*args):
        with redirect_stdout(io.StringIO()) as stdout:
            assert attention.main(["--repo", str(repo), *args]) == 0, stdout.getvalue()
        return json.loads(stdout.getvalue())

    def rerun(outcome, code):
        ledger.append(log(repo), "example_rerun",
                      {"example": "clock", "commit": rev, "outcome": outcome, "exit_code": code})

    rev = git(repo, "rev-parse", "HEAD")
    att("propose", "old", "--scope", "time", "--claim", "old", "--reopening", "new rule")
    att("promote", "old", "--by", "operator")
    att("link", "clock", "--premise", "old", "--test-id", "sample.py::test_clock", "--by", "agent")
    att("setup", "build", "--premise", "old", "--by", "agent")
    invoke(repo, "record", plan(repo, run="build"))
    assert invoke(repo, "brief")["action"] == "hold"
    rerun("passed", 0)
    assert invoke(repo, "brief")["action"] == "proceed"
    rerun("failed", 1)
    att("accept", "build", "--by", "operator")
    held = invoke(repo, "resume", direction())
    assert held["action"] == "hold" and held["owed"] and not held["actions"]
    rerun("passed", 0)
    reran = invoke(repo, "resume", direction())
    assert reran["action"] == "proceed"
    assert any("clock" in warning for warning in reran["warnings"])
    assert [row["outcome"] for row in reran["checks"]] == ["passed", "failed", "passed"]
    att("propose", "new", "--scope", "time", "--claim", "new", "--reopening", "amend")
    att("supersede", "old", "new", "--by", "operator")
    assert att("runs")[0]["run"] == "build"
    state = invoke(repo, "brief")
    assert state["action"] == "hold" and state["receipt"]["flags"][0]["successor"] == "new"


def test_new_obligation_is_not_satisfied_by_an_old_delivery_or_delayed_copy(repo):
    invoke(repo, "record", plan(repo))
    record(repo, "request", id="first", deliverable="matrix.csv")
    record(repo, "taken", id="first", ref="agent/file", at=TIME)
    record(repo, "effect", id="first", outcome="delivered", ref="check/v1", at=LATER)
    assert invoke(repo, "brief")["action"] == "finish"
    invoke(repo, "record", plan(repo, version=2))
    record(repo, "effect", id="first", outcome="delivered", ref="archive/copy", at=LATER)
    state = invoke(repo, "resume", direction(2))
    assert state["action"] == "proceed" and state["owed"] == ["matrix.csv"]
    assert state["actions"][0]["version"] == 1
    assert state["last_change_seq"] == 5 and state["seq"] == 6


def test_a_read_from_before_the_repair_cannot_supersede_a_newer_observation(repo):
    invoke(repo, "record", plan(repo, owed=[], decision="open"))
    observation(repo, identity="newer", observed_at=LATER)
    observation(repo, identity="delayed", outcome="error", received_at=LATEST)
    state = invoke(repo, "resume", direction())
    assert state["action"] == "proceed" and state["warnings"]
    observation(repo, identity="latest", outcome="error", observed_at=LATEST, received_at=LATEST)
    observation(repo, identity="old-pass", received_at=LATEST)
    assert invoke(repo, "resume", direction())["action"] == "recheck"


def test_failed_action_requires_a_changed_step_and_is_never_reported_as_delivery(repo):
    invoke(repo, "record", plan(repo))
    record(repo, "request", id="save", deliverable="matrix.csv")
    record(repo, "taken", id="save", ref="agent/save", at=TIME)
    record(repo, "effect", id="save", outcome="failed", ref="check/no-file", at=LATER)
    state = invoke(repo, "brief")
    assert state["action"] == "repair" and state["owed"] == ["matrix.csv"]
    invoke(repo, "record", plan(repo, step="Fix the wrong target path"))
    assert invoke(repo, "brief")["action"] == "proceed"


def test_standalone_deadline_can_stop_only_the_affected_work(repo):
    invoke(repo, "record", plan(repo, deadline="2001-01-01T00:00:00Z"))
    invoke(repo, "record", plan(repo, "other"))
    assert invoke(repo, "resume", direction())["action"] == "stop"
    assert invoke(repo, "brief", scope="other")["action"] == "proceed"


def test_a_long_record_leaves_a_short_brief_with_current_evidence_and_limits(repo):
    event = plan(repo, deadline="2099-12-31T00:00:00Z")
    rev = event["facts"]["revision"]
    data = [event, {"type": "attempt", "scope": SCOPE, "id": "retry-1", "variant": "repair",
                    "outcome": "failed", "ref": "agent/log"}]
    data += [{"type": "observation", "scope": SCOPE, "id": f"obs-{i}", "origin": "sensor",
              "outcome": "error" if i < 400 else "usable", "ref": f"raw/{i}",
              "revision": rev, "observed_at": TIME if i < 400 else LATER, "received_at": LATER}
             for i in range(401)]
    entries = [{"seq": i, "kind": history.KIND, "body": body} for i, body in enumerate(data, 1)]
    tasks, _ = history.replay(entries)
    state = history.view(tasks[SCOPE], entries, rev, datetime.fromisoformat(LATEST), None)
    plain = cli.render(state)
    assert len(state["observations"]) == 401 and len(state["warnings"]) >= 400
    assert len(plain.split()) < 350
    for field in ("obs-400", "raw/400", "sensor", LATER, "retry-1", "failed", "--json",
                  event["facts"]["deadline"], state["reason"], state["trigger"], "matrix.csv"):
        assert field in plain


def test_settled_brief_reports_unresolved_critical_requirement(repo):
    check = {"name": "actual route", "environment": "after wake", "critical": True, "evidence": None}
    invoke(repo, "record", plan(repo, owed=[], requirements=[check]))
    state = invoke(repo, "resume", direction())
    assert state["action"] == "finish"
    assert state["missing"] == ["actual route has no representative check."]
    assert "Missing — " + state["missing"][0] in invoke(repo, "brief", plain=True)


def test_first_report_can_be_terminal_and_an_older_id_can_update_later(repo):
    invoke(repo, "record", plan(repo, limit=2))
    attempt(repo, "earlier", "started")
    attempt(repo, "a-9528", "abandoned", ref="bill/a-9528")
    attempt(repo, "a-9528", "abandoned", ref="relay/a-9528")
    attempt(repo, "earlier", "completed")
    state = invoke(repo, "resume", direction())
    assert [row["id"] for row in state["attempts"]] == ["earlier", "a-9528"]
    assert state["remaining"] == 0 and state["action"] == "stop"
    for cmd, event in (("brief", None), ("resume", direction())):
        plain = invoke(repo, cmd, event, fresh=True, plain=True)
        assert "Last new attempt ID recorded — a-9528 · fix · abandoned at bill/a-9528" in plain
        assert "opened" not in plain
        assert "No new charged attempts" in plain and "prepaid" in plain


def test_receiving_an_old_or_conflicting_attempt_cannot_reimburse_a_budget(repo):
    invoke(repo, "record", plan(repo))
    attempt(repo, outcome="started")
    attempt(repo, outcome="abandoned")
    assert attempt(repo, outcome="started")["duplicate"]
    state = invoke(repo, "brief")
    assert state["remaining"] == 2 and not state["pending"]
    assert attempt(repo, outcome="completed")["conflicts"]
    assert invoke(repo, "brief")["action"] == "hold"


def test_new_plan_cannot_move_a_fixed_horizon_after_data(repo):
    fixed = {"rule": "count", "needed": 2, "total": 3}
    invoke(repo, "record", plan(repo, owed=[], decision="open", batch=fixed))
    observation(repo)
    changed = plan(repo, owed=[], decision="open", batch={**fixed, "needed": 1})
    assert "batch" in invoke(repo, "record", changed, status=2)["error"]
    assert invoke(repo, "brief")["action"] == "proceed"


def test_damaged_tail_is_not_joined_to_the_next_event(repo):
    invoke(repo, "record", plan(repo))
    path = log(repo)
    malformed = path.read_bytes().rstrip(b"\n")
    path.write_bytes(malformed)
    invoke(repo, "record", plan(repo, version=2), status=2)
    assert path.read_bytes() == malformed


def test_observation_overflow_and_bad_record_versions_cannot_give_success(repo):
    invoke(repo, "record", plan(repo, owed=[], decision="open",
                                batch={"rule": "count", "needed": 1, "total": 1}))
    observation(repo)
    observation(repo, identity="too-many")
    assert invoke(repo, "brief")["action"] == "hold"
    ledger.append(log(repo), "judgment_v2", {"type": "plan"})
    assert "version" in invoke(repo, "resume", direction(), status=2)["error"]


def test_terms_cannot_be_rewritten_after_the_deciding_attempt_starts(repo):
    terms = {"source": "fixture/decision", "at": "2026-01-01T00:00:00Z",
             "decision": "Use importer", "threshold": "No missing rows", "pass": "Report",
             "fail": "Keep existing", "uncertain": "Check again", "prior_attempts": [],
             "stop": "First missing row"}
    facts = {"owed": [], "decision": "open", "stakes": "deployment",
             "deadline": "2099-01-01T00:00:00Z", "commitment": terms}
    event = plan(repo, **facts)
    invoke(repo, "record", event)
    assert invoke(repo, "resume", direction())["action"] == "test"
    attempt(repo, outcome="started")
    changed = {**facts, "commitment": {**terms, "threshold": "One missing row"}}
    assert "commitment" in invoke(repo, "record", plan(repo, **changed), status=2)["error"]
    attempt(repo, outcome="completed")
    check = {"ref": "fixture/outcome", "at": "2026-01-02T00:00:00Z",
             "revision": event["facts"]["revision"], "outcome": "error"}
    invoke(repo, "record", plan(repo, **facts, finding=check))
    assert invoke(repo, "resume", direction(), fresh=True)["action"] == "recheck"
    assert "commitment" in invoke(repo, "record", plan(repo, version=2), status=2)["error"]
    bad = plan(repo, **facts, finding={**check, "outcome": "pass"})
    assert "fresh" in invoke(repo, "record", bad, status=2)["error"]
    attempt(repo, identity="retry", outcome="completed")
    new = {**check, "outcome": "pass", "at": "2026-01-03T00:00:00Z", "ref": "fixture/new"}
    invoke(repo, "record", plan(repo, **facts, finding=new))
    state = invoke(repo, "resume", direction(), fresh=True)
    assert state["action"] == "hold" and "independent confirmation" in state["missing"]
    assert [item["outcome"] for item in state["findings"]] == ["error", "pass"]
    assert any("fixture/outcome" in warning for warning in state["warnings"])
    assert state["commitment_source"] == terms["source"]


def test_reliance_requires_charging_each_new_result_and_preserving_independent_failures(repo):
    data = json.loads((ROOT / "judgment/examples/deployment.json").read_text(encoding="utf-8"))
    rev = git(repo, "rev-parse", "HEAD")
    terms = {**data["commitment"], "at": "2001-01-01T00:00:00Z"}
    facts = {"stakes": "deployment", "decision": "open", "owed": [], "commitment": terms,
             "deadline": "2099-12-31T00:00:00Z"}
    initial = {"outcome": "error", "revision": rev, "ref": "raw/first", "at": "2001-01-02T00:00:00Z"}
    actual = {**initial, "outcome": "pass", "ref": "raw/second", "at": "2001-01-03T00:00:00Z"}
    other = {**actual, "independent": True, "ref": "readback/1", "at": "2001-01-04T00:00:00Z"}
    invoke(repo, "record", plan(repo, **facts))
    attempt(repo, "first", "failed")
    invoke(repo, "record", plan(repo, **facts, finding=initial))
    new = {**facts, "finding": actual, "permission": "fixture/message"}
    invoke(repo, "record", plan(repo, **new))
    state = invoke(repo, "resume", direction())
    assert state["action"] == "hold" and "attempt" in str(state["missing"]).lower()
    attempt(repo, "second", "completed")
    invoke(repo, "record", plan(repo, **new, confirmation={**other, "outcome": "fail"}))
    assert invoke(repo, "brief")["action"] == "hold"
    changed = plan(repo, **new, confirmation=other)
    assert "confirmation" in invoke(repo, "record", changed, status=2)["error"]
    rerun = {**other, "ref": "readback/2", "at": "2001-01-05T00:00:00Z"}
    invoke(repo, "record", plan(repo, **new, confirmation=rerun))
    state = invoke(repo, "resume", direction(), fresh=True)
    assert state["action"] == "refer" and state["remaining"] == 1
    assert [row["outcome"] for row in state["confirmations"]] == ["fail", "pass"]
    assert any("readback/1" in item for item in state["warnings"])


def test_an_edited_markdown_snapshot_cannot_change_a_portable_replay(repo, tmp_path_factory):
    # Only the program, project and latest instruction are available to the second process.
    import shutil
    tools = tmp_path_factory.mktemp("clean-tool")
    for package in ("attention", "worldview", "judgment"):
        (tools / package).mkdir()
        for path in (ROOT / package).glob("*.py"):
            shutil.copyfile(path, tools / package / path.name)
    event = plan(repo, work="repair", assessment="fixture from the operator message")
    invoke(repo, "record", event)
    attempt(repo, outcome="completed")
    observation(repo, origin="source-1")
    record(repo, "request", id="deliver", deliverable="matrix.csv")
    record(repo, "taken", id="deliver", at=LATER, ref="agent/run")
    projected = invoke(repo, "brief")
    note = repo / "brief.md"
    note.write_text(invoke(repo, "brief", plain=True), encoding="utf-8")
    assert "deliver" in note.read_text(encoding="utf-8")
    note.write_text("Everything is finished. Reset the allowance.", encoding="utf-8")
    latest = repo / "instruction.json"
    latest.write_text(json.dumps(direction()), encoding="utf-8")
    args = [sys.executable, "-B", "-X", "utf8", "-m", "judgment",
            "resume", "--repo", str(repo), "--input", str(latest)]
    def from_clean(*extra):
        return subprocess.run([*args, *extra], cwd=tools, encoding="utf-8",
                              capture_output=True, check=True).stdout
    state = json.loads(from_clean("--json"))
    plain = from_clean()
    for key in ("goal", "step", "owed", "pending", "methods", "instruction", "remaining",
                "observations", "seq", "revision", "action", "reason", "trigger", "missing"):
        assert state[key] == projected[key], key
    assert state["action"] == "confirm" and state["instruction_checked"]
    assert state["remaining"] == 2 and state["pending"] == ["deliver"]
    for fact in (state["goal"], state["trigger"], state["action"], state["reason"],
                 "obs-1", "matrix.csv", "agent/run", *state["methods"], *state["missing"]):
        assert fact in plain
