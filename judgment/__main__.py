"""Advisory judgment on local, explicitly supplied facts."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .decision import judge
from .project import StopStatusError, brief, record


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def _invalid(value):
    raise ValueError(f"invalid JSON constant {value}")


def read_input(path: str) -> dict:
    data = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8-sig")
    return json.loads(data, object_pairs_hook=_unique, parse_constant=_invalid)


def render(result: dict) -> str:
    if "error" in result:
        if result.get("action") == "stop":
            status = ("The stop is recorded. Brief unavailable." if result.get("recorded")
                      else "Recording unconfirmed.")
            return f"Stop {result['scope']} immediately. {status} " + result["error"]
        return "Unable to advise — " + result["error"]
    if "recorded" in result:
        suffix = " (duplicate)" if result["duplicate"] else ""
        return "\n".join([f"Recorded {result['type']} for {result['scope']} at {result['seq']}{suffix}.",
                          *result["conflicts"]])
    lines = [
        f"## {result['scope']} — {result['action']} (advisory)",
        f"Goal — {result['goal']}", f"Step — {result['step']}",
        f"Methods — {', '.join(result['methods'])}",
        f"Revision — {result['revision']}", f"Question — {result['decision']}",
        f"Still owed — {', '.join(result['owed']) or 'none recorded'}",
        result["reason"], f"Next — {result['trigger']}",
    ]
    if result["remaining"] is not None:
        lines.append(f"Attempts remaining — {result['remaining']}")
    if result["deadline"]:
        lines.append(f"Deadline — {result['deadline']}")
    if result["stop_condition"]:
        lines.append(f"Stop condition — {result['stop_condition']}")
    if result["assessment"]:
        lines.append(f"Agent assessment — {result['assessment']}")
    if result["commitment_source"]:
        lines.append(f"Commitment — {result['commitment_source']}")
    if "instruction" in result:
        order = result["instruction"]
        lines += [f"Instruction {order['version']} — {order['direction']} from {order['source']}",
                  f"Ledger entry {result['seq']} · Last change {result['last_change_seq']}",
                  f"HEAD {result['head']} · {result['as_of']}",
                  f"Distinct observations — {len(result['observations'])} · Duplicate reports — {result['duplicates']}",
                  f"Pending — {', '.join(result['pending']) or 'none'}"]
        if not result["instruction_checked"]:
            lines.append("Snapshot only. Check the latest instruction before acting.")
        if result["attempts"]:
            attempt = result["attempts"][-1]
            lines.append(f"Last new attempt ID recorded — {attempt['id']} · {attempt['variant']} · "
                         f"{attempt['outcome']} at {attempt['ref']}")
        latest = result["latest_observation"]
        if latest:
            lines.append(f"Latest at HEAD — {latest['id']} from {latest['origin']} · "
                         f"{latest['outcome']} at {latest['observed_at']} · {latest['ref']}")
        if len(result["observations"]) > 1 or len(result["actions"]) > 1 or len(result["attempts"]) > 1:
            lines.append("Use --json for all observations, attempts and requests.")
        if result["actions"]:
            last = result["actions"][-1]
            effect = last["effect"]
            taken = f"taken at {last['taken']['ref']}" if last["taken"] else "action unconfirmed"
            observed = f"{effect['outcome']} at {effect['ref']}" if effect else "effect unconfirmed"
            state = (f"did not run per {last['not_taken']['ref']}" if last["not_taken"]
                     else f"{taken} · {observed}")
            lines.append(f"Last request — {last['id']} · {last['step']} · {state}")
    lines += ["Missing — " + gap for gap in result["missing"]]
    warnings = result["warnings"]
    if len(warnings) > 4:
        lines.append(f"{len(warnings)} cautions. First and last three shown. See --json for all.")
        warnings = warnings[:1] + warnings[-3:]
    lines += ["Caution — " + warning for warning in warnings]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m judgment", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, description in {
        "judge": "evaluate one snapshot without writing",
        "record": "append one event to the checked project ledger",
        "brief": "show saved facts and current checks without writing",
        "resume": "reconcile the latest instruction and persist any new stop",
    }.items():
        command = sub.add_parser(name, help=description)
        if name != "judge":
            command.add_argument("--repo", required=True, type=Path, help="target Git project")
        if name == "brief":
            command.add_argument("--scope", required=True)
        else:
            command.add_argument("--input", required=True, help="UTF-8 JSON file, or - for stdin")
        command.add_argument("--json", action="store_true", help="emit structured JSON")
    args = parser.parse_args(argv)
    data = None
    try:
        if args.command != "brief":
            data = read_input(args.input)
            if not isinstance(data, dict):
                raise ValueError("expected a JSON object")
        if args.command == "judge":
            result = judge(data)
        elif args.command == "record":
            result = record(args.repo, data)
        elif args.command == "brief":
            result = brief(args.repo, args.scope)
        else:
            result = brief(args.repo, data.get("scope"),
                           {k: v for k, v in data.items() if k != "scope"})
    except (ValueError, OSError) as exc:
        result = {"schema": 1, "advisory": True, "error": str(exc)}
        if isinstance(exc, StopStatusError):
            result.update(action="stop", scope=exc.scope, recorded=exc.recorded)
        elif isinstance(data, dict) and (
                (args.command == "resume" and data.get("direction") == "stop") or
                (args.command == "record" and data.get("type") == "stop"
                 and isinstance(data.get("instruction"), dict)
                 and data["instruction"].get("direction") == "stop") or
                (args.command == "judge" and data.get("stop") is True)):
            result.update(action="stop", scope=data.get("scope"), recorded=False)
    print(json.dumps(result, indent=2) if args.json else render(result))
    return 2 if "error" in result else 0


if __name__ == "__main__":
    # Python on Windows otherwise uses the local code page for redirected streams.
    sys.stdin.reconfigure(encoding="utf-8-sig")
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
