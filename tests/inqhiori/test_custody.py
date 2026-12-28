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
    c.event(dict(event="granted",scope=scope))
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
