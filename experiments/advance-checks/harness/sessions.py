"""Run one fresh model session in its own folder, time it, price it and keep its transcript."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path

from cost import claude_cost, codex_cost, may_start

HERE = Path(__file__).resolve().parent
LAUNCHER = Path(os.environ.get("CODEX_LAUNCHER", "run-codex.ps1"))
CODEX_SESSIONS = Path.home() / ".codex-isolated" / "sessions"
WORK = Path("C:/Temp/advance-trial")  # holds a folder only while its session runs

CODEX_MODEL, CODEX_EFFORT = "gpt-6.3-astra", "medium"
ROLES = {  # role: (model, effort, minutes)
    "check-writer": (CODEX_MODEL, CODEX_EFFORT, 15),
    "reviewer": (CODEX_MODEL, CODEX_EFFORT, 15),
    "fixer": ("claude-opus-5-5", "medium", 30),
    "examiner": ("claude-fable-5-2", "high", 30),
}
OUTPUTS = {"check-writer": "checks", "fixer": "code", "examiner": "exam"}  # folders to keep
CACHES = {"__pycache__", ".pytest_cache"}
FILE_TOOLS = "Read,Edit,Write,Glob,Grep"
# Words that should never appear in a tool call. Hits are for the person or agent who reads the
# transcript; no hit is not proof of isolation.
SUSPECT = re.compile(r"web_search|https?://|wsl|\.claude|\.codex|[Uu]sers[\\/]|advance-trial[\\/]"
                     r"|\$env:te?mp|%te?mp%|/mnt/|\.\.[\\/]", re.I)


class NotStarted(RuntimeError):
    """The model never answered: signed out, refused or offline. Not a session, so not recorded."""


@dataclass
class Session:
    role: str
    model: str
    prompt_sha256: str
    ended: str = "crash"  # finished, timeout, crash, or error if this script failed
    seconds: float = 0.0
    cost: float = 0.0
    final: str = ""
    suspects: list[str] = field(default_factory=list)
    code_sha256: str = ""  # the session's code/ folder when it ended


def tree_hash(folder: Path) -> str:
    """One hash for every file's name and content, ignoring what Python writes while running."""
    files = [path for path in sorted(folder.rglob("*"))
             if path.is_file() and not CACHES & set(path.relative_to(folder).parts)]
    lines = [f"{hashlib.sha256(path.read_bytes()).hexdigest()}  "
             f"{path.relative_to(folder).as_posix()}" for path in files]
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()


def new_folder(files: dict[str, Path | str]) -> Path:
    """A fresh folder with the named files: text, or a path to copy."""
    folder = WORK / uuid.uuid4().hex[:12]
    folder.mkdir(parents=True)
    for name, source in files.items():
        if isinstance(source, str):
            (folder / name).write_text(source, encoding="utf-8", newline="\n")
        elif source.is_dir():
            shutil.copytree(source, folder / name)
        else:
            shutil.copy2(source, folder / name)
    return folder


def recorded(records: Path) -> Session | None:
    """The session already recorded here, if any, so that a stopped run never repeats one."""
    if not records.exists():
        return None
    path = records / "session.json"
    session = Session(**json.loads(path.read_text())) if path.exists() else None
    if session is None or session.ended == "error":
        raise RuntimeError(f"a session was cut off: check its cost in the ledger, then move "
                           f"{records} away")
    return session


def run(role: str, folder: Path, records: Path, ledger: Path) -> Session:
    """Run a role's session in `folder`. Its transcript and the folder it was asked to write go to
    `records`, its cost to `ledger`."""
    spent = [json.loads(line)["cost"] for line in ledger.read_text().splitlines()] if (
        ledger.exists()) else []
    if not may_start(spent):
        raise RuntimeError(f"spending limit: ${sum(spent):.2f} used")
    model, effort, minutes = ROLES[role]
    prompt = (HERE / "prompts" / f"{role}.md").read_text(encoding="utf-8")
    session = Session(role, model, hashlib.sha256(prompt.encode()).hexdigest())
    if model == CODEX_MODEL:
        wait_for_codex()
    records.mkdir(parents=True)
    start = time.monotonic()
    runner = _codex if model == CODEX_MODEL else _claude
    try:
        runner(session, prompt, effort, minutes, folder, records)
    except NotStarted:
        shutil.rmtree(records)
        raise
    except Exception:
        session.ended = "error"
        _record(session, start, folder, records, ledger)
        raise
    _record(session, start, folder, records, ledger)
    return session


def _record(session: Session, start: float, folder: Path, records: Path, ledger: Path) -> None:
    """The cost first, and session.json last: it marks the record as complete."""
    session.seconds = round(time.monotonic() - start, 1)
    with ledger.open("a", newline="\n") as out:
        out.write(json.dumps({"bug": records.parent.name, "session": records.name,
                              "role": session.role, "ended": session.ended,
                              "seconds": session.seconds, "cost": session.cost}) + "\n")
    output = OUTPUTS.get(session.role)
    if output and (folder / output).is_dir():
        shutil.copytree(folder / output, records / output, ignore=shutil.ignore_patterns(*CACHES))
    session.code_sha256 = tree_hash(folder / "code")
    (records / "session.json").write_text(json.dumps(asdict(session), indent=1))


def wait_for_codex(hours: float = 6) -> None:
    """The launcher refuses to run beside another Codex. Waiting costs nothing and is not timed."""
    deadline = time.monotonic() + hours * 3600
    while True:
        listing = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True,
                                 check=True).stdout.lower()
        others = {line.split('"')[1] for line in listing.splitlines() if line.startswith('"codex')}
        others -= {"codex-windows-sandbox-service.exe"}
        if not others:
            return
        if time.monotonic() > deadline:
            raise RuntimeError(f"other Codex programs kept running: {sorted(others)}")
        time.sleep(15)


def _codex(session, prompt, effort, minutes, folder, records) -> None:
    (folder / "PROMPT.md").write_text(prompt, encoding="utf-8", newline="\n")
    launch = ["pwsh", "-NoProfile", "-File", str(LAUNCHER), "-Folder", str(folder)]
    # No -Model: the launcher then passes the model and effort from the user's Codex config, and
    # the transcript check below refuses anything but the registered pair.
    process = subprocess.Popen([*launch, "-Session", "advance-checks trial", "-IsolatedConfig",
                                "-NoWeb"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        output, _ = process.communicate(timeout=minutes * 60)
        session.ended = "finished" if process.returncode == 0 else "crash"
    except subprocess.TimeoutExpired:
        subprocess.run([*launch, "-Stop"], check=True, capture_output=True, timeout=120)
        output, _ = process.communicate(timeout=120)
        session.ended = "timeout"
    (records / "launcher.txt").write_bytes(output)
    for name in ("RUN.json", "codex-final.md", "codex-run.log"):
        if (folder / name).exists():
            shutil.copy2(folder / name, records / name)
    if not (folder / "RUN.json").exists():
        raise NotStarted(f"Codex did not start: {output.decode('utf-8', 'replace')[-2000:]}")
    # Codex can start helper agents. Each writes its own transcript, so keep and price them all.
    for number, path in enumerate(_codex_transcripts(folder)):
        copy = records / f"transcript-{number}.jsonl"
        shutil.copy2(path, copy)
        events = read_events(copy)
        session.cost += codex_session_cost(events, effort)
        session.suspects += suspects(codex_calls(events))
    final = folder / "codex-final.md"
    session.final = final.read_text(encoding="utf-8", errors="replace") if final.exists() else ""


def _codex_transcripts(folder: Path) -> list[Path]:
    found = []
    for path in sorted(CODEX_SESSIONS.rglob("*.jsonl")):
        with path.open(encoding="utf-8") as lines:
            meta = json.loads(next(lines))
        if Path(meta["payload"].get("cwd", "")) == folder:
            found.append(path)
    if not found:
        raise RuntimeError(f"no Codex transcript for {folder}")
    return found


def read_events(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def codex_session_cost(events: list[dict], effort: str) -> float:
    usage = None
    for event in events:
        body = event.get("payload") or {}
        if event["type"] == "turn_context" and (body["model"], body["effort"]) != (
                CODEX_MODEL, effort):
            raise RuntimeError(f"unregistered model or effort: {body['model']} {body['effort']}")
        if body.get("type") == "token_count" and body.get("info"):
            # Requests above 272,000 input tokens cost more; this window keeps them all below.
            if body["info"]["model_context_window"] > 272_000:
                raise RuntimeError("context window reaches the dearer long-context prices")
            usage = body["info"]["total_token_usage"]
    if usage is None:
        raise RuntimeError("no token counts in the Codex transcript")
    return codex_cost(CODEX_MODEL, usage)


def codex_calls(events: list[dict]) -> list[str]:
    calls = []
    for event in events:
        body = event.get("payload") or {}
        kind = str(body.get("type", ""))
        if event["type"] == "response_item" and kind.endswith("_call"):
            calls.append(f"{kind} {body.get('name', '')} "
                         f"{body.get('input') or body.get('arguments') or body.get('action')}")
    return calls


def claude_calls(events: list[dict]) -> list[str]:
    return [f"{part['name']} {json.dumps(part['input'])}" for event in events
            if event.get("type") == "assistant" for part in event["message"]["content"]
            if part["type"] == "tool_use"]


def suspects(calls: list[str]) -> list[str]:
    return [call[:500] for call in calls if SUSPECT.search(call)]


def _claude(session, prompt, effort, minutes, folder, records) -> None:
    server = {"mcpServers": {"box": {"command": sys.executable,
                                     "args": [str(HERE / "box_mcp.py"), str(folder)]}}}
    command = [
        shutil.which("claude"), "-p", "--model", session.model, "--effort", effort,
        "--restricted", "--strict-mcp-config", "--mcp-config", json.dumps(server),
        "--tools", FILE_TOOLS, "--allowedTools", f"{FILE_TOOLS},mcp__box__run",
        "--permission-mode", "dontAsk", "--disable-slash-commands", "--no-session-persistence",
        "--max-budget-usd", "8", "--output-format", "stream-json", "--verbose"]
    # The parent session's own variables must not configure this one.
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ANTHROPIC"))}
    transcript = records / "transcript.jsonl"
    with transcript.open("wb") as out, (records / "stderr.txt").open("wb") as err:
        process = subprocess.Popen(command, cwd=folder, env=env, stdin=subprocess.PIPE,
                                   stdout=out, stderr=err)
        try:
            process.communicate(prompt.encode(), timeout=minutes * 60)
            session.ended = "finished" if process.returncode == 0 else "crash"
        except subprocess.TimeoutExpired:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True)
            process.wait()
            session.ended = "timeout"
    events = read_events(transcript)
    session.cost = claude_session_cost(events, session.model)
    session.suspects = suspects(claude_calls(events))
    results = [event for event in events if event.get("type") == "result"]
    if session.cost == 0 and session.ended != "timeout":
        raise NotStarted(f"Claude did not start: {results[-1].get('result') if results else ''}")
    if results:
        session.final = results[-1].get("result") or ""


def claude_session_cost(events: list[dict], model: str) -> float:
    """Our count or the program's own, whichever is higher. It has no total after a timeout."""
    usage = {}
    for event in events:
        # The program writes its own error messages as "<synthetic>" ones, which cost nothing.
        if event.get("type") == "assistant" and event["message"]["model"] != "<synthetic>":
            if not event["message"]["model"].startswith(model):
                raise RuntimeError(f"unregistered model: {event['message']['model']}")
            usage[event["message"]["id"]] = event["message"]["usage"]
    ours = sum(claude_cost(model, part) for part in usage.values())
    reported = [event.get("total_cost_usd") or 0 for event in events
                if event.get("type") == "result"]
    return max([ours, *reported])
