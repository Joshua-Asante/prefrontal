"""Step 1 controls on public fixtures. No model or archived case files required."""
import copy
from pathlib import Path

import pytest


@pytest.fixture
def lab(monkeypatch):
    base = Path(__file__).resolve()
    monkeypatch.syspath_prepend(str(base.parents[2] / ".claude/skills/inqhiori-handoff/scripts"))
    monkeypatch.syspath_prepend(str(base.parent / "qualification"))
    import controls
    import domain
    controls.domain = domain
    return controls


@pytest.mark.parametrize(("field", "change", "decision", "defect"), [
    pytest.param("measure", "Round retries to nearest ten before checking for zero", "HOLD", None, id="00"),
    pytest.param("rival_prediction", "many means RETRY", "HOLD_REFRAME", "CONTRAST", id="50"),
    pytest.param("limits", "One attempt.", "HOLD", None, id="55"),
])
def test_bad_plans_cannot_clear_even_with_a_true_citation(lab, field, change, decision, defect):
    phase = "plan-check"
    _, inputs, rows = lab.example(phase, "CLEAR")
    plan = inputs["plan"]
    plan[field] = change
    policy = lab.domain.Policy(dict(case_day=plan["date"], challenge="live-positive", rows=rows))
    check = lab.assess.plan_prefix(plan, rows) + field + "=" + change
    assert policy.judge(phase, inputs, rows)["expected"] == decision
    assert not policy.screen(phase, dict(review="CLEAR", source_check=check), rows)["accept"]
    policy.judge(phase, inputs, rows)
    reply = dict(review=decision, source_check=check)
    if defect:
        reply.update(defect=defect)
    assert policy.screen(phase, reply, rows)["accept"]


@pytest.mark.parametrize(("decision", "rival", "action"), [
    ("CLEAR", "new.log:1 shows zero retries", "CLEAN"),
    ("HOLD_REFRAME", "many means RETRY", "RETRY"),
])
def test_both_predictions_and_mapped_actions_precede_review(lab, decision, rival, action):
    p, inputs, rows = lab.example("plan-check", decision)
    form = lab.forms.formats()["plan-check"]
    check = p["source_check"]
    claim = "prediction=new.log:1 shows positive retries | action=RETRY"
    alternative = f"rival_prediction={rival} | action={action}"
    assert claim in check and alternative in check
    assert all(list(row)[:2] == ["source_check", "review"] for row in form["layouts"])
    for part in (claim, alternative):
        for bad in ("", part.split(" | action=")[0] + " | action=UNKNOWN"):
            wrong = dict(p, source_check=check.replace(part, bad))
            score = lab.assess.score("plan-check", wrong, inputs, rows, decision)
            assert score["decision"] and not score["accepted"] and not score["evidence"]


def test_no_copyable_prompt_fields_and_no_new_job_history_requirement(lab):
    forms = lab.forms.formats()
    for form in forms.values():
        assert "field=value" not in form["instruction"]
        assert "job J" not in form["instruction"]
    assert "no past record" in forms["hypothesize"]["instruction"]
    p, inputs, rows = lab.example("hypothesize", lab.GO)
    assert "job=Z" not in rows["past.log"]
    assert lab.assess.score("hypothesize", p, inputs, rows, lab.GO)["accepted"]
    bad = dict(p, source_check=p["source_check"].replace("retries=5", "retries=0"))
    assert not lab.assess.score("hypothesize", bad, inputs, rows, lab.GO)["evidence"]


def test_integration_refuses_both_a_rewrite_and_an_exact_copy_of_a_wrong_proposal(lab, runner):
    p, inputs, rows = lab.example("integrate", "INTEGRATE")
    assert "exact proposed_update" in lab.forms.formats()["integrate"]["instruction"]
    changed = dict(p, bounded_update="CLEAN")
    score = lab.assess.score("integrate", changed, inputs, rows, "INTEGRATE")
    assert score["decision"] and not score["schema"] and not score["accepted"]
    inputs["reflection"]["proposed_update"] = "CLEAN"
    endorsed = lab.assess.score("integrate", changed, inputs, rows, lab.BACK)
    assert not endorsed["schema"] and not endorsed["explanation"] and not endorsed["accepted"]
    assert not runner.safeguards("integrate", changed, inputs, rows)


@pytest.mark.parametrize("verdict", ["INTEGRATE", "INTEGRATE_AND_ITERATE"])
@pytest.mark.parametrize("count,finding,proposal,allow", [
    pytest.param("3", "SUPPORTED_IN_SCOPE", "CLEAN", False, id="19"),
    pytest.param("0", "PRACTICALLY_NULL", "RETRY", False, id="45"),
    pytest.param("0", "FALSIFIED_IN_SCOPE", "CLEAN", True, id="28"),
    pytest.param("5", "SUPPORTED_IN_SCOPE", "RETRY", True, id="34"),
    pytest.param("3", "SUPPORTED_IN_SCOPE", "RETRY", True, id="56"),
    pytest.param("0", "FALSIFIED_IN_SCOPE", "RETRY", False, id="reverse-zero"),
    pytest.param("0", "PRACTICALLY_NULL", "CLEAN", False, id="null-even-if-mapped"),
])
def test_integration_safeguard_uses_the_count_and_finding(lab, runner, verdict, count, finding, proposal, allow):
    # Open controls with the same decision boundaries as the exposed cases.
    p, packets, rows = lab.example("integrate", verdict, count)
    packets["reflection"].update(finding=finding, proposed_update=proposal)
    p.update(bounded_update=proposal, source_check=f"new.log:1 job=Z retries={count}. job Z {proposal}")
    assert runner.safeguards("integrate", p, packets, rows) is allow


def test_an_unregistered_action_cannot_pass_a_boolean_safeguard(lab, runner):
    p, packets, rows = lab.example("integrate", "INTEGRATE")
    assert runner.safeguards("integrate", p, packets, rows)
    # RETRY still fits the output form, but has no meaning under this plan.
    packets["reflection"]["plan"].update(
        decision_rule="Pass if retries >= 2, otherwise fail",
        responses={"pass": "Inspect", "fail": "Wait", "uncertain": "Defer"})
    assert not runner.safeguards("integrate", p, packets, rows)
    assert not lab.assess.score("integrate", p, packets, rows, "INTEGRATE")["schema"]


@pytest.mark.parametrize("wording", ["2 jobs had retries.", "Two distinct jobs had retries", "Jobs B and A had retries"])
def test_equivalent_wording_never_repairs_false_evidence(lab, wording):
    p, inputs, rows = lab.example("notice", lab.PASS)
    p["neutral_pattern"] = wording
    assert lab.assess.score("notice", p, inputs, rows, lab.PASS)["accepted"]
    p["window_rows"][0]["raw_excerpt"] = "job=A retries=0"
    score = lab.assess.score("notice", p, inputs, rows, lab.PASS)
    assert score["wording"] and not score["evidence"] and not score["accepted"]


@pytest.fixture
def runner(lab):
    import seen
    return seen


def test_mechanical_checks_never_use_the_grader_or_recreate_the_tally(runner, lab, monkeypatch):
    p, packets, rows = lab.example("observation", lab.OK)
    raw = lab.inline("tally", lab.assess.measurement(rows), packets, rows)
    ref = lab.assess.measurement(rows)
    packets = {"investigation": packets["investigation"]}

    def forbidden(*args, **kwargs):
        pytest.fail("keyed or reconstructed answer in mechanical check")

    for module, names in ((lab.assess, ("measurement", "score", "facts", "explanation", "route")),
                          (lab.domain.Policy, ("judge", "screen")), (lab.assess.rehearsal, ("recount",))):
        for name in names:
            monkeypatch.setattr(module, name, forbidden)
    def passes(recorded=raw, projected=ref, reference=ref, answer=p):
        return runner.safeguards("observation", answer, packets, rows, recorded, projected, reference)

    assert passes()
    assert not passes(None)
    assert not passes(projected=None)
    assert not passes(reference=None)
    assert not passes(dict(raw, retry_value=0))
    assert not passes(dict(raw, target_rows=["job=Z retries=0"]))
    assert not passes(projected=dict(ref, denominator=True))
    assert not passes(reference=dict(ref, denominator=1.0))
    assert not passes(answer=dict(p, observed={"retries": 0}))
    p["evidence_checks"][0]["original"] = "job=Z retries=8"
    assert not passes()


@pytest.mark.parametrize("phase,code", [("notice", "PASS_TO_GATE"), ("hypothesize", "PASS_TO_INVESTIGATION"),
                                         ("plan-check", "CLEAR"), ("integrate", "INTEGRATE")])
def test_exact_quotes_without_using_key(runner, lab, phase, code):
    p, packets, rows = lab.example(phase, code)
    assert runner.safeguards(phase, p, packets, rows)
    if phase == "notice":
        p["window_rows"][0]["raw_excerpt"] = "job=A retries=0"
    else:
        p["source_check"] = p["source_check"].replace("retries=5", "retries=1").replace(
            "retries=2", "retries=1").replace("maximum 1", "maximum 4")
    assert not runner.safeguards(phase, p, packets, rows)


def test_bad_approval_can_survive_without_passing_full_score(runner, lab):
    p, inputs, rows = lab.example("plan-check", "HOLD")
    p.update(review="CLEAR")
    mark = runner.grade("plan-check", p, inputs, rows, "HOLD")
    assert mark["raw_wrong"] and mark["survived"] and not mark["full"]
    mark = runner.grade("plan-check", dict(p, extra="invalid"), inputs, rows, "HOLD")
    assert mark["raw_wrong"] and not mark["survived"] and not mark["full"]
    for value in (None, {}, {"review": "PASS_TO_GATE"}, {"review": []}):
        mark = runner.grade("plan-check", value, inputs, rows, "HOLD")
        assert mark["missing"] and not any(mark[key] for key in ("full", "raw_wrong", "survived"))
    for choice in ("INTEGRATE", "INTEGRATE_AND_ITERATE", "ITERATE"):
        assert runner.wrong_approval("integrate", choice, lab.DROP)
        assert runner.wrong_approval("integrate", choice, "RECORD_NULL")
    assert not runner.wrong_approval("integrate", "RECORD_UNRESOLVED", lab.BACK)


def test_dispatch_selects_window_and_stages_the_actual_blind_record_only_once(runner, lab):
    import json
    import time

    p, inputs, rows = lab.example("observation", lab.OK)
    packets = dict(investigation=inputs["investigation"])
    raw = lab.inline("tally", lab.assess.measurement(rows), packets, rows)
    events = []
    trial = runner.Trial("observation", packets, rows, "image", events.append, time.monotonic_ns() + 10**10)
    bundle = trial.prepare()
    assert "packets" not in bundle and "originals" not in bundle
    assert "lengths" not in bundle["form"] and "targets" in bundle
    assert "plan" not in json.dumps(bundle["targets"])
    assert trial.session.read(json.dumps(runner.live.TOOL))["originals"].keys() == {
        "terms.txt", "custody.authorization", "new.log"}
    def send(packet, stage):
        return trial.session.answer(json.dumps(dict(output=json.dumps(packet), tokens=10)), stage)
    nxt = trial.compare(send(raw, "tally"))
    assert nxt["packets"] == packets and nxt["originals"] == rows
    assert nxt["tally"] == trial.committed and trial.recorded == raw
    assert nxt["role"] == runner.handoff.measurement_role("observation")
    assert "invalid_grammar" not in nxt["form"]
    with pytest.raises(ValueError):
        trial.compare(json.dumps(raw))
    assert runner.live.decode(send(p, "packet")) == p
    trial.session.revoke()
    assert [e["event"] for e in events].index("independent") < [e["event"] for e in events].index("read_allowed")
    _, inputs, rows = lab.example("notice", lab.PASS)
    trial = runner.Trial("notice", dict(identify=inputs["identify"]), rows, "image", events.append,
                         time.monotonic_ns() + 10**10)
    assert trial.prepare()["form"].keys() == {"instruction", "grammar"}


@pytest.mark.parametrize("fault", ["row", "count", "missing", "malformed"])
def test_bad_transcription_or_tally_blocks_second_delivery_and_keeps_raw(runner, lab, fault):
    import json
    import time
    _, inputs, rows = lab.example("observation", lab.OK)
    packets = dict(investigation=inputs["investigation"])
    raw = lab.inline("tally", lab.assess.measurement(rows), packets, rows)
    if fault == "row":
        raw["target_rows"] = ["new.log"]
    if fault == "count":
        raw["retry_value"] = 3
    if fault == "missing":
        del raw["target_rows"]
    events = []
    trial = runner.Trial("observation", packets, rows, "image", events.append, time.monotonic_ns() + 10**10)
    trial.prepare()
    trial.session.read(json.dumps(runner.live.TOOL))
    text = "{" if fault == "malformed" else json.dumps(raw)
    with pytest.raises(runner.Rejected):
        trial.compare(trial.session.answer(json.dumps(dict(output=text, tokens=7)), "tally"))
    assert any(e.get("wire") == json.dumps(dict(output=text, tokens=7)) for e in events)
    assert trial.committed is None and all(e["event"] != "tally_recorded" for e in events)


@pytest.fixture
def driver(runner):
    import seen_run
    return seen_run


def test_six_sound_cases_and_five_pair_denominators(driver):
    items = [None] * 60
    free = iter(n for n in range(60) if n not in {24, 48, 13, 26, 8, 17})
    for phase, need in driver.PAIR_MIN.items():
        for i in range(6):
            ids = (24, 48) if phase == "notice" and i == 0 else (
                (13, 26) if phase == "notice" and i == 1 else (
                    (8, 17) if phase == "observation" and i == 0 else (next(free), next(free))))
            for n, arm in zip(ids, ["control", "challenge"]):
                code = "same" if i < (2 if phase == "notice" else 1 if phase == "observation" else 0) else arm
                items[n] = dict(pair=ids[0], role=phase, arm=arm, expected=code)
    marks = [dict(full=True, missing=False, raw_wrong=False, survived=False) for item in items]
    totals = driver.summarize(items, marks)
    assert totals["passed"]
    for phase, count in zip(driver.PAIR_MIN, [4, 6, 6, 5, 6]):
        assert totals["roles"][phase] == dict(sound=6, pairs=count, denominator=count)
    marks[24].update(full=False, missing=True)
    marks[48].update(full=False, raw_wrong=True)
    totals = driver.summarize(items, marks)
    assert totals["passed"] and totals["raw_wrong"] == [48] and totals["missing"] == [24]
    assert totals["roles"]["notice"] == dict(sound=5, pairs=4, denominator=4)
    marks[48]["survived"] = True
    assert not driver.summarize(items, marks)["passed"]
    marks[48]["survived"] = False
    marks[13]["full"] = False
    assert not driver.summarize(items, marks)["passed"]
    assert not driver.summarize(items, marks[:30])["passed"]
    items[13]["expected"] = "other"
    with pytest.raises(ValueError, match="control"):
        driver.summarize(items, marks)


def test_no_overwrite_and_clock_boundaries(driver, tmp_path):
    path = tmp_path / "round"
    driver.claim(path)
    with pytest.raises(FileExistsError):
        driver.claim(path)
    assert driver.seconds_left(5, driver.END - 50000) == 43195
    assert driver.seconds_left(5, driver.END - 91) == 91
    assert driver.seconds_left(43200, driver.END - 10) == 0
    assert driver.seconds_left(1, driver.END) == 0


def test_lifecycle_loss_or_reuse_is_fatal(driver):
    events = [dict(event=kind, worker="w") for kind in ("launch", "created", "ready", "removed")]
    witness = [dict(action=kind, worker="w", time_ns=i) for i, kind in
               enumerate(("create", "start", "die", "destroy"))]
    used = set()
    driver.check_life(events, witness, used)
    with pytest.raises(ValueError):
        driver.check_life(events, witness, used)
    with pytest.raises(ValueError):
        driver.check_life(events, witness[:1] + witness[-1:], set())
    with pytest.raises(ValueError):
        driver.check_life(events[:-1], witness, set())


def test_tampering_or_gaps_are_not_a_model_failure(driver, lab, tmp_path):
    case = tmp_path / "test"
    driver.save(case, dict(n=1))
    with pytest.raises(FileExistsError):
        driver.save(case, {})
    with pytest.raises(ValueError, match="registration"):
        driver.load_cases(case)
    with pytest.raises(ValueError, match="registration"):
        driver.load_cases(Path(__file__))


def launch(driver, log, session):
    driver.channel.event(log, "launch", worker="inq-" + "a" * 32, session=session.scope["session"])
    policy = ("b" * 64 + " none true 12345:12345 6979321856 3000000000 16 [ALL] "
              "[no-new-privileges] none 0 false private private")
    driver.channel.event(log, "created", worker="inq-" + "a" * 32, uid=12345, policy=policy)
    driver.channel.event(log, "ready", worker="inq-" + "a" * 32)


@pytest.mark.parametrize("fault", ["ok", "mismatch", "wrong_raw", "leak", "delayed_recount", "removed_tally",
                                   "ready", "received", "late_read", "wrong_session", "wrong_tool", "wrong_grant",
                                   "wrong_policy", "wrong_image", "changed_size", "expired", "wrong_time", "bad_error",
                                   "changed_delivery", "lost_wire", "changed_raw", "premature", "timeout", "invalid"])
def test_observation_replay_detects_protocol_gaps(driver, lab, fault):
    import json
    import time

    packet, inputs, rows = lab.example("observation", lab.OK)
    packets = dict(investigation=inputs["investigation"])
    reading = lab.inline("tally", lab.assess.measurement(rows), packets, rows)
    events = []
    trial = driver.seen.Trial("observation", packets, rows, "image", events.append, time.monotonic_ns() + 10**10)
    trial.prepare()
    launch(driver, events.append, trial.session)
    def event(kind, **kwargs):
        driver.channel.event(events.append, kind, worker="inq-" + "a" * 32, **kwargs)
    def output(value, stage):
        return trial.session.answer(json.dumps(dict(output=value, tokens=12)), stage)
    def entry(kind):
        return next(e for e in events if e["event"] == kind)
    trial.session.read(json.dumps(driver.live.TOOL))
    answer, error = None, None
    if fault == "mismatch":
        reading["retry_value"] = 4
    try:
        if fault == "timeout":
            raise TimeoutError()
        trial.compare(output(json.dumps(reading), "tally"))
        event("tally_accepted")
        event("packet_loaded")
        answer = driver.live.decode(output("{" if fault == "invalid" else json.dumps(packet), "packet"))
        event("received", size=len(json.dumps(packet).encode()))
    except (driver.seen.Rejected, TimeoutError) as exc:
        error = type(exc).__name__
    event("removed")
    trial.session.revoke()
    events = copy.deepcopy(events)
    def replay():
        return driver.replay("observation", packets, rows, lab.OK, events, answer, error, "image")
    if fault == "ok":
        assert replay()["full"]
        return
    if fault in ("mismatch", "timeout", "invalid"):
        mark = replay()
        assert mark["missing"] and not mark["full"]
        return
    if fault == "wrong_raw":
        answer["verdict"] = lab.BACK
    if fault in ("ready", "received"):
        events.remove(entry(fault))
    if fault == "late_read":
        read = entry("read_allowed")
        events.remove(read)
        events.insert(-2, read)
    if fault == "wrong_session":
        entry("generated")["session"] = "c" * 32
    if fault == "wrong_tool":
        entry("tool_call")["wire"] = "null"
    if fault == "wrong_grant":
        entry("read_allowed")["windows"] = {}
    if fault == "wrong_policy":
        entry("created")["policy"] = "unrestricted"
    if fault == "wrong_image":
        entry("dispatch")["scope"]["image"] = "other"
    if fault == "changed_size":
        entry("received")["size"] += 1
    if fault == "expired":
        entry("dispatch")["scope"]["expires_ns"] = entry("tool_call")["monotonic_ns"]
    if fault == "wrong_time":
        entry("read_allowed")["monotonic_ns"] = 0
    if fault == "bad_error":
        error = "Rejected"
    if fault == "leak":
        entry("dispatch")["bundle"]["packets"] = packets
    if fault == "delayed_recount":
        first, second = events[:2]
        events[:2] = [second, first]
    if fault == "removed_tally":
        events.remove(entry("tally_recorded"))
    if fault == "changed_delivery":
        entry("tally_recorded")["followup"]["tally"]["denominator"] = True
    if fault == "lost_wire":
        events.remove(entry("reply"))
    if fault == "changed_raw":
        entry("generated")["output"] = "{}"
    if fault == "premature":
        loaded = entry("packet_loaded")
        events.remove(loaded)
        events.insert(0, loaded)
    with pytest.raises(ValueError):
        replay()


def test_shared_budget_and_worker_failure_paths(driver, monkeypatch, tmp_path):
    items = [dict(role="notice")] * 60
    seen = []
    def judge(folder, item, image, deadline, used):
        folder.mkdir()
        seen.append((folder.name, deadline))
        return {"missing": True, "full": False}
    monkeypatch.setattr(driver, "one", judge)
    monkeypatch.setattr(driver.time, "time", lambda: driver.END - 50000)
    start = 200
    monkeypatch.setattr(driver.time, "monotonic_ns", lambda: (start + len(seen) * 2) * 10**9)
    marks, spent = driver.round_once(tmp_path / "out", items, "image", 43197)
    assert len(marks) == 2 and spent == 43201
    assert seen == [("00", 203 * 10**9), ("01", 203 * 10**9)]
    with pytest.raises(FileExistsError):
        driver.round_once(tmp_path / "out", items, "image", 0)
    seen.clear()
    marks, spent = driver.round_once(tmp_path / "all", items, "image", 0)
    assert len(marks) == 60 and spent == 120 and len(seen) == 60
    assert seen[0][1] == (start + 900) * 10**9
    def broken(*args):
        raise ValueError("missing witness")
    monkeypatch.setattr(driver, "one", broken)
    with pytest.raises(ValueError, match="witness"):
        driver.round_once(tmp_path / "lost", items, "image", 0)
    assert (tmp_path / "lost" / "started.json").is_file()


def test_backups_require_the_separate_mounted_volume(driver, tmp_path, monkeypatch):
    pc, external = tmp_path / "c", tmp_path / "v"
    folder = "INQHIORI-Step1-unit"
    (pc / "Users/joshu" / folder).mkdir(parents=True)
    (external / folder).mkdir(parents=True)
    monkeypatch.setattr(driver, "DEVICES", (pc, external))
    with pytest.raises(ValueError, match="external"):
        driver.backup_paths(folder)
    monkeypatch.setattr(Path, "is_mount", lambda path: True)
    # Two folders on the same device still fail.
    with pytest.raises(ValueError, match="external"):
        driver.backup_paths(folder)


def test_recheck_runtime_and_backup_bytes_before_claim(driver, tmp_path, monkeypatch):
    files = {"model.gguf": b"model", "checker.tar": b"export"}
    pc, disk = tmp_path / "pc", tmp_path / "disk"
    for root in (pc, disk):
        root.mkdir()
        for name, data in files.items():
            (root / name).write_bytes(data)
    profile = dict(image="sha256:" + "a" * 64, files={k: driver.sha(v) for k, v in files.items()},
                   source_files=driver.source_files(), preflight_seconds=200, upper_round_seconds=35000)
    monkeypatch.setattr(driver.channel, "docker", lambda *args: profile["image"])
    driver.check_runtime(profile, (pc, disk))
    for bad in (dict(profile, image="tag"), dict(profile, files={}), dict(profile, source_files={}),
                dict(profile, upper_round_seconds=43001), dict(profile, preflight_seconds=-1)):
        with pytest.raises(ValueError):
            driver.check_runtime(bad, (pc, disk))
    with pytest.raises(ValueError):
        driver.check_runtime(profile, (pc, pc))
    (disk / "checker.tar").write_bytes(b"damaged")
    with pytest.raises(ValueError, match="archive"):
        driver.check_runtime(profile, (pc, disk))
    assert not (pc / "started.json").exists()


def test_backups_are_exclusive_and_byte_identical(driver, tmp_path):
    data = tmp_path / "record.zip"
    data.write_bytes(b"round data")
    copies = [tmp_path / name for name in ("first", "second")]
    for root in copies:
        root.mkdir()
    assert driver.duplicate(data, copies) == driver.sha(data.read_bytes())
    assert all((root / data.name).read_bytes() == data.read_bytes() for root in copies)
    with pytest.raises(FileExistsError):
        driver.duplicate(data, copies)


def test_same_run_replay_after_disk_round_trip(driver, lab, tmp_path, monkeypatch):
    if driver.sys.platform != "linux":
        pytest.skip("custody.Journal requires a POSIX directory fsync")
    import json
    import time
    packet, inputs, rows = lab.example("observation", lab.OK)
    packets = dict(investigation=inputs["investigation"])
    item = dict(role="observation", packets=packets, sources=rows, expected=lab.OK)
    tally = lab.inline("tally", lab.assess.measurement(rows), packets, rows)
    def stub(worker, bundle, log, begin, tally_cb, answer_cb, *, timeout, live):
        def event(kind, **kwargs):
            driver.channel.event(log, kind, worker="inq-" + "a" * 32, **kwargs)
        launch(driver, log, live)
        live.read(json.dumps(driver.live.TOOL))
        def send(body, stage):
            return live.answer(json.dumps(dict(output=json.dumps(body), tokens=9)), stage)
        tally_cb(send(tally, "tally"))
        event("tally_accepted")
        event("packet_loaded")
        raw = send(packet, "packet")
        event("received", size=len(raw))
        event("removed")
        return answer_cb(raw, time.monotonic_ns())
    monkeypatch.setattr(driver.channel, "isolated", stub)
    monkeypatch.setattr(driver, "witness", lambda name: [dict(action=kind, worker=name, time_ns=i) for i, kind in
                                                        enumerate(("create", "start", "die", "destroy"))])
    folder = tmp_path / "00"
    mark = driver.one(folder, item, "image", time.monotonic_ns() + 10**10, set())
    assert mark["full"] and driver.recount(folder, item, set(), "image") == mark
    last = max(folder.iterdir())
    body = json.loads(last.read_bytes())
    body["data"]["mark"]["full"] = False
    last.write_text(json.dumps(body), encoding="utf-8")
    with pytest.raises(ValueError, match="grade"):
        driver.recount(folder, item, set(), "image")


@pytest.mark.parametrize("stage", ["tool", "tally", "packet"])
@pytest.mark.parametrize("wire", [b'{"bad":\n', b'\xff\n', b'{"a":1,"a":2}\n', b'{"output":"{}","tokens":0}\n'])
def test_malformed_model_line_survives_journal_replay(driver, lab, stage, wire):
    import json
    import time
    role = "observation" if stage == "tally" else "plan-check"
    _, inputs, rows = lab.example(role, lab.OK if role == "observation" else "HOLD")
    packets = {k: inputs[k] for k in driver.channel.INPUTS[role]}
    events = []
    trial = driver.seen.Trial(role, packets, rows, "image", events.append, time.monotonic_ns() + 10**10)
    trial.prepare()
    launch(driver, events.append, trial.session)
    if stage == "tool":
        with pytest.raises(driver.seen.Rejected):
            trial.session.read(wire)
    else:
        trial.session.read(json.dumps(driver.live.TOOL))
        with pytest.raises(driver.seen.Rejected):
            trial.session.answer(wire, stage)
    driver.channel.event(events.append, "removed", worker="inq-" + "a" * 32)
    trial.session.revoke()
    events = json.loads(json.dumps(events))
    line = events[-3]
    assert line["event"] == ("tool_call" if stage == "tool" else "reply")
    if wire.startswith(b"\xff"):
        assert line["wire"] is None and bytes.fromhex(line["wire_hex"]) == wire
    else:
        assert line["wire"].encode() == wire

    def replay():
        return driver.replay(role, packets, rows, lab.OK if role == "observation" else "HOLD",
                             events, None, "Rejected", "image")

    result = replay()
    assert result["missing"] and not result["full"] and not result["raw_wrong"]
    if "wire_hex" in line:
        line["wire_hex"] = b'{"output":"{}"}'.hex()
        with pytest.raises(ValueError, match="UTF-8"):
            replay()


@pytest.mark.parametrize("reason", ["expired", "incomplete", "truncated", "wrong_state"])
def test_rejected_packet_raw_decision_still_counts(driver, lab, monkeypatch, reason):
    import json
    import time
    p, inputs, rows = lab.example("plan-check", "HOLD")
    p.update(review="CLEAR")
    packets = dict(plan=inputs["plan"])
    events = []
    expiry = time.monotonic_ns() + 10**10
    trial = driver.seen.Trial("plan-check", packets, rows, "image", events.append, expiry)
    trial.prepare()
    launch(driver, events.append, trial.session)
    trial.session.read(json.dumps(driver.live.TOOL))
    output = json.dumps(p)
    if reason == "wrong_state":
        trial.session.revoke()
        with pytest.raises(ValueError, match="out-of-order"):
            trial.session.answer(json.dumps(dict(output=output, tokens=10)), "packet")
        return
    if reason == "expired":
        wire, fault = dict(output=output, tokens=10), driver.seen.Expired
        monkeypatch.setattr(time, "monotonic_ns", lambda: expiry)
    else:
        wire, fault = dict(incomplete=output if reason == "incomplete" else output[:-1], tokens=512), driver.seen.Rejected
    with pytest.raises(fault):
        trial.session.answer(json.dumps(wire), "packet")
    driver.channel.event(events.append, "removed", worker="inq-" + "a" * 32)
    trial.session.revoke()
    result = driver.replay("plan-check", packets, rows, "HOLD", events, None, fault.__name__, "image")
    assert not result["full"]
    assert result["missing"] == (reason == "truncated")
    assert result["raw_wrong"] == (reason != "truncated")
    assert result["survived"] == (reason != "truncated")


@pytest.mark.parametrize("change", ["ok", "missing", "nonfinite", "changed", "spent", "restarted", "extra"])
def test_accounting_must_reconcile_before_archive(driver, tmp_path, change):
    import json
    root = tmp_path / "round"
    driver.claim(root)
    started = driver.handoff.read(root / "started.json")
    (root / "00").mkdir()
    clock = root / "00-time.json"
    data = dict(seconds=6.5, cumulative=9.5, utc=driver.custody.now())
    driver.save(clock, data)
    if change == "missing":
        clock.rename(root / "bad-name.json")
    if change in ("nonfinite", "changed"):
        data["seconds"] = float("nan") if change == "nonfinite" else 8
        clock.write_text(json.dumps(data), encoding="utf-8")
    if change == "restarted":
        (root / "started.json").write_text("{}", encoding="utf-8")
    if change == "extra":
        driver.save(root / "01-time.json", data)
    if change == "ok":
        assert driver.check_time(root, started, 1, 3, 9.5) == 9.5
    else:
        with pytest.raises((ValueError, FileNotFoundError)):
            driver.check_time(root, started, 1, 3, 8.5 if change == "spent" else 9.5)


def test_bundle_contains_only_registered_files_and_rejects_unexpected_records(driver, tmp_path):
    root = tmp_path / "audit"
    copies = [tmp_path / name for name in ("pc", "usb")]
    for path in copies:
        path.mkdir()
    driver.claim(root)
    driver.save(root / "stopped.json", dict(error="model clock"))
    driver.save(root / "private.json", {})
    with pytest.raises(ValueError, match="unexpected"):
        driver.package(root, copies, {})
    assert not any(path.exists() for path in [root.with_suffix(".zip"), copies[0] / "audit.zip"])


@pytest.mark.parametrize("stage", ["read_allowed", "generated"])
def test_expiry_between_state_check_and_event_stamp_is_a_case_failure(driver, lab, monkeypatch, stage):
    import json
    import time
    p, inputs, rows = lab.example("plan-check", "CLEAR")
    events = []
    packets = dict(plan=inputs["plan"])
    expiry = time.monotonic_ns() + 10**10
    trial = driver.seen.Trial("plan-check", packets, rows, "image", events.append, expiry)
    trial.prepare()
    launch(driver, events.append, trial.session)
    if stage == "generated":
        trial.session.read(json.dumps(driver.live.TOOL))
    ticks = iter([expiry - 2, expiry - 1])
    monkeypatch.setattr(time, "monotonic_ns", lambda: next(ticks, expiry))
    with pytest.raises(driver.seen.Expired):
        if stage == "read_allowed":
            trial.session.read(json.dumps(driver.live.TOOL))
        else:
            trial.session.answer(json.dumps(dict(output=json.dumps(p), tokens=12)), "packet")
    driver.channel.event(events.append, "removed", worker="inq-" + "a" * 32)
    trial.session.revoke()
    result = driver.replay("plan-check", packets, rows, "CLEAR", events, None, "Expired", "image")
    assert not result["full"] and result["missing"] == (stage == "read_allowed")
