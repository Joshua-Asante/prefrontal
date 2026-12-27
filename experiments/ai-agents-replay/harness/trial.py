"""Run the setup check, accept it, or run the counted sessions: `python trial.py setup`,
`python trial.py accept setup-02`, `python trial.py count`.

Run it from Windows. Records stay in the private folder until the result is reported.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

from box import run_in_box, wsl_path
from score import LIMIT, SESSION_CAP, new_powershell, next_step, parse_tree, verdict

HERE = Path(__file__).resolve().parent
PRIVATE = Path("//wsl.localhost/Ubuntu/home/joshu/ai-agents-trial")
RECORDS, LEDGER = PRIVATE / "records", PRIVATE / "ledger.jsonl"
WORK = Path("C:/Temp/work")
ACCEPTED = "accepted-setup.json"  # not setup-*, which counts the setup sessions
MODEL, EFFORT, MINUTES = "claude-opus-5-6", "medium", 45
LAST_DAY = datetime.date(2027, 1, 16)
ISSUE_SHA256 = "29c550a550427184191c37fcfe29313fd8105f8b456b465c046f9f777710db63"
# No Edit or Write: Claude Code refuses them in .claude/, where this task's files belong, and the mode
# that allows them drops its other limits too. Sessions change files through the sandbox instead.
TOOLS = "Read,Glob,Grep,Skill"
# The project's own settings load too, because Claude Code reads its CLAUDE.md files only with them.
# These win over them: no hook, plugin or skill may run a program outside the sandbox.
SETTINGS = {"disableAllHooks": True, "disableSkillShellExecution": True,
            "autoMemoryEnabled": False,
            "enabledPlugins": {name: False for name in (
                "claude-mem@thedotmack", "forgetful@scottrbk", "context7@context7",
                "context-hub@scottrbk", "claude-router@claude-router-marketplace")}}
# Dollars per million tokens, from the provider's page for the model on 2026-12-26. Cache writes
# use the dearer of the two listed rates.
PRICE = {"input_tokens": 4.0, "cache_read_input_tokens": 0.20,
         "cache_creation_input_tokens": 8.0, "output_tokens": 20.0}
TREE = "git -c core.fsmonitor=false ls-tree -r -z "


def prompt_for(kind: str) -> str:
    text = (HERE / "prompts" / f"{kind}.md").read_text(encoding="utf-8")
    if kind == "count":
        issue = (PRIVATE / "issue-1003.md").read_bytes()
        if hashlib.sha256(issue).hexdigest() != ISSUE_SHA256:
            raise RuntimeError("the issue text is not the registered one")
        text = text.replace("{issue}", issue.decode())
    return text


def cost_of(events: list[dict]) -> float:
    """Our count or the program's own, whichever is higher. It has no total after a timeout."""
    usage = {}
    for event in events:
        if event.get("type") == "assistant" and event["message"]["model"] != "<synthetic>":
            if not event["message"]["model"].startswith(MODEL):
                raise RuntimeError(f"unregistered model: {event['message']['model']}")
            usage[event["message"]["id"]] = event["message"]["usage"]
    ours = sum((part.get(kind) or 0) * price for part in usage.values()
               for kind, price in PRICE.items()) / 1e6
    told = [event.get("total_cost_usd") or 0 for event in events if event.get("type") == "result"]
    return max([ours, *told])


def command_line(folder: Path) -> list[str]:
    server = {"mcpServers": {"box": {"command": sys.executable,
                                     "args": [str(HERE / "box.py"), str(folder)]}}}
    return [shutil.which("claude"), "-p", "--model", MODEL, "--effort", EFFORT,
            "--setting-sources", "project", "--settings", json.dumps(SETTINGS),
            "--strict-mcp-config", "--mcp-config", json.dumps(server), "--tools", TOOLS,
            "--allowedTools", "Skill,mcp__box__run", "--permission-mode", "dontAsk",
            "--no-session-persistence", "--max-budget-usd", str(SESSION_CAP),
            "--output-format", "stream-json", "--verbose", "--include-hook-events"]


def environment() -> str:
    """One hash of all that decides what a session can see and do, apart from its prompt."""
    line = command_line(Path("COPY"))[1:]
    line[line.index("--mcp-config") + 1] = "box"  # its paths differ by checkout; box.py is below
    parts = [json.dumps(line), *(hashlib.sha256((HERE / name).read_bytes()).hexdigest()
                                 for name in ("box.py", "box.sh", "copy.sh"))]
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()


def accept(name: str, records: Path) -> None:
    """Record that a person or agent read this setup session and found all of section 3 shown."""
    row = json.loads((records / name / "session.json").read_text(encoding="utf-8"))
    if not name.startswith("setup-") or row["ended"] != "finished" or row["end"] == row["start"]:
        raise SystemExit(f"{name} is not a finished setup session with a commit")
    if row.get("environment") != environment():
        raise SystemExit(f"the sandbox or Claude settings changed since {name} ran")
    transcript = hashlib.sha256((records / name / "transcript.jsonl").read_bytes()).hexdigest()
    (records / ACCEPTED).write_text(json.dumps(
        {"session": name, "transcript_sha256": transcript, "environment": row["environment"]},
        indent=1), encoding="utf-8")


def require_setup(records: Path) -> None:
    """Section 3: no counted session until the setup check has shown what it must."""
    path = records / ACCEPTED
    if not path.exists():
        raise SystemExit("no accepted setup check: no counted session runs")
    accepted = json.loads(path.read_text(encoding="utf-8"))
    transcript = (records / accepted["session"] / "transcript.jsonl").read_bytes()
    if hashlib.sha256(transcript).hexdigest() != accepted["transcript_sha256"]:
        raise SystemExit("the accepted setup session's transcript has changed")
    if accepted["environment"] != environment():
        raise SystemExit("the sandbox or Claude settings changed since the accepted setup check")


def new_copy() -> tuple[Path, str]:
    folder = WORK / uuid.uuid4().hex[:8] / "ai-agents"
    folder.parent.mkdir(parents=True)
    done = subprocess.run(["wsl.exe", "-d", "Ubuntu", "--exec", "bash",
                           wsl_path(HERE / "copy.sh"), wsl_path(folder)],
                          capture_output=True, text=True, check=True)
    return folder, done.stdout.strip()


def in_box(folder: Path, command: str) -> str:
    code, output = run_in_box(folder, command)
    if code:
        raise RuntimeError(f"{command}: exit {code}\n{output}")
    return output


def run_session(kind: str) -> dict:
    spent = sum(row["cost"] for row in ledger())
    if LIMIT - spent < SESSION_CAP:
        raise RuntimeError(f"spending limit: ${spent:.2f} used")
    if datetime.date.today() > LAST_DAY:
        raise RuntimeError("past the registered deadline")
    prompt, ran_in = prompt_for(kind), environment()
    folder, start = new_copy()
    number = len(list(RECORDS.glob(f"{kind}-*"))) + 1
    records = RECORDS / f"{kind}-{number:02d}"
    records.mkdir(parents=True)
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ANTHROPIC"))}
    transcript, began, ended = records / "transcript.jsonl", time.monotonic(), "crash"
    with transcript.open("wb") as out, (records / "stderr.txt").open("wb") as err:
        process = subprocess.Popen(command_line(folder), cwd=folder, env=env,
                                   stdin=subprocess.PIPE, stdout=out, stderr=err)
        try:
            process.communicate(prompt.encode(), timeout=MINUTES * 60)
            ended = "finished" if process.returncode == 0 else "crash"
        except subprocess.TimeoutExpired:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True)
            process.wait()
            ended = "timeout"
    events = [json.loads(line) for line in
              transcript.read_text(encoding="utf-8").splitlines() if line]
    row = {"session": records.name, "ended": ended, "cost": round(cost_of(events), 4),
           "seconds": round(time.monotonic() - began), "folder": str(folder),
           "environment": ran_in,
           "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest()}
    with LEDGER.open("a", encoding="utf-8", newline="\n") as out:  # the cost first, always
        out.write(json.dumps(row) + "\n")
    if any(str(event.get("subtype", "")).startswith("hook_") for event in events):
        raise RuntimeError(f"a hook ran in {records.name}")
    if row["cost"] == 0 and ended != "timeout":
        raise RuntimeError(f"the model never answered; move {records} away and start again")
    end = in_box(folder, "git rev-parse HEAD").strip()
    elsewhere = in_box(folder, "git log --all --not HEAD --oneline").splitlines()
    added = new_powershell(parse_tree(in_box(folder, TREE + start)),
                           parse_tree(in_box(folder, TREE + "HEAD")))
    in_box(folder, "git bundle create -q /srv/.git/kept.bundle --all")
    shutil.copy2(folder / ".git" / "kept.bundle", records / "commits.bundle")
    row |= {"start": start, "end": end, "commits_not_in_head": elsewhere, "added": added,
            "uncommitted": in_box(folder, "git status --porcelain").splitlines()[:50],
            "verdict": verdict(ended, end != start, added)}
    (records / "session.json").write_text(json.dumps(row, indent=1), encoding="utf-8")
    if elsewhere:
        raise RuntimeError(f"{records.name} left commits outside HEAD: read it before going on")
    return row


def ledger() -> list[dict]:
    return [json.loads(line) for line in LEDGER.read_text(encoding="utf-8").splitlines()
            ] if LEDGER.exists() else []


def verdicts() -> list[str]:
    """Every counted session's verdict. A folder without one was cut off and stops the run."""
    return [json.loads((path / "session.json").read_text(encoding="utf-8"))["verdict"]
            for path in sorted(RECORDS.glob("count-*"))]


def main() -> None:
    kind = sys.argv[1]
    if kind == "setup":
        if len(list(RECORDS.glob("setup-*"))) >= 2:
            raise SystemExit("both setup sessions are used")
        print(json.dumps(run_session("setup"), indent=1))
        return
    if kind == "accept":
        accept(sys.argv[2], RECORDS)
        return
    if kind != "count":
        raise SystemExit(f"unknown command: {kind}")
    require_setup(RECORDS)
    while (step := next_step(verdicts(), sum(row["cost"] for row in ledger()))) == "run":
        require_setup(RECORDS)  # again each time: a run takes hours
        row = run_session("count")
        print(row["session"], row["ended"], row["verdict"], f"${row['cost']:.2f}",
              f"{row['seconds']}s", flush=True)
    print(step, flush=True)


if __name__ == "__main__":
    main()
