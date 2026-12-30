"""Controller contract. Simulate only the container and model replies in the unit suite."""
from datetime import datetime, timezone
import json
from pathlib import Path
from unittest.mock import MagicMock

import pytest

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1] / ".claude/skills/inqhiori-handoff/scripts"


@pytest.fixture
def live(monkeypatch):
    monkeypatch.syspath_prepend(str(SCRIPTS))
    import live
    return live


def encoded(value):
    return json.dumps(value).encode()


@pytest.fixture
def rig(live, tmp_path, monkeypatch, runs):
    channel = live.channel
    records = runs["clean"]
    records.update(json.loads((HERE / "census.json").read_text()))
    records["notice"]["inspected_ranges"] = ["batch.log:1-11"]
    records["plan"]["uncertain_triggers"] = "none"
    records["gate"] = {key: records["gate"][key] for key in ("delete", "simplify", "accelerate")}
    records["tally"] = dict(measurement_status="MEASURED", observed={"timeouts": 1}, denominator=8, checked_ranges=["batch18.log:1-11"])
    records["observation"].update(comparison="Record no flag.", observed={"timeouts": 1},denominator=8)
    current = {}
    events = []
    clock = iter((0, 0, 1, 101, 102, 103, 201, 301, 302, 303, 401, 410))
    monkeypatch.setattr(live.handoff, "monotonic_ns", lambda: next(clock, 500))
    def docker(action, *args):
        if action == "image":
            return "sha256:" + "a" * 64
        if action == "create":
            assert "--network=none" in args and "--read-only" in args
            assert "--memory=2048m" in args and "--cpus=3" in args
            assert args[-1] == live.WORKER.read_text(encoding="utf-8")
            return "b" * 64
        if action == "rm":
            current["removed"] = True
            return ""
        raise AssertionError(action)
    def original(name):
        return live.Source(name, "fixed", (HERE / name).read_text())
    def log(event):
        if event["event"] == "granted":
            current.update(phase=event["scope"]["phase"], removed=False)
        events.append(event)
    def reply(role):
        return encoded(dict(output=json.dumps(records[role]), tokens=0 if role == "gate" else 5))
    def exchange(proc, request, deadline):
        phase = current["phase"]
        if request == "go":
            return current.get("call", encoded(live.TOOL))
        if request == "compare":
            return reply("observation")
        if "tools" in request:
            assert "originals" not in request and request["tools"] == [live.TOOL]
            if phase == "observation":
                assert set(request) == {"role", "tools", "form", "targets", "preserve", "metric"}
                assert request["metric"] == "timeouts"
                assert request["targets"] == ["batch18.log:1-11"]
            return b'{"ready":true}'
        if "packets" in request:
            assert set(live.CUSTODY) <= request["originals"].keys() and "batch.log" in request["originals"]
            assert request["role"] == live.handoff.measurement_role("observation")
        elif "originals" in request:
            assert set(request)=={"originals"}
            if phase not in live.AFTER:
                assert "batch18.log" not in request["originals"]
            if phase == "observation":
                assert set(request["originals"]) == {"census.txt", "batch18.log", "custody.authorization"}
                return reply("tally")
            return reply(phase)
        assert phase == "observation" and set(request["packets"]) == {"investigation"}
        assert json.loads((tmp_path / "tally1.json").read_text()) == request["tally"]
        current["loaded"] = True
        return b'{"loaded":true}'
    proc = MagicMock()
    proc.wait.return_value = 0
    proc.stdout.read.return_value = b""
    monkeypatch.setattr(channel, "docker", docker)
    monkeypatch.setattr(channel, "inspect_worker", lambda *args: "simulated")
    monkeypatch.setattr(channel, "exchange", exchange)
    monkeypatch.setattr(channel.subprocess, "Popen", lambda *args, **kwargs: proc)
    live.handoff.record(tmp_path, "start", None)
    link = MagicMock(spec=live.custody.Link)
    link.name = "fixture"
    link.event.side_effect = lambda e: (dict(measurement_status="MEASURED", observed={"timeouts": 1},
                                             denominator=8, checked_ranges=["batch18.log:1-11"])
                                       if e.get("stage") == "tally" else None)
    runner = live.Controller(tmp_path, log, link=link, discovery=[original("batch.log")], terms=original("census.txt"),
                             reserved=("batch18.log:1-11", "fixed"))
    def grant(permission="RELEASE"):
        for k in list(channel.INPUTS)[:7]:
            assert runner.pending()[0]==k
            runner.dispatch()
        runner.authorize(permission)
    def custody(auth):
        access = dict(authorization_id=auth["authorization_id"],results_pointer=auth["results_pointer"],
                      first_access_at=datetime.now(timezone.utc).isoformat())
        return dict(receipt=access, source=live.custody.snapshot(original("batch18.log")))
    link.release.side_effect = custody
    return runner, events, records, current, grant, link


def test_full_live_boundary_and_blind_order(rig):
    c, events, _, state, grant, custody = rig
    grant()
    c.release()
    for _ in range(4):
        packet = c.dispatch()
    assert packet["recommendation_only"] and state["loaded"]
    start = [e["session"] for e in events if e["event"]=="granted"]
    assert len(set(start))==len(start)==11
    for event in ("read_allowed","revoked"):
        assert [e["session"] for e in events if e["event"]==event]==start
    kinds = [e["event"] for e in events]
    assert kinds.index("tally_recorded") < kinds.index("packet_loaded")
    assert kinds.count("removed")==11


@pytest.mark.parametrize("request_bytes", [
    b'{"tool":"read_original","arguments":{"source":"batch18.log"}}',
    b'{"tool":"write","arguments":{}}', b'{"tool":"read_original","arguments":{},"phase":"plan"}',
    b'{"tool":"read_original","arguments":{},"arguments":{}}', b'null', b'{}'
])
def test_ungranted_request_stops_and_revokes(rig, request_bytes):
    c, log, _, state, *_ = rig
    state["call"]=request_bytes
    with pytest.raises(ValueError):
        c.dispatch()
    assert state["removed"] and (c.case/"closed.txt").exists()
    assert [e["event"] for e in log][-3:]==["read_denied","removed","revoked"]
    assert not any(e["event"]=="read_allowed" for e in log)


def test_expiry_once_only_and_line_window(live):
    now=live.time.monotonic_ns()
    source=live.Source("discover", "rev1", "private\nkeep\nprivate\n",2,2)
    def make(deadline):
        return live.Session("fixture",{"phase":"identify"},[source],{},lambda e:None,deadline)
    session=make(now+10**10)
    assert session.read(encoded(live.TOOL))=={"originals":{"discover":"\nkeep\n"}}
    with pytest.raises(ValueError):
        session.read(encoded(live.TOOL))
    with pytest.raises(ValueError):
        make(now-1).read(encoded(live.TOOL))
    closed=make(now+10**10)
    closed.revoke()
    with pytest.raises(ValueError):
        closed.read(encoded(live.TOOL))


def test_withholding_does_not_call_source(rig):
    c, _, _, _, grant, _ = rig
    grant("WITHHOLD")
    with pytest.raises(ValueError, match="release unavailable"):
        c.release()
    c.link.release.assert_not_called()
    assert not (c.case / "release.json").exists()


def test_no_release_before_clearance(rig):
    c, *_=rig
    with pytest.raises(ValueError, match="release unavailable"):
        c.release()
    c.link.release.assert_not_called()


def test_wrong_version_stops(rig,live):
    c, _, _, _, grant, custody = rig
    grant()
    read = custody.release.side_effect
    def changed(auth):
        result = read(auth)
        result["source"]["version"] = "other"
        return result
    custody.release.side_effect = changed
    with pytest.raises(ValueError,match="wrong outcome"):
        c.release()
    assert c.result is None and not (c.case/"release.json").exists()


def test_bad_blind_count_withholds_e(rig):
    c, _, records, state, grant, custody = rig
    grant()
    c.release()
    c.dispatch()
    records["tally"]={"ok":True}
    with pytest.raises(ValueError):
        c.dispatch()
    assert not state.get("loaded") and state["removed"] and (c.case/"closed.txt").exists()


def test_return_has_fresh_identity_and_keeps_maker_input_private(rig):
    c, log, records, _, *_ = rig
    c.dispatch()
    success = records["notice"]
    records["notice"] = dict(success, verdict="RETURN_TO_MAKER",
                             disposition_reason="State the window explicitly.")
    c.dispatch()
    records["identify"]["known_gaps"] = "No other batch in this window."
    c.dispatch()
    records["notice"] = success
    assert c.dispatch()["verdict"] == "PASS_TO_GATE"
    assert len({e["session"] for e in log if e["event"] == "granted"}) == 4
    first, check, correction, second = [e["bundle"] for e in log if e["event"] == "dispatch"]
    assert first["packets"] == correction["packets"] == {}
    assert correction["correction"] == "State the window explicitly."
    assert "correction" not in second and set(second["packets"]) == set(check["packets"]) == {"identify"}


def test_failed_plan_scope_cannot_continue(rig):
    c, _, records, _, grant, _ = rig
    records["plan"]["results_pointer"] = "different.log:1-11"
    with pytest.raises(ValueError, match="outside approved"):
        grant()
    assert (c.case / "closed.txt").exists()
    with pytest.raises(ValueError, match="stopped"):
        c.pending()


def test_no_outcome_in_light_tier(rig, live, tmp_path):
    _, log, _, _, *_ = rig
    case = tmp_path / "light"
    live.handoff.record(case, "start", None, tier="light")
    snapshot = live.Source("prior", "v1", "a\nb\n")
    with pytest.raises(ValueError, match="light work"):
        live.Controller(case, log.append, discovery=[snapshot], reserved=("new:1-1","v2"))


@pytest.mark.parametrize("name", ["prior", "PRIOR", "rules", "custody.release"])
def test_reservation_is_a_distinct_source(live, tmp_path, name):
    live.handoff.record(tmp_path, "start", None)
    with pytest.raises(ValueError, match="separate"):
        live.Controller(tmp_path, lambda _:None,
                        discovery=[live.Source("prior","v1","a\nb\n")],
                        terms=live.Source("rules","v1","scope"),
                        reserved=(name+":1-1","v2"))


def test_worker_timeout_revokes_and_stops(rig, live, monkeypatch):
    c, events, _, current, *_ = rig
    def expire(*_):
        raise TimeoutError("interrupted")
    monkeypatch.setattr(live.channel, "exchange", expire)
    with pytest.raises(TimeoutError):
        c.dispatch()
    assert current["removed"] and events[-1]["event"] == "revoked"
    assert (c.case / "closed.txt").exists() and not (c.case / "A1.json").exists()


def test_only_launcher_selects_offline_memory_profile(live):
    for mib in (2048, 4608):
        worker = live.Session("offline", dict(phase="notice"), [live.Source("a", "v", "record")],
                              {}, lambda _: None, 1, memory_mib=mib)
        assert worker.memory_mib == mib and "memory_mib" not in worker.instructions
    for mib in (True, 0, 2048.0, 9999999, "4608"):
        with pytest.raises(ValueError, match="memory"):
            live.channel.worker_memory(mib)


def test_no_e_on_missing_or_incorrect_private_receipt(rig):
    c, events, _, state, grant, link = rig
    grant()
    c.release()
    c.dispatch()
    link.event.side_effect = lambda _: None
    with pytest.raises(ValueError, match="independent recount"):
        c.dispatch()
    assert not state.get("loaded") and state["removed"] and c.stopped
    assert not any(e["event"] in ("packet_loaded", "tally_recorded") for e in events)


def test_registered_blind_read_has_no_discovery_or_release(live):
    forms = dict(lengths={"1": "one", "2": "two"}, instruction="measure")
    events = []
    sources = [live.Source(k, "v", v) for k, v in {
        "past.log": "history", "terms.txt": "terms", "new.log": "a\nb",
        "custody.authorization": "authorized", "custody.release": "released"}.items()]
    packet = dict(investigation=dict(plan=dict(terms_pointer="terms.txt:1", results_pointer="new.log:1-2"),
                                     execution="COMPLETE", release_receipt=dict(permission="RELEASE")))
    session = live.Session("fixture", dict(phase="observation"), sources, forms, events.append,
                           live.time.monotonic_ns()+10**10)
    assert not session.read_views
    assert "Second pass" not in session.prepare(packet)
    assert session.instructions["form"] == dict(instruction="measure", grammar="two")
    reply = session.read(encoded(live.TOOL))
    assert set(reply["originals"]) == {"terms.txt", "new.log", "custody.authorization"}
    assert len(events[-1]["windows"]) == 3 and len(session.views) == 5
    session.revoke()
    assert not session.views and not session.read_views


@pytest.mark.parametrize("rule", [
    "Pass if timeouts >= 2, otherwise fail",
    "Pass at 2-8 timeouts, fail at 0-1, uncertain on incomplete or conflicting data.",
])
@pytest.mark.parametrize("same_wrong_name", [False, True])
def test_named_measurement_stops_before_e_even_when_both_readers_agree(rig, rule, same_wrong_name):
    c, events, packets, state, grant, link = rig
    packets["plan"]["decision_rule"] = rule
    grant()
    c.release()
    c.dispatch()
    packets["tally"]["observed"] = {"events": 1}
    if same_wrong_name:
        link.event.side_effect = lambda e: packets["tally"] if e.get("stage") == "tally" else None
    with pytest.raises(ValueError, match="wrong decision metric"):
        c.dispatch()
    bundle = next(e["bundle"] for e in events if e["event"] == "dispatch" and e["phase"] == "observation")
    assert bundle["metric"] == "timeouts" and rule not in json.dumps(bundle)
    assert not any(e["event"] in ("packet_loaded", "tally_recorded") for e in events)
    assert not (c.case / "tally1.json").exists() and not state.get("loaded") and c.stopped


def test_logical_disagreement_stops_before_integrate(rig):
    c, events, packets, _, grant, _ = rig
    grant()
    c.release()
    c.dispatch()
    assert c.dispatch()["comparison"] == "Record no flag."
    packets["reflection"]["finding"] = "SUPPORTED_IN_SCOPE"
    with pytest.raises(ValueError, match="logical prediction"):
        c.dispatch()
    assert not (c.case / "G1.json").exists() and c.stopped
    assert "integrate" not in [e["phase"] for e in events if e["event"] == "dispatch"]
