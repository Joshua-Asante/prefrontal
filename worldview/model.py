"""A bitemporal belief store read from the run ledger, after Graphiti's edge model.

Design and open questions: ``worldview/README.md``. In short:

* A belief is replayed from ledger entries, never stored as mutable state. Each transition
  is one entry, so the ledger ``seq`` is the store's transaction clock: ``recorded_seq`` (Graphiti
  ``created_at``), ``standing_seq`` and ``expired_seq`` (Graphiti ``expired_at``).
* Graphiti's valid time (``valid_at``, ``invalid_at``) is not kept: dates a person states are
  checked by nothing, and the seq is hash-chained (Joshua, 2026-11-19, question 2).
* Supersession and retirement end a belief; they never delete it. ``replay(entries,
  as_of_seq=n)`` answers what the store held after entry ``n``; ``seq_at_commit`` maps a commit
  to that ``n``.
* Only the operator promotes, supersedes, retires or rejects. Anyone may propose a belief or a
  supersession; a proposal changes no status.

This module reads the bodies ``experiments/min-experiment/minexp/beliefs.py`` writes
(``belief_proposed``, ``belief_promoted``) and adds four kinds. It does not import the
harness and the harness does not import it: the minimum experiment is still running, and its
registered code stays as it is until the operator rules.

Limits: ``by == "operator"`` is an accident guard, not authentication; whether the operator
said it is settled by his words in the record, as ``docs/rulings.md`` does. Replay is linear
in the ledger, which is fine at the experiment's size.
"""
from __future__ import annotations

import json
import subprocess
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from pathlib import Path

OPERATOR = "operator"

PROPOSED = "belief_proposed"
PROMOTED = "belief_promoted"
SUPERSEDED = "belief_superseded"
RETIRED = "belief_retired"
SUPERSESSION_PROPOSED = "supersession_proposed"
SUPERSESSION_REJECTED = "supersession_rejected"
KINDS = (PROPOSED, PROMOTED, SUPERSEDED, RETIRED, SUPERSESSION_PROPOSED, SUPERSESSION_REJECTED)

CANDIDATE, STANDING, ENDED_SUPERSEDED, ENDED_RETIRED = (
    "candidate", "standing", "superseded", "retired")

# Required and optional fields of each entry body. A missing required field, an unknown field
# or a wrong type is refused, so a malformed entry stops replay instead of being skipped.
_SCHEMAS: dict[str, tuple[dict[str, type], dict[str, type]]] = {
    PROPOSED: ({"id": str, "scope": str, "claim": str, "evidence": list, "reopening": str},
               {"by": str}),
    PROMOTED: ({"id": str, "by": str, "simulated": bool}, {}),
    SUPERSEDED: ({"id": str, "successor": str, "by": str, "simulated": bool},
                 {"proposal_seq": int}),
    RETIRED: ({"id": str, "by": str, "simulated": bool}, {"reason": str}),
    SUPERSESSION_PROPOSED: ({"id": str, "successor": str, "by": str, "reason": str}, {}),
    SUPERSESSION_REJECTED: ({"proposal_seq": int, "by": str, "simulated": bool},
                            {"reason": str}),
}
_OPERATOR_ONLY = (PROMOTED, SUPERSEDED, RETIRED, SUPERSESSION_REJECTED)


class WorldviewError(ValueError):
    """An entry or a query the belief store refuses."""


@dataclass(frozen=True)
class Belief:
    """One belief as replayed up to some ledger seq. Text fields are word for word."""

    id: str
    scope: str
    claim: str
    evidence: tuple[str, ...]
    reopening: str
    status: str
    recorded_seq: int
    standing_seq: int | None = None
    expired_seq: int | None = None
    superseded_by: str | None = None
    supersedes: tuple[str, ...] = ()
    simulated: bool | None = None
    proposed_by: str | None = None


@dataclass(frozen=True)
class SupersessionProposal:
    """A proposal that ``successor`` replace ``old``, waiting for the operator's ruling."""

    seq: int
    old: str
    successor: str
    by: str
    reason: str
    status: str = "pending"  # pending | accepted | rejected | moot
    ruled_seq: int | None = None


@dataclass
class _State:
    beliefs: dict[str, Belief] = field(default_factory=dict)
    proposals: dict[int, SupersessionProposal] = field(default_factory=dict)


def _check_body(kind: str, body: object, seq: int) -> dict:
    if not isinstance(body, dict):
        raise WorldviewError(f"seq {seq} {kind}: body is not an object")
    required, optional = _SCHEMAS[kind]
    unknown = set(body) - set(required) - set(optional)
    if unknown:
        raise WorldviewError(f"seq {seq} {kind}: unknown fields {sorted(unknown)}")
    for name, kind_type in {**required, **optional}.items():
        if name not in body:
            if name in required:
                raise WorldviewError(f"seq {seq} {kind}: missing {name!r}")
            continue
        value = body[name]
        # bool is an int in Python; a seq must not be accepted as True.
        if not isinstance(value, kind_type) or (kind_type is int and isinstance(value, bool)):
            raise WorldviewError(f"seq {seq} {kind}: {name!r} must be {kind_type.__name__}")
    if kind == PROPOSED and not all(isinstance(item, str) for item in body["evidence"]):
        raise WorldviewError(f"seq {seq} {kind}: evidence must be a list of episode ids")
    if kind in _OPERATOR_ONLY and body["by"] != OPERATOR:
        raise WorldviewError(f"seq {seq} {kind}: only the operator may do this, not "
                             f"{body['by']!r}")
    return body


def _require(state: _State, belief_id: str, statuses: tuple[str, ...], seq: int,
             kind: str) -> Belief:
    belief = state.beliefs.get(belief_id)
    if belief is None:
        raise WorldviewError(f"seq {seq} {kind}: no belief {belief_id!r}")
    if belief.status not in statuses:
        raise WorldviewError(f"seq {seq} {kind}: {belief_id!r} is {belief.status}, "
                             f"not {' or '.join(statuses)}")
    return belief


def _settle_proposals(state: _State, ended: str, seq: int, accepted_seq: int | None) -> None:
    """A belief has ended: its pending proposals are accepted (the one ruled on) or moot."""
    for number, proposal in state.proposals.items():
        if proposal.status == "pending" and ended in (proposal.old, proposal.successor):
            status = "accepted" if number == accepted_seq else "moot"
            state.proposals[number] = replace(proposal, status=status, ruled_seq=seq)


def _apply(state: _State, seq: int, kind: str, body: dict) -> None:
    body = _check_body(kind, body, seq)
    beliefs = state.beliefs
    if kind == PROPOSED:
        if body["id"] in beliefs:
            raise WorldviewError(f"seq {seq} {kind}: {body['id']!r} already exists")
        beliefs[body["id"]] = Belief(
            id=body["id"], scope=body["scope"], claim=body["claim"],
            evidence=tuple(body["evidence"]), reopening=body["reopening"], status=CANDIDATE,
            recorded_seq=seq, proposed_by=body.get("by"))
    elif kind == PROMOTED:
        belief = _require(state, body["id"], (CANDIDATE,), seq, kind)
        beliefs[belief.id] = replace(belief, status=STANDING, standing_seq=seq,
                                     simulated=body["simulated"])
    elif kind == SUPERSEDED:
        old = _require(state, body["id"], (STANDING,), seq, kind)
        successor = _require(state, body["successor"], (CANDIDATE, STANDING), seq, kind)
        if successor.id == old.id:
            raise WorldviewError(f"seq {seq} {kind}: a belief cannot supersede itself")
        if successor.scope != old.scope:
            raise WorldviewError(f"seq {seq} {kind}: {successor.id!r} has scope "
                                 f"{successor.scope!r}, not {old.scope!r}")
        proposal_seq = body.get("proposal_seq")
        if proposal_seq is not None:
            proposal = state.proposals.get(proposal_seq)
            if (proposal is None or proposal.status != "pending"
                    or (proposal.old, proposal.successor) != (old.id, successor.id)):
                raise WorldviewError(f"seq {seq} {kind}: seq {proposal_seq} is not a pending "
                                     f"proposal that {successor.id!r} replace {old.id!r}")
        beliefs[old.id] = replace(old, status=ENDED_SUPERSEDED, expired_seq=seq,
                                  superseded_by=successor.id)
        # One entry ends the old belief and makes the successor standing, so there is no seq
        # at which both stand or neither does.
        beliefs[successor.id] = replace(
            successor, status=STANDING,
            standing_seq=seq if successor.status == CANDIDATE else successor.standing_seq,
            simulated=body["simulated"] if successor.status == CANDIDATE else successor.simulated,
            supersedes=successor.supersedes + (old.id,))
        _settle_proposals(state, old.id, seq, proposal_seq)
    elif kind == RETIRED:
        belief = _require(state, body["id"], (CANDIDATE, STANDING), seq, kind)
        beliefs[belief.id] = replace(belief, status=ENDED_RETIRED, expired_seq=seq)
        _settle_proposals(state, belief.id, seq, None)
    elif kind == SUPERSESSION_PROPOSED:
        old = _require(state, body["id"], (STANDING,), seq, kind)
        successor = _require(state, body["successor"], (CANDIDATE, STANDING), seq, kind)
        if successor.id == old.id or successor.scope != old.scope:
            raise WorldviewError(f"seq {seq} {kind}: {successor.id!r} cannot replace "
                                 f"{old.id!r} (same belief or another scope)")
        state.proposals[seq] = SupersessionProposal(seq=seq, old=old.id, successor=successor.id,
                                                    by=body["by"], reason=body["reason"])
    elif kind == SUPERSESSION_REJECTED:
        proposal = state.proposals.get(body["proposal_seq"])
        if proposal is None or proposal.status != "pending":
            raise WorldviewError(f"seq {seq} {kind}: seq {body['proposal_seq']} is not a "
                                 f"pending supersession proposal")
        state.proposals[proposal.seq] = replace(proposal, status="rejected", ruled_seq=seq)


def _replay(entries: list[dict], as_of_seq: int | None) -> _State:
    if as_of_seq is not None and not 0 <= as_of_seq <= len(entries):
        raise WorldviewError(f"as_of_seq {as_of_seq} is outside the ledger (0..{len(entries)})")
    state = _State()
    for entry in entries:
        if as_of_seq is not None and entry["seq"] > as_of_seq:
            break
        if entry["kind"] in KINDS:
            _apply(state, entry["seq"], entry["kind"], entry["body"])
    return state


def walk(entries: list[dict]) -> Iterator[tuple[dict, dict[str, Belief]]]:
    """Each entry with every belief as it stood just before it, in one pass.

    The mapping is the same object throughout and changes as the walk goes on.
    """
    state = _State()
    for entry in entries:
        yield entry, state.beliefs
        if entry["kind"] in KINDS:
            _apply(state, entry["seq"], entry["kind"], entry["body"])


def replay(entries: list[dict], *, as_of_seq: int | None = None) -> dict[str, Belief]:
    """Every belief by id as the store held it after entry ``as_of_seq`` (default: the last).

    ``entries`` are a checked ledger's entries, oldest first (``minexp.ledger.read``). An
    entry that breaks a schema or a transition raises ``WorldviewError``; it is not skipped.
    """
    return _replay(entries, as_of_seq).beliefs


def standing(entries: list[dict], scope: str, *, as_of_seq: int | None = None) -> list[Belief]:
    """Beliefs standing in exactly ``scope`` after entry ``as_of_seq``, in the order they stood."""
    found = [belief for belief in replay(entries, as_of_seq=as_of_seq).values()
             if belief.status == STANDING and belief.scope == scope]
    return sorted(found, key=lambda belief: belief.standing_seq)


def proposals(entries: list[dict], *, as_of_seq: int | None = None) -> list[SupersessionProposal]:
    """Every supersession proposal after entry ``as_of_seq``, with its ruling if any."""
    return sorted(_replay(entries, as_of_seq).proposals.values(), key=lambda p: p.seq)


def history(entries: list[dict], belief_id: str) -> list[dict]:
    """Every ledger entry that names ``belief_id``, word for word, oldest first."""
    named = []
    proposal_seqs = set()
    for entry in entries:
        body = entry["body"]
        if entry["kind"] not in KINDS or not isinstance(body, dict):
            continue
        if belief_id in (body.get("id"), body.get("successor")):
            named.append(entry)
            if entry["kind"] == SUPERSESSION_PROPOSED:
                proposal_seqs.add(entry["seq"])
        elif entry["kind"] == SUPERSESSION_REJECTED and body.get("proposal_seq") in proposal_seqs:
            named.append(entry)
    return named


def provenance(entries: list[dict], belief_id: str) -> dict[str, int | None]:
    """The ledger seq of the ``episode`` entry behind each evidence id of ``belief_id``.

    Each id resolves to the latest entry for that episode recorded before the belief was
    proposed: a retried episode has several entries, and consolidation reads the latest run
    (``minexp.experiment._episodes``), not the first. ``None`` means the ledger holds no such
    entry before the proposal; it is reported, not dropped.
    """
    belief = replay(entries).get(belief_id)
    if belief is None:
        raise WorldviewError(f"no belief {belief_id!r}")
    seqs: dict[str, int] = {}
    for entry in entries:
        if entry["seq"] >= belief.recorded_seq:
            break
        if entry["kind"] == "episode" and isinstance(entry["body"], dict):
            seqs[entry["body"].get("episode")] = entry["seq"]
    return {episode: seqs.get(episode) for episode in belief.evidence}


def check_next(entries: list[dict], kind: str, body: dict) -> None:
    """Raise ``WorldviewError`` unless appending ``kind`` and ``body`` would replay cleanly.

    Call it before ``minexp.ledger.append``; this module writes nothing itself.
    """
    if kind not in KINDS:
        raise WorldviewError(f"{kind!r} is not a belief entry kind")
    _replay(entries + [{"seq": len(entries) + 1, "kind": kind, "body": body}], None)


def _committed(repo: Path, commit: str, path: str) -> str | None:
    """The text of ``path`` as committed at ``commit``, or ``None`` if it is not there."""
    listed = subprocess.run(["git", "-C", str(repo), "ls-tree", "--name-only", commit, "--",
                             path], capture_output=True, text=True, check=True)
    if not listed.stdout.strip():
        return None
    return subprocess.run(["git", "-C", str(repo), "show", f"{commit}:{path}"],
                          capture_output=True, text=True, check=True).stdout


def seq_at_commit(entries: list[dict], repo: Path, commit: str, ledger_path: str) -> int:
    """The seq to pass as ``as_of_seq`` to ask what the store held at ``commit``.

    ``entries`` must be the current ledger as ``minexp.ledger.read`` returns it, chain and
    anchor checked. The ledger is append-only, so the ledger committed at ``commit`` must be
    a prefix of it, entry for entry, and its committed ``.head`` anchor must name its last
    entry, as ``ledger.read`` requires. Comparing every committed entry with the checked one
    at the same seq proves the committed chain too, so an edited interior entry, a reordering
    or a truncation behind a stale anchor raises. An answer from such a ledger would be about
    a history that no longer exists. ``ledger_path`` is relative to the repository root.
    """
    resolved = subprocess.run(["git", "-C", str(repo), "rev-parse", "--verify",
                               f"{commit}^{{commit}}"], capture_output=True, text=True)
    if resolved.returncode != 0:
        raise WorldviewError(f"git cannot resolve commit {commit!r}: {resolved.stderr.strip()}")
    sha = resolved.stdout.strip()
    text = _committed(repo, sha, ledger_path)
    anchor_text = _committed(repo, sha, ledger_path + ".head")
    lines = text.splitlines() if text is not None else []
    if not lines:
        if anchor_text is not None:
            raise WorldviewError(f"at {commit}, {ledger_path}.head exists but the ledger "
                                 f"has no entries")
        return 0
    try:
        committed = [json.loads(line) for line in lines]
        anchor = json.loads(anchor_text) if anchor_text is not None else None
    except ValueError as exc:
        raise WorldviewError(f"at {commit}, the ledger or its anchor is not JSON: "
                             f"{exc}") from exc
    if len(committed) > len(entries) or committed != entries[:len(committed)]:
        raise WorldviewError(f"the ledger at {commit} is not a prefix of the current "
                             f"ledger, entry for entry")
    last = committed[-1]
    if anchor != {"seq": last["seq"], "entry_sha256": last["entry_sha256"]}:
        raise WorldviewError(f"at {commit}, {ledger_path}.head does not name the last "
                             f"committed entry (seq {last['seq']})")
    return last["seq"]
