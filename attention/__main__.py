"""``prefrontal``, or ``python -m attention``: the stale-context slice's command line.

Built by plan 10 (PRs C to E); installed as a command by plan 11 (PR 11C).

The ledger is ``<repo>/.prefrontal/ledger.jsonl`` with its ``.head`` anchor, one per target
repository (Joshua, 2026-12-18). Every write is checked first (``stale.check_next`` or
``model.check_next``) and only then appended; a refused write leaves the ledger as it was.
Committing the ledger is left to the caller, through a reviewed pull request.

Output is one JSON document on stdout. Exit status: 0 recorded, or the receipt says ``continue``
(for ``rerun``: the example passed); 1 refused, a receipt says ``hold``, or the example did not
pass; 2 a usage error, a commit or path git cannot resolve, or an example that could not be run.

Limits: ``--by operator`` is Worldview's accident guard, not authentication; the operator's
words are what settle that he said it. One writer at a time is assumed, as in the ledger.
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import os
import subprocess
import sys
from pathlib import Path

from attention import hooks, place, rerun, sessions, stale
from worldview import ledger, model

LEDGER = place.LEDGER


class UsageError(Exception):
    """A bad argument, or a commit or path git cannot resolve."""


def _git(repo: Path, *args: str) -> str:
    done = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if done.returncode != 0:
        raise UsageError(f"git {' '.join(args)}: {done.stderr.strip()}")
    return done.stdout.strip()


def _commit(repo: Path, rev: str) -> str:
    return _git(repo, "rev-parse", "--verify", "--end-of-options", f"{rev}^{{commit}}")


def _blob(repo: Path, rev: str, path: str) -> str:
    commit = _commit(repo, rev)
    if _git(repo, "cat-file", "-t", f"{commit}:{path}") != "blob":
        raise UsageError(f"{path} is not a file at {commit}")
    return _git(repo, "rev-parse", "--verify", f"{commit}:{path}")


def _write(path: Path, kind: str, body: dict) -> dict:
    entries = ledger.read(path)
    if kind in stale.KINDS:
        stale.check_next(entries, kind, body)
    else:
        model.check_next(entries, kind, body)
    return ledger.append(path, kind, body)


def _plain(value):
    return json.loads(json.dumps(value, default=dataclasses.asdict))


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="prefrontal", description=__doc__.split("\n")[0])
    parser.add_argument("--repo", default=".", help="the target repository (default: here)")
    sub = parser.add_subparsers(dest="command", required=True)

    propose = sub.add_parser("propose", help="record a candidate belief (a decision)")
    propose.add_argument("id")
    propose.add_argument("--scope", required=True)
    propose.add_argument("--claim", required=True)
    propose.add_argument("--reopening", required=True)
    propose.add_argument("--evidence", action="append", default=[])
    propose.add_argument("--by")

    promote = sub.add_parser("promote", help="make a candidate standing (operator)")
    promote.add_argument("id")
    promote.add_argument("--by", required=True)

    supersede = sub.add_parser("supersede", help="replace a standing belief (operator)")
    supersede.add_argument("id")
    supersede.add_argument("successor")
    supersede.add_argument("--by", required=True)

    link = sub.add_parser("link", help="link a frozen example (a test at a commit) to a belief")
    link.add_argument("id")
    link.add_argument("--premise", required=True)
    link.add_argument("--test-id", required=True, help="PATH::NAME, as pytest names it")
    link.add_argument("--commit", default="HEAD", help="where the test is frozen (default HEAD)")
    link.add_argument("--by", required=True)

    setup = sub.add_parser("setup", help="the prepare checkpoint: record a run's premises, "
                                              "also after no-premise")
    setup.add_argument("run")
    setup.add_argument("--premise", action="append", required=True)
    setup.add_argument("--commit", default="HEAD")
    setup.add_argument("--by", required=True)

    none = sub.add_parser("no-premise", help="record that a session's run relies on none of the "
                                             "decisions it was shown")
    none.add_argument("run")
    none.add_argument("--reason", required=True)
    none.add_argument("--commit", default="HEAD")
    none.add_argument("--by", required=True)

    again = sub.add_parser("reassess", help="record that work resting on an ended decision was "
                                            "checked against what stands now, at a commit")
    again.add_argument("run")
    again.add_argument("--ended", required=True)
    again.add_argument("--reason", required=True)
    again.add_argument("--commit", default="HEAD")
    again.add_argument("--by", required=True)

    show = sub.add_parser("show", help="show a session the standing decisions and its run id")
    show.add_argument("--session", required=True)

    hook = sub.add_parser("hook", help="answer a Claude Code hook; reads its JSON on stdin")
    hook.add_argument("event", choices=hooks.EVENTS)

    sub.add_parser("init", help="print the Claude Code user settings that call the hooks; "
                                "changes nothing")

    for name, text in (("dispatch", "the dispatch checkpoint: record the commit handed on"),
                       ("accept", "record an accepted output of a run")):
        command = sub.add_parser(name, help=text)
        command.add_argument("run")
        command.add_argument("--commit", default="HEAD")
        command.add_argument("--by", required=True)

    check = sub.add_parser("check", help="a run's receipt at prepare or dispatch; writes nothing")
    check.add_argument("run")
    check.add_argument("point", choices=(stale.PREPARE, stale.DISPATCH))
    check.add_argument("--commit", help="dispatch only (default HEAD)")

    affected = sub.add_parser("affected", help="receipts for the runs that relied on a "
                                                "superseded belief; writes nothing")
    affected.add_argument("id")

    again = sub.add_parser("rerun", help="run a frozen example on an exact commit and record "
                                         "the outcome")
    again.add_argument("example")
    again.add_argument("--commit", default="HEAD")
    again.add_argument("--timeout", type=float, default=600, help="seconds (default 600)")
    again.add_argument("--python", help="the interpreter to run pytest with (default: the one "
                                        "running this command)")

    ruling = sub.add_parser("rule-hold", help="record the operator's ruling on a hold; it "
                                              "releases nothing")
    ruling.add_argument("--attempt", required=True, help="what was held, as text")
    ruling.add_argument("--gate", required=True, help="the gate that held it")
    ruling.add_argument("--rule", required=True, help="the rule that fired")
    ruling.add_argument("--verdict", required=True, choices=stale.VERDICTS)
    ruling.add_argument("--words", required=True, help="his words")
    ruling.add_argument("--by", required=True)

    sub.add_parser("runs", help="every recorded run; writes nothing")
    sub.add_parser("hold-rulings", help="every ruling on a hold; writes nothing")
    return parser


def _execute(args: argparse.Namespace) -> tuple[int, object]:
    if args.command == "init":
        return 0, hooks.settings()
    repo = place.repository(Path(args.repo))
    path = repo / LEDGER
    command = args.command
    if command == "show":
        shown = sessions.show(repo, args.session)
        return 0, {**dataclasses.asdict(shown), "briefing": sessions.briefing(repo, shown)}
    if command == "runs":
        return 0, stale.runs(ledger.read(path))
    if command == "hold-rulings":
        return 0, stale.hold_rulings(ledger.read(path))
    if command == "check":
        if args.point == stale.PREPARE and args.commit is not None:
            raise UsageError("prepare uses the setup commit; give no --commit")
        commit = None if args.point == stale.PREPARE else _commit(repo, args.commit or "HEAD")
        receipt = stale.checkpoint(ledger.read(path), args.run, args.point, commit)
        return (1 if receipt.disposition == stale.HOLD else 0), receipt
    if command == "rerun":
        entry = rerun.rerun(repo, args.example, _commit(repo, args.commit),
                            timeout=args.timeout, python=args.python)
        outcome = entry["body"]["outcome"]
        return (0 if outcome == stale.PASSED else 1), {
            "recorded": True, "seq": entry["seq"], "kind": entry["kind"], **entry["body"]}
    if command == "affected":
        receipts = stale.after_supersession(ledger.read(path), args.id)
        return (1 if any(r.disposition == stale.HOLD for r in receipts) else 0), receipts

    if command == "propose":
        kind, body = model.PROPOSED, {"id": args.id, "scope": args.scope, "claim": args.claim,
                                      "evidence": args.evidence, "reopening": args.reopening}
        if args.by is not None:
            body["by"] = args.by
    elif command == "promote":
        kind, body = model.PROMOTED, {"id": args.id, "by": args.by, "simulated": False}
    elif command == "supersede":
        kind, body = model.SUPERSEDED, {"id": args.id, "successor": args.successor,
                                        "by": args.by, "simulated": False}
    elif command == "link":
        test_path = args.test_id.split("::", 1)[0]
        kind, body = stale.EXAMPLE_LINKED, {
            "id": args.id, "premise": args.premise, "path": test_path,
            "blob": _blob(repo, args.commit, test_path), "test_id": args.test_id,
            "by": args.by}
    elif command == "rule-hold":
        kind, body = stale.HOLD_RULING, {"attempt": args.attempt, "gate": args.gate,
                                         "rule": args.rule, "verdict": args.verdict,
                                         "words": args.words, "by": args.by}
    elif command == "setup":
        kind, body = stale.RUN_SETUP, {"run": args.run, "premises": args.premise,
                                       "commit": _commit(repo, args.commit), "by": args.by}
        flags = stale.check_setup(ledger.read(path), args.premise)
        if flags:
            return 1, {"recorded": False, "flags": flags, **body}
    elif command == "reassess":
        kind, body = stale.REASSESSED, {"run": args.run, "ended": args.ended,
                                        "reason": args.reason,
                                        "commit": _commit(repo, args.commit), "by": args.by}
        beliefs = model.replay(ledger.read(path))
        successor = (stale.successor_of(beliefs, args.ended) if args.ended in beliefs else None)
        if successor is not None:
            body["successor"] = successor
    elif command == "no-premise":
        kind, body = stale.RUN_NO_PREMISE, {"run": args.run, "reason": args.reason,
                                            "commit": _commit(repo, args.commit), "by": args.by}
    else:
        kind = stale.RUN_DISPATCHED if command == "dispatch" else stale.OUTPUT_ACCEPTED
        body = {"run": args.run, "commit": _commit(repo, args.commit), "by": args.by}
    entry = _write(path, kind, body)
    return 0, {"recorded": True, "seq": entry["seq"], "kind": kind, **body}


def main(argv: list[str] | None = None) -> int:
    try:
        args = _parser().parse_args(argv)
    except SystemExit as exc:  # argparse prints its own usage message
        return 2 if exc.code else 0
    if args.command != "rerun":
        # Windows otherwise runs a ``git.exe`` in the current folder, the repository's, before the
        # installed one. ``rerun`` runs the repository's code by design, in its usual environment.
        os.environ["NoDefaultCurrentDirectoryInExePath"] = "1"
    if args.command == "hook":
        return hooks.main(args.event)
    try:
        code, result = _execute(args)
    except (UsageError, hooks.NotInstalled, place.PlaceError, rerun.RerunError) as exc:
        code, result = 2, {"recorded": False, "error": str(exc)}
    except (stale.StaleContextError, model.WorldviewError, ledger.LedgerError) as exc:
        code, result = 1, {"recorded": False, "error": str(exc)}
    sys.stdout.write(json.dumps(_plain(result), indent=2) + "\n")
    return code


if __name__ == "__main__":
    sys.exit(main())
