"""Attention's stale-context slice: which premises each run relied on (plan 10; plan 11, 11D-E).

Goal 4's ruling of 2026-11-22 (``docs/goals.md``): from a record of which premises (Worldview
beliefs) each run was shown, the slice flags at run setup any premise the operator has
superseded, and when he supersedes one it lists the runs and accepted outputs that relied on it.
The ruling of 2026-12-12 adds recorded links from acceptance examples to decisions, with frozen
examples checked on the exact commit when a decision is superseded.

Ledger entry kinds, beside Worldview's own:

* ``run_setup``: ``run, premises, commit, by``. The ``prepare`` checkpoint: the beliefs a run was
  shown and the full commit it started from. Refused unless every premise is standing. A later
  one for the same run adds the premises it names, since a run learns what its work relies on as
  it goes; none is ever removed, so a run cannot drop one to avoid a hold (Joshua, 2026-12-29).
* ``decisions_shown``: ``run, session, branch, commit, decisions``. Every decision standing when
  an agent session was briefed, before its run is set up. What was shown is kept apart from what
  the run says it relied on (Joshua, 2026-12-23), and a run that was shown decisions can be set up
  only while that is still the whole standing set.
* ``run_no_premise``: ``run, commit, reason, by``. A shown run that relies on none of them. It
  counts as a run, so it can be dispatched and have outputs accepted. A later ``run_setup`` for
  the same run corrects it: work changes, and in the hold message test every agent that fixed
  outdated work had said this first (Joshua, 2026-12-29). The correction covers all of the run's
  work, and this entry is refused for a run already recorded.
* ``work_committed``: ``session, branch, commit``. A session's git command put this commit on this
  branch. Sessions often start on one branch and work on another, so the branch is taken here.
  For names that could also be older Git display labels (``heads/x``, ``refs/heads/x``), new
  branch records also give the exact ``branch_ref``. Old rows stay intact and can be ambiguous.
* ``reassessed``: ``run, ended, successor, commit, reason, by``. A run's statement that work which
  relied on an ended decision was checked, at this commit, against the decision standing in its
  place (``successor`` is left out when none is). It is a statement, not a test, and is refused
  while the successor has a linked example (Joshua, 2026-12-23).
* ``push_checked``: ``run, branch, commit``. A push of this commit passed the push check.
* ``run_dispatched``: ``run, commit, by``. The ``dispatch`` checkpoint: the exact commit handed
  on. Refused unless the run's receipt at that commit says ``continue``.
* ``output_accepted``: ``run, commit, by``. An output of a recorded run, accepted at a full
  commit. Refused unless every premise of the run is still standing, so an output built on a
  premise superseded during the run (P4's order of events) is not accepted.
* ``example_linked``: ``id, premise, path, blob, test_id, by``. A frozen acceptance example for a
  decision: a test file's git blob at ``path`` and the pytest id to run in it.
* ``example_rerun``: ``example, commit, outcome, exit_code``. One run of an example on an exact
  commit. ``outcome`` must agree with pytest's exit code: passed only on 0, failed only on 1,
  error on anything but 1 (on 0 when the example was skipped or not executed).
* ``hold_ruling``: ``attempt, gate, rule, verdict, words, by``. The operator's ruling on any hold,
  named as text, so it covers holds from outside the slice too (audit exclusions, needs-review,
  refused scope). ``verdict`` is ``wrong_hold`` or ``right_catch``, ``words`` are his, and ``by``
  must be ``operator`` (Joshua, 2026-12-18). It is a record only: no receipt reads it, a held run
  is released only by setting it up again or by a passing re-run, and nothing is learned from it
  (decision 2 of 2026-12-07).

A receipt (``checkpoint``, ``after_supersession``) says ``continue`` or ``hold`` for one run at
one commit. It holds on a premise that is not standing, or on a linked example that did not pass
on that exact commit: failed, error, or untested (no re-run recorded there). After a supersession
it also holds when the successor has no linked example, since the decision changed and nothing
checks the output against the new one. A hold stops only that run, as in PR #96's B arm, and
asks no one for approval. A premise with no linked example does not hold at ``prepare`` or
``dispatch``: the slice catches only recorded links, and it lists such premises as ``unlinked``.

Nothing here reads a claim's text or judges whether two decisions conflict, and supersession
stays the operator's own entry (``belief_superseded``). Like ``worldview.model``, this module is
pure: it reads a checked ledger's entries (``minexp.ledger.read``) and writes nothing, and
``check_next`` is called before an append. Re-runs are recorded here, not executed. ``replay``
reads the ledger in one pass; a caller with several questions asks them of one ``State``.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field, replace

from worldview import model

RUN_SETUP = "run_setup"
DECISIONS_SHOWN = "decisions_shown"
RUN_NO_PREMISE = "run_no_premise"
WORK_COMMITTED = "work_committed"
REASSESSED = "reassessed"
PUSH_CHECKED = "push_checked"
RUN_DISPATCHED = "run_dispatched"
OUTPUT_ACCEPTED = "output_accepted"
EXAMPLE_LINKED = "example_linked"
EXAMPLE_RERUN = "example_rerun"
HOLD_RULING = "hold_ruling"
KINDS = (RUN_SETUP, DECISIONS_SHOWN, RUN_NO_PREMISE, WORK_COMMITTED, REASSESSED, PUSH_CHECKED,
         RUN_DISPATCHED, OUTPUT_ACCEPTED,
         EXAMPLE_LINKED, EXAMPLE_RERUN, HOLD_RULING)

PREPARE, DISPATCH, SUPERSESSION = "prepare", "dispatch", "supersession"
CONTINUE, HOLD = "continue", "hold"
PASSED, FAILED, ERROR, UNTESTED = "passed", "failed", "error", "untested"
UNKNOWN = "unknown"
WRONG_HOLD, RIGHT_CATCH = "wrong_hold", "right_catch"
VERDICTS = (WRONG_HOLD, RIGHT_CATCH)

_SCHEMAS: dict[str, dict[str, type]] = {
    RUN_SETUP: {"run": str, "premises": list, "commit": str, "by": str},
    DECISIONS_SHOWN: {"run": str, "session": str, "branch": str, "branch_ref": str, "commit": str,
                      "decisions": list},
    RUN_NO_PREMISE: {"run": str, "commit": str, "reason": str, "by": str},
    WORK_COMMITTED: {"session": str, "branch": str, "branch_ref": str, "commit": str},
    REASSESSED: {"run": str, "ended": str, "successor": str, "commit": str, "reason": str,
                 "by": str},
    PUSH_CHECKED: {"run": str, "branch": str, "branch_ref": str, "commit": str},
    RUN_DISPATCHED: {"run": str, "commit": str, "by": str},
    OUTPUT_ACCEPTED: {"run": str, "commit": str, "by": str},
    EXAMPLE_LINKED: {"id": str, "premise": str, "path": str, "blob": str, "test_id": str,
                     "by": str},
    EXAMPLE_RERUN: {"example": str, "commit": str, "outcome": str, "exit_code": int},
    HOLD_RULING: {"attempt": str, "gate": str, "rule": str, "verdict": str, "words": str,
                  "by": str},
}
# Fields that may be left out. When given, they are checked like the rest.
_OPTIONAL = {REASSESSED: {"successor"}, DECISIONS_SHOWN: {"branch_ref"},
             WORK_COMMITTED: {"branch_ref"}, PUSH_CHECKED: {"branch_ref"}}
# A full SHA-1 or SHA-256 object id. An abbreviation can come to name a second object later.
_FULL_ID = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")


class StaleContextError(ValueError):
    """A record the slice refuses, or a query it cannot answer."""


def _other_branch(label: str) -> str | None:
    """An older symbolic-ref --short could print the literal name or retain one prefix."""
    for prefix in ("heads/", "refs/heads/"):
        if label.startswith(prefix):
            return label.removeprefix(prefix) or None
    return None


def branch_fields(name: str, *, ambiguous_work: bool = False) -> dict[str, str]:
    """Disambiguate literal names when necessary, keeping ordinary records unchanged."""
    fields = {"branch": name}
    if ambiguous_work or _other_branch(name) is not None:
        fields["branch_ref"] = f"refs/heads/{name}"
    return fields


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
    """A recorded run: its premises, the commits dispatched and the outputs accepted from it.

    ``setup_seq`` is the run's first record. A later ``run_setup`` leaves it, since it also marks
    where the session's run before this one ends. ``commit`` is the latest one's.
    """

    run: str
    setup_seq: int
    commit: str
    premises: tuple[str, ...]
    outputs: tuple[Output, ...] = ()
    dispatches: tuple[str, ...] = ()
    reason: str | None = None  # why it relies on no decision, for run_no_premise


@dataclass(frozen=True)
class Shown:
    """What one run of an agent session was shown, before it was set up."""

    run: str
    session: str
    branch: str
    commit: str
    decisions: tuple[str, ...]
    seq: int


@dataclass(frozen=True)
class Work:
    """A commit a session put on a branch."""

    session: str
    branch: str
    commit: str
    seq: int
    other_branch: str | None = None


@dataclass(frozen=True)
class PushCheck:
    """A push that passed the push check."""

    run: str
    branch: str
    commit: str
    seq: int
    branch_ref: str | None = None

    def covers(self, branch: str, *, ambiguous_work: bool = False) -> bool:
        """An old checker matched only exact labels. It could not see an alternative name."""
        return self.branch == branch and (self.branch_ref is not None or
                                          (not ambiguous_work and _other_branch(branch) is None))


@dataclass(frozen=True)
class Example:
    """A frozen acceptance example linked to one decision."""

    id: str
    premise: str
    path: str
    blob: str
    test_id: str
    seq: int


@dataclass(frozen=True)
class ExampleResult:
    example: str
    premise: str
    result: str  # passed | failed | error | untested


@dataclass(frozen=True)
class Receipt:
    """``continue`` or ``hold`` for one run at one commit, and why."""

    run: str
    point: str  # prepare | dispatch | supersession
    commit: str
    flags: tuple[Flag, ...]
    results: tuple[ExampleResult, ...]
    unlinked: tuple[str, ...]
    disposition: str


@dataclass(frozen=True)
class HoldRuling:
    """The operator's ruling on one hold, in his words. Changes no receipt."""

    seq: int
    attempt: str
    gate: str
    rule: str
    verdict: str  # wrong_hold | right_catch
    words: str


@dataclass
class State:
    """Everything the slice's entries say, after the last one."""

    beliefs: dict[str, model.Belief] = field(default_factory=dict)
    runs: dict[str, Reliance] = field(default_factory=dict)
    shown: dict[str, Shown] = field(default_factory=dict)
    examples: dict[str, Example] = field(default_factory=dict)
    reruns: dict[tuple[str, str], str] = field(default_factory=dict)
    rulings: list[HoldRuling] = field(default_factory=list)
    work: list[Work] = field(default_factory=list)
    checks: list[PushCheck] = field(default_factory=list)
    reassessed: set[tuple[str, str | None, str]] = field(default_factory=set)


def _successor(beliefs: dict[str, model.Belief], belief: model.Belief) -> str | None:
    """Follow ``superseded_by`` to the belief standing now; ``None`` if the chain ends otherwise."""
    seen = set()
    while belief.status == model.ENDED_SUPERSEDED and belief.id not in seen:
        seen.add(belief.id)
        belief = beliefs[belief.superseded_by]
    return belief.id if belief.status == model.STANDING else None


def successor_of(beliefs: dict[str, model.Belief], belief_id: str) -> str | None:
    """The decision standing in an ended one's place now, if any."""
    return _successor(beliefs, beliefs[belief_id])


def _flags(beliefs: dict[str, model.Belief], premises) -> list[Flag]:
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


def standing_ids(entries: list[dict], *, as_of_seq: int | None = None) -> tuple[str, ...]:
    """Every decision standing after entry ``as_of_seq``, in every scope, oldest first."""
    return standing_in(model.replay(entries, as_of_seq=as_of_seq))


def standing_in(beliefs: dict[str, model.Belief]) -> tuple[str, ...]:
    found = [belief for belief in beliefs.values() if belief.status == model.STANDING]
    return tuple(b.id for b in sorted(found, key=lambda b: (b.standing_seq, b.id)))


def check_setup(entries: list[dict], premises: list[str], *,
                as_of_seq: int | None = None) -> list[Flag]:
    """The premises that are not standing after entry ``as_of_seq`` (default: the last).

    An empty list means a run may be set up on these premises.
    """
    return _flags(model.replay(entries, as_of_seq=as_of_seq), premises)


def _describe(flags, results=()) -> str:
    parts = []
    for flag in flags:
        text = f"premise {flag.premise!r} is {flag.status}"
        if flag.successor is not None:
            text += f"; standing now: {flag.successor!r}"
        parts.append(text)
    parts += [f"example {r.example!r} (premise {r.premise!r}) is {r.result}"
              for r in results if r.result != PASSED]
    return "; ".join(parts)


def _receipt(state: State, run: Reliance, point: str, commit: str, flags, premises,
             unlinked_holds: bool) -> Receipt:
    results, unlinked = [], []
    for premise in premises:
        linked = [example for example in state.examples.values() if example.premise == premise]
        if not linked:
            unlinked.append(premise)
        results += [ExampleResult(example.id, premise,
                                  state.reruns.get((example.id, commit), UNTESTED))
                    for example in linked]
    held = (bool(flags) or any(r.result != PASSED for r in results)
            or (unlinked_holds and bool(unlinked)))
    return Receipt(run=run.run, point=point, commit=commit, flags=tuple(flags),
                   results=tuple(results), unlinked=tuple(unlinked),
                   disposition=HOLD if held else CONTINUE)


def _check_body(kind: str, body: object, seq: int) -> dict:
    if not isinstance(body, dict):
        raise StaleContextError(f"seq {seq} {kind}: body is not an object")
    schema = _SCHEMAS[kind]
    unknown = set(body) - set(schema)
    if unknown:
        raise StaleContextError(f"seq {seq} {kind}: unknown fields {sorted(unknown)}")
    for name, kind_type in schema.items():
        if name not in body:
            if name in _OPTIONAL.get(kind, ()):
                continue
            raise StaleContextError(f"seq {seq} {kind}: missing {name!r}")
        value = body[name]
        # bool is an int in Python; an exit code must not be accepted as True.
        if not isinstance(value, kind_type) or (kind_type is int and isinstance(value, bool)):
            raise StaleContextError(f"seq {seq} {kind}: {name!r} must be {kind_type.__name__}")
        if kind_type is str and not value.strip():
            raise StaleContextError(f"seq {seq} {kind}: {name!r} is empty")
    if "branch_ref" in body and body["branch_ref"] != f"refs/heads/{body['branch']}":
        raise StaleContextError(f"seq {seq} {kind}: 'branch_ref' does not match 'branch'")
    if "commit" in schema and not _FULL_ID.fullmatch(body["commit"]):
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
    elif kind == DECISIONS_SHOWN:
        if not all(isinstance(item, str) and item for item in body["decisions"]):
            raise StaleContextError(f"seq {seq} {kind}: decisions must be belief ids")
    elif kind == EXAMPLE_LINKED:
        path = body["path"]
        parts = path.split("/")
        if ("\\" in path or ":" in path or path.startswith("/")
                or any(part in ("", ".", "..") for part in parts)):
            raise StaleContextError(f"seq {seq} {kind}: 'path' must be a relative path with / "
                                    f"separators inside the repository, not {path!r}")
        if not _FULL_ID.fullmatch(body["blob"]):
            raise StaleContextError(f"seq {seq} {kind}: 'blob' must be a full object id in "
                                    f"lower-case hex, not {body['blob']!r}")
        test_id = body["test_id"]
        if test_id != path and not test_id.startswith(path + "::"):
            raise StaleContextError(f"seq {seq} {kind}: test_id must name a test in {path!r}, "
                                    f"not {test_id!r}")
    elif kind == EXAMPLE_RERUN:
        outcomes = (PASSED, FAILED, ERROR)
        if body["outcome"] not in outcomes:
            raise StaleContextError(f"seq {seq} {kind}: 'outcome' must be one of {outcomes}, "
                                    f"not {body['outcome']!r}")
        said = {0: PASSED, 1: FAILED}.get(body["exit_code"], ERROR)
        # An error may also stand on exit 0: pytest exits 0 when it skipped or only collected
        # the example, and a run that executed nothing is not a pass.
        if body["outcome"] != said and not (body["outcome"] == ERROR and said == PASSED):
            raise StaleContextError(f"seq {seq} {kind}: exit code {body['exit_code']} is "
                                    f"{said!r}, not {body['outcome']!r}")
    elif kind == HOLD_RULING:
        if body["verdict"] not in VERDICTS:
            raise StaleContextError(f"seq {seq} {kind}: 'verdict' must be one of {VERDICTS}, "
                                    f"not {body['verdict']!r}")
        if body["by"] != model.OPERATOR:
            raise StaleContextError(f"seq {seq} {kind}: a ruling on a hold is recorded as the "
                                    f"operator's (by {model.OPERATOR!r}), not {body['by']!r}")
    return body


def _run(state: State, name: str, seq: int, kind: str) -> Reliance:
    run = state.runs.get(name)
    if run is None:
        raise StaleContextError(f"seq {seq} {kind}: run {name!r} has no run_setup, so the "
                                f"slice holds no record of what it relied on")
    return run


def _apply(state: State, beliefs: dict[str, model.Belief], seq: int, kind: str,
           body: dict) -> None:
    """Apply one entry. ``beliefs`` are those before it."""
    body = _check_body(kind, body, seq)
    if kind == HOLD_RULING:
        state.rulings.append(HoldRuling(seq=seq, attempt=body["attempt"], gate=body["gate"],
                                        rule=body["rule"], verdict=body["verdict"],
                                        words=body["words"]))
        return
    if kind == EXAMPLE_LINKED:
        if body["id"] in state.examples:
            raise StaleContextError(f"seq {seq} {kind}: example {body['id']!r} is already "
                                    f"linked at seq {state.examples[body['id']].seq}")
        belief = beliefs.get(body["premise"])
        if belief is None:
            raise StaleContextError(f"seq {seq} {kind}: no belief {body['premise']!r}")
        if belief.status not in (model.CANDIDATE, model.STANDING):
            raise StaleContextError(f"seq {seq} {kind}: {belief.id!r} is {belief.status}; an "
                                    f"example is linked to a candidate or standing decision")
        state.examples[body["id"]] = Example(id=body["id"], premise=body["premise"],
                                             path=body["path"], blob=body["blob"],
                                             test_id=body["test_id"], seq=seq)
        return
    if kind == EXAMPLE_RERUN:
        if body["example"] not in state.examples:
            raise StaleContextError(f"seq {seq} {kind}: no example {body['example']!r}")
        state.reruns[(body["example"], body["commit"])] = body["outcome"]
        return
    if kind == WORK_COMMITTED:
        other = None if "branch_ref" in body else _other_branch(body["branch"])
        state.work.append(Work(body["session"], body["branch"], body["commit"], seq, other))
        return
    if kind == DECISIONS_SHOWN:
        if body["run"] in state.shown or body["run"] in state.runs:
            raise StaleContextError(f"seq {seq} {kind}: run {body['run']!r} is already recorded")
        now = standing_in(beliefs)
        if tuple(body["decisions"]) != now:
            raise StaleContextError(f"seq {seq} {kind}: the decisions standing are {list(now)}, "
                                    f"not {body['decisions']}")
        state.shown[body["run"]] = Shown(run=body["run"], session=body["session"],
                                         branch=body["branch"], commit=body["commit"],
                                         decisions=now, seq=seq)
        return
    if kind in (RUN_SETUP, RUN_NO_PREMISE):
        shown = state.shown.get(body["run"])
        if shown is None and kind == RUN_NO_PREMISE:
            raise StaleContextError(f"seq {seq} {kind}: run {body['run']!r} was shown no "
                                    f"decisions, so it cannot say that none of them apply")
        if shown is not None and shown.decisions != standing_in(beliefs):
            raise StaleContextError(f"seq {seq} {kind}: the standing decisions have changed since "
                                    f"run {body['run']!r} was shown them; show them again")
    if kind in (RUN_SETUP, RUN_NO_PREMISE):
        recorded = state.runs.get(body["run"])
        premises = tuple(body.get("premises", ()))
        added = premises if recorded is None else tuple(
            premise for premise in premises if premise not in recorded.premises)
        if recorded is not None and not added:
            raise StaleContextError(f"seq {seq} {kind}: run {body['run']!r} is already set "
                                    f"up at seq {recorded.setup_seq}")
        flags = _flags(beliefs, premises)
        if flags:
            raise StaleContextError(f"seq {seq} {kind}: run {body['run']!r}: "
                                    f"{_describe(flags)}")
        if recorded is not None:
            state.runs[body["run"]] = replace(recorded, commit=body["commit"], reason=None,
                                              premises=recorded.premises + added)
            return
        state.runs[body["run"]] = Reliance(run=body["run"], setup_seq=seq,
                                           commit=body["commit"], premises=premises,
                                           reason=body.get("reason"))
        return
    run = _run(state, body["run"], seq, kind)
    flags = _flags(beliefs, run.premises)
    if kind == PUSH_CHECKED:
        if body["commit"] not in run.dispatches:
            raise StaleContextError(f"seq {seq} {kind}: run {run.run!r} has not dispatched "
                                    f"{body['commit']}")
        state.checks.append(PushCheck(run.run, body["branch"], body["commit"], seq,
                                      body.get("branch_ref")))
        return
    if kind == REASSESSED:
        ended = beliefs.get(body["ended"])
        if ended is None or ended.status not in (model.ENDED_SUPERSEDED, model.ENDED_RETIRED):
            raise StaleContextError(f"seq {seq} {kind}: {body['ended']!r} is not an ended "
                                    f"decision, so there is nothing to reassess")
        successor = _successor(beliefs, ended)
        if body.get("successor") != successor:
            raise StaleContextError(f"seq {seq} {kind}: what stands in place of {ended.id!r} is "
                                    f"{successor!r}, not {body.get('successor')!r}")
        linked = [e.id for e in state.examples.values() if e.premise == successor]
        if linked:
            raise StaleContextError(f"seq {seq} {kind}: {successor!r} has linked examples "
                                    f"{linked}; they must pass on the commit instead")
        state.reassessed.add((ended.id, successor, body["commit"]))
        return
    if kind == RUN_DISPATCHED:
        receipt = _receipt(state, run, DISPATCH, body["commit"], flags, run.premises, False)
        if receipt.disposition == HOLD:
            raise StaleContextError(f"seq {seq} {kind}: run {run.run!r} is held at dispatch on "
                                    f"{body['commit']}: "
                                    f"{_describe(receipt.flags, receipt.results)}")
        state.runs[run.run] = replace(run, dispatches=run.dispatches + (body["commit"],))
        return
    if flags:
        raise StaleContextError(f"seq {seq} {kind}: run {run.run!r}: {_describe(flags)}")
    state.runs[run.run] = replace(run, outputs=run.outputs + (
        Output(seq=seq, commit=body["commit"], by=body["by"]),))


def replay(entries: list[dict]) -> State:
    """The whole record in one pass, so that a check's cost follows the ledger's length."""
    state = State(beliefs=model.replay(entries))  # Worldview's own entries must be sound first.
    for entry, beliefs in model.walk(entries):
        if entry["kind"] in KINDS:
            _apply(state, beliefs, entry["seq"], entry["kind"], entry["body"])
    return state


def runs(entries: list[dict]) -> list[Reliance]:
    """Every recorded run with its premises, dispatches and accepted outputs, in setup order.

    A slice entry that breaks its schema or a rule above raises ``StaleContextError``; it is not
    skipped.
    """
    return sorted(replay(entries).runs.values(), key=lambda run: run.setup_seq)


def shown(entries: list[dict]) -> list[Shown]:
    """What each run of an agent session was shown, in the order recorded."""
    return sorted(replay(entries).shown.values(), key=lambda item: item.seq)


def work(entries: list[dict]) -> list[Work]:
    """Every commit a session is recorded as making, in order."""
    return list(replay(entries).work)


def push_checks(entries: list[dict]) -> list[PushCheck]:
    """Every push that passed the push check, in order."""
    return list(replay(entries).checks)


def results_at(state: State, premise: str, commit: str) -> dict[str, str]:
    """The result of each example linked to ``premise`` on ``commit``, by example id."""
    return {example.id: state.reruns.get((example.id, commit), UNTESTED)
            for example in state.examples.values() if example.premise == premise}


def examples(entries: list[dict]) -> dict[str, Example]:
    """Every linked example by id, in the order they were linked."""
    return dict(replay(entries).examples)


def hold_rulings(entries: list[dict]) -> list[HoldRuling]:
    """The operator's rulings on holds, in the order recorded. No receipt reads them."""
    return list(replay(entries).rulings)


def relied_on(entries: list[dict], belief_id: str) -> list[Reliance]:
    """The recorded runs whose setup named ``belief_id``, with their accepted outputs.

    Call it when the operator supersedes ``belief_id``. Only recorded reliance is listed.
    """
    if belief_id not in model.replay(entries):
        raise StaleContextError(f"no belief {belief_id!r}")
    return [run for run in runs(entries) if belief_id in run.premises]


def checkpoint(entries: list[dict], run: str, point: str, commit: str | None = None) -> Receipt:
    """The receipt for ``run`` at ``prepare`` (its setup commit) or ``dispatch`` (``commit``)."""
    if point not in (PREPARE, DISPATCH):
        raise StaleContextError(f"{point!r} is not a checkpoint; use {PREPARE!r} or "
                                f"{DISPATCH!r}")
    state = replay(entries)
    recorded = state.runs.get(run)
    if recorded is None:
        raise StaleContextError(f"run {run!r} has no run_setup, so the slice holds no record "
                                f"of what it relied on")
    if point == PREPARE:
        if commit is not None:
            raise StaleContextError("prepare uses the setup commit; give no commit")
        commit = recorded.commit
    elif commit is None or not _FULL_ID.fullmatch(commit):
        raise StaleContextError(f"dispatch needs the commit handed on, as a full commit id, "
                                f"not {commit!r}")
    flags = check_setup(entries, list(recorded.premises))
    return _receipt(state, recorded, point, commit, flags, recorded.premises, False)


def after_supersession(entries: list[dict], belief_id: str) -> list[Receipt]:
    """One receipt per accepted output of each run that relied on ``belief_id``, now superseded.

    Each output is checked against the standing successor's linked examples on its exact commit;
    a successor with no linked example holds. A run with no accepted output gets one receipt at
    its setup commit, held: it must be set up again on the successor.
    """
    beliefs = model.replay(entries)
    belief = beliefs.get(belief_id)
    if belief is None:
        raise StaleContextError(f"no belief {belief_id!r}")
    if belief.status != model.ENDED_SUPERSEDED:
        raise StaleContextError(f"{belief_id!r} is {belief.status}, not superseded")
    successor = _successor(beliefs, belief)
    state = replay(entries)
    ended = Flag(premise=belief_id, status=belief.status, successor=successor)
    receipts = []
    for run in sorted(state.runs.values(), key=lambda run: run.setup_seq):
        if belief_id not in run.premises:
            continue
        others = _flags(beliefs, [p for p in run.premises if p != belief_id])
        if not run.outputs or successor is None:
            commits = [o.commit for o in run.outputs] or [run.commit]
            receipts += [Receipt(run=run.run, point=SUPERSESSION, commit=commit,
                                 flags=(ended, *others), results=(), unlinked=(),
                                 disposition=HOLD) for commit in commits]
            continue
        receipts += [_receipt(state, run, SUPERSESSION, output.commit, others, (successor,),
                              True) for output in run.outputs]
    return receipts


def check_next(entries: list[dict], kind: str, body: dict) -> None:
    """Raise ``StaleContextError`` unless appending ``kind`` and ``body`` would replay cleanly.

    Call it before ``minexp.ledger.append``; this module writes nothing itself.
    """
    if kind not in KINDS:
        raise StaleContextError(f"{kind!r} is not a stale-context entry kind")
    replay(entries + [{"seq": len(entries) + 1, "kind": kind, "body": body}])
