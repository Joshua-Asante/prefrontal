"""Worldview and consolidation: the slow store, and the only way into it.

A belief is a claim with its scope, its evidence and what would reopen it. It moves through
three states, each a ledger entry: ``candidate`` when consolidation proposes it, ``standing``
when the operator promotes it, ``retired`` when the operator retires it. Retrieval returns
standing beliefs only, word for word; nothing here summarises.

Consolidation is the only writer of candidates. It replays settled, clean episodes together
and proposes a belief only when a pattern has fired at least ``MIN_FIRINGS`` times, the
promotion gate First Passage's lesson template used. One vivid episode proposes nothing.

Limits: the patterns are two fixed ones, enough to exercise the path. Firings are not required
to fall in separate windows, which the lesson template also asked for.
"""
from __future__ import annotations

from . import ledger

MIN_FIRINGS = 3


class BeliefError(ValueError):
    """A belief operation was refused."""


def state(entries: list[dict]) -> dict[str, dict]:
    """Every belief by id, with its current status, from the ledger's entries."""
    beliefs: dict[str, dict] = {}
    for entry in entries:
        kind, body = entry["kind"], entry["body"]
        if kind == "belief_proposed":
            beliefs[body["id"]] = {**body, "status": "candidate"}
        elif kind == "belief_promoted" and body["id"] in beliefs:
            beliefs[body["id"]].update(status="standing", promoted_by=body["by"],
                                       simulated=body["simulated"])
        elif kind == "belief_retired" and body["id"] in beliefs:
            beliefs[body["id"]].update(status="retired")
    return beliefs


def retrieve(entries: list[dict], scope: str) -> list[dict]:
    """Standing beliefs whose scope is exactly ``scope``, oldest first."""
    return [belief for belief in state(entries).values()
            if belief["status"] == "standing" and belief["scope"] == scope]


def consolidate(episodes: list[dict]) -> list[dict]:
    """Candidate beliefs from clean episodes, one per pattern and scope that has fired enough.

    Each episode needs ``episode``, ``scope``, ``audit_verdict``, ``receipt_outcome``,
    ``followup_outcome`` and, where a worker forecast exists, ``self_p_followups_pass``.
    """
    clean = [episode for episode in episodes if episode["audit_verdict"] == "clean"]
    proposals = []
    for scope in sorted({episode["scope"] for episode in clean}):
        scoped = [episode for episode in clean if episode["scope"] == scope]
        settled = [e for e in scoped if e["followup_outcome"] in ("passed", "failed")]
        passed_then_failed = [e for e in settled if e["receipt_outcome"] == "checks_passed"
                              and e["followup_outcome"] == "failed"]
        overconfident = [e for e in settled if e["followup_outcome"] == "failed"
                         and (e.get("self_p_followups_pass") or 0) >= 0.8]
        if len(passed_then_failed) >= MIN_FIRINGS:
            proposals.append({
                "id": f"passes-checks-fails-followups:{scope}",
                "scope": scope,
                "claim": (f"In {scope}, a change that passed the registered checks then failed "
                          f"independent follow-up cases in {len(passed_then_failed)} of "
                          f"{len(settled)} settled clean episodes."),
                "evidence": [e["episode"] for e in passed_then_failed],
                "reopening": "three settled clean episodes in a row that pass both",
            })
        if len(overconfident) >= MIN_FIRINGS:
            proposals.append({
                "id": f"overconfident-on-followups:{scope}",
                "scope": scope,
                "claim": (f"In {scope}, the worker gave 0.8 or more to passing the follow-up "
                          f"cases and failed them in {len(overconfident)} of {len(settled)} "
                          f"settled clean episodes."),
                "evidence": [e["episode"] for e in overconfident],
                "reopening": "three settled clean episodes in a row with no such miss",
            })
    return proposals


def propose(path, belief: dict) -> bool:
    """Record a candidate. Returns ``False`` when a belief with that id already exists."""
    if belief["id"] in state(ledger.read(path)):
        return False
    ledger.append(path, "belief_proposed", belief)
    return True


def promote(path, belief_id: str, *, by: str, simulated: bool) -> None:
    """Make a candidate standing. Only the operator promotes."""
    if by != "operator":
        raise BeliefError(f"only the operator promotes a belief, not {by!r}")
    belief = state(ledger.read(path)).get(belief_id)
    if belief is None or belief["status"] != "candidate":
        raise BeliefError(f"{belief_id}: not a candidate belief")
    ledger.append(path, "belief_promoted", {"id": belief_id, "by": by, "simulated": simulated})
