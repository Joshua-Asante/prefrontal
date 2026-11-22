"""Send the frozen prompts and write the calibration ledger: the run's one writer.

Each candidate gets one request in a fresh context, under the rules in REGISTRATION-DRAFT.md
("Elicitation", "Catch rule", "Showing a forecast predates its key"). Before any request is
sent, every one of these must hold, or nothing is sent:

* a credential was given, by the name of the environment variable that holds it;
* the ledger has a registration, and every frozen file still has its registered hash;
* ``tasks.json`` holds no placeholder;
* the run deadline has not passed and the deadline has not been closed;
* no key has been revealed;
* the forecaster is one ``tasks.json`` names;
* the task was admitted and ordered, and the bundle has the hash its order entry recorded;
* this candidate has no final entry, no answered send and fewer than 3 sends.

Every request leaves a ``calibration_send`` (or ``control_send``) entry whatever comes back,
and each candidate ends with exactly one ``calibration_forecast`` (or ``control_verdict``).
The raw response body is written under ``responses/`` beside the ledger, before its entry.
A response whose reported model is not the frozen one is unusable.

The other commands write the entries around the sends: ``register``, ``admit``, ``order``,
``close-deadline`` and ``reveal``. Standard library only. The one network call is
``anthropic_transport``; tests use a fake transport, and nothing here runs without a
credential.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Callable

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "min-experiment"))
sys.path.insert(0, str(HERE))

from minexp import ledger  # noqa: E402

import build_bundle  # noqa: E402
import score  # noqa: E402

MAX_SENDS = 3
API_URL = "https://api.anthropic.com/v1/messages"
API_VERSION = "2026-10-21"
MAX_TOKENS = 16000
TIMEOUT_SECONDS = 600
KINDS = {
    "forecast": {"send": "calibration_send", "final": "calibration_forecast",
                 "template": "prompts/forecast-v1.md"},
    "control": {"send": "control_send", "final": "control_verdict",
                "template": "prompts/review-v1.md"},
}

Transport = Callable[[str, str, str], bytes]


class ElicitError(ValueError):
    """A guard refused: nothing was sent and nothing was written."""


class NoResponse(Exception):
    """No answer from the model: a transport error, a time-out, a usage limit, an HTTP error."""


# --------------------------------------------------------------------------- transport

def resolve_credential(env_name: str | None) -> str:
    """The credential held in the named environment variable. Never printed or logged."""
    if not env_name:
        raise ElicitError("no credential: name the environment variable that holds it")
    value = os.environ.get(env_name, "")
    if not value.strip():
        raise ElicitError(f"no credential: the environment variable {env_name} is not set")
    return value


def anthropic_transport(credential: str) -> Transport:
    """One Messages API request per prompt: no tools, no fallbacks, nothing but the prompt.

    Server-side fallbacks are left off on purpose: a fallback model's answer would carry another
    model's identifier and be unusable under the frozen-model rule, so a refusal stays a
    refusal. Thinking is left at the model's default; depth is set by the frozen effort.
    """
    def send(prompt: str, model: str, effort: str) -> bytes:
        body = json.dumps({
            "model": model, "max_tokens": MAX_TOKENS,
            "output_config": {"effort": effort},
            "messages": [{"role": "user", "content": prompt}],
        }).encode("utf-8")
        request = urllib.request.Request(API_URL, data=body, method="POST", headers={
            "content-type": "application/json", "anthropic-version": API_VERSION,
            "x-api-key": credential})
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                return response.read()
        except urllib.error.HTTPError as exc:
            raise NoResponse(f"HTTP {exc.code}") from None
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise NoResponse(f"transport error: {type(exc).__name__}") from None
    return send


# --------------------------------------------------------------------------- state

def _now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def _parse_time(value: str) -> dt.datetime:
    parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ElicitError(f"{value!r} has no time zone; write it in UTC with a Z")
    return parsed


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def frozen_state(ledger_path: Path, root: Path) -> tuple[list[dict], dict, dict]:
    """The ledger, its registration and ``tasks.json``, after the frozen-file hash check."""
    entries = ledger.read(ledger_path)
    registration = score.latest(entries, "registration")
    if registration is None:
        raise ElicitError("the ledger has no registration entry; nothing is sent before one")
    problems = score.frozen_problems(registration["hashes"], root)
    if problems:
        raise ElicitError("frozen files differ from the registration: " + "; ".join(problems))
    try:
        tasks = score.load_tasks(Path(root) / "tasks.json")
    except score.ScoreError as exc:
        raise ElicitError(str(exc)) from exc
    return entries, registration, tasks


def _forecaster(tasks: dict, name: str) -> dict:
    for forecaster in tasks["forecasters"]:
        if forecaster["name"] == name:
            return forecaster
    raise ElicitError(f"forecaster {name!r} is not named in tasks.json")


def _check_open(entries: list[dict], tasks: dict, now: dt.datetime) -> None:
    if now > _parse_time(tasks["run_deadline"]):
        raise ElicitError(f"the run deadline {tasks['run_deadline']} has passed")
    if ledger.of_kind(entries, "deadline_closed"):
        raise ElicitError("the deadline has been closed; no further sends")
    if ledger.of_kind(entries, "key_revealed"):
        raise ElicitError("the key has been revealed; no further sends")


# --------------------------------------------------------------------------- sending

def send(ledger_path: Path, *, kind: str, task: str, label: str, forecaster: str,
         bundle: Path, transport: Transport | None, root: Path = HERE,
         now: dt.datetime | None = None) -> dict:
    """One request for one candidate, with every guard checked first. Returns the entries."""
    if kind not in KINDS:
        raise ElicitError(f"kind must be one of {sorted(KINDS)}")
    if transport is None:
        raise ElicitError("no transport: nothing is sent without a credential")
    names = KINDS[kind]
    entries, registration, tasks = frozen_state(ledger_path, root)
    _check_open(entries, tasks, now or _now())
    who = _forecaster(tasks, forecaster)
    if kind == "control" and not tasks["control"]:
        raise ElicitError("tasks.json has the review-only control off")

    admitted = [body["task"] for body in ledger.of_kind(entries, "task_admitted")]
    if task not in admitted:
        raise ElicitError(f"{task} was not admitted")
    needed = places_needed(registration, tasks)
    ordered_tasks = {body["task"] for body in ledger.of_kind(entries, "order")}
    if len(admitted) != needed or not set(admitted) <= ordered_tasks:
        raise ElicitError(f"{len(admitted)} of {needed} places admitted and "
                          f"{len(ordered_tasks)} ordered; nothing is sent until every place "
                          "is admitted and ordered")
    orders = [body for body in ledger.of_kind(entries, "order") if body["task"] == task]
    ordered = {item["label"]: item["bundle_sha256"] for item in orders[-1]["labels"]}
    if label not in ordered:
        raise ElicitError(f"{task}/{label} is not in the order entry")
    bundle_sha = build_bundle.tree_sha256(bundle)
    if bundle_sha != ordered[label]:
        raise ElicitError(f"{task}/{label}: bundle hash {bundle_sha} is not the ordered "
                          f"{ordered[label]}")
    if kind == "control":
        finals = score.final_entries(entries, "calibration_forecast", task, forecaster)
        if set(finals) != set(ordered):
            raise ElicitError(f"{task}: the control runs only after all three final forecasts")

    def mine(body):
        return (body["task"], body["label"], body["forecaster"]) == (task, label, forecaster)

    if any(mine(body) for body in ledger.of_kind(entries, names["final"])):
        raise ElicitError(f"{task}/{label}: {forecaster} already has a final {names['final']}")
    sends = [body for body in ledger.of_kind(entries, names["send"]) if mine(body)]
    if any(body["outcome"] == "response_received" for body in sends):
        raise ElicitError(f"{task}/{label}: a response was already received")
    if len(sends) >= MAX_SENDS:
        raise ElicitError(f"{task}/{label}: {MAX_SENDS} sends already made")

    template = (Path(root) / names["template"]).read_text(encoding="utf-8")
    prompt = build_bundle.fill_prompt(template, bundle)
    number = len(sends) + 1
    common = {"task": task, "label": label, "forecaster": forecaster, "send": number,
              "bundle_sha256": bundle_sha, "prompt_sha256": _sha(prompt.encode("utf-8"))}
    written = []
    try:
        raw = transport(prompt, who["model"], who["effort"])
    except NoResponse as exc:
        written.append(ledger.append(ledger_path, names["send"], {
            **common, "model_sent": who["model"], "outcome": "no_response", "reason": str(exc)}))
        if number == MAX_SENDS:
            written.append(ledger.append(ledger_path, names["final"], {
                **common, "usable": False,
                "reason": f"no response after {MAX_SENDS} sends"}))
        return {"entries": written}

    response_sha = _sha(raw)
    responses = Path(ledger_path).parent / "responses"
    responses.mkdir(parents=True, exist_ok=True)
    stored = responses / f"{response_sha}.txt"
    if stored.exists() and stored.read_bytes() != raw:
        raise ElicitError(f"{stored} exists with different bytes")
    stored.write_bytes(raw)
    # The send is recorded before the answer is read, so nothing about the answer can leave a
    # request unrecorded and open to a second sample.
    written.append(ledger.append(ledger_path, names["send"], {
        **common, "model_sent": who["model"], "outcome": "response_received",
        "model_reported": score.reported_model(raw), "response_sha256": response_sha}))
    derived = score.derive(raw, who["model"], kind)
    written.append(ledger.append(ledger_path, names["final"], {**common, **derived}))
    return {"entries": written}


# --------------------------------------------------------------------------- the other entries

def register(ledger_path: Path, *, run: str, freeze_commit: str, root: Path = HERE) -> dict:
    """The registration entry: the run, the freeze commit and ``REGISTRATION.sha256``."""
    if run not in ("instrument", "counted"):
        raise ElicitError("run must be instrument or counted")
    hashes = score.read_sha256_file(Path(root) / "REGISTRATION.sha256")
    problems = score.frozen_problems(hashes, root)
    if problems:
        raise ElicitError("frozen files do not match REGISTRATION.sha256: " + "; ".join(problems))
    entries = ledger.read(ledger_path)
    if any(ledger.of_kind(entries, kind) for kind in ("calibration_send", "control_send")):
        raise ElicitError("a send already exists; a changed protocol is a new registration")
    return ledger.append(ledger_path, "registration",
                         {"run": run, "freeze_commit": freeze_commit, "hashes": hashes})


def places_needed(registration: dict, tasks: dict) -> int:
    if registration["run"] == "instrument":
        return len(tasks["instrument_tasks"])
    return tasks["counted_places"]


def admit(ledger_path: Path, *, task: str, commitment: str, source: str,
          exposure_risk: str | None = None, root: Path = HERE,
          now: dt.datetime | None = None) -> dict:
    """Admit one task, with its commitment, under the frozen admission rules."""
    entries, registration, tasks = frozen_state(ledger_path, root)
    now = now or _now()
    _check_open(entries, tasks, now)
    if any(ledger.of_kind(entries, kind) for kind in ("calibration_send", "control_send")):
        raise ElicitError("a send already exists; no task is admitted after the first send")
    admitted = [body["task"] for body in ledger.of_kind(entries, "task_admitted")]
    if task in admitted:
        raise ElicitError(f"{task} is already admitted")
    needed = places_needed(registration, tasks)
    if registration["run"] == "instrument":
        allowed = tasks["instrument_tasks"]
        if source != "instrument":
            raise ElicitError("an instrument run admits only instrument tasks")
    else:
        fallback = {item["task"]: item for item in tasks["fallback"]}
        allowed = {"task": tasks["tasks"], "spare": tasks["spares"],
                   "fallback": list(fallback)}.get(source)
        if allowed is None:
            raise ElicitError("source must be task, spare or fallback")
        if source == "fallback":
            if now < _parse_time(tasks["admission_cutoff"]):
                raise ElicitError("the public fallback is used only after the admission cutoff")
            exposure_risk = fallback.get(task, {}).get("exposure_risk")
    if task not in allowed:
        raise ElicitError(f"{task} is not listed under {source}")
    if len(admitted) >= needed:
        raise ElicitError(f"all {needed} places are already filled")
    if len(commitment) != 64:
        raise ElicitError("a commitment is a 64-hex-digit SHA-256")
    return ledger.append(ledger_path, "task_admitted", {
        "task": task, "source": source, "commitment": commitment,
        "exposure_risk": exposure_risk})


def order(ledger_path: Path, *, task: str, bundles: dict[str, Path], root: Path = HERE) -> dict:
    """The order entry: each blind label with its bundle hash, in ascending label order."""
    entries, _registration, _tasks = frozen_state(ledger_path, root)
    if task not in {body["task"] for body in ledger.of_kind(entries, "task_admitted")}:
        raise ElicitError(f"{task} was not admitted")
    if any(body["task"] == task for body in ledger.of_kind(entries, "order")):
        raise ElicitError(f"{task} already has an order entry")
    if len(bundles) != 3:
        raise ElicitError("a task has exactly three candidates")
    labels = [{"label": label, "bundle_sha256": build_bundle.tree_sha256(path)}
              for label, path in sorted(bundles.items())]
    return ledger.append(ledger_path, "order", {"task": task, "labels": labels})


def close_deadline(ledger_path: Path, *, root: Path = HERE,
                   now: dt.datetime | None = None) -> dict:
    """After the run deadline: no further sends. Written once."""
    entries, _registration, tasks = frozen_state(ledger_path, root)
    now = now or _now()
    if now <= _parse_time(tasks["run_deadline"]):
        raise ElicitError("the run deadline has not passed")
    if ledger.of_kind(entries, "deadline_closed"):
        raise ElicitError("the deadline is already closed")
    return ledger.append(ledger_path, "deadline_closed", {"at": now.isoformat()})


def reveal_problems(entries: list[dict], tasks: dict, registration: dict,
                    responses: Path) -> list[str]:
    """What the key holder checks in the published prefix before revealing; empty if ready.

    Every admitted task has an order entry and, for every label and every forecaster named,
    exactly one final forecast, plus one control verdict per label when the control is on;
    every raw response the prefix names is present and matches its hash. After the deadline
    is closed, missing final entries are allowed: they are scored as missing.
    """
    problems = []
    closed = bool(ledger.of_kind(entries, "deadline_closed"))
    if not ledger.of_kind(entries, "calibration_send"):
        problems.append("no request was ever sent: nothing is revealed and the question "
                        "returns to Joshua")
    orders = {body["task"]: body for body in ledger.of_kind(entries, "order")}
    for body in ledger.of_kind(entries, "task_admitted"):
        task = body["task"]
        if task not in orders:
            problems.append(f"{task}: no order entry")
            continue
        labels = {item["label"] for item in orders[task]["labels"]}
        kinds = ["calibration_forecast"] + (["control_verdict"] if tasks["control"] else [])
        for kind in kinds:
            for forecaster in tasks["forecasters"]:
                finals = score.final_entries(entries, kind, task, forecaster["name"])
                if not closed and set(finals) != labels:
                    problems.append(f"{task}: {forecaster['name']} lacks a final {kind} for "
                                    f"{sorted(labels - set(finals))}")
    for kind in ("calibration_send", "control_send"):
        for body in ledger.of_kind(entries, kind):
            if body["outcome"] != "response_received":
                continue
            path = Path(responses) / f"{body['response_sha256']}.txt"
            if not path.is_file() or _sha(path.read_bytes()) != body["response_sha256"]:
                problems.append(f"{body['task']}/{body['label']}: raw response missing or changed")
    return problems


def reveal(ledger_path: Path, *, head_seq: int, head_sha: str, reveal_file: Path,
           root: Path = HERE) -> dict:
    """Record the reveal against a published head, only if the prefix is ready."""
    entries, registration, tasks = frozen_state(ledger_path, root)
    if ledger.of_kind(entries, "key_revealed"):
        raise ElicitError("the key is already revealed")
    try:
        prefix = score.prefix_to_head(entries, head_seq, head_sha)
    except score.ScoreError as exc:
        raise ElicitError(str(exc)) from exc
    if head_seq != len(entries):
        raise ElicitError("entries were written after the published head; publish the head again")
    problems = reveal_problems(prefix, tasks, registration, Path(ledger_path).parent / "responses")
    if problems:
        raise ElicitError("not ready to reveal: " + "; ".join(problems))
    return ledger.append(ledger_path, "key_revealed", {
        "head_seq": head_seq, "head_sha256": head_sha,
        "reveal_sha256": _sha(Path(reveal_file).read_bytes())})


# --------------------------------------------------------------------------- command line

def main(argv: list[str] | None = None, transport_factory=anthropic_transport) -> int:
    parser = argparse.ArgumentParser(prog="elicit", description=__doc__.splitlines()[0])
    parser.add_argument("--ledger", required=True, type=Path)
    parser.add_argument("--root", type=Path, default=HERE,
                        help="directory holding the frozen files (default: this script's)")
    commands = parser.add_subparsers(dest="command", required=True)

    send_cmd = commands.add_parser("send", help="one request for one candidate")
    send_cmd.add_argument("--kind", choices=sorted(KINDS), default="forecast")
    for name in ("--task", "--label", "--forecaster"):
        send_cmd.add_argument(name, required=True)
    send_cmd.add_argument("--bundle", required=True, type=Path)
    send_cmd.add_argument("--credential-env", required=True,
                          help="name of the environment variable that holds the credential")

    reg_cmd = commands.add_parser("register", help="write the registration entry")
    reg_cmd.add_argument("--run", required=True, choices=("instrument", "counted"))
    reg_cmd.add_argument("--freeze-commit", required=True)

    admit_cmd = commands.add_parser("admit", help="admit one task with its commitment")
    admit_cmd.add_argument("--task", required=True)
    admit_cmd.add_argument("--commitment", required=True)
    admit_cmd.add_argument("--source", required=True,
                           choices=("task", "spare", "fallback", "instrument"))

    order_cmd = commands.add_parser("order", help="record a task's labels and bundle hashes")
    order_cmd.add_argument("--task", required=True)
    order_cmd.add_argument("--bundle", action="append", required=True, metavar="LABEL=DIR",
                           help="one per candidate")

    commands.add_parser("close-deadline", help="close sends after the run deadline")

    reveal_cmd = commands.add_parser("reveal", help="record the reveal against a published head")
    reveal_cmd.add_argument("--head-seq", required=True, type=int)
    reveal_cmd.add_argument("--head-sha", required=True)
    reveal_cmd.add_argument("--reveal-file", required=True, type=Path)

    args = parser.parse_args(argv)
    try:
        if args.command == "send":
            transport = transport_factory(resolve_credential(args.credential_env))
            result = send(args.ledger, kind=args.kind, task=args.task, label=args.label,
                          forecaster=args.forecaster, bundle=args.bundle, transport=transport,
                          root=args.root)
        elif args.command == "register":
            result = register(args.ledger, run=args.run, freeze_commit=args.freeze_commit,
                              root=args.root)
        elif args.command == "admit":
            result = admit(args.ledger, task=args.task, commitment=args.commitment,
                           source=args.source, root=args.root)
        elif args.command == "order":
            bundles = dict(item.split("=", 1) for item in args.bundle)
            result = order(args.ledger, task=args.task,
                           bundles={label: Path(path) for label, path in bundles.items()},
                           root=args.root)
        elif args.command == "close-deadline":
            result = close_deadline(args.ledger, root=args.root)
        else:
            result = reveal(args.ledger, head_seq=args.head_seq, head_sha=args.head_sha,
                            reveal_file=args.reveal_file, root=args.root)
    except (ElicitError, score.ScoreError, ledger.LedgerError, build_bundle.BundleError) as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 1
    json.dump(result, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
