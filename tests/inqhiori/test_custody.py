"""Authenticated local delivery, screening and fail-closed audit recovery."""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / ".claude/skills/inqhiori-handoff/scripts"


@pytest.fixture
def api(monkeypatch):
    monkeypatch.syspath_prepend(str(SCRIPTS))
    import live
    return live


def test_layouts_require_measured_choices(api):
    compile_forms = api.layouts.compile_forms
    with pytest.raises(ValueError):
        compile_forms({"notice":dict(instruction="choose", grammar='root ::= "answer"')})
    layout = dict(verdict="INTEGRATE", source_check="already done")
    spec = dict(integrate=dict(instruction="check", layouts=[layout]))
    with pytest.raises(ValueError, match="refusal"):
        compile_forms(spec)
    layout["verdict"] = "{INTEGRATE|RETURN_TO_MAKER}"
    with pytest.raises(ValueError, match="own measurements"):
        compile_forms(spec)
    layout["source_check"] = "file:1 count={digit}"
    with pytest.raises(ValueError, match="before the decision"):
        compile_forms(spec)
    layout["verdict"] = layout.pop("verdict")
    assert "[0-9]" in compile_forms(spec)["integrate"]["grammar"]
    with pytest.raises(ValueError, match="measurement"):
        compile_forms(dict(tally=dict(instruction="read", layouts=[dict(observed=dict(count=2))])))


@pytest.mark.skipif(sys.platform != "linux", reason="Linux peer credentials and synced directories")
def test_real_two_process_link(api, tmp_path):
    # The listener must be created by the service for SO_PEERCRED to attest it.
    proc = subprocess.Popen([sys.executable, "-I", "-B", "-c", """
import os,socket,sys
sys.path.insert(0,sys.argv[1])
import custody
s=socket.socket(socket.AF_UNIX)
s.bind("audit.sock")
s.listen()
print('ready', flush=True)
with s.accept()[0] as c:
    try:
        custody._peer(c,(os.getppid(),os.getuid()))
    except ValueError as e:
        assert "independent service account" in str(e)
    else:
        raise AssertionError("same account")
    peer={"pid":os.getppid(),"uid":os.getuid()}
    with c.makefile('rb') as f:
        req=custody._receive(f)
        custody._send(c,dict(n=req['n'],result=peer))
""",str(SCRIPTS)], cwd=tmp_path, stdout=subprocess.PIPE)
    try:
        assert proc.stdout.readline()==b"ready\n"
        with socket.socket(socket.AF_UNIX) as s:
            s.connect(str(tmp_path / "audit.sock"))
            with pytest.raises(ValueError,match="unexpected"):
                api.custody._peer(s,(proc.pid+1,os.getuid()))
            with pytest.raises(ValueError,match="independent service"):
                api.custody._peer(s,(proc.pid,os.getuid()))
            with pytest.raises(ValueError,match="independent service"):
                api.custody.Link(s,(proc.pid,os.getuid()))
            api.custody._send(s,dict(n=1))
            with s.makefile("rb") as stream:
                assert api.custody._receive(stream)==dict(n=1,result=dict(pid=os.getpid(),uid=os.getuid()))
        assert proc.wait(timeout=5)==0
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait()


@pytest.fixture
def policy(api, tmp_path):
    if sys.platform != "linux":
        pytest.skip("Linux custody journal")
    src=api.Source("a","v1","a\nb")
    return dict(root=tmp_path / "records",history=dict(case_id="slot"),deadline=time.time()+300,
                approval="synthetic only",retention="local tests",image="image",forms={},
                discovery=[src],terms=api.Source("t","v1","terms"),reserved=("z:1-1","v2"),
                identities={"a:1-2":"first","z:1-1":"next","t:1-1":"terms"},
                screen=lambda *_:dict(accept=True,reason="test"),
                inspect_seal=lambda:dict(intact=True,reads=0),
                authorize=lambda *_:True,read_once=lambda *_:pytest.fail("unapproved read"),
                lifecycle=lambda name:[])


def test_provenance_and_custody_required(api,policy):
    with pytest.raises(ValueError,match="canonical"):
        api.custody.Custodian(**(policy|dict(identities=policy["identities"]|{"z:1-1":"FIRST"})))
    c=api.custody.Custodian(**policy)
    with pytest.raises(ValueError,match="unapproved deployment"):
        c.process("register",dict(c.manifest,history=c.history,image="other"))
    c.process("register",dict(c.manifest,history=c.history))
    with pytest.raises(ValueError,match="withheld"):
        c.process("access",dict(authorization=dict(permission="RELEASE")))
    with pytest.raises(FileExistsError):
        api.custody.Custodian(**policy)


def test_registered_screen_and_evidence(api,policy):
    c=api.custody.Custodian(**policy)
    scope=dict(case="slot",session="s",phase="identify",fresh=True,windows={"a:1-2":"v1"},attempt=1)
    c.event(dict(event="granted",session="s",scope=scope))
    with pytest.raises(ValueError,match="source bytes"):
        c.event(dict(event="read_allowed",session="s",originals=dict(a="wrong")))
    c.event(dict(event="read_allowed",session="s",originals=dict(a="a\nb")))
    c.screen=lambda *_:dict(accept=False,reason="unsupported claim")
    with pytest.raises(ValueError,match="screening stopped"):
        c.event(dict(event="generated",session="s",output="{}",stage="packet"))
    records=api.custody.Journal.read(policy['root']/'custody')
    assert records[-1]['data']['accept'] is False


def cleared(api, policy):
    c=api.custody.Custodian(**policy)
    c.supervisor="principal"
    c.registered=True
    plan=dict(recorded_at=api.custody.now(),results_pointer="z:1-1",terms_pointer="t:1",review_requested=True)
    check=dict(review="CLEAR",recorded_at=api.custody.now())
    c.screened={("plan",1):dict(results_pointer="z:1-1"),("plan-check",1):dict(review="CLEAR")}
    c.document("plan.json",json.dumps(plan))
    c.document("plan-check.json",json.dumps(check))
    auth=api.handoff.scope(c.history,plan,1,check["recorded_at"])
    auth.update(authorization_id="one",supervisor="principal",authorized_at=api.custody.now(),permission="RELEASE")
    return c,auth


@pytest.mark.parametrize("key,value", [("revision",2), ("case_id","other"),
    ("results_pointer","a:1-2"),("supervisor","other"),("cleared_at","old"),("plan_recorded_at","old")])
def test_bind_current_permission(api,policy,key,value):
    c,auth=cleared(api,policy)
    auth[key]=value
    with pytest.raises(ValueError,match="principal"):
        c.document("authorization.json",json.dumps(auth))


def test_independent_permission(api,policy):
    c,auth=cleared(api,policy)
    c.authorize=lambda *_:False
    with pytest.raises(ValueError,match="approval denied"):
        c.document("authorization.json",json.dumps(auth))
    assert not c.used


def test_hold_and_withholding(api,policy):
    c,auth=cleared(api,policy)
    c.docs["plan-check.json"]["review"]="HOLD"
    with pytest.raises(ValueError,match="review required"):
        c.document("authorization.json",json.dumps(auth))
    c.docs["plan-check.json"]["review"]="CLEAR"
    auth["permission"]="WITHHOLD"
    c.document("authorization.json",json.dumps(auth))
    with pytest.raises(ValueError,match="withheld"):
        c.process("access",dict(authorization=auth))
    assert not c.used


@pytest.mark.parametrize("issue", ["earlier", "expired","good","source lost"])
def test_custodian_read_once(api,policy,issue):
    c,auth=cleared(api,policy)
    c.document("authorization.json",json.dumps(auth))
    if issue=="earlier":
        c.inspect_seal=lambda:dict(intact=True,reads=1)
    if issue=="expired":
        c.deadline=0
    def access():
        return c.process("access",dict(authorization=auth))
    if issue in ("earlier","expired"):
        with pytest.raises(ValueError,match="prior access|expired"):
            access()
        assert not c.used
        return
    def read(a):
        if issue=="source lost":
            raise OSError("lost")
        receipt=dict(first_access_at=api.custody.now(),authorization_id="one",results_pointer="z:1-1")
        return receipt,api.Source("z","v2","raw"),dict(reads=1,prior_reads=0)
    c.read_once=read
    if issue=="source lost":
        with pytest.raises(OSError):
            access()
    else:
        assert access()["source"]["text"]=="raw"
    assert c.used
    with pytest.raises(ValueError,match="unavailable"):
        access()


def test_journal_loss_is_terminal(api,policy):
    root=policy["root"]
    c=api.custody.Custodian(**policy)
    c.audit.append("connected")
    c.archive.append("register")
    c.archive.append("document",key="closed.txt",text="stop")
    with pytest.raises(ValueError,match="incomplete archive"):
        api.custody.reconcile(root)
    c.archive.append("finish")
    c.audit.append("finished",records=3)
    assert api.custody.reconcile(root)["status"]=="STOPPED"
    (root/"records"/"000002.json").rename(root/"held")
    with pytest.raises(ValueError,match="gap"):
        api.custody.reconcile(root)


def test_docker_witness_required(api):
    log=[dict(worker="role",action=k,time_ns=i) for i,k in enumerate(("create","start","die","destroy"))]
    api.custody.check_lifecycle("role",log)
    with pytest.raises(ValueError,match="incomplete"):
        api.custody.check_lifecycle("role",log[:-1])


def test_recheck_seal_after_archive_sync(api,policy):
    c,auth=cleared(api,policy)
    c.document("authorization.json",json.dumps(auth))
    checks=iter([dict(intact=True,reads=0),dict(intact=False,reads=1)])
    c.inspect_seal=lambda:next(checks)
    with pytest.raises(ValueError,match="prior access"):
        c.process("access",dict(authorization=auth))
    assert c.used
    assert c.audit.read(c.audit.directory)[-1]["kind"]=="consume"


def count_session(api, policy, *, reference=True, rule="Pass if retries >= 6, otherwise fail", value=7):
    """Exercise the real custody event and document handlers with a permissive packet screen."""
    def recount(targets, raw, *, metric):
        assert metric == "retries"
        assert targets == ["z:1-1"] and raw == {"t": "terms", "z": f"job=X retries={value}"}
        return dict(measurement_status="MEASURED", observed={"retries": int(raw["z"].split("=")[-1])},
                    denominator=1, checked_ranges=targets)
    c = api.custody.Custodian(**policy, recount=recount if reference else None,
                              judge=lambda *_: dict(expected="PASS_TO_REFLECTION", basis="complete"))
    c.auth = {"permission": "RELEASE", "authorization_id": "fixture"}
    c.docs["authorization.json"] = c.auth
    c.result = {"source": dict(pointer="z:1-1", version="v2", text=f"job=X retries={value}")}
    c.docs["plan.json"] = dict(results_pointer="z:1-1", terms_pointer="t:1-1", decision_rule=rule)
    c.docs["release.json"] = {"first_access_at": "instant"}
    raw = dict(execution="COMPLETE", deviations="none", evidence=[dict(source_pointer="z:1",
               raw_excerpt=f"job=X retries={value}")])
    c.screened["investigation", 1] = raw
    e = dict(raw, plan=c.docs["plan.json"], release_receipt=dict(c.auth, **c.docs["release.json"]))
    c.registered = True
    def submit(kind, **fields):
        c.archive.append(kind, **fields)
        return c.process(kind, fields)
    def document(key, value):
        submit("document", key=key, text=json.dumps(value))
    def event(kind, **values):
        return submit("event", event=dict(event=kind, **values))
    document("E1.json", e)
    sources = c.originals("observation")
    scope = dict(session="independent", phase="observation", executor="model", attempt=1, fresh=True,
                 case="slot", windows={s["pointer"]: s["version"] for s in sources})
    event("granted", scope=scope, session="independent")
    bundle = dict(role=api.handoff.measurement_role("tally"), form={}, tools=[api.TOOL], preserve=False,
                  targets=["z:1-1"], metric="retries")
    originals = {s["pointer"].split(":")[0]: s["text"] for s in sources}
    return c, event, document, bundle, originals


@pytest.mark.parametrize("problem", ["none", "wrong", "boolean", "stop", "denominator", "float", "early_context",
                                     "provider", "wrong_target", "hint", "changed_e", "changed_document",
                                     "changed_followup", "unscreened"])
def test_private_recount_before_exposure(api, policy, problem):
    import vault
    c, event, document, bundle, originals = count_session(api, policy, reference=problem != "provider")
    if problem == "wrong_target":
        bundle["targets"] = ["a:1-1"]
    if problem == "hint":
        bundle["answer"] = 7
    if problem == "changed_e":
        c.docs["E1.json"]["execution"] = "NOT_RUN"
    if problem in ("provider", "wrong_target", "hint", "changed_e"):
        with pytest.raises(ValueError):
            event("dispatch", phase="observation", bundle=bundle)
        return
    assert event("dispatch", phase="observation", bundle=bundle) is None
    if problem == "early_context":
        with pytest.raises(ValueError, match="source bytes"):
            event("read_allowed", session="independent", originals=originals)
        return
    event("read_allowed", session="independent", originals=api.handoff.blind_sources(originals, c.docs["E1.json"]))
    t = dict(measurement_status="MEASURED", observed={"retries": 7}, denominator=1, checked_ranges=["z:1-1"])
    changes = dict(wrong={"observed": {"retries": 1}}, boolean={"denominator": True},
                   stop=dict(measurement_status="NOT_RUN", observed={"runs": 0}, denominator="unknown"),
                   denominator={"denominator": "unknown"}, float={"observed": {"retries": 7.0}})
    def generate(answer):
        return event("generated", session="independent", output=json.dumps(answer), tokens=32, stage="tally")
    if problem in changes:
        with pytest.raises(ValueError, match="screening stopped"):
            generate(t | changes[problem])
        assert ("tally", 1) not in c.screened
    else:
        if problem == "unscreened":
            with pytest.raises((ValueError, KeyError)):
                document("tally1.json", t)
            return
        assert generate(t) == t
        if problem == "changed_document":
            with pytest.raises(ValueError, match="unapproved tally"):
                document("tally1.json", dict(t, denominator=True))
            return
        document("tally1.json", t)
        follow = dict(form={}, packets={"investigation": c.docs["E1.json"]}, tally=t,
                      originals=originals, role=api.handoff.measurement_role("observation"))
        if problem == "changed_followup":
            with pytest.raises(ValueError, match="changed tally"):
                event("tally_recorded", followup=dict(follow, tally=dict(t, denominator=0)))
            return
        event("tally_recorded", followup=follow)
        event("packet_loaded")
    event("revoked", session="independent")
    read = api.custody.Journal.read
    records, audit = read(c.archive.directory), read(c.audit.directory)
    vault._recounts(records, audit)
    count, = [r for r in audit if r["kind"] == "recount"]
    if problem == "none":
        count["data"]["tally"]["observed"]["retries"] = 0
        with pytest.raises(ValueError, match="wrong tally"):
            vault._recounts(records, audit)
        count["data"]["tally"]["observed"]["retries"] = 7
    count["monotonic_ns"] = records[-1]["monotonic_ns"]
    with pytest.raises(ValueError, match="late recount"):
        vault._recounts(records, audit)


def test_forward_final_count_across_distinct_return_cycles(api):
    check = api.custody.check_forwarded_tally
    first = dict(observed={"counts": 1}, denominator=1)
    second = dict(observed={"counts": 2}, denominator=1)
    docs = {"tally1.json": first, "F1.json": {"verdict": "RETURN_TO_MAKER"}, "tally2.json": second}
    f = dict(verdict="PASS_TO_REFLECTION", blind_tally=second)
    with pytest.raises(ValueError, match="changed downstream"):
        check("F2.json", dict(f, blind_tally=first), docs)
    check("F2.json", f, docs)
    with pytest.raises(ValueError, match="missing passing"):
        check("G1.json", dict(blind_tally=first), docs)
    docs["F2.json"] = f
    docs["E2.json"] = dict(plan=dict(decision_rule="Pass if counts >= 1, otherwise fail",
                                     error_limits="logical", under_claim="pass", under_rival="fail"))
    second["measurement_status"] = "MEASURED"
    for name in ("G1.json", "G2.json"):
        check(name, dict(blind_tally=second, finding="SUPPORTED_IN_SCOPE"), docs)
        with pytest.raises(ValueError, match="logical prediction"):
            check(name, dict(blind_tally=second, finding="FALSIFIED_IN_SCOPE"), docs)
        for changed in (first, dict(second, denominator=True)):
            with pytest.raises(ValueError, match="changed downstream"):
                check(name, dict(blind_tally=changed), docs)


@pytest.mark.parametrize("issue", ["none", "early_context", "mistranscribed", "no_reading", "wrong_context"])
def test_staged_measurement_and_replay(api, policy, issue):
    import vault
    policy["forms"]["tally"] = dict(instruction="read", lengths={"1": "grammar"})
    c, event, document, bundle, full = count_session(api, policy)
    e = c.docs["E1.json"]
    bundle.update(role=api.handoff.measurement_role("tally"), form=dict(instruction="read", grammar="grammar"))
    event("dispatch", phase="observation", bundle=bundle)
    blind = api.handoff.blind_sources(full, e)
    assert set(blind) == {"z", "t", "custody.authorization"} and {"a", "custody.release"} <= full.keys()
    if issue == "early_context":
        with pytest.raises(ValueError, match="source bytes"):
            event("read_allowed", session="independent", originals=full)
        return
    event("read_allowed", session="independent", originals=blind)
    t = dict(measurement_status="MEASURED", observed={"retries": 7}, denominator=1, checked_ranges=["z:1-1"])
    answer = dict(target_rows=[blind["z"]], **t)
    if issue in ("mistranscribed", "no_reading"):
        answer = t if issue == "no_reading" else dict(answer, target_rows=["job=X retries=0"])
        with pytest.raises(ValueError, match="screening stopped"):
            event("generated", session="independent", output=json.dumps(answer), tokens=32, stage="tally")
        return
    assert event("generated", session="independent", output=json.dumps(answer), tokens=32, stage="tally") == t
    document("tally1.json", t)
    follow = dict(form={}, packets={"investigation": e}, tally=t, originals=full,
                  role=api.handoff.measurement_role("observation"))
    if issue == "wrong_context":
        with pytest.raises(ValueError, match="comparison inputs"):
            event("tally_recorded", followup=dict(follow, originals=blind))
        return
    event("tally_recorded", followup=follow)
    event("packet_loaded")
    event("revoked", session="independent")
    read = api.custody.Journal.read
    vault._recounts(read(c.archive.directory), read(c.audit.directory))


def test_custodian_chooses_notice_form_from_approved_window(api, policy):
    src = api.Source("a", "v1", "outside\na\nb\nafter", 2, 3)
    form = dict(lengths={"2": "two", "3": "three"}, instruction="count")
    policy.update(discovery=[src], identities={src.pointer: "first", "z:1-1": "next", "t:1-1": "terms"},
                  forms={"notice": form}, judge=lambda *_: dict(expected="PASS_TO_GATE", basis="rows 2 and 3"))
    c = api.custody.Custodian(**policy)
    scope = dict(case="slot", session="s", phase="notice", fresh=True, windows={src.pointer: src.version},
                 attempt=1, executor="model")
    c.event(dict(event="granted", session="s", scope=scope))
    originals = {"a": src.view()}
    approved = api.handoff.measurement_form(form, originals, windows=scope["windows"])
    assert approved["grammar"] == "two" and "a:2-3" in approved["instruction"]
    bundle = dict(role=api.handoff.measurement_role("notice"), packets={}, form=approved)
    wrong = dict(bundle, form=api.handoff.measurement_form(form, originals))
    with pytest.raises(ValueError, match="unregistered role layout"):
        c.event(dict(event="dispatch", phase="notice", bundle=wrong))
    c.event(dict(event="dispatch", phase="notice", bundle=bundle))
    assert c.expected == "PASS_TO_GATE"


@pytest.mark.parametrize("phase", ["notice", "observation"])
def test_registered_review_shape_required_even_with_matching_vote(api, policy, phase, monkeypatch):
    import vault
    monkeypatch.syspath_prepend(str(Path(__file__).parent / "qualification"))
    import forms
    spec = forms.formats()[phase]
    if phase == "notice":
        src = api.Source("past.log", "fixed", "a\nb")
        policy.update(discovery=[src], identities={src.pointer: "first", "z:1-1": "next", "t:1-1": "terms"},
                      judge=lambda *_: dict(expected="PASS_TO_GATE", basis="both rows"))
        policy["forms"] = api.layouts.compile_forms({phase: spec})
        c = api.custody.Custodian(**policy)
        def event(kind, **values):
            row = dict(event=kind, **values)
            c.archive.append("event", event=row)
            c.event(row)
        scope = dict(case="slot", session="independent", phase=phase, attempt=1, executor="model",
                     fresh=True, windows={src.pointer: src.version})
        event("granted", session="independent", scope=scope)
        originals = {src.name: src.view()}
        form = api.handoff.measurement_form(policy["forms"][phase], originals, windows=scope["windows"])
        event("dispatch", phase=phase, bundle=dict(role=api.handoff.measurement_role(phase), packets={}, form=form))
        event("read_allowed", session="independent", originals=originals)
        reply = dict(verdict="PASS_TO_GATE", verified_instances=[], base_rate_note="2 of 2")
    else:
        policy["forms"] = api.layouts.compile_forms({phase: spec})
        c, event, document, bundle, originals = count_session(api, policy)
        e = c.docs["E1.json"]
        event("dispatch", phase=phase, bundle=bundle)
        event("read_allowed", session="independent", originals=api.handoff.blind_sources(originals, e))
        t = dict(measurement_status="MEASURED", observed={"retries": 7}, denominator=1, checked_ranges=["z:1-1"])
        event("generated", session="independent", output=json.dumps(t), tokens=15, stage="tally")
        document("tally1.json", t)
        form = api.handoff.comparison_form(policy["forms"][phase], e)
        event("tally_recorded", followup=dict(form=form, packets={"investigation": e}, tally=t,
                                              originals=originals, role=api.handoff.measurement_role(phase)))
        event("packet_loaded")
        reply = dict(verdict="PASS_TO_REFLECTION", status="VALID", evidence=e["evidence"])
    with pytest.raises(ValueError, match="screening stopped"):
        event("generated", session="independent", output=json.dumps(reply), tokens=24, stage="packet")
    assert (phase, 1) not in c.screened
    event("revoked", session="independent")
    read = api.custody.Journal.read
    records, audit = read(c.archive.directory), read(c.audit.directory)
    assert audit[-2]["data"]["matches"] and audit[-1]["data"]["accept"] is False
    vault._reviews(records, audit)
    audit[-1]["data"]["accept"] = True
    with pytest.raises(ValueError, match="accepted reply outside registered form"):
        vault._reviews(records, audit)


@pytest.mark.parametrize("issue", ["missing", "changed", "private", "reference", "worker"])
def test_custodian_checks_public_metric_before_sharing_e(api, policy, issue):
    c, event, _, bundle, originals = count_session(api, policy)
    if issue == "reference":
        # A reader with a fixed schema still has to use the registered name.
        c.recount = lambda targets, raw: dict(measurement_status="MEASURED", observed={"events": 7},
                                              denominator=1, checked_ranges=targets)
    if issue == "missing":
        del bundle["metric"]
    if issue == "changed":
        bundle["metric"] = "events"
    if issue == "private":
        bundle["threshold"] = 6
    if issue == "worker":
        event("dispatch", phase="observation", bundle=bundle)
        event("read_allowed", session="independent",
              originals=api.handoff.blind_sources(originals, c.docs["E1.json"]))
        wrong = dict(measurement_status="MEASURED", observed={"events": 7},
                     denominator=1, checked_ranges=bundle["targets"])
        with pytest.raises(ValueError, match="screening stopped"):
            event("generated", session="independent", output=json.dumps(wrong), tokens=8, stage="tally")
    else:
        with pytest.raises(ValueError, match="metric"):
            event("dispatch", phase="observation", bundle=bundle)
        assert c.reference is None and c.read is None
    assert ("tally", 1) not in c.screened and c.expected is None


def test_archive_checks_metric_against_registered_census(api, policy):
    import vault
    rule = "Pass at 1-1 retries, fail at 0-0, uncertain on incomplete or conflicting data"
    c, event, _, bundle, originals = count_session(api, policy, rule=rule, value=1)
    event("dispatch", phase="observation", bundle=bundle)
    event("read_allowed", session="independent", originals=api.handoff.blind_sources(originals, c.docs["E1.json"]))
    event("revoked", session="independent")
    read = api.custody.Journal.read
    records, audit = read(c.archive.directory), read(c.audit.directory)
    vault._recounts(records, audit)
    sent = next(r["data"]["event"]["bundle"] for r in records if r["kind"] == "event"
                and r["data"]["event"]["event"] == "dispatch")
    sent["metric"] = "events"
    with pytest.raises(ValueError, match="metric"):
        vault._recounts(records, audit)
