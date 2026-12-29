"""The stale-context slice's records: the setup check and the reliance listing (plan 10, PR A).

Entries are built in memory, as ``minexp.ledger.read`` would return them, so these tests need
no ledger file. The cases follow plan 10's done check: T2 (ledger seq 25), P4's order of events,
a supersession of an unrelated decision (TestKit's E1), and the limit that only recorded
reliance is caught.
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

COMMIT_A = "a" * 40
COMMIT_B = "b" * 40
COMMIT_C = "c" * 40


def add(entries: list[dict], kind: str, **body) -> dict:
    """Append one entry after the checks the slice or Worldview would run before writing it."""
    if kind in stale.KINDS:
        stale.check_next(entries, kind, body)
    else:
        model.check_next(entries, kind, body)
    entry = {"seq": len(entries) + 1, "kind": kind, "body": body}
    entries.append(entry)
    return entry


def raw(entries: list[dict], kind: str, **body) -> dict:
    """Append one entry with no check, as a writer that skipped ``check_next`` would."""
    entry = {"seq": len(entries) + 1, "kind": kind, "body": body}
    entries.append(entry)
    return entry


def premise(entries: list[dict], belief_id: str, claim: str, scope: str = "t2",
            promote: bool = True) -> None:
    add(entries, model.PROPOSED, id=belief_id, scope=scope, claim=claim, evidence=[],
        reopening="a later operator ruling in the same scope", by=model.OPERATOR)
    if promote:
        add(entries, model.PROMOTED, id=belief_id, by=model.OPERATOR, simulated=True)


def supersede(entries: list[dict], old: str, new: str, claim: str) -> dict:
    premise(entries, new, claim, scope=model.replay(entries)[old].scope, promote=False)
    return add(entries, model.SUPERSEDED, id=old, successor=new, by=model.OPERATOR,
               simulated=True)


def setup(entries: list[dict], run: str, premises: list[str], commit: str = COMMIT_A) -> dict:
    return add(entries, stale.RUN_SETUP, run=run, premises=premises, commit=commit,
               by="claude")


def accept(entries: list[dict], run: str, commit: str = COMMIT_B) -> dict:
    return add(entries, stale.OUTPUT_ACCEPTED, run=run, commit=commit, by=model.OPERATOR)


# At run setup ---------------------------------------------------------------------------------

def test_a_standing_premise_is_not_flagged_and_the_setup_is_recorded():
    entries: list[dict] = []
    premise(entries, "parent", "start T2 from the t1-a2 candidate")
    assert stale.check_setup(entries, ["parent"]) == []
    setup(entries, "t2", ["parent"])
    assert [run.run for run in stale.runs(entries)] == ["t2"]


def test_t2_seq_25_a_superseded_table_is_flagged_with_its_successor():
    # Seq 24 replaced Request 2's table; another session then built task/t2 from the old
    # draft (seq 25). Recorded as beliefs, the setup names the old one and is flagged.
    entries: list[dict] = []
    premise(entries, "request-2-draft", "parent tree 5a3432b")
    supersede(entries, "request-2-draft", "request-2-ruled", "parent: the t1-a2 candidate")
    flags = stale.check_setup(entries, ["request-2-draft"])
    assert flags == [stale.Flag(premise="request-2-draft", status=model.ENDED_SUPERSEDED,
                                successor="request-2-ruled")]
    with pytest.raises(stale.StaleContextError, match="request-2-draft.*request-2-ruled"):
        setup(entries, "t2", ["request-2-draft"])
    assert stale.runs(entries) == []


def test_a_chain_of_supersessions_names_the_premise_standing_now():
    entries: list[dict] = []
    premise(entries, "rule-1", "16:00 ET")
    supersede(entries, "rule-1", "rule-2", "15:55 ET")
    supersede(entries, "rule-2", "rule-3", "15:50 ET")
    assert stale.check_setup(entries, ["rule-1"]) == [
        stale.Flag(premise="rule-1", status=model.ENDED_SUPERSEDED, successor="rule-3")]


def test_a_chain_that_ends_in_retirement_names_no_successor():
    entries: list[dict] = []
    premise(entries, "rule-1", "16:00 ET")
    supersede(entries, "rule-1", "rule-2", "15:55 ET")
    add(entries, model.RETIRED, id="rule-2", by=model.OPERATOR, simulated=True)
    assert stale.check_setup(entries, ["rule-1"]) == [
        stale.Flag(premise="rule-1", status=model.ENDED_SUPERSEDED, successor=None)]


@pytest.mark.parametrize("status", ["retired", "candidate", "unknown"])
def test_a_premise_that_is_not_standing_is_flagged(status):
    entries: list[dict] = []
    if status == "retired":
        premise(entries, "p", "claim")
        add(entries, model.RETIRED, id="p", by=model.OPERATOR, simulated=True)
    elif status == "candidate":
        premise(entries, "p", "claim", promote=False)
    assert stale.check_setup(entries, ["p"]) == [
        stale.Flag(premise="p", status=status, successor=None)]
    with pytest.raises(stale.StaleContextError):
        setup(entries, "run", ["p"])


def test_only_the_stale_premise_of_several_is_flagged():
    entries: list[dict] = []
    premise(entries, "current", "claim")
    premise(entries, "old", "claim", scope="other")
    supersede(entries, "old", "new", "claim 2")
    assert [flag.premise for flag in stale.check_setup(entries, ["current", "old"])] == ["old"]


def test_the_check_reads_the_store_as_of_a_seq():
    entries: list[dict] = []
    premise(entries, "rule-a", "16:00 ET")
    before = len(entries)
    supersede(entries, "rule-a", "rule-b", "15:55 ET")
    assert stale.check_setup(entries, ["rule-a"], as_of_seq=before) == []
    assert stale.check_setup(entries, ["rule-a"]) != []


# When a premise is superseded -----------------------------------------------------------------

def test_supersession_lists_the_runs_that_relied_on_it_and_their_accepted_outputs():
    entries: list[dict] = []
    premise(entries, "rule-a", "16:00 ET")
    premise(entries, "docs", "README parent", scope="docs")
    first = setup(entries, "run-1", ["rule-a"], COMMIT_A)
    accepted = accept(entries, "run-1", COMMIT_B)
    second = setup(entries, "run-2", ["rule-a", "docs"], COMMIT_A)
    setup(entries, "run-3", ["docs"], COMMIT_A)
    supersede(entries, "rule-a", "rule-b", "15:55 ET")
    relied = stale.relied_on(entries, "rule-a")
    assert relied == [
        stale.Reliance(run="run-1", setup_seq=first["seq"], commit=COMMIT_A,
                       premises=("rule-a",),
                       outputs=(stale.Output(seq=accepted["seq"], commit=COMMIT_B,
                                             by=model.OPERATOR),)),
        stale.Reliance(run="run-2", setup_seq=second["seq"], commit=COMMIT_A,
                       premises=("rule-a", "docs"), outputs=()),
    ]


def test_an_unrelated_supersession_lists_nothing_per_decision_not_per_file():
    # TestKit's E1: a ruling appended to the same log staled a run that did not rely on it.
    entries: list[dict] = []
    premise(entries, "rule-a", "16:00 ET")
    premise(entries, "docs", "README parent", scope="docs")
    setup(entries, "run-1", ["rule-a"])
    supersede(entries, "docs", "docs-2", "another parent")
    assert stale.relied_on(entries, "docs") == []
    assert stale.check_setup(entries, ["rule-a"]) == []


def test_p4_order_an_output_is_not_accepted_after_its_premise_is_superseded():
    # P4 attempt 3: propose under Rule A, Rule B supersedes it, then solidify. The run is
    # listed, and its acceptance is refused, naming the superseded premise and its successor.
    entries: list[dict] = []
    premise(entries, "rule-a", "flat deadline 16:00 ET")
    setup(entries, "p4", ["rule-a"])
    supersede(entries, "rule-a", "rule-b", "flat deadline 15:55 ET")
    assert [reliance.run for reliance in stale.relied_on(entries, "rule-a")] == ["p4"]
    with pytest.raises(stale.StaleContextError, match="rule-a.*rule-b"):
        accept(entries, "p4")
    assert stale.relied_on(entries, "rule-a")[0].outputs == ()


def test_limit_reliance_that_was_not_recorded_is_not_caught():
    # A run that recorded no setup relied on nothing, as far as the slice can tell. Its output
    # cannot be accepted through the slice either.
    entries: list[dict] = []
    premise(entries, "rule-a", "16:00 ET")
    supersede(entries, "rule-a", "rule-b", "15:55 ET")
    assert stale.relied_on(entries, "rule-a") == []
    with pytest.raises(stale.StaleContextError, match="no run_setup"):
        accept(entries, "unrecorded")


def test_relied_on_refuses_an_unknown_belief():
    with pytest.raises(stale.StaleContextError, match="no belief"):
        stale.relied_on([], "missing")


# Strict records -------------------------------------------------------------------------------

@pytest.mark.parametrize("body, message", [
    ({"run": "r", "premises": ["p"], "commit": COMMIT_A}, "missing 'by'"),
    ({"run": "r", "premises": ["p"], "commit": COMMIT_A, "by": "x", "note": "y"}, "unknown"),
    ({"run": "r", "premises": "p", "commit": COMMIT_A, "by": "x"}, "'premises' must be list"),
    ({"run": "r", "premises": [], "commit": COMMIT_A, "by": "x"}, "at least one"),
    ({"run": "r", "premises": ["p", "p"], "commit": COMMIT_A, "by": "x"}, "more than once"),
    ({"run": "r", "premises": [1], "commit": COMMIT_A, "by": "x"}, "belief ids"),
    ({"run": "r", "premises": ["p"], "commit": "abc1234", "by": "x"}, "full commit"),
    ({"run": "", "premises": ["p"], "commit": COMMIT_A, "by": "x"}, "'run' is empty"),
])
def test_a_malformed_setup_is_refused(body, message):
    entries: list[dict] = []
    premise(entries, "p", "claim")
    with pytest.raises(stale.StaleContextError, match=message):
        stale.check_next(entries, stale.RUN_SETUP, body)


def test_a_setup_that_adds_nothing_is_refused():
    entries: list[dict] = []
    premise(entries, "p", "claim")
    setup(entries, "run", ["p"])
    with pytest.raises(stale.StaleContextError, match="already set up"):
        setup(entries, "run", ["p"])


def test_a_stale_setup_written_without_the_check_stops_replay():
    entries: list[dict] = []
    premise(entries, "rule-a", "16:00 ET")
    supersede(entries, "rule-a", "rule-b", "15:55 ET")
    raw(entries, stale.RUN_SETUP, run="r", premises=["rule-a"], commit=COMMIT_A, by="x")
    with pytest.raises(stale.StaleContextError, match="seq 5"):
        stale.runs(entries)


def test_check_next_refuses_a_kind_that_is_not_the_slices():
    with pytest.raises(stale.StaleContextError, match="not a stale-context entry kind"):
        stale.check_next([], model.PROMOTED, {})


def test_entries_of_other_kinds_are_passed_over():
    entries: list[dict] = []
    raw(entries, "episode", episode="t1-a1")
    premise(entries, "p", "claim")
    setup(entries, "run", ["p"], COMMIT_C)
    assert [run.commit for run in stale.runs(entries)] == [COMMIT_C]
