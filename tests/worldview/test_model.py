"""The Worldview data model: transitions, point-in-time retrieval, provenance, commit mapping.

Entries are written with the harness's own ledger and beliefs modules, so these tests also
check that the model reads what the running experiment writes. The model itself imports
neither.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "experiments" / "min-experiment"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from minexp import beliefs, ledger  # noqa: E402

from worldview import model  # noqa: E402

SCOPE = "scripts/check_order.py"
RUN_LEDGER = ROOT / "experiments" / "min-experiment" / "run" / "ledger.jsonl"


def belief(belief_id: str, claim: str, scope: str = SCOPE, **extra) -> dict:
    return {"id": belief_id, "scope": scope, "claim": claim, "evidence": ["t1-a2"],
            "reopening": "an operator ruling that replaces it", **extra}


def operator(**body) -> dict:
    return {"by": "operator", "simulated": True, **body}


def write(path: Path, kind: str, body: dict) -> dict:
    model.check_next(ledger.read(path), kind, body)
    return ledger.append(path, kind, body)


@pytest.fixture
def path(tmp_path) -> Path:
    return tmp_path / "ledger.jsonl"


def test_reads_what_the_harness_writes(path):
    ledger.append(path, "episode", {"episode": "t1-a2"})
    episodes = [{"episode": f"e{n}", "scope": SCOPE, "audit_verdict": "clean",
                 "receipt_outcome": "checks_passed", "followup_outcome": "failed"}
                for n in range(3)]
    proposal = beliefs.consolidate(episodes)[0]
    assert beliefs.propose(path, proposal)
    beliefs.promote(path, proposal["id"], by="operator", simulated=True)
    entries = ledger.read(path)

    replayed = model.replay(entries)[proposal["id"]]
    assert replayed.status == "standing"
    assert (replayed.recorded_seq, replayed.standing_seq) == (2, 3)
    assert [b.id for b in model.standing(entries, SCOPE)] == [
        b["id"] for b in beliefs.retrieve(entries, SCOPE)]
    assert replayed.claim == proposal["claim"]  # word for word


def test_the_real_run_ledger_replays():
    entries = ledger.read(RUN_LEDGER)
    assert len(entries) >= 31
    model.replay(entries)  # no belief entries yet; nothing may raise
    for seq in (0, 25, len(entries)):
        model.replay(entries, as_of_seq=seq)


def test_supersession_ends_without_deleting_and_answers_as_of(path):
    write(path, model.PROPOSED, belief("table-v1", "T2 uses table v1."))
    write(path, model.PROMOTED, operator(id="table-v1"))
    write(path, model.PROPOSED, belief("table-v2", "T2 uses table v2."))
    write(path, model.SUPERSEDED, operator(id="table-v1", successor="table-v2"))
    entries = ledger.read(path)

    assert [b.id for b in model.standing(entries, SCOPE, as_of_seq=2)] == ["table-v1"]
    assert [b.id for b in model.standing(entries, SCOPE, as_of_seq=3)] == ["table-v1"]
    assert [b.id for b in model.standing(entries, SCOPE)] == ["table-v2"]
    assert model.standing(entries, SCOPE, as_of_seq=1) == []

    old = model.replay(entries)["table-v1"]
    assert (old.status, old.expired_seq, old.superseded_by) == ("superseded", 4, "table-v2")
    assert old.claim == "T2 uses table v1."  # history stays
    new = model.replay(entries)["table-v2"]
    assert (new.standing_seq, new.supersedes) == (4, ("table-v1",))
    assert [e["seq"] for e in model.history(entries, "table-v1")] == [1, 2, 4]


def test_no_seq_has_two_standing_or_none_across_a_supersession(path):
    write(path, model.PROPOSED, belief("a", "A."))
    write(path, model.PROMOTED, operator(id="a"))
    write(path, model.PROPOSED, belief("b", "B."))
    write(path, model.SUPERSEDED, operator(id="a", successor="b"))
    entries = ledger.read(path)
    for seq in range(2, len(entries) + 1):
        assert len(model.standing(entries, SCOPE, as_of_seq=seq)) == 1


@pytest.mark.parametrize("kind,body", [
    (model.PROMOTED, {"id": "a", "by": "claude", "simulated": True}),
    (model.RETIRED, {"id": "a", "by": "codex", "simulated": False}),
    (model.SUPERSEDED, {"id": "a", "successor": "b", "by": "consolidation",
                        "simulated": True}),
])
def test_only_the_operator_promotes_supersedes_or_retires(path, kind, body):
    write(path, model.PROPOSED, belief("a", "A."))
    if kind != model.PROMOTED:
        write(path, model.PROMOTED, operator(id="a"))
        write(path, model.PROPOSED, belief("b", "B."))
    with pytest.raises(model.WorldviewError, match="only the operator"):
        model.check_next(ledger.read(path), kind, body)


def test_a_detected_contradiction_only_proposes(path):
    write(path, model.PROPOSED, belief("a", "A."))
    write(path, model.PROMOTED, operator(id="a"))
    write(path, model.PROPOSED, belief("b", "Not A."))
    write(path, model.SUPERSESSION_PROPOSED, {"id": "a", "successor": "b",
                                              "by": "contradiction-check",
                                              "reason": "b contradicts a"})
    entries = ledger.read(path)
    assert [b.id for b in model.standing(entries, SCOPE)] == ["a"]
    assert [(p.seq, p.status) for p in model.proposals(entries)] == [(4, "pending")]

    write(path, model.SUPERSEDED, operator(id="a", successor="b", proposal_seq=4))
    entries = ledger.read(path)
    assert [b.id for b in model.standing(entries, SCOPE)] == ["b"]
    assert [(p.status, p.ruled_seq) for p in model.proposals(entries)] == [("accepted", 5)]
    assert [p.status for p in model.proposals(entries, as_of_seq=4)] == ["pending"]


def test_the_operator_can_reject_a_proposed_supersession(path):
    write(path, model.PROPOSED, belief("a", "A."))
    write(path, model.PROMOTED, operator(id="a"))
    write(path, model.PROPOSED, belief("b", "Not A."))
    write(path, model.SUPERSESSION_PROPOSED, {"id": "a", "successor": "b", "by": "check",
                                              "reason": "conflict"})
    write(path, model.SUPERSESSION_REJECTED, operator(proposal_seq=4, reason="not a conflict"))
    entries = ledger.read(path)
    assert [b.id for b in model.standing(entries, SCOPE)] == ["a"]
    assert model.proposals(entries)[0].status == "rejected"
    assert [e["seq"] for e in model.history(entries, "b")] == [3, 4, 5]
    with pytest.raises(model.WorldviewError, match="not a pending"):
        model.check_next(entries, model.SUPERSEDED, operator(id="a", successor="b",
                                                             proposal_seq=4))


def test_retiring_a_belief_makes_its_pending_proposals_moot(path):
    write(path, model.PROPOSED, belief("a", "A."))
    write(path, model.PROMOTED, operator(id="a"))
    write(path, model.PROPOSED, belief("b", "B."))
    write(path, model.SUPERSESSION_PROPOSED, {"id": "a", "successor": "b", "by": "check",
                                              "reason": "conflict"})
    write(path, model.RETIRED, operator(id="b"))
    entries = ledger.read(path)
    assert [(p.status, p.ruled_seq) for p in model.proposals(entries)] == [("moot", 5)]


@pytest.mark.parametrize("setup,kind,body,message", [
    ([], model.PROMOTED, operator(id="ghost"), "no belief"),
    ([(model.PROPOSED, belief("a", "A."))], model.PROPOSED, belief("a", "again"),
     "already exists"),
    ([(model.PROPOSED, belief("a", "A.")), (model.RETIRED, operator(id="a"))],
     model.PROMOTED, operator(id="a"), "is retired"),
    ([(model.PROPOSED, belief("a", "A."))], model.SUPERSEDED,
     operator(id="a", successor="a"), "is candidate"),
    ([(model.PROPOSED, belief("a", "A.")), (model.PROMOTED, operator(id="a")),
      (model.PROPOSED, belief("b", "B.", scope="other.py"))],
     model.SUPERSEDED, operator(id="a", successor="b"), "has scope"),
    ([(model.PROPOSED, belief("a", "A."))], model.PROMOTED,
     {"id": "a", "by": "operator"}, "missing 'simulated'"),
    ([(model.PROPOSED, belief("a", "A."))], model.PROMOTED,
     operator(id="a", note="extra"), "unknown fields"),
    # Valid time was dropped (Joshua, 2026-11-19); its fields are now unknown, not ignored.
    ([(model.PROPOSED, belief("a", "A."))], model.PROMOTED,
     operator(id="a", valid_from="2026-11-18"), "unknown fields"),
    ([], model.PROPOSED, {**belief("a", "A."), "evidence": [25]}, "list of episode ids"),
    ([], model.SUPERSESSION_REJECTED, operator(proposal_seq=True), "must be int"),
])
def test_refused_entries_raise_and_are_never_skipped(path, setup, kind, body, message):
    for setup_kind, setup_body in setup:
        write(path, setup_kind, setup_body)
    with pytest.raises(model.WorldviewError, match=message):
        model.check_next(ledger.read(path), kind, body)
    # An entry that got into the ledger anyway stops replay rather than being ignored.
    ledger.append(path, kind, body)
    with pytest.raises(model.WorldviewError, match=message):
        model.replay(ledger.read(path))


def test_as_of_seq_outside_the_ledger_is_refused(path):
    write(path, model.PROPOSED, belief("a", "A."))
    with pytest.raises(model.WorldviewError, match="outside the ledger"):
        model.replay(ledger.read(path), as_of_seq=2)


def test_provenance_maps_evidence_to_episode_entries(path):
    ledger.append(path, "episode", {"episode": "t1-a2"})
    write(path, model.PROPOSED, {**belief("a", "A."), "evidence": ["t1-a2", "t9-a1"]})
    assert model.provenance(ledger.read(path), "a") == {"t1-a2": 1, "t9-a1": None}


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=test",
                           "-c", "user.email=test@example.invalid", *args],
                          capture_output=True, text=True, check=True).stdout.strip()


def test_a_commit_maps_to_the_seq_its_ledger_ended_at(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    path = repo / "run" / "ledger.jsonl"
    (repo / "README").write_text("x\n", encoding="utf-8")
    _git(repo, "add", "README")
    _git(repo, "commit", "-qm", "before the ledger")
    before = _git(repo, "rev-parse", "HEAD")

    write(path, model.PROPOSED, belief("table-v1", "v1."))
    write(path, model.PROMOTED, operator(id="table-v1"))
    _git(repo, "add", "run")
    _git(repo, "commit", "-qm", "v1 standing")
    at_v1 = _git(repo, "rev-parse", "HEAD")
    write(path, model.PROPOSED, belief("table-v2", "v2."))
    write(path, model.SUPERSEDED, operator(id="table-v1", successor="table-v2"))
    entries = ledger.read(path)

    assert model.seq_at_commit(entries, repo, before, "run/ledger.jsonl") == 0
    seq = model.seq_at_commit(entries, repo, at_v1, "run/ledger.jsonl")
    assert seq == 2
    assert [b.id for b in model.standing(entries, SCOPE, as_of_seq=seq)] == ["table-v1"]

    with pytest.raises(model.WorldviewError, match="cannot resolve"):
        model.seq_at_commit(entries, repo, "0" * 40, "run/ledger.jsonl")

    rewritten = tmp_path / "rewritten.jsonl"
    ledger.append(rewritten, model.PROPOSED, belief("other", "a different history"))
    ledger.append(rewritten, model.PROPOSED, belief("other-2", "still different"))
    with pytest.raises(model.WorldviewError, match="not a prefix"):
        model.seq_at_commit(ledger.read(rewritten), repo, at_v1, "run/ledger.jsonl")


def test_provenance_names_the_latest_run_before_the_proposal(path):
    # Codex review of 75b7ffb: a retried episode has several entries, and consolidation
    # reads the latest run (minexp.experiment._episodes), not the first.
    ledger.append(path, "episode", {"episode": "t1-a2", "run": "errored"})
    ledger.append(path, "episode", {"episode": "t1-a2", "run": "rerun"})
    write(path, model.PROPOSED, belief("a", "A."))
    ledger.append(path, "episode", {"episode": "t1-a2", "run": "after the proposal"})
    assert model.provenance(ledger.read(path), "a") == {"t1-a2": 2}


def _commit_ledger(repo: Path, lines: list[str], anchor: str | None) -> str:
    run = repo / "run"
    run.mkdir(exist_ok=True)
    (run / "ledger.jsonl").write_text("".join(f"{line}\n" for line in lines),
                                      encoding="utf-8")
    head = run / "ledger.jsonl.head"
    if anchor is None:
        head.unlink(missing_ok=True)
    else:
        head.write_text(anchor, encoding="utf-8")
    _git(repo, "add", "-A", "run")
    _git(repo, "commit", "-qm", "ledger state", "--allow-empty")
    return _git(repo, "rev-parse", "HEAD")


def test_a_committed_ledger_must_be_a_checked_prefix_with_its_anchor(tmp_path):
    # Codex review of 75b7ffb: comparing only the last committed hash accepted an edited
    # interior entry and a truncation behind a stale anchor.
    current = tmp_path / "current" / "ledger.jsonl"
    write(current, model.PROPOSED, belief("table-v1", "v1."))
    write(current, model.PROMOTED, operator(id="table-v1"))
    write(current, model.PROPOSED, belief("table-v2", "v2."))
    entries = ledger.read(current)
    lines = current.read_text(encoding="utf-8").splitlines()
    anchor_2 = json.dumps({"seq": 2, "entry_sha256": entries[1]["entry_sha256"]})

    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    good = _commit_ledger(repo, lines[:2], anchor_2)
    assert model.seq_at_commit(entries, repo, good, "run/ledger.jsonl") == 2

    edited = json.loads(lines[0])
    edited["body"]["claim"] = "a different claim, hashes kept"
    interior = _commit_ledger(repo, [json.dumps(edited), lines[1]], anchor_2)
    with pytest.raises(model.WorldviewError, match="not a prefix"):
        model.seq_at_commit(entries, repo, interior, "run/ledger.jsonl")

    truncated = _commit_ledger(repo, lines[:1], anchor_2)
    with pytest.raises(model.WorldviewError, match="does not name the last"):
        model.seq_at_commit(entries, repo, truncated, "run/ledger.jsonl")

    no_anchor = _commit_ledger(repo, lines[:2], None)
    with pytest.raises(model.WorldviewError, match="does not name the last"):
        model.seq_at_commit(entries, repo, no_anchor, "run/ledger.jsonl")

    orphan_anchor = _commit_ledger(repo, [], anchor_2)
    with pytest.raises(model.WorldviewError, match="has no entries"):
        model.seq_at_commit(entries, repo, orphan_anchor, "run/ledger.jsonl")
