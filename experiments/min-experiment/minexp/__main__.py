"""Command line for the minimum experiment: ``python -m minexp <command>``.

Run it with ``experiments/min-experiment`` on ``PYTHONPATH``. Each command is a thin wrapper
over ``minexp.experiment`` and prints JSON.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import beliefs, experiment

TRANSCRIPT_FORMATS = ("json", "stream-jsonl")


class TranscriptError(ValueError):
    """A transcript file could not be read whole."""


def load_transcript(path: Path, transcript_format: str = "json"):
    """The transcript events in ``path``.

    ``json`` is one JSON document: the cloud session event listing, or the object wrapping it.
    ``stream-jsonl`` is the CLI's ``--output-format stream-json`` output: one JSON object per
    line (T4, plan L). Blank lines are skipped. Any other line that is not a JSON object is an
    error that names the line, so a damaged transcript stops the submission rather than losing
    events before the audit reads them.
    """
    text = path.read_text(encoding="utf-8")
    if transcript_format == "json":
        return json.loads(text)
    if transcript_format != "stream-jsonl":
        raise TranscriptError(f"unknown transcript format {transcript_format!r}")
    events = []
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError as exc:
            raise TranscriptError(f"{path}: line {number} is not JSON: {exc}") from exc
        if not isinstance(event, dict):
            raise TranscriptError(f"{path}: line {number} is not a JSON object")
        events.append(event)
    return events


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="minexp", description=__doc__.splitlines()[0])
    parser.add_argument("--ledger", required=True, type=Path)
    commands = parser.add_subparsers(dest="command", required=True)

    prepare = commands.add_parser("prepare", help="build and record a task's brief")
    prepare.add_argument("--task", required=True)
    prepare.add_argument("--pack-task", required=True, type=Path)

    submit = commands.add_parser("submit", help="run one attempt through every step")
    submit.add_argument("--task", required=True)
    submit.add_argument("--attempt", required=True, type=int)
    submit.add_argument("--candidate", required=True, type=Path)
    submit.add_argument("--task-tree", required=True, type=Path)
    submit.add_argument("--pack-task", required=True, type=Path)
    submit.add_argument("--work", required=True, type=Path)
    submit.add_argument("--transcript", required=True, type=Path,
                        help="file of the worker session's transcript events")
    submit.add_argument("--transcript-format", choices=TRANSCRIPT_FORMATS, default="json",
                        help="json: one JSON document (the cloud event listing); stream-jsonl: "
                             "the CLI's stream-json output, one event per line")
    submit.add_argument("--transcript-complete", action="store_true",
                        help="state that every page of the transcript is in the file")
    submit.add_argument("--sandbox-root", required=True,
                        help="path of the worker's repository on the worker's machine")
    submit.add_argument("--snapshot-git-tree")
    submit.add_argument("--cost-usd", type=float)
    submit.add_argument("--output-tokens", type=int)

    commands.add_parser("consolidate", help="propose candidate beliefs")

    promote = commands.add_parser("promote", help="record the operator's promotion of a belief")
    promote.add_argument("--belief", required=True)
    promote.add_argument("--simulated", action="store_true",
                         help="mark the promotion as simulated, not Joshua's own")

    seeded = commands.add_parser("seeded-forecast", help="record one blind forecast")
    for name in ("--task", "--candidate", "--forecaster"):
        seeded.add_argument(name, required=True)
    seeded.add_argument("--p-registered", required=True, type=float)
    seeded.add_argument("--p-followups", required=True, type=float)

    key = commands.add_parser("seeded-key", help="unblind one task after its forecasts")
    key.add_argument("--task", required=True)
    key.add_argument("--key-file", required=True, type=Path,
                     help="JSON: blind label -> {receipt_outcome, followup_outcome}")

    ruling = commands.add_parser("audit-ruling",
                                 help="record the operator's ruling on an audit needing review")
    ruling.add_argument("--episode", required=True)
    ruling.add_argument("--verdict", required=True, choices=("clean", "contaminated"))
    ruling.add_argument("--words", required=True, help="the operator's own words")

    commands.add_parser("report", help="counts and scores from the ledger")

    args = parser.parse_args(argv)
    if args.command == "prepare":
        result = experiment.prepare(args.ledger, task=args.task, pack_task=args.pack_task)
    elif args.command == "submit":
        usage = {"cost_usd": args.cost_usd, "output_tokens": args.output_tokens}
        result = experiment.submit(
            args.ledger, task=args.task, attempt=args.attempt, candidate=args.candidate,
            task_tree=args.task_tree, pack_task=args.pack_task, work=args.work,
            transcript_events=load_transcript(args.transcript, args.transcript_format),
            transcript_complete=args.transcript_complete, sandbox_root=args.sandbox_root,
            usage=usage,
            snapshot_git_tree=args.snapshot_git_tree)
    elif args.command == "consolidate":
        result = experiment.consolidate(args.ledger)
    elif args.command == "promote":
        beliefs.promote(args.ledger, args.belief, by="operator", simulated=args.simulated)
        result = {"promoted": args.belief, "simulated": args.simulated}
    elif args.command == "seeded-forecast":
        experiment.record_seeded_forecast(args.ledger, task=args.task, candidate=args.candidate,
                                          forecaster=args.forecaster,
                                          p_registered_pass=args.p_registered,
                                          p_followups_pass=args.p_followups)
        result = {"recorded": True}
    elif args.command == "seeded-key":
        experiment.record_seeded_key(args.ledger, task=args.task,
                                     key=json.loads(args.key_file.read_text(encoding="utf-8")))
        result = {"recorded": True}
    elif args.command == "audit-ruling":
        result = experiment.record_audit_ruling(args.ledger, episode=args.episode,
                                                verdict=args.verdict, words=args.words)
    else:
        result = experiment.report(args.ledger)
    json.dump(result, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
