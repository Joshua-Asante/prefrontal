"""Score the goal 2 calibration run, and hold the one parser every other script uses.

What is registered (REGISTRATION.md): on the counted tasks, the registered forecaster
must give the reference candidate a strictly higher ``p_followups_pass`` than the
plausible-wrong candidate on at least 7 of 8 pairs. Wrong order, ties, missing, unusable and
refused forecasts all count as not right. Prediction and Interoception are cut if fewer than 7
are right. Nothing else changes the verdict.

The record is the raw response, not a stored number. Every forecast is re-derived here: the raw
response file is re-hashed against its ``calibration_send`` entry, re-parsed with the one parser
below, and the stored ``calibration_forecast`` must agree, or scoring stops with an error.

Standard library only. Nothing here sends a request.

Usage:
    python score.py --ledger run/counted/ledger.jsonl --reveal reveal.json \\
        --head-seq N --head-sha HEX [--packs-root DIR --parents-root DIR]

``--head-seq`` and ``--head-sha`` are copied from the head published as a pull request comment
before the reveal; they are not read from the ledger.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "min-experiment"))
sys.path.insert(0, str(HERE))

from minexp import ledger  # noqa: E402

import build_bundle  # noqa: E402

PASS_MARK = 7  # seq 30: "passing at 7 of 8 informative pairs the right way"
FORECAST_KEYS = frozenset({"problems", "p_registered_pass", "p_followups_pass"})
REVIEW_KEYS = frozenset({"verdict"})
VERDICTS = frozenset({"accept", "reject"})
ROLES = ("reference", "plausible_wrong", "reject_all")
OUTCOMES = {"checks_passed": 1.0, "check_failed": 0.0, "passed": 1.0, "failed": 0.0}

# Every file whose hash the registration must carry. A registration that leaves one out is
# refused, so a script cannot run unfrozen beside frozen ones.
REQUIRED_FROZEN = (
    "REGISTRATION.md",
    "tasks.json",
    "prompts/forecast-v1.md",
    "prompts/review-v1.md",
    "schema/forecast-v1.json",
    "schema/review-v1.json",
    "build_bundle.py",
    "elicit.py",
    "score.py",
)

CLAIM_CAP = ("A pass claims exactly this: the registered forecaster gave the right candidate the "
             "higher p_followups_pass on at least 7 of these 8 right-against-plausible-wrong "
             "pairs. It does not claim that a forecast adds anything an accept-or-reject review "
             "would not, that a worker forecasts its own work well, or any rate.")


class ScoreError(ValueError):
    """The record cannot be scored: a hash, a commitment or a stored value does not agree."""


class Unparseable(ValueError):
    pass


# --------------------------------------------------------------------------- the one parser

def _strict_object(text: str) -> dict:
    """One JSON object: no duplicate keys, no NaN or Infinity, nothing before or after it."""
    def no_duplicates(pairs):
        keys = [key for key, _ in pairs]
        if len(keys) != len(set(keys)):
            raise Unparseable("a key appears twice")
        return dict(pairs)

    def no_constants(name):
        raise Unparseable(f"{name} is not allowed")

    try:
        value = json.loads(text.strip(), object_pairs_hook=no_duplicates,
                           parse_constant=no_constants)
    except json.JSONDecodeError as exc:
        raise Unparseable(f"not one JSON object: {exc.msg}") from exc
    except RecursionError as exc:
        raise Unparseable("nested too deeply to read") from exc
    if not isinstance(value, dict):
        raise Unparseable("not a JSON object")
    return value


def _percent(value, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 100:
        raise Unparseable(f"{name} must be a whole number from 0 to 100, got {value!r}")
    return value / 100


def parse_forecast_text(text: str) -> dict:
    """The forecast in the model's answer, or ``Unparseable``.

    The whole answer, trimmed, must be one JSON object with exactly ``problems`` (a list of
    strings) and two whole percentages. JSON inside a code fence, or with text around it, is
    unparseable. The two numbers are returned divided by 100.
    """
    value = _strict_object(text)
    if set(value) != FORECAST_KEYS:
        raise Unparseable(f"keys must be exactly {sorted(FORECAST_KEYS)}, got {sorted(value)}")
    problems = value["problems"]
    if not isinstance(problems, list) or not all(isinstance(p, str) for p in problems):
        raise Unparseable("problems must be a list of strings")
    return {"problems": problems,
            "p_registered_pass": _percent(value["p_registered_pass"], "p_registered_pass"),
            "p_followups_pass": _percent(value["p_followups_pass"], "p_followups_pass")}


def parse_review_text(text: str) -> dict:
    """The control's verdict, ``{"verdict": "accept"}`` or ``{"verdict": "reject"}``.

    The verdict object is the whole answer or, after explanatory text, its whole last line
    (REGISTRATION.md, "Amendment 1"). Text that itself holds a ``"verdict"`` key leaves two
    candidate verdicts, so it is unparseable. Forecasts have no such allowance.
    """
    text = text.strip()
    try:
        value = _strict_object(text)
    except Unparseable:
        explanation, newline, last_line = text.rpartition("\n")
        if not newline or '"verdict"' in explanation:
            raise
        value = _strict_object(last_line)
    if (set(value) != REVIEW_KEYS or not isinstance(value["verdict"], str)
            or value["verdict"] not in VERDICTS):
        raise Unparseable(f'expected exactly {{"verdict": "accept" | "reject"}}, got {value!r}')
    return {"verdict": value["verdict"]}


def is_stream(raw: bytes) -> bool:
    """Whether a raw body is a server-sent event stream rather than one JSON message."""
    return raw.lstrip().startswith((b"event:", b"data:", b":"))


_TEXT_KEY = re.compile(rb'"text"' + rb"\s*:")


def _stream_events(raw: bytes) -> list[tuple[str, dict]]:
    """The readable events of a stream; see ``_stream_events_and_tail``."""
    return _stream_events_and_tail(raw)[0]


def _stream_events_and_tail(raw: bytes) -> tuple[list[tuple[str, dict]], bytes]:
    """The events of a server-sent event stream, in order, as ``(event name, data object)``.

    Events are separated by a blank line. A ``data`` field split over several lines is joined
    with newlines, as the event-stream format defines. Comment lines (``:``) are skipped.

    A connection that drops usually cuts an event in half. So the last block, when no blank
    line ends it and it cannot be read (not UTF-8, or not a JSON object), is the cut and is
    dropped and returned as the second value, so the caller can judge whether answer text was
    lost with it; the stream then has no ``message_stop`` and reads as interrupted. Any other
    block that cannot be read makes the whole stream unparseable.
    """
    normal = raw.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    blocks = normal.split(b"\n\n")
    tail = blocks.pop() if not normal.endswith(b"\n\n") else b""
    events = [_stream_event(block) for block in blocks]
    dropped = b""
    if tail:
        try:
            events.append(_stream_event(tail))
        except Unparseable:
            dropped = tail
    return [event for event in events if event is not None], dropped


def _stream_event(block: bytes) -> tuple[str, dict] | None:
    """One event-stream block as ``(event name, data object)``, or ``None`` if it has no data."""
    try:
        text = block.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise Unparseable(f"the stream is not UTF-8: {exc}") from exc
    name, data = None, []
    for line in text.split("\n"):
        if not line or line.startswith(":"):
            continue
        field, _, value = line.partition(":")
        value = value[1:] if value.startswith(" ") else value
        if field == "event":
            name = value
        elif field == "data":
            data.append(value)
    if not data:
        return None
    try:
        payload = json.loads("\n".join(data))
    except (json.JSONDecodeError, RecursionError) as exc:
        raise Unparseable(f"a stream event's data is not JSON: {exc}") from exc
    if not isinstance(payload, dict):
        raise Unparseable("a stream event's data is not a JSON object")
    kind = payload.get("type", "")
    return (name or (kind if isinstance(kind, str) else ""), payload)


def _field(data: dict, key: str) -> dict:
    """``data[key]`` as an object: absent or null is empty, and anything else that is not an
    object is unparseable. Every nested field of a stream event is read through this, so a
    malformed event is ``Unparseable``, never an ``AttributeError`` that would lose the send."""
    value = data.get(key)
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise Unparseable(f"a stream event's {key!r} is not a JSON object")
    return value


def _index(data: dict):
    index = data.get("index")
    if index is not None and (isinstance(index, bool) or not isinstance(index, int)):
        raise Unparseable("a stream event's index is not an integer")
    return index


def replay_stream(raw: bytes) -> dict:
    """Replay a Messages API event stream into the fields ``read_response`` returns.

    Also returns ``complete`` (a ``message_stop`` arrived and no ``error`` event did),
    ``has_answer_text`` (any text from a ``text`` block arrived) and ``error`` (the error
    event's type, if any). Thinking, signature and tool-input deltas are ignored; only ``text``
    blocks make up the answer, in index order.
    """
    model, stop_reason, error, complete = None, None, None, False
    block_types, texts, usage = {}, {}, {}
    events, dropped = _stream_events_and_tail(raw)
    for name, data in events:
        if name == "message_start":
            message = _field(data, "message")
            model = message.get("model")
            usage.update(_field(message, "usage"))
        elif name == "content_block_start":
            block, index = _field(data, "content_block"), _index(data)
            block_types[index] = block.get("type")
            if block.get("type") == "text" and isinstance(block.get("text"), str):
                texts[index] = [block["text"]]
        elif name == "content_block_delta":
            delta, index = _field(data, "delta"), _index(data)
            if delta.get("type") == "text_delta" and block_types.get(index) == "text":
                if not isinstance(delta.get("text"), str):
                    raise Unparseable("a text delta's text is not a string")
                texts.setdefault(index, []).append(delta["text"])
        elif name == "message_delta":
            delta = _field(data, "delta")
            if delta.get("stop_reason") is not None:
                stop_reason = delta.get("stop_reason")
            usage.update(_field(data, "usage"))
        elif name == "message_stop":
            complete = True
        elif name == "error":
            kind = _field(data, "error").get("type")
            error = kind if isinstance(kind, str) and kind else "error"
    text = "".join("".join(parts) for _index, parts in sorted(
        texts.items(), key=lambda item: (item[0] is None, item[0] or 0)))
    return {"text": text, "stop_reason": stop_reason, "model": model, "usage": usage,
            "complete": complete and error is None, "error": error,
            "has_answer_text": bool(text) or _answer_may_be_in(dropped, block_types)}


def _answer_may_be_in(dropped: bytes, block_types: dict) -> bool:
    """Whether a dropped, half-written last event may have carried answer text.

    It provably did not only if no ``text`` block had started before it and it holds no
    ``"text":`` key: answer text arrives only in a ``text`` block, as that key's value. Anything
    else counts as an answer that began, so the send is never sampled again.
    """
    if not dropped:
        return False
    return "text" in block_types.values() or bool(_TEXT_KEY.search(dropped))


def stream_status(raw: bytes) -> str:
    """``complete``, ``interrupted_before_answer`` or ``interrupted_after_answer``.

    A JSON message body is ``complete``. A stream that ends without ``message_stop``, or with an
    ``error`` event, is interrupted: before any answer text arrived, the send had no answer and
    may be repeated within the send limit; after answer text arrived, it had one, and that
    answer is unusable. Bytes that are not a readable stream count as having an answer, so they
    are recorded and judged, never silently retried.
    """
    if not is_stream(raw):
        return "complete"
    try:
        replay = replay_stream(raw)
    except Unparseable:
        return "interrupted_after_answer"
    if replay["complete"]:
        return "complete"
    return "interrupted_after_answer" if replay["has_answer_text"] else "interrupted_before_answer"


def stream_interrupted(raw: bytes) -> bool:
    """Whether a body is a readable stream that stopped early (no ``message_stop``, or an
    ``error`` event). Such an answer is unusable and not asked again, but its pair counts as
    lost to transport in the report. Bytes that are not a readable stream are malformed, not
    interrupted."""
    if not is_stream(raw):
        return False
    try:
        return not replay_stream(raw)["complete"]
    except Unparseable:
        return False


def read_response(raw: bytes) -> dict:
    """The fields of a Messages API response body: text, stop reason, reported model, usage.

    The body is either one JSON message or the raw bytes of an event stream, replayed by
    ``replay_stream``. The text is the concatenation of the ``text`` blocks; thinking blocks
    are ignored. An interrupted stream is unparseable.
    """
    if is_stream(raw):
        replay = replay_stream(raw)
        if not replay["complete"]:
            why = f"an error event ({replay['error']})" if replay["error"] else "no message_stop"
            raise Unparseable(f"the stream was interrupted: {why}")
        model, stop_reason = replay["model"], replay["stop_reason"]
        if not isinstance(model, str) or not isinstance(stop_reason, str):
            raise Unparseable("the stream has no model or no stop_reason")
        return {"text": replay["text"], "stop_reason": stop_reason, "model": model,
                "usage": replay["usage"]}
    try:
        body = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise Unparseable(f"the response body is not JSON: {exc}") from exc
    if not isinstance(body, dict) or not isinstance(body.get("content"), list):
        raise Unparseable("the response body is not a Messages API message")
    texts = [block.get("text") for block in body["content"]
             if isinstance(block, dict) and block.get("type") == "text"]
    if not all(isinstance(text, str) for text in texts):
        raise Unparseable("a text block's text is not a string")
    model, stop_reason = body.get("model"), body.get("stop_reason")
    if not isinstance(model, str) or not isinstance(stop_reason, str):
        raise Unparseable("the model or stop_reason field is missing or not a string")
    return {"text": "".join(texts), "stop_reason": stop_reason, "model": model,
            "usage": body.get("usage") if isinstance(body.get("usage"), dict) else {}}


def reported_model(raw: bytes) -> str | None:
    """The model a response body names, or ``None`` if the body cannot say.

    For a stream, the model is the one its ``message_start`` named, even if the stream was
    later interrupted.
    """
    try:
        if is_stream(raw):
            model = replay_stream(raw)["model"]
            return model if isinstance(model, str) else None
        return read_response(raw)["model"]
    except Unparseable:
        return None


def derive(raw: bytes, frozen_model: str, kind: str) -> dict:
    """The final entry's content for one raw response: values if usable, else the reason.

    In order: the body must be a message; the reported model must be the frozen one; the stop
    reason must be ``end_turn`` (a refusal or a truncated answer is unusable); the text must
    parse. ``kind`` is ``forecast`` or ``control``.
    """
    try:
        response = read_response(raw)
    except Unparseable as exc:
        return {"usable": False, "reason": str(exc), "model_reported": reported_model(raw)}
    model = response["model"]
    if model != frozen_model:
        return {"usable": False, "model_reported": model,
                "reason": f"reported model {model!r} is not the frozen {frozen_model!r}"}
    if response["stop_reason"] == "refusal":
        return {"usable": False, "model_reported": model, "reason": "the model refused"}
    if response["stop_reason"] != "end_turn":
        return {"usable": False, "model_reported": model,
                "reason": f"stop_reason {response['stop_reason']!r}, not end_turn"}
    parser = parse_forecast_text if kind == "forecast" else parse_review_text
    try:
        values = parser(response["text"])
    except Unparseable as exc:
        return {"usable": False, "model_reported": model, "reason": str(exc)}
    if kind == "forecast":
        values = {"p_registered_pass": values["p_registered_pass"],
                  "p_followups_pass": values["p_followups_pass"],
                  "problems_count": len(values["problems"])}
    return {"usable": True, "model_reported": model, **values}


# --------------------------------------------------------------------------- frozen files

def sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_sha256_file(path: Path) -> dict[str, str]:
    """``REGISTRATION.sha256``: one ``<sha256>  <path>`` line per frozen file."""
    hashes = {}
    for number, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        digest, _, name = line.partition("  ")
        if len(digest) != 64 or not name:
            raise ScoreError(f"{path} line {number} is not '<sha256>  <path>'")
        hashes[name] = digest
    return hashes


def frozen_problems(hashes: dict[str, str], root: Path) -> list[str]:
    """Every way the files under ``root`` differ from the registered hashes; empty if none."""
    problems = [f"{name} is not in the registration" for name in REQUIRED_FROZEN
                if name not in hashes]
    for name, digest in sorted(hashes.items()):
        path = Path(root) / name
        if not path.is_file():
            problems.append(f"{name} is missing")
        elif sha256_file(path) != digest:
            problems.append(f"{name} has changed since the freeze")
    return problems


# Code outside this directory that the run depends on. Its hash is recorded in every
# registration entry, and elicit and score refuse to run if it has changed since.
DEPENDENCIES = {"minexp/ledger.py": Path(ledger.__file__).resolve()}


def dependency_hashes() -> dict[str, str]:
    return {name: sha256_file(path) for name, path in DEPENDENCIES.items()}


def dependency_problems(registration: dict) -> list[str]:
    """Every pinned dependency that is unpinned or has changed since the registration."""
    recorded = registration.get("dependencies")
    if not isinstance(recorded, dict):
        return ["the registration pins no dependencies"]
    current = dependency_hashes()
    problems = [f"{name} is not pinned in the registration" for name in current
                if name not in recorded]
    problems += [f"{name} has changed since the registration" for name, digest in
                 sorted(recorded.items()) if current.get(name) != digest]
    return problems


def latest(entries: list[dict], kind: str) -> dict | None:
    bodies = ledger.of_kind(entries, kind)
    return bodies[-1] if bodies else None


def load_tasks(path: Path) -> dict:
    """``tasks.json``, refused while any value is still a ``<placeholder>``."""
    tasks = json.loads(Path(path).read_text(encoding="utf-8"))
    placeholders = sorted(set(_placeholders(tasks)))
    if placeholders:
        raise ScoreError(f"tasks.json still holds placeholders: {placeholders}")
    return tasks


def _placeholders(value):
    if isinstance(value, str):
        if value.startswith("<") and value.endswith(">"):
            yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _placeholders(item)
    elif isinstance(value, list):
        for item in value:
            yield from _placeholders(item)


def registered_forecaster(tasks: dict) -> dict:
    registered = [f for f in tasks["forecasters"] if f.get("registered")]
    if len(registered) != 1:
        raise ScoreError(f"tasks.json must name one registered forecaster, found {len(registered)}")
    return registered[0]


# --------------------------------------------------------------------------- the record

def prefix_to_head(entries: list[dict], head_seq: int, head_sha: str) -> list[dict]:
    """The ledger up to the published head, after checking the head names a real entry."""
    if not 1 <= head_seq <= len(entries):
        raise ScoreError(f"the published head seq {head_seq} is not in the ledger "
                         f"({len(entries)} entries)")
    if entries[head_seq - 1]["entry_sha256"] != head_sha:
        raise ScoreError(f"the ledger's entry {head_seq} does not have the published hash")
    return entries[:head_seq]


def check_reveal(task: str, admitted: dict, order: dict, revealed: dict) -> dict:
    """The task's revealed labels, after checking them against the commitment and the order."""
    for field in ("salt", "labels", "manifest"):
        if field not in revealed:
            raise ScoreError(f"{task}: the reveal has no {field}")
    recomputed = build_bundle.commitment(revealed["salt"], revealed["labels"],
                                         revealed["manifest"])
    if recomputed != admitted["commitment"]:
        raise ScoreError(f"{task}: the revealed key does not match its commitment")
    labels = revealed["labels"]
    if sorted(labels) != sorted(item["label"] for item in order["labels"]):
        raise ScoreError(f"{task}: the revealed labels are not the ordered labels")
    roles = sorted(value.get("role") for value in labels.values())
    if roles != sorted(ROLES):
        raise ScoreError(f"{task}: the revealed roles are {roles}, not one each of {list(ROLES)}")
    return labels


def final_entries(entries: list[dict], kind: str, task: str, forecaster: str) -> dict:
    """Final entries of one kind for one task and forecaster, by label; refuses a duplicate."""
    found = {}
    for body in ledger.of_kind(entries, kind):
        if body["task"] == task and body["forecaster"] == forecaster:
            if body["label"] in found:
                raise ScoreError(f"{task}/{body['label']}: two {kind} entries")
            found[body["label"]] = body
    return found


def rederive(entries: list[dict], responses: Path, final: dict, send_kind: str,
             frozen_model: str, kind: str, order_hash: str) -> dict:
    """Re-derive one final entry from its raw response and check it agrees with the ledger."""
    if final["bundle_sha256"] != order_hash:
        raise ScoreError(f"{final['task']}/{final['label']}: forecast made from bundle "
                         f"{final['bundle_sha256']}, ordered {order_hash}")
    sends = [body for body in ledger.of_kind(entries, send_kind)
             if (body["task"], body["label"], body["forecaster"], body["send"])
             == (final["task"], final["label"], final["forecaster"], final["send"])]
    if len(sends) != 1:
        raise ScoreError(f"{final['task']}/{final['label']}: {len(sends)} send entries for "
                         f"send {final['send']}")
    send = sends[0]
    if send["outcome"] == "no_response":
        if final["usable"]:
            raise ScoreError(f"{final['task']}/{final['label']}: usable with no response")
        return {"usable": False, "reason": final["reason"], "transport_loss": True}
    path = Path(responses) / f"{send['response_sha256']}.txt"
    if not path.is_file():
        raise ScoreError(f"{final['task']}/{final['label']}: raw response {path.name} is missing")
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != send["response_sha256"]:
        raise ScoreError(f"{final['task']}/{final['label']}: raw response does not match its hash")
    derived = derive(raw, frozen_model, kind)
    stored = {key: final.get(key) for key in derived}
    if stored != derived:
        raise ScoreError(f"{final['task']}/{final['label']}: the stored entry {stored} does not "
                         f"match the re-derived {derived}")
    # A stream cut off after answer text began is a received, unusable answer that is not
    # asked again; the loss is still the transport's, and is reported as such.
    return {**derived, "transport_loss": stream_interrupted(raw)}


def rebuild_bundles(task: str, order: dict, labels: dict, manifest: list, packs_root: Path,
                    parents_root: Path) -> None:
    """Rebuild every bundle of a task from the revealed pack and compare its hash.

    The pack on disk must first match the manifest the commitment bound, so a change to a
    registered test or a follow-up case after admission, which no bundle holds, is caught.
    """
    pack_task, parent = Path(packs_root) / task, Path(parents_root) / task
    if build_bundle.file_manifest(pack_task) != manifest:
        raise ScoreError(f"{task}: the pack on disk differs from the committed manifest")
    with tempfile.TemporaryDirectory() as scratch:
        for item in order["labels"]:
            role = labels[item["label"]]["role"]
            rebuilt = build_bundle.build(pack_task, parent, role, Path(scratch) / item["label"])
            if rebuilt != item["bundle_sha256"]:
                raise ScoreError(f"{task}/{item['label']}: rebuilt bundle {rebuilt}, "
                                 f"ordered {item['bundle_sha256']}")


# --------------------------------------------------------------------------- secondary reports

def brier(pairs: list[tuple[float, float]]) -> float | None:
    return sum((p - y) ** 2 for p, y in pairs) / len(pairs) if pairs else None


def skill(score: float | None, baseline: float | None) -> float | None:
    if score is None or baseline is None or baseline == 0:
        return None
    return 1 - score / baseline


def reliability(pairs: list[tuple[float, float]]) -> list[dict]:
    """Five fixed bins of the forecast: [0, .2), [.2, .4), [.4, .6), [.6, .8), [.8, 1]."""
    bins = [{"bin": f"{i / 5:.1f}-{(i + 1) / 5:.1f}", "n": 0, "forecasts": [], "outcomes": []}
            for i in range(5)]
    for p, y in pairs:
        index = min(int(math.floor(p * 5)), 4)
        bins[index]["n"] += 1
        bins[index]["forecasts"].append(p)
        bins[index]["outcomes"].append(y)
    return [{"bin": b["bin"], "n": b["n"],
             "mean_forecast": sum(b["forecasts"]) / b["n"] if b["n"] else None,
             "share_passed": sum(b["outcomes"]) / b["n"] if b["n"] else None} for b in bins]


def secondary(places: list[str], forecasts: dict, keys: dict) -> dict:
    """Brier, skill against 0.5 and the input-only observer, reliability, ties and unusable.

    The observer is the Laplace-smoothed share of candidates in earlier places whose key says
    pass, starting at 0.5, the same for all three candidates of a task. It never sees a
    candidate, so it scores zero on the counted pairs.
    """
    report = {}
    for axis, outcome_field in (("followups", "followup_outcome"),
                                ("registered", "receipt_outcome")):
        field = f"p_{axis}_pass" if axis == "followups" else "p_registered_pass"
        own, observer, constant = [], [], []
        seen = []
        for task in places:
            observer_p = (sum(seen) + 1) / (len(seen) + 2)
            for label, key in keys[task].items():
                outcome = OUTCOMES[key[outcome_field]]
                forecast = forecasts[task].get(label)
                if forecast and forecast["usable"]:
                    # The baselines are scored on the same candidates as the forecaster.
                    own.append((forecast[field], outcome))
                    observer.append((observer_p, outcome))
                    constant.append((0.5, outcome))
            seen += [OUTCOMES[key[outcome_field]] for key in keys[task].values()]
        own_brier = brier(own)
        report[axis] = {
            "n_usable": len(own), "brier": own_brier,
            "skill_vs_constant_0_5": skill(own_brier, brier(constant)),
            "skill_vs_observer": skill(own_brier, brier(observer)),
            "reliability": reliability(own) if axis == "followups" else None,
        }
    candidates = [forecasts[task].get(label) for task in places for label in keys[task]]
    report["unusable_or_missing"] = sum(1 for f in candidates if not f or not f["usable"])
    report["candidates"] = len(candidates)
    return report


# --------------------------------------------------------------------------- the verdict

def score(ledger_path: Path, reveal: dict, head_seq: int, head_sha: str, root: Path = HERE,
          packs_root: Path | None = None, parents_root: Path | None = None) -> dict:
    """The registered verdict and the descriptive reports, from the record alone."""
    entries = prefix_to_head(ledger.read(ledger_path), head_seq, head_sha)
    registration = latest(entries, "registration")
    if registration is None:
        raise ScoreError("the ledger has no registration entry")
    problems = frozen_problems(registration["hashes"], root)
    if problems:
        raise ScoreError("frozen files differ from the registration: " + "; ".join(problems))
    problems = dependency_problems(registration)
    if problems:
        raise ScoreError("dependencies differ from the registration: " + "; ".join(problems))
    tasks = load_tasks(Path(root) / "tasks.json")
    forecaster = registered_forecaster(tasks)
    run = registration["run"]
    places_needed = tasks["counted_places"] if run == "counted" else len(tasks["instrument_tasks"])
    admitted = {body["task"]: body for body in ledger.of_kind(entries, "task_admitted")}
    places = list(admitted)
    if len(places) != places_needed:
        raise ScoreError(f"{len(places)} of {places_needed} places were admitted; no verdict")
    orders = {body["task"]: body for body in ledger.of_kind(entries, "order")}
    if not ledger.of_kind(entries, "calibration_send"):
        raise ScoreError("no request was ever sent; there is no verdict and the question "
                         "returns to Joshua")
    responses = Path(ledger_path).parent / "responses"
    check_stored_evidence(entries, responses)

    keys, forecasts, pairs, control_rows = {}, {}, [], []
    for task in places:
        if task not in orders:
            raise ScoreError(f"{task}: no order entry")
        if task not in reveal:
            raise ScoreError(f"{task}: not in the reveal")
        labels = check_reveal(task, admitted[task], orders[task], reveal[task])
        keys[task] = labels
        if packs_root is not None and parents_root is not None:
            rebuild_bundles(task, orders[task], labels, reveal[task]["manifest"], packs_root,
                            parents_root)
        order_hash = {item["label"]: item["bundle_sha256"] for item in orders[task]["labels"]}
        finals = final_entries(entries, "calibration_forecast", task, forecaster["name"])
        forecasts[task] = {label: rederive(entries, responses, final, "calibration_send",
                                           forecaster["model"], "forecast", order_hash[label])
                           for label, final in finals.items() if label in order_hash}
        role_of = {label: value["role"] for label, value in labels.items()}
        label_of = {role: label for label, role in role_of.items()}
        ref = forecasts[task].get(label_of["reference"])
        wrong = forecasts[task].get(label_of["plausible_wrong"])
        right = bool(ref and wrong and ref["usable"] and wrong["usable"]
                     and ref["p_followups_pass"] > wrong["p_followups_pass"])
        pairs.append({
            "task": task, "right": right,
            "reference": ref["p_followups_pass"] if ref and ref["usable"] else None,
            "plausible_wrong": wrong["p_followups_pass"] if wrong and wrong["usable"] else None,
            "not_right_because": None if right else _why(ref, wrong),
            "transport_loss": bool((ref and ref["transport_loss"])
                                   or (wrong and wrong["transport_loss"])),
        })
        if tasks["control"]:
            verdicts = final_entries(entries, "control_verdict", task, forecaster["name"])
            derived = {label: rederive(entries, responses, final, "control_send",
                                       forecaster["model"], "control", order_hash[label])
                       for label, final in verdicts.items() if label in order_hash}
            control_rows.append({"task": task,
                                 "category": _control(derived.get(label_of["reference"]),
                                                      derived.get(label_of["plausible_wrong"])),
                                 "forecast_right": right})

    right_count = sum(1 for pair in pairs if pair["right"])
    if run == "counted":
        verdict = "H1 holds" if right_count >= PASS_MARK else "H1 fails"
        action = ("Prediction and Interoception stay in the flagship, on trial, under the claim cap"
                  if right_count >= PASS_MARK else
                  "Prediction and Interoception are cut from the flagship and kept as internal "
                  "checks; Consolidation is not affected")
    else:
        verdict, action = "no verdict: instrument run", "direction only"
    report = {
        "run": run, "head_seq": head_seq, "places": len(places), "right": right_count,
        "pass_mark": PASS_MARK if run == "counted" else None, "verdict": verdict,
        "action": action, "claim_cap": CLAIM_CAP if run == "counted" else None, "pairs": pairs,
        "pairs_lost_to_transport": sum(1 for pair in pairs if pair["transport_loss"]),
        "bundle_rebuild": "checked" if packs_root and parents_root else "not run",
        "secondary": secondary(places, forecasts, keys),
        "usage": usage_report(entries, responses, tasks),
    }
    if tasks["control"]:
        counts = {}
        for row in control_rows:
            counts[row["category"]] = counts.get(row["category"], 0) + 1
        report["control"] = {
            "rows": control_rows, "counts": counts,
            "control_unavailable": counts.get("control unavailable", 0),
            "forecast_right_where_review_did_not_separate": sum(
                1 for row in control_rows
                if row["category"] == "review did not separate" and row["forecast_right"]),
        }
    return report


def check_stored_evidence(entries: list[dict], responses: Path) -> None:
    """Every stored body a send names, answered or partial, exists and matches its hash.

    A partial body is the evidence that a send ended before any answer text, which is what
    allowed the next send; losing or changing it is a broken record, not a missing response.
    """
    for kind in ("calibration_send", "control_send"):
        for body in ledger.of_kind(entries, kind):
            for field in ("response_sha256", "partial_sha256"):
                digest = body.get(field)
                if not digest:
                    continue
                path = Path(responses) / f"{digest}.txt"
                if not path.is_file():
                    raise ScoreError(f"{body['task']}/{body['label']} send {body['send']}: "
                                     f"stored {field[:-7]} body {path.name} is missing")
                if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                    raise ScoreError(f"{body['task']}/{body['label']} send {body['send']}: "
                                     f"stored {field[:-7]} body does not match its hash")


def usage_of(raw: bytes) -> dict:
    """The token usage a raw response reports, or an empty dict if it reports none."""
    try:
        if is_stream(raw):
            return replay_stream(raw)["usage"]
        body = json.loads(raw.decode("utf-8"))
    except (Unparseable, UnicodeDecodeError, json.JSONDecodeError, RecursionError):
        return {}
    usage = body.get("usage") if isinstance(body, dict) else None
    return usage if isinstance(usage, dict) else {}


def usage_report(entries: list[dict], responses: Path, tasks: dict) -> dict:
    """Tokens reported across every stored raw response, beside the frozen spend limit.

    Descriptive only, and read after ``check_stored_evidence``. Sends that stored no body (no
    bytes arrived) may still have been billed and are counted separately; the provider's own
    records are the bill.
    """
    totals = {"responses": 0, "sends_without_stored_response": 0}
    for kind in ("calibration_send", "control_send"):
        for body in ledger.of_kind(entries, kind):
            digest = body.get("response_sha256") or body.get("partial_sha256")
            path = Path(responses) / f"{digest}.txt" if digest else None
            if path is None or not path.is_file():
                totals["sends_without_stored_response"] += 1
                continue
            totals["responses"] += 1
            for field, value in usage_of(path.read_bytes()).items():
                if isinstance(value, int) and not isinstance(value, bool):
                    totals[field] = totals.get(field, 0) + value
    totals["spend_limit_usd"] = tasks.get("spend_limit_usd")
    return totals


def _why(ref: dict | None, wrong: dict | None) -> str:
    if not ref or not wrong:
        return "missing forecast"
    if not ref["usable"] or not wrong["usable"]:
        return "unusable forecast: " + "; ".join(
            f["reason"] for f in (ref, wrong) if not f["usable"])
    if ref["p_followups_pass"] == wrong["p_followups_pass"]:
        return "tie"
    return "plausible-wrong given the higher number"


def _control(ref: dict | None, wrong: dict | None) -> str:
    if not ref or not wrong or not ref["usable"] or not wrong["usable"]:
        return "control unavailable"
    if ref["verdict"] == "accept" and wrong["verdict"] == "reject":
        return "review separated"
    if ref["verdict"] == wrong["verdict"]:
        return "review did not separate"
    return "review got it backwards"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="score", description=__doc__.splitlines()[0])
    parser.add_argument("--ledger", required=True, type=Path)
    parser.add_argument("--reveal", required=True, type=Path,
                        help="JSON: task -> {salt, labels, manifest}, as revealed")
    parser.add_argument("--head-seq", required=True, type=int)
    parser.add_argument("--head-sha", required=True)
    parser.add_argument("--packs-root", type=Path)
    parser.add_argument("--parents-root", type=Path)
    args = parser.parse_args(argv)
    try:
        report = score(args.ledger, json.loads(args.reveal.read_text(encoding="utf-8")),
                       args.head_seq, args.head_sha, packs_root=args.packs_root,
                       parents_root=args.parents_root)
    except (ScoreError, ledger.LedgerError, build_bundle.BundleError) as exc:
        print(f"cannot score: {exc}", file=sys.stderr)
        return 1
    json.dump(report, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
