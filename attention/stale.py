"""Attention's stale-context slice: which premises each run relied on (plan 10, PR A).

Goal 4's ruling of 2026-11-22 (``docs/goals.md``): from a record of which premises (Worldview
beliefs) each run was shown, the slice flags at run setup any premise the operator has
superseded, and when he supersedes one it lists the runs and accepted outputs that relied on it.

Two ledger entry kinds carry that record, beside Worldview's own:

* ``run_setup``: ``run, premises, commit, by``. The beliefs a run was shown and the full commit
  it started from. It is refused unless every premise is standing at that point.
* ``output_accepted``: ``run, commit, by``. An output of a recorded run, accepted at a full
  commit. It is refused unless every premise of the run is still standing, so an output built
  on a premise superseded during the run (P4's order of events) is not accepted.

A flag is a hold, not a request for approval: the run is set up again with the standing premise.
Nothing here reads a claim's text or judges whether two decisions conflict, and supersession
stays the operator's own entry (``belief_superseded``). The slice catches only reliance that was
recorded: a run with no ``run_setup`` relied on nothing, as far as it can tell.

Like ``worldview.model``, this module is pure. It reads a checked ledger's entries
(``minexp.ledger.read``) and writes nothing; ``check_next`` is called before an append. Replay
is quadratic in the number of setups, which is fine at this size.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, replace

from worldview import model

RUN_SETUP = "run_setup"
OUTPUT_ACCEPTED = "output_accepted"
KINDS = (RUN_SETUP, OUTPUT_ACCEPTED)

UNKNOWN = "unknown"

_SCHEMAS: dict[str, dict[str, type]] = {
    RUN_SETUP: {"run": str, "premises": list, "commit": str, "by": str},
    OUTPUT_ACCEPTED: {"run": str, "commit": str, "by": str},
}
# A full SHA-1 or SHA-256 object id. An abbreviation can come to name a second commit later.
_FULL_COMMIT = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")


class StaleContextError(ValueError):
    """A record the slice refuses, or a query it cannot answer."""


@dataclass(frozen=True)
class Flag:
    """A premise that is not standing. ``successor`` is what stands in its place now, if any."""

    premise: str
    status: str  # superseded | retired | candidate | unknown
    successor: str | None = None


@dataclass(frozen=True)
class Output:
    """An accepted output: the ``output_accepted`` entry's seq, its commit and who accepted it."""

    seq: int
    commit: str
    by: str


@dataclass(frozen=True)
class Reliance:
    """A recorded run: the premises it was shown at setup and the outputs accepted from it."""

    run: str
    setup_seq: int
    commit: str
    premises: tuple[str, ...]
    outputs: tuple[Output, ...] = ()


def _successor(beliefs: dict[str, model.Belief], belief: model.Belief) -> str | None:
    """Follow ``superseded_by`` to the belief standing now; ``None`` if the chain ends otherwise."""
    seen = set()
    while belief.status == model.ENDED_SUPERSEDED and belief.id not in seen:
        seen.add(belief.id)
        belief = beliefs[belief.superseded_by]
    return belief.id if belief.status == model.STANDING else None


def _flags(beliefs: dict[str, model.Belief], premises: list[str] | tuple[str, ...]) -> list[Flag]:
    flags = []
    for premise in premises:
        belief = beliefs.get(premise)
        if belief is None:
            flags.append(Flag(premise=premise, status=UNKNOWN))
        elif belief.status == model.ENDED_SUPERSEDED:
            flags.append(Flag(premise=premise, status=belief.status,
                              successor=_successor(beliefs, belief)))
        elif belief.status != model.STANDING:
            flags.append(Flag(premise=premise, status=belief.status))
    return flags


def check_setup(entries: list[dict], premises: list[str], *,
                as_of_seq: int | None = None) -> list[Flag]:
    """The premises that are not standing after entry ``as_of_seq`` (default: the last).

    An empty list means a run may be set up on these premises.
    """
    return _flags(model.replay(entries, as_of_seq=as_of_seq), premises)


def _describe(flags: list[Flag]) -> str:
    parts = []
    for flag in flags:
        text = f"premise {flag.premise!r} is {flag.status}"
        if flag.successor is not None:
            text += f"; standing now: {flag.successor!r}"
        parts.append(text)
    return "; ".join(parts)


def _check_body(kind: str, body: object, seq: int) -> dict:
    if not isinstance(body, dict):
        raise StaleContextError(f"seq {seq} {kind}: body is not an object")
    schema = _SCHEMAS[kind]
    unknown = set(body) - set(schema)
    if unknown:
        raise StaleContextError(f"seq {seq} {kind}: unknown fields {sorted(unknown)}")
    for name, kind_type in schema.items():
        if name not in body:
            raise StaleContextError(f"seq {seq} {kind}: missing {name!r}")
        if not isinstance(body[name], kind_type):
            raise StaleContextError(f"seq {seq} {kind}: {name!r} must be {kind_type.__name__}")
        if kind_type is str and not body[name].strip():
            raise StaleContextError(f"seq {seq} {kind}: {name!r} is empty")
    if not _FULL_COMMIT.fullmatch(body["commit"]):
        raise StaleContextError(f"seq {seq} {kind}: 'commit' must be a full commit id in "
                                f"lower-case hex, not {body['commit']!r}")
    if kind == RUN_SETUP:
        premises = body["premises"]
        if not premises:
            raise StaleContextError(f"seq {seq} {kind}: premises must name at least one belief")
        if not all(isinstance(item, str) and item for item in premises):
            raise StaleContextError(f"seq {seq} {kind}: premises must be belief ids")
        if len(set(premises)) != len(premises):
            raise StaleContextError(f"seq {seq} {kind}: names a premise more than once")
    return body


def _replay(entries: list[dict]) -> dict[str, Reliance]:
    model.replay(entries)  # Worldview's own entries must replay cleanly first.
    runs: dict[str, Reliance] = {}
    for entry in entries:
        kind, seq = entry["kind"], entry["seq"]
        if kind not in KINDS:
            continue
        body = _check_body(kind, entry["body"], seq)
        run = runs.get(body["run"])
        if kind == RUN_SETUP:
            if run is not None:
                raise StaleContextError(f"seq {seq} {kind}: run {body['run']!r} is already set "
                                        f"up at seq {run.setup_seq}")
            premises = tuple(body["premises"])
        else:
            if run is None:
                raise StaleContextError(f"seq {seq} {kind}: run {body['run']!r} has no "
                                        f"run_setup, so the slice holds no record of what it "
                                        f"relied on")
            premises = run.premises
        flags = check_setup(entries, list(premises), as_of_seq=seq - 1)
        if flags:
            raise StaleContextError(f"seq {seq} {kind}: run {body['run']!r}: "
                                    f"{_describe(flags)}")
        if kind == RUN_SETUP:
            runs[body["run"]] = Reliance(run=body["run"], setup_seq=seq, commit=body["commit"],
                                         premises=premises)
        else:
            runs[run.run] = replace(run, outputs=run.outputs + (
                Output(seq=seq, commit=body["commit"], by=body["by"]),))
    return runs


def runs(entries: list[dict]) -> list[Reliance]:
    """Every recorded run with its premises and accepted outputs, in the order they were set up.

    A slice entry that breaks its schema, names a run twice, accepts an output of an unrecorded
    run or relies on a premise that was not standing at its seq raises ``StaleContextError``;
    it is not skipped.
    """
    return sorted(_replay(entries).values(), key=lambda run: run.setup_seq)


def relied_on(entries: list[dict], belief_id: str) -> list[Reliance]:
    """The recorded runs whose setup named ``belief_id``, with their accepted outputs.

    Call it when the operator supersedes ``belief_id``. Only recorded reliance is listed.
    """
    if belief_id not in model.replay(entries):
        raise StaleContextError(f"no belief {belief_id!r}")
    return [run for run in runs(entries) if belief_id in run.premises]


def check_next(entries: list[dict], kind: str, body: dict) -> None:
    """Raise ``StaleContextError`` unless appending ``kind`` and ``body`` would replay cleanly.

    Call it before ``minexp.ledger.append``; this module writes nothing itself.
    """
    if kind not in KINDS:
        raise StaleContextError(f"{kind!r} is not a stale-context entry kind")
    _replay(entries + [{"seq": len(entries) + 1, "kind": kind, "body": body}])
