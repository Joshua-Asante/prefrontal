"""The slice's checkpoints and receipts (plan 10, PR B).

Frozen examples are linked to decisions (``example_linked``), their re-runs on exact commits are
recorded (``example_rerun``), and a receipt says ``continue`` or ``hold`` for one run at
``prepare``, at ``dispatch`` (``run_dispatched``) or after a supersession, as PR #96's B arm
describes: an unresolved or untested dependency holds only the affected run. Re-runs are recorded
here, not executed; PR D runs them.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from attention import stale  # noqa: E402
from worldview import model  # noqa: E402

SETUP = "a" * 40
BUILT = "b" * 40
OTHER = "c" * 40
BLOB = "d" * 40
BLOB_2 = "e" * 40


def add(entries: list[dict], kind: str, **body) -> dict:
    if kind in stale.KINDS:
        stale.check_next(entries, kind, body)
    else:
        model.check_next(entries, kind, body)
    entry = {"seq": len(entries) + 1, "kind": kind, "body": body}
    entries.append(entry)
    return entry


def premise(entries, belief_id, claim, scope="t2", promote=True):
    add(entries, model.PROPOSED, id=belief_id, scope=scope, claim=claim, evidence=[],
        reopening="a later operator ruling in the same scope", by=model.OPERATOR)
    if promote:
        add(entries, model.PROMOTED, id=belief_id, by=model.OPERATOR, simulated=True)


def propose_successor(entries, old, new, claim):
    premise(entries, new, claim, scope=model.replay(entries)[old].scope, promote=False)


def supersede(entries, old, new):
    add(entries, model.SUPERSEDED, id=old, successor=new, by=model.OPERATOR, simulated=True)


def link(entries, example, belief, blob=BLOB, path="tests/test_deadline.py"):
    return add(entries, stale.EXAMPLE_LINKED, id=example, premise=belief, path=path, blob=blob,
               test_id=f"{path}::test_flat_deadline", by="claude")


def rerun(entries, example, commit, exit_code):
    outcome = {0: "passed", 1: "failed"}.get(exit_code, "error")
    return add(entries, stale.EXAMPLE_RERUN, example=example, commit=commit, outcome=outcome,
               exit_code=exit_code)


def setup(entries, run, premises, commit=SETUP):
    return add(entries, stale.RUN_SETUP, run=run, premises=premises, commit=commit, by="claude")


def dispatch(entries, run, commit=BUILT):
    return add(entries, stale.RUN_DISPATCHED, run=run, commit=commit, by="claude")


def accept(entries, run, commit=BUILT):
    return add(entries, stale.OUTPUT_ACCEPTED, run=run, commit=commit, by=model.OPERATOR)


def results(receipt):
    return [(r.example, r.result) for r in receipt.results]


# prepare and dispatch -------------------------------------------------------------------------

def test_prepare_continues_when_every_linked_example_passed_on_the_setup_commit():
    entries: list[dict] = []
    premise(entries, "rule-a", "16:00 ET")
    link(entries, "ex-a", "rule-a")
    rerun(entries, "ex-a", SETUP, 0)
    setup(entries, "p4", ["rule-a"])
    receipt = stale.checkpoint(entries, "p4", stale.PREPARE)
    assert (receipt.point, receipt.commit, receipt.disposition) == (stale.PREPARE, SETUP,
                                                                    stale.CONTINUE)
    assert results(receipt) == [("ex-a", "passed")]
    assert receipt.flags == ()


@pytest.mark.parametrize("exit_code, result", [(1, "failed"), (4, "error"), (None, "untested")])
def test_an_example_that_did_not_pass_on_the_exact_commit_holds(exit_code, result):
    entries: list[dict] = []
    premise(entries, "rule-a", "16:00 ET")
    link(entries, "ex-a", "rule-a")
    rerun(entries, "ex-a", OTHER, 0)  # a pass on another commit does not count
    if exit_code is not None:
        rerun(entries, "ex-a", SETUP, exit_code)
    setup(entries, "p4", ["rule-a"])
    receipt = stale.checkpoint(entries, "p4", stale.PREPARE)
    assert results(receipt) == [("ex-a", result)]
    assert receipt.disposition == stale.HOLD


def test_the_latest_rerun_on_a_commit_counts():
    entries: list[dict] = []
    premise(entries, "rule-a", "16:00 ET")
    link(entries, "ex-a", "rule-a")
    rerun(entries, "ex-a", SETUP, 1)
    rerun(entries, "ex-a", SETUP, 0)
    setup(entries, "p4", ["rule-a"])
    assert stale.checkpoint(entries, "p4", stale.PREPARE).disposition == stale.CONTINUE


def test_a_premise_with_no_linked_example_does_not_hold_at_a_checkpoint():
    # The slice catches only recorded links; an unlinked premise is listed, not held.
    entries: list[dict] = []
    premise(entries, "rule-a", "16:00 ET")
    setup(entries, "p4", ["rule-a"])
    receipt = stale.checkpoint(entries, "p4", stale.PREPARE)
    assert receipt.results == ()
    assert receipt.unlinked == ("rule-a",)
    assert receipt.disposition == stale.CONTINUE


def test_dispatch_checks_the_commit_handed_on_and_is_recorded_only_when_it_continues():
    entries: list[dict] = []
    premise(entries, "rule-a", "16:00 ET")
    link(entries, "ex-a", "rule-a")
    setup(entries, "p4", ["rule-a"])
    assert stale.checkpoint(entries, "p4", stale.DISPATCH, BUILT).disposition == stale.HOLD
    with pytest.raises(stale.StaleContextError, match="ex-a.*untested"):
        dispatch(entries, "p4", BUILT)
    rerun(entries, "ex-a", BUILT, 0)
    dispatch(entries, "p4", BUILT)
    assert stale.runs(entries)[0].dispatches == (BUILT,)


def test_dispatch_is_held_when_a_premise_was_superseded_after_setup():
    # P4's order: the run is prepared under Rule A, Rule B replaces it before dispatch.
    entries: list[dict] = []
    premise(entries, "rule-a", "16:00 ET")
    setup(entries, "p4", ["rule-a"])
    propose_successor(entries, "rule-a", "rule-b", "15:55 ET")
    supersede(entries, "rule-a", "rule-b")
    receipt = stale.checkpoint(entries, "p4", stale.DISPATCH, BUILT)
    assert receipt.flags == (stale.Flag("rule-a", model.ENDED_SUPERSEDED, "rule-b"),)
    assert receipt.disposition == stale.HOLD
    with pytest.raises(stale.StaleContextError, match="rule-a.*rule-b"):
        dispatch(entries, "p4", BUILT)


def test_a_hold_stops_only_the_affected_run():
    entries: list[dict] = []
    premise(entries, "rule-a", "16:00 ET")
    premise(entries, "docs", "README parent", scope="docs")
    link(entries, "ex-a", "rule-a")
    link(entries, "ex-docs", "docs", blob=BLOB_2, path="tests/test_docs.py")
    rerun(entries, "ex-docs", BUILT, 0)
    setup(entries, "p4", ["rule-a"])
    setup(entries, "docs-run", ["docs"])
    assert stale.checkpoint(entries, "p4", stale.DISPATCH, BUILT).disposition == stale.HOLD
    dispatch(entries, "docs-run", BUILT)


def test_dispatch_needs_its_commit_and_prepare_takes_none():
    entries: list[dict] = []
    premise(entries, "rule-a", "16:00 ET")
    setup(entries, "p4", ["rule-a"])
    with pytest.raises(stale.StaleContextError, match="dispatch needs the commit"):
        stale.checkpoint(entries, "p4", stale.DISPATCH)
    with pytest.raises(stale.StaleContextError, match="prepare uses the setup commit"):
        stale.checkpoint(entries, "p4", stale.PREPARE, BUILT)
    with pytest.raises(stale.StaleContextError, match="no run_setup"):
        stale.checkpoint(entries, "other", stale.PREPARE)
    with pytest.raises(stale.StaleContextError, match="not a checkpoint"):
        stale.checkpoint(entries, "p4", "review")


# after a supersession -------------------------------------------------------------------------

def test_after_supersession_the_successors_example_is_checked_on_each_accepted_output():
    entries: list[dict] = []
    premise(entries, "rule-a", "16:00 ET")
    link(entries, "ex-a", "rule-a")
    rerun(entries, "ex-a", BUILT, 0)
    rerun(entries, "ex-a", OTHER, 0)
    setup(entries, "run-1", ["rule-a"])
    accept(entries, "run-1", BUILT)
    setup(entries, "run-2", ["rule-a"])
    accept(entries, "run-2", OTHER)
    propose_successor(entries, "rule-a", "rule-b", "15:55 ET")
    link(entries, "ex-b", "rule-b", blob=BLOB_2)
    rerun(entries, "ex-b", BUILT, 1)  # run-1's output keeps 16:00: fails under Rule B
    rerun(entries, "ex-b", OTHER, 0)  # run-2's output already meets Rule B (an editorial case)
    supersede(entries, "rule-a", "rule-b")
    receipts = stale.after_supersession(entries, "rule-a")
    assert [(r.run, r.commit, r.point, results(r), r.disposition) for r in receipts] == [
        ("run-1", BUILT, stale.SUPERSESSION, [("ex-b", "failed")], stale.HOLD),
        ("run-2", OTHER, stale.SUPERSESSION, [("ex-b", "passed")], stale.CONTINUE),
    ]


def test_after_supersession_a_successor_with_no_example_holds_every_output():
    entries: list[dict] = []
    premise(entries, "rule-a", "16:00 ET")
    setup(entries, "run-1", ["rule-a"])
    accept(entries, "run-1", BUILT)
    propose_successor(entries, "rule-a", "rule-b", "15:55 ET")
    supersede(entries, "rule-a", "rule-b")
    [receipt] = stale.after_supersession(entries, "rule-a")
    assert receipt.unlinked == ("rule-b",)
    assert receipt.disposition == stale.HOLD


def test_after_supersession_a_run_with_no_accepted_output_is_held_at_its_setup_commit():
    entries: list[dict] = []
    premise(entries, "rule-a", "16:00 ET")
    setup(entries, "p4", ["rule-a"])
    propose_successor(entries, "rule-a", "rule-b", "15:55 ET")
    supersede(entries, "rule-a", "rule-b")
    [receipt] = stale.after_supersession(entries, "rule-a")
    assert (receipt.run, receipt.commit, receipt.disposition) == ("p4", SETUP, stale.HOLD)


def test_after_supersession_a_chain_ending_in_retirement_holds_with_no_successor():
    entries: list[dict] = []
    premise(entries, "rule-a", "16:00 ET")
    setup(entries, "run-1", ["rule-a"])
    accept(entries, "run-1", BUILT)
    propose_successor(entries, "rule-a", "rule-b", "15:55 ET")
    link(entries, "ex-b", "rule-b")
    rerun(entries, "ex-b", BUILT, 0)
    supersede(entries, "rule-a", "rule-b")
    add(entries, model.RETIRED, id="rule-b", by=model.OPERATOR, simulated=True)
    [receipt] = stale.after_supersession(entries, "rule-a")
    assert receipt.flags == (stale.Flag("rule-a", model.ENDED_SUPERSEDED, None),)
    assert (receipt.commit, receipt.results, receipt.disposition) == (BUILT, (), stale.HOLD)


def test_after_supersession_lists_nothing_for_unrelated_runs_and_needs_a_superseded_belief():
    entries: list[dict] = []
    premise(entries, "rule-a", "16:00 ET")
    premise(entries, "docs", "README parent", scope="docs")
    setup(entries, "run-1", ["rule-a"])
    propose_successor(entries, "docs", "docs-2", "another parent")
    supersede(entries, "docs", "docs-2")
    assert stale.after_supersession(entries, "docs") == []
    with pytest.raises(stale.StaleContextError, match="'rule-a' is standing, not superseded"):
        stale.after_supersession(entries, "rule-a")


# strict records -------------------------------------------------------------------------------

@pytest.mark.parametrize("body, message", [
    ({"id": "x", "premise": "rule-a", "path": "t.py", "blob": BLOB, "test_id": "t.py::t"},
     "missing 'by'"),
    ({"id": "x", "premise": "nope", "path": "t.py", "blob": BLOB, "test_id": "t.py::t",
      "by": "c"}, "no belief 'nope'"),
    ({"id": "x", "premise": "rule-a", "path": "/t.py", "blob": BLOB, "test_id": "/t.py::t",
      "by": "c"}, "relative path"),
    ({"id": "x", "premise": "rule-a", "path": "../t.py", "blob": BLOB, "test_id": "../t.py::t",
      "by": "c"}, "relative path"),
    ({"id": "x", "premise": "rule-a", "path": "a\\t.py", "blob": BLOB, "test_id": "a\\t.py::t",
      "by": "c"}, "relative path"),
    ({"id": "x", "premise": "rule-a", "path": "t.py", "blob": "abc", "test_id": "t.py::t",
      "by": "c"}, "'blob' must be a full object id"),
    ({"id": "x", "premise": "rule-a", "path": "t.py", "blob": BLOB, "test_id": "u.py::t",
      "by": "c"}, "test_id must name a test in 't.py'"),
])
def test_a_malformed_example_link_is_refused(body, message):
    entries: list[dict] = []
    premise(entries, "rule-a", "16:00 ET")
    with pytest.raises(stale.StaleContextError, match=message):
        stale.check_next(entries, stale.EXAMPLE_LINKED, body)


def test_an_example_is_linked_once_and_not_to_an_ended_decision():
    entries: list[dict] = []
    premise(entries, "rule-a", "16:00 ET")
    link(entries, "ex-a", "rule-a")
    with pytest.raises(stale.StaleContextError, match="already linked"):
        link(entries, "ex-a", "rule-a")
    propose_successor(entries, "rule-a", "rule-b", "15:55 ET")
    supersede(entries, "rule-a", "rule-b")
    with pytest.raises(stale.StaleContextError, match="'rule-a' is superseded"):
        link(entries, "ex-late", "rule-a")


@pytest.mark.parametrize("example, outcome, exit_code, message", [
    ("nope", "passed", 0, "no example 'nope'"),
    ("ex-a", "passed", 1, "exit code 1 is 'failed', not 'passed'"),
    ("ex-a", "failed", 0, "exit code 0 is 'passed', not 'failed'"),
    ("ex-a", "error", 1, "exit code 1 is 'failed', not 'error'"),
    ("ex-a", "passed", 2, "exit code 2 is 'error', not 'passed'"),
    ("ex-a", "skipped", 5, "'outcome' must be one of"),
    ("ex-a", "passed", True, "'exit_code' must be int"),
])
def test_a_rerun_must_say_what_its_exit_code_says(example, outcome, exit_code, message):
    entries: list[dict] = []
    premise(entries, "rule-a", "16:00 ET")
    link(entries, "ex-a", "rule-a")
    with pytest.raises(stale.StaleContextError, match=message):
        stale.check_next(entries, stale.EXAMPLE_RERUN, {
            "example": example, "commit": BUILT, "outcome": outcome, "exit_code": exit_code})


def test_an_error_may_be_recorded_on_exit_0_when_the_example_did_not_run():
    # pytest exits 0 when every test was skipped or only collected; that is not a pass.
    entries: list[dict] = []
    premise(entries, "rule-a", "16:00 ET")
    link(entries, "ex-a", "rule-a")
    add(entries, stale.EXAMPLE_RERUN, example="ex-a", commit=BUILT, outcome="error", exit_code=0)
    setup(entries, "p4", ["rule-a"])
    receipt = stale.checkpoint(entries, "p4", stale.DISPATCH, BUILT)
    assert (results(receipt), receipt.disposition) == ([("ex-a", "error")], stale.HOLD)


def test_a_dispatch_of_an_unrecorded_run_is_refused():
    with pytest.raises(stale.StaleContextError, match="no run_setup"):
        stale.check_next([], stale.RUN_DISPATCHED, {"run": "r", "commit": BUILT, "by": "c"})
