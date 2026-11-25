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
The request is streamed, and the raw bytes of the stream are the record: they are written
under ``responses/`` beside the ledger, before their entry, and replayed by ``score.py``. A
stream cut off before any answer text is a send with no answer, and may be repeated within the
send limit; one cut off after answer text arrived is an answer, and it is unusable. A response
whose reported model is not the frozen one is unusable.

The other commands write the entries around the sends: ``register``, ``admit``, ``refuse``,
``close-admission``, ``order``, ``close-deadline`` and ``reveal``. Each run has its own ledger
(``RUN_LEDGERS``). ``transport-check`` and ``count-tokens`` send a request and write nothing.
Standard library only. The network calls are ``anthropic_transport`` and ``count_tokens``;
tests use fakes, and nothing here runs without a credential. There are no automatic retries:
every attempt is a recorded send.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import http.client
import json
import os
import sys
import time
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
COUNT_URL = "https://api.anthropic.com/v1/messages/count_tokens"
API_VERSION = "2026-10-21"
# Thinking counts toward max_tokens, and a truncated answer is unusable (FREEZE-PACKAGE P1).
MAX_TOKENS = 32000
IDLE_TIMEOUT_SECONDS = 300     # the longest wait for the next bytes of a stream
TOTAL_DEADLINE_SECONDS = 1800  # the longest a whole stream may take
ERROR_BODY_LIMIT = 2000        # characters of an HTTP error body kept in the reason
CHECK_PROMPT = "Reply with the single word: ok"
# Each run writes its own ledger, relative to the frozen root (FREEZE-PACKAGE P2), so the
# instrument run's sends never block the counted run's registration.
RUN_LEDGERS = {"instrument": Path("run/instrument/ledger.jsonl"),
               "counted": Path("run/counted/ledger.jsonl")}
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
    """No complete answer: a transport error, a time-out, a usage limit, an HTTP error.

    ``partial`` holds any bytes of the stream that arrived before the failure; ``send`` decides
    from them whether an answer had begun.
    """

    def __init__(self, reason: str, partial: bytes = b""):
        super().__init__(reason)
        self.partial = partial


# --------------------------------------------------------------------------- transport

def resolve_credential(env_name: str | None) -> str:
    """The credential held in the named environment variable. Never printed or logged."""
    if not env_name:
        raise ElicitError("no credential: name the environment variable that holds it")
    value = os.environ.get(env_name, "")
    if not value.strip():
        raise ElicitError(f"no credential: the environment variable {env_name} is not set")
    return value


def _headers(credential: str) -> dict:
    return {"content-type": "application/json", "anthropic-version": API_VERSION,
            "x-api-key": credential}


def _http_error(exc: urllib.error.HTTPError) -> str:
    """``HTTP <code>``, the request id and the start of the error body; never the credential."""
    try:
        detail = exc.read().decode("utf-8", "replace")[:ERROR_BODY_LIMIT]
    except Exception:  # the body is evidence, not a requirement: a failed read leaves it out
        detail = "(error body unreadable)"
    request_id = exc.headers.get("request-id") if exc.headers else None
    return f"HTTP {exc.code} (request-id {request_id}): {detail}"


def anthropic_transport(credential: str, opener=urllib.request.urlopen,
                        clock=time.monotonic) -> Transport:
    """One streamed Messages API request per prompt: no tools, no fallbacks, only the prompt.

    Server-side fallbacks are left off on purpose: a fallback model's answer would carry another
    model's identifier and be unusable under the frozen-model rule, so a refusal stays a
    refusal. Thinking is left at the model's default; depth is set by the frozen effort. The
    stream is read whole and its raw bytes returned unchanged. A wait of more than
    ``IDLE_TIMEOUT_SECONDS`` for the next bytes, or a stream longer than
    ``TOTAL_DEADLINE_SECONDS``, is ``NoResponse`` carrying the bytes that did arrive.
    """
    def send(prompt: str, model: str, effort: str) -> bytes:
        body = json.dumps({
            "model": model, "max_tokens": MAX_TOKENS, "stream": True,
            "output_config": {"effort": effort},
            "messages": [{"role": "user", "content": prompt}],
        }).encode("utf-8")
        request = urllib.request.Request(API_URL, data=body, method="POST",
                                         headers=_headers(credential))
        started, chunks = clock(), []
        try:
            with opener(request, timeout=IDLE_TIMEOUT_SECONDS) as response:
                while True:
                    if clock() - started > TOTAL_DEADLINE_SECONDS:
                        raise NoResponse(
                            f"the stream took longer than {TOTAL_DEADLINE_SECONDS} s",
                            b"".join(chunks))
                    chunk = response.read1(65536)
                    if not chunk:
                        return b"".join(chunks)
                    chunks.append(chunk)
        except urllib.error.HTTPError as exc:
            raise NoResponse(_http_error(exc)) from None
        except (urllib.error.URLError, http.client.HTTPException, TimeoutError,
                OSError) as exc:
            # http.client.HTTPException covers IncompleteRead, raised when a chunked stream
            # stops without its last chunk: the bytes that did arrive decide the outcome.
            raise NoResponse(f"transport error: {type(exc).__name__}",
                             b"".join(chunks)) from None
    return send


def count_tokens(credential: str, prompt: str, model: str,
                 opener=urllib.request.urlopen) -> int:
    """The input tokens a prompt costs, from the token-counting endpoint. Nothing is generated."""
    body = json.dumps({"model": model,
                       "messages": [{"role": "user", "content": prompt}]}).encode("utf-8")
    request = urllib.request.Request(COUNT_URL, data=body, method="POST",
                                     headers=_headers(credential))
    try:
        with opener(request, timeout=IDLE_TIMEOUT_SECONDS) as response:
            answer = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise ElicitError(_http_error(exc)) from None
    except (urllib.error.URLError, http.client.HTTPException, TimeoutError, OSError,
            ValueError) as exc:
        raise ElicitError(f"token count failed: {type(exc).__name__}") from None
    if not isinstance(answer, dict) or not isinstance(answer.get("input_tokens"), int):
        raise ElicitError("the token-count answer has no input_tokens")
    return answer["input_tokens"]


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
    problems = score.dependency_problems(registration)
    if problems:
        raise ElicitError("dependencies differ from the registration: " + "; ".join(problems))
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
    responses = Path(ledger_path).parent / "responses"
    failure = None
    try:
        raw = transport(prompt, who["model"], who["effort"])
    except NoResponse as exc:
        failure, raw = str(exc), exc.partial
    except Exception as exc:
        # A failure the transport does not classify is still a request that may have been
        # answered. It is recorded as a send, so it counts toward the send limit, and then
        # raised, so the fault is seen and not hidden. Its bytes, if any, were lost.
        written.append(ledger.append(ledger_path, names["send"], {
            **common, "model_sent": who["model"], "outcome": "no_response",
            "reason": f"unclassified transport failure: {type(exc).__name__}"}))
        raise
    try:
        status = score.stream_status(raw) if raw else None
    except Exception:
        # Reading the bytes failed in a way the parser does not classify. They are an answer
        # of some kind, so they are stored and the send is recorded as answered (no second
        # sample can follow), and then the fault is raised, not hidden. No final is written.
        written.append(ledger.append(ledger_path, names["send"], {
            **common, "model_sent": who["model"], "outcome": "response_received",
            "model_reported": None, "response_sha256": _store(responses, raw),
            "reason": "the response could not be classified"}))
        raise
    if not raw or status == "interrupted_before_answer":
        # No answer began, so the send had no answer and may be repeated. Any bytes that did
        # arrive are kept as evidence that no answer text was among them.
        entry = {**common, "model_sent": who["model"], "outcome": "no_response",
                 "reason": failure or "the stream ended before any answer text"}
        if raw:
            entry["partial_sha256"] = _store(responses, raw)
        written.append(ledger.append(ledger_path, names["send"], entry))
        if number == MAX_SENDS:
            written.append(ledger.append(ledger_path, names["final"], {
                **common, "usable": False,
                "reason": f"no response after {MAX_SENDS} sends"}))
        return {"entries": written}

    response_sha = _store(responses, raw)
    # The send is recorded before the answer is read, so nothing about the answer can leave a
    # request unrecorded and open to a second sample. An answer cut off mid-stream is still an
    # answer: it is recorded here and judged unusable by the parser.
    written.append(ledger.append(ledger_path, names["send"], {
        **common, "model_sent": who["model"], "outcome": "response_received",
        "model_reported": score.reported_model(raw), "response_sha256": response_sha}))
    derived = score.derive(raw, who["model"], kind)
    written.append(ledger.append(ledger_path, names["final"], {**common, **derived}))
    return {"entries": written}


def _store(responses: Path, raw: bytes) -> str:
    """Write raw bytes under their SHA-256 and return it; refuse to overwrite other bytes."""
    digest = _sha(raw)
    responses.mkdir(parents=True, exist_ok=True)
    stored = responses / f"{digest}.txt"
    if stored.exists() and stored.read_bytes() != raw:
        raise ElicitError(f"{stored} exists with different bytes")
    stored.write_bytes(raw)
    return digest


# --------------------------------------------------------------------------- the other entries

def register(ledger_path: Path, *, run: str, freeze_commit: str, root: Path = HERE) -> dict:
    """The registration entry: the run, the freeze commit, ``REGISTRATION.sha256`` and the
    hashes of the code outside this directory that the run depends on.

    Each run writes only its own ledger, at ``RUN_LEDGERS[run]`` under the frozen root.
    """
    if run not in RUN_LEDGERS:
        raise ElicitError("run must be instrument or counted")
    if Path(ledger_path).resolve() != (Path(root) / RUN_LEDGERS[run]).resolve():
        raise ElicitError(f"the {run} run's ledger is {RUN_LEDGERS[run].as_posix()} under the "
                          "frozen root")
    if len(freeze_commit) != 40 or any(c not in "0123456789abcdef" for c in freeze_commit):
        raise ElicitError("the freeze commit is a full 40-hex-digit commit id")
    hashes = score.read_sha256_file(Path(root) / "REGISTRATION.sha256")
    problems = score.frozen_problems(hashes, root)
    if problems:
        raise ElicitError("frozen files do not match REGISTRATION.sha256: " + "; ".join(problems))
    entries = ledger.read(ledger_path)
    if any(ledger.of_kind(entries, kind) for kind in ("calibration_send", "control_send")):
        raise ElicitError("a send already exists; a changed protocol is a new registration")
    return ledger.append(ledger_path, "registration",
                         {"run": run, "freeze_commit": freeze_commit, "hashes": hashes,
                          "dependencies": score.dependency_hashes()})


def places_needed(registration: dict, tasks: dict) -> int:
    if registration["run"] == "instrument":
        return len(tasks["instrument_tasks"])
    return tasks["counted_places"]


def _admission_state(entries: list[dict]) -> tuple[list[str], list[str]]:
    """The tasks admitted and the tasks refused admission, in ledger order."""
    admitted = [body["task"] for body in ledger.of_kind(entries, "task_admitted")]
    refused = [body["task"] for body in ledger.of_kind(entries, "admission_refused")]
    return admitted, refused


def _listed(registration: dict, tasks: dict, source: str) -> list[str]:
    """The tasks a source lists, in their frozen order."""
    if registration["run"] == "instrument":
        if source != "instrument":
            raise ElicitError("an instrument run admits only instrument tasks")
        return list(tasks["instrument_tasks"])
    listed = {"task": tasks["tasks"], "spare": tasks["spares"],
              "fallback": [item["task"] for item in tasks["fallback"]]}.get(source)
    if listed is None:
        raise ElicitError("source must be task, spare or fallback")
    return list(listed)


def _check_before_sends(entries: list[dict], what: str) -> None:
    if any(ledger.of_kind(entries, kind) for kind in ("calibration_send", "control_send")):
        raise ElicitError(f"a send already exists; no task is {what} after the first send")


def admit(ledger_path: Path, *, task: str, commitment: str, source: str,
          exposure_risk: str | None = None, root: Path = HERE,
          now: dt.datetime | None = None) -> dict:
    """Admit one task, with its commitment, under the frozen admission rules.

    In the counted run (FREEZE-PACKAGE P5): listed tasks and spares only up to the admission
    cutoff, and fallbacks only after it, once ``close-admission`` has recorded the vacancies. A
    spare takes only a place that a refused task left, and spares and fallbacks are taken in
    their frozen order: each earlier one must already be admitted or refused.
    """
    entries, registration, tasks = frozen_state(ledger_path, root)
    now = now or _now()
    _check_open(entries, tasks, now)
    _check_before_sends(entries, "admitted")
    admitted, refused = _admission_state(entries)
    if task in admitted:
        raise ElicitError(f"{task} is already admitted")
    if task in refused:
        raise ElicitError(f"{task} was refused admission; a refusal is final")
    listed = _listed(registration, tasks, source)
    if task not in listed:
        raise ElicitError(f"{task} is not listed under {source}")
    needed = places_needed(registration, tasks)
    if len(admitted) >= needed:
        raise ElicitError(f"all {needed} places are already filled")
    if registration["run"] == "counted":
        after_cutoff = now > _parse_time(tasks["admission_cutoff"])
        if source in ("task", "spare") and after_cutoff:
            raise ElicitError("after the admission cutoff, only the fallback order admits")
        if source in ("spare", "fallback"):
            earlier = listed[:listed.index(task)]
            waiting = [item for item in earlier if item not in admitted and item not in refused]
            if waiting:
                raise ElicitError(f"{source} order: {waiting} must be admitted or refused first")
        if source == "spare":
            vacated = sum(1 for item in tasks["tasks"] if item in refused)
            taken = sum(1 for item in tasks["spares"] if item in admitted)
            if vacated <= taken:
                raise ElicitError("a spare takes only a place that a refused task left")
        if source == "fallback":
            if not after_cutoff:
                raise ElicitError("the public fallback is used only after the admission cutoff")
            if not ledger.of_kind(entries, "admission_closed"):
                raise ElicitError("record the vacancies with close-admission before a fallback")
            fallback = {item["task"]: item for item in tasks["fallback"]}
            exposure_risk = fallback[task]["exposure_risk"]
    if len(commitment) != 64:
        raise ElicitError("a commitment is a 64-hex-digit SHA-256")
    return ledger.append(ledger_path, "task_admitted", {
        "task": task, "source": source, "commitment": commitment,
        "exposure_risk": exposure_risk})


def refuse(ledger_path: Path, *, task: str, source: str, reason: str, root: Path = HERE,
           now: dt.datetime | None = None) -> dict:
    """Record that a listed task failed admission, and why. A refusal is final.

    The admission checks themselves (labels reproduced, request fits, parent rule) run outside
    this script; this entry is their auditable result, so the final places can be
    reconstructed from the ledger alone.
    """
    entries, registration, tasks = frozen_state(ledger_path, root)
    _check_open(entries, tasks, now or _now())
    _check_before_sends(entries, "refused")
    admitted, refused = _admission_state(entries)
    if task in admitted or task in refused:
        raise ElicitError(f"{task} is already admitted or refused")
    if task not in _listed(registration, tasks, source):
        raise ElicitError(f"{task} is not listed under {source}")
    if not reason.strip():
        raise ElicitError("a refusal needs its reason")
    return ledger.append(ledger_path, "admission_refused",
                         {"task": task, "source": source, "reason": reason})


def close_admission(ledger_path: Path, *, root: Path = HERE,
                    now: dt.datetime | None = None) -> dict:
    """After the admission cutoff, record the places, the refusals and the vacancies. Once.

    Listed tasks and spares that were neither admitted nor refused by the cutoff can no longer
    be admitted; the vacancies are filled from the fallback order, in order.
    """
    entries, registration, tasks = frozen_state(ledger_path, root)
    now = now or _now()
    _check_open(entries, tasks, now)
    _check_before_sends(entries, "admitted")
    if registration["run"] != "counted":
        raise ElicitError("only the counted run has an admission cutoff")
    if now <= _parse_time(tasks["admission_cutoff"]):
        raise ElicitError("the admission cutoff has not passed")
    if ledger.of_kind(entries, "admission_closed"):
        raise ElicitError("admission is already closed")
    admitted, refused = _admission_state(entries)
    unresolved = [item for item in tasks["tasks"] + tasks["spares"]
                  if item not in admitted and item not in refused]
    return ledger.append(ledger_path, "admission_closed", {
        "at": now.isoformat(), "admitted": admitted, "refused": refused,
        "not_admitted_by_cutoff": unresolved,
        "vacancies": tasks["counted_places"] - len(admitted),
        "fallback_order": [item["task"] for item in tasks["fallback"]]})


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
            digest = body.get("response_sha256") or body.get("partial_sha256")
            if not digest:
                continue
            path = Path(responses) / f"{digest}.txt"
            if not path.is_file() or _sha(path.read_bytes()) != digest:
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

def transport_check(transport: Transport, *, model: str, effort: str) -> dict:
    """Send one fixed, non-seeded prompt and report what came back. Writes nothing.

    Run with the coordinator's own key before the freeze (FREEZE-PACKAGE P1): it shows the
    reported model, that the stream completes and replays, and the usage it reports.
    """
    try:
        raw = transport(CHECK_PROMPT, model, effort)
    except NoResponse as exc:
        return {"outcome": "no_response", "reason": str(exc), "partial_bytes": len(exc.partial)}
    status = score.stream_status(raw)
    try:
        response = score.read_response(raw)
    except score.Unparseable as exc:
        return {"outcome": "unparseable", "reason": str(exc), "stream_status": status,
                "model_reported": score.reported_model(raw), "bytes": len(raw)}
    return {"outcome": "response_received", "stream_status": status, "bytes": len(raw),
            "streamed": score.is_stream(raw), "model_sent": model,
            "model_reported": response["model"], "stop_reason": response["stop_reason"],
            "text": response["text"][:200], "usage": response["usage"]}


def main(argv: list[str] | None = None, transport_factory=anthropic_transport,
         token_counter=count_tokens) -> int:
    parser = argparse.ArgumentParser(prog="elicit", description=__doc__.splitlines()[0])
    parser.add_argument("--ledger", type=Path,
                        help="the run's ledger (RUN_LEDGERS); every command but "
                             "transport-check and count-tokens needs it")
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

    refuse_cmd = commands.add_parser("refuse", help="record that a task failed admission")
    refuse_cmd.add_argument("--task", required=True)
    refuse_cmd.add_argument("--source", required=True,
                            choices=("task", "spare", "fallback", "instrument"))
    refuse_cmd.add_argument("--reason", required=True)

    commands.add_parser("close-admission",
                        help="after the admission cutoff, record places and vacancies")

    check_cmd = commands.add_parser("transport-check",
                                    help="one non-seeded request; prints, writes nothing")
    check_cmd.add_argument("--model", required=True)
    check_cmd.add_argument("--effort", required=True)
    check_cmd.add_argument("--credential-env", required=True)

    count_cmd = commands.add_parser("count-tokens",
                                    help="input tokens of one filled prompt; writes nothing")
    count_cmd.add_argument("--bundle", required=True, type=Path)
    count_cmd.add_argument("--kind", choices=sorted(KINDS), default="forecast")
    count_cmd.add_argument("--model", required=True)
    count_cmd.add_argument("--credential-env", required=True)

    commands.add_parser("close-deadline", help="close sends after the run deadline")

    reveal_cmd = commands.add_parser("reveal", help="record the reveal against a published head")
    reveal_cmd.add_argument("--head-seq", required=True, type=int)
    reveal_cmd.add_argument("--head-sha", required=True)
    reveal_cmd.add_argument("--reveal-file", required=True, type=Path)

    args = parser.parse_args(argv)
    try:
        if args.ledger is None and args.command not in ("transport-check", "count-tokens"):
            raise ElicitError(f"{args.command} needs --ledger")
        if args.command == "transport-check":
            transport = transport_factory(resolve_credential(args.credential_env))
            result = transport_check(transport, model=args.model, effort=args.effort)
        elif args.command == "count-tokens":
            credential = resolve_credential(args.credential_env)
            template = (Path(args.root) / KINDS[args.kind]["template"]).read_text(encoding="utf-8")
            prompt = build_bundle.fill_prompt(template, args.bundle)
            result = {"input_tokens": token_counter(credential, prompt, args.model),
                      "bundle_sha256": build_bundle.tree_sha256(args.bundle)}
        elif args.command == "refuse":
            result = refuse(args.ledger, task=args.task, source=args.source, reason=args.reason,
                            root=args.root)
        elif args.command == "close-admission":
            result = close_admission(args.ledger, root=args.root)
        elif args.command == "send":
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
