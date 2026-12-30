"""Review agreement, independent custody and archival retention."""
import json
import os
from pathlib import Path
import sys
import time
from unittest.mock import MagicMock

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / ".claude/skills/inqhiori-handoff/scripts"


@pytest.fixture
def api(monkeypatch):
    monkeypatch.syspath_prepend(str(SCRIPTS))
    import live
    import vault
    return live, vault


@pytest.fixture
def linux(api):
    if sys.platform != "linux":
        pytest.skip("Local Linux principal and storage contract")
    return api


def policy(case="initial", reserved="forecast"):
    return dict(case=case, approval="ticket-" + case, identities={"d:1-1":"original","z:1-1":reserved},
                history=dict(case_id=case), purpose="synthetic comparison",
                manifest=dict(reserved=["z:1-1", "1"]), deadline=time.time()+60, dispose_at=time.time()+120)


@pytest.mark.parametrize("second", ["forecast", "FORECAST", "original", "../bad"])
def test_durable_reservation(linux, tmp_path, second):
    _, vault = linux
    _, slot = vault._register(tmp_path, policy())
    assert (slot / "reserved").is_dir()
    with pytest.raises(ValueError):
        vault._register(tmp_path, policy("later", second))


def test_past_outcomes_do_not_become_discovery(linux, tmp_path):
    _, vault = linux
    vault._register(tmp_path, policy())
    different = policy("later", "new")
    different["identities"]["d:1-1"] = "forecast"
    with pytest.raises(ValueError, match="previously used"):
        vault._register(tmp_path, different)


def test_approval_id_single_use(linux, tmp_path):
    _, vault = linux
    vault._register(tmp_path, policy())
    with pytest.raises(FileExistsError):
        vault._register(tmp_path, policy("later","new") | {"approval":"ticket-initial"})


@pytest.mark.parametrize("change", [dict(dispose_at=0),dict(purpose=" "),dict(deadline=0)])
def test_policy_needs_scope_and_retention(linux, tmp_path, change):
    _, vault = linux
    with pytest.raises(ValueError, match="retention"):
        vault._register(tmp_path, policy() | change)


def test_private_storage_only(linux, tmp_path):
    _, vault = linux
    public = tmp_path/"records"
    public.mkdir()
    public.chmod(0o755)
    with pytest.raises(ValueError, match="private"):
        vault._register(public, policy())


def test_loss_of_replica_stops_write(linux, tmp_path):
    live, _ = linux
    sink = MagicMock(spec=live.custody.Link)
    sink.send.return_value=["records",2]
    j = live.custody.Journal(tmp_path/"records",sink)
    with pytest.raises(ValueError, match="acknowledgement"):
        j.append("example")
    assert j.read(tmp_path/"records")[0]["kind"]=="example"


def test_archive_refuses_shared_uid_and_refusal(linux, tmp_path):
    live, vault = linux
    link = MagicMock(spec=live.custody.Link)
    link.peer = dict(pid=21,uid=os.getuid()+1)
    archive = vault.Archive(tmp_path,link)
    with pytest.raises(ValueError, match="shared service"):
        archive.open(dict(pid=22,uid=os.getuid()+1),policy())
    link.send.return_value = dict(approved=False)
    with pytest.raises(ValueError, match="authority refused"):
        archive.open(dict(pid=22,uid=os.getuid()+2),policy())
    assert not (tmp_path/"cases"/"initial"/"records").exists()


def test_incomplete_archive_quarantined(linux, tmp_path):
    live, vault = linux
    with pytest.raises(ValueError, match="quarantine"):
        vault.recover(tmp_path,tmp_path/"second",tmp_path/"third")


@pytest.mark.parametrize("actual", ["CLEAR","HOLD"])
def test_private_assessment_is_never_substituted(linux, tmp_path, actual):
    live, _ = linux
    def judge(phase, packets, originals):
        assert phase=="plan-check" and packets["plan"]["attempt_limit"]==2
        assert originals["rules"]=="1"
        return dict(expected="HOLD",basis="rules:1 single attempt")
    c=live.custody.Custodian(tmp_path/"test",history=dict(case_id="x"),deadline=time.time()+100,
        approval="training",retention="local",image="fixed",forms={},
        discovery=[live.Source("o","1","raw")], terms=live.Source("rules","2","1"),
        identities={"o:1-1":"d","rules:1-1":"t"},screen=lambda *_:dict(accept=True,reason="checked"),
        inspect_seal=None,read_once=None,lifecycle=None,authorize=None,judge=judge)
    c.event(dict(event="granted",session="s",scope=dict(phase="plan-check",attempt=1,session="s",fresh=True,
        case="x",executor="model",windows={"o:1-1":"1","rules:1-1":"2"})))
    bundle=dict(form={},packets=dict(plan=dict(attempt_limit=2)))
    c.event(dict(event="dispatch",phase="plan-check",bundle=bundle))
    assert bundle==dict(form={},packets=dict(plan=dict(attempt_limit=2)))
    c.event(dict(event="read_allowed",session="s",originals={"o":"raw","rules":"1"}))
    e=dict(event="generated",session="s",tokens=5,stage="packet",output=json.dumps(dict(review=actual)))
    if actual=="CLEAR":
        with pytest.raises(ValueError,match="screening stopped"):
            c.event(e)
        assert not c.screened
    else:
        c.event(e)
        assert c.screened["plan-check",1]["review"]==actual
    rows=c.audit.read(c.audit.directory)
    assert [r["kind"] for r in rows[-3:]]==["assessment","comparison","screen"]
    assert rows[-2]["data"]["actual"]==actual
    assert rows[-1]["data"]["accept"]==(actual=="HOLD")


def test_ballot_preserves_all_choices_and_requires_observations(api):
    live,_=api
    spec=dict(instruction="record",layouts=[dict(review="{HOLD|CLEAR}",source_check="line {digit}")],
              ballot=dict(measure="one {digit} | two {digit}",instruction="compare",rule="equal?"))
    with pytest.raises(ValueError,match="every disposition"):
        live.layouts.compile_forms({"plan-check":spec})
    spec["layouts"].append(dict(review="HOLD_REFRAME",source_check="line {digit}",defect="{SCOPE|CONTRAST}"))
    ballot=live.layouts.compile_forms({"plan-check":spec})["plan-check"]["ballot"]
    assert set(ballot["choices"])=={"HOLD","HOLD_REFRAME","CLEAR"}
    spec["ballot"]["measure"]="one {digit}"
    with pytest.raises(ValueError,match="both sides"):
        live.layouts.compile_forms({"plan-check":spec})


@pytest.mark.parametrize("issue", ["none","late","missing","bad_match","scripted","unblocked"])
def test_compare_original_disposition_on_recovery(api, issue):
    _, vault = api
    def item(n,kind,**fields):
        return dict(monotonic_ns=n,kind=kind,data=dict(phase="plan-check",session="s",**fields))
    records=[dict(kind="event",data=dict(event=dict(event="granted",session="s",
                  scope=dict(phase="plan-check",executor="fixture" if issue=="scripted" else "model")))),
             dict(kind="event",monotonic_ns=3,data=dict(event=dict(event="generated",session="s",tokens=8,
                  stage="packet",output=json.dumps(dict(review="CLEAR")))))]
    audit=[item(4 if issue=="late" else 2,"assessment",expected="HOLD"),
           item(5,"comparison",matches=issue=="bad_match",actual="CLEAR"),
           item(6,"screen",accept=issue=="unblocked")]
    if issue=="none":
        vault._reviews(records,audit)
        return
    if issue=="missing":
        audit.pop()
    with pytest.raises((ValueError,KeyError)):
        vault._reviews(records,audit)
