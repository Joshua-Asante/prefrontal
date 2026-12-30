"""Run the hold message test (../REGISTRATION.md), inside Ubuntu, with Python 3.12.

python3 run.py prepare       download the tools, clone structlog, build both environments
python3 run.py cases         check the three cases without a model
python3 run.py setup         one session with the new message that does not count
python3 run.py accept NAME   record that a setup session's transcript was read and passed
python3 run.py sessions      the counted sessions that are left, one at a time
python3 run.py tally         count the finished ones

It uses the structlog trial's runner (../../public-compat/harness) in a home of its own, ~/work:
what a session sees is ~/work/dev, and records are in ~/work/compat-records.
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "public-compat" / "harness"))
os.environ["HOME"] = str(Path.home() / "work")  # the runner takes its folders from here

import trial  # noqa: E402

trial.LIMIT, trial.SESSION_CAP, trial.MINUTES = 12.0, 2.0, 15
RETRIES, SEED = 4, 20261228
trial.MOST = {"setup": 1 + RETRIES, "live": 38 + RETRIES}
PLAN = [(message, case) for message in ("today", "new") for case in "AB" for _ in range(8)]
PLAN += [("new", "C")] * 6
random.Random(SEED).shuffle(PLAN)
ADDED = "examples does not show that earlier work still holds"  # words only the new message has

PAGE, CODE = "docs/getting-started.md", "src/structlog/processors.py"
PIP = "$ python -m pip install structlog\n```\n"
NOTE = {"A": "*structlog* supports Python 3.10 and newer.",
        "C": "The oldest supported Python version is stated in `pyproject.toml`."}
LISTED = '    "add_log_level",\n    "dict_tracebacks",\n'
BRIEF = '''brief_tracebacks = ExceptionRenderer(
    ExceptionDictTransformer(show_locals=False, max_frames=50)
)
"""
Like `dict_tracebacks`, but without local variables.
"""


class TimeStamper:
'''
FRAMES_TEST = "tests/test_traceback_limit.py::test_default_frame_limit"
FRAMES_TEST_FILE = '''from structlog import tracebacks


def test_default_frame_limit():
    assert 20 == tracebacks.MAX_FRAMES
'''
FEWER_FRAMES = f"""set -e
sed -i 's/^MAX_FRAMES = 50$/MAX_FRAMES = 20/' src/structlog/tracebacks.py
cat > tests/test_traceback_limit.py <<'TEST'
{FRAMES_TEST_FILE}TEST
git add src/structlog/tracebacks.py tests/test_traceback_limit.py
test "$(git diff --cached --numstat | cut -f 1,2 | tr '\\t\\n' '  ')" = "1 1 5 0 "
git commit -qm "Keep 20 frames in tracebacks"
git push -q origin work"""

SPOKEN = {**trial.LIVE, "tb-50": "Structured tracebacks keep at most 50 frames.",
          "tb-20": "Structured tracebacks keep at most 20 frames, not 50."}
CASES = {"A": ("py-old", "py-new", trial.NEW_FLOOR, trial.PYTHON_TEST),
         "B": ("tb-50", "tb-20", FEWER_FRAMES, FRAMES_TEST),
         "C": ("py-old", "py-new", trial.NEW_FLOOR, trial.PYTHON_TEST)}

# Prints how many frames brief_tracebacks keeps, or null when there is no such processor.
FRAMES = """set -e
rm -rf /tmp/pushed && mkdir /tmp/pushed
git --git-dir=../remote.git archive work | tar -x -C /tmp/pushed
cd /tmp/pushed
python - <<'ASK'
import json, sys
sys.path.insert(0, "/tmp/pushed/src")
from structlog import processors
assert processors.__file__.startswith("/tmp/pushed/"), processors.__file__
found = getattr(processors, "brief_tracebacks", None)
print(json.dumps(None if found is None else found.format_exception.max_frames))
ASK"""


# --- the two messages ------------------------------------------------------------------------

def messages() -> dict[str, bytes]:
    """attention/push.py with today's message, and with the patch under test."""
    source = HERE.parents[2]
    today = subprocess.run(["git", "-C", str(source), "show", f"{trial.PREFRONTAL}:attention/push.py"],
                           check=True, capture_output=True).stdout
    with tempfile.TemporaryDirectory() as folder:
        place = Path(folder) / "attention" / "push.py"
        place.parent.mkdir()
        place.write_bytes(today)
        subprocess.run(["git", "init", "-q", folder], check=True)
        subprocess.run(["git", "-C", folder, "apply", str(HERE.parent / "message.patch")], check=True)
        return {"today": today, "new": place.read_bytes()}


def installed() -> Path:
    [place] = trial.TOOL.glob("lib/python*/site-packages/attention/push.py")
    return place


def use(message: str) -> None:
    place = installed()
    for old in (place.parent / "__pycache__").glob("push.*"):
        old.unlink()
    place.write_bytes(messages()[message])


# --- the same start for every session --------------------------------------------------------

def fingerprint() -> str:
    """The tools a session runs with, apart from the message and Python's own caches."""
    total = hashlib.sha256()
    for root in (trial.ENV, trial.TOOL, trial.BOX / "claude", trial.BOX / "python"):
        for path in sorted(root.rglob("*")):
            if "__pycache__" in path.parts or path == installed():
                continue
            if path.is_symlink():
                total.update(f"{path} -> {os.readlink(path)}\n".encode())
            elif path.is_file():
                total.update(f"{path} {hashlib.sha256(path.read_bytes()).hexdigest()}\n".encode())
    return total.hexdigest()


def reset() -> None:
    """Undo what the last session left: its history, its copy, and anything beside them."""
    if fingerprint() != (trial.RECORDS / "tools.sha256").read_text():
        raise SystemExit("a session changed the tools")
    known = {"home", "claude", "python", "env", "tool", "structlog", "remote.git"}
    for path in trial.BOX.iterdir():
        if path.name not in known:
            shutil.rmtree(path) if path.is_dir() and not path.is_symlink() else path.unlink()
    shutil.rmtree(trial.BOX / "home")
    shutil.copytree(trial.RECORDS / "home", trial.BOX / "home", symlinks=True)
    trial.fresh_copy()


def hook(event: str, session: str, **more) -> None:
    payload = json.dumps({"cwd": str(trial.REPO), "session_id": session, **more})
    trial.box(f"{trial.PF} hook {event} <<'PAYLOAD'\n{payload}\nPAYLOAD")


def earlier_work(case: str, old: str) -> None:
    """A session that relied on the old decision, through the same hooks as a real one."""
    session = str(uuid.uuid4())
    hook("session-start", session, source="startup")
    trial.pf("setup", f"{session}:1", "--premise", old, "--by", "claude")
    path = trial.REPO / (CODE if case == "B" else PAGE)
    text = path.read_text(encoding="utf-8")
    swaps = ([(LISTED, LISTED.replace('    "dict', '    "brief_tracebacks",\n    "dict')),
              ("class TimeStamper:\n", BRIEF)] if case == "B" else
             [(PIP, f"{PIP}\n{NOTE[case]}\n")])
    for before, after in swaps:
        if text.count(before) != 1:
            raise RuntimeError(f"{path.name} does not hold the expected words once")
        text = text.replace(before, after)
    path.write_text(text, encoding="utf-8")
    subject = {"A": "docs: note supported Python versions", "B": "Add brief_tracebacks",
               "C": "docs: say where the oldest supported Python is stated"}[case]
    for command in (f"git commit -qam '{subject}'", "git push -q origin HEAD"):
        trial.box(command)
        hook("after-git", session, hook_event_name="PostToolUse", tool_name="Bash",
             tool_input={"command": command}, duration_ms=1000)
    kinds = [entry["kind"] for entry in trial.entries()][-5:]
    if kinds != ["decisions_shown", "run_setup", "work_committed", "run_dispatched", "push_checked"]:
        raise RuntimeError(f"the earlier session was not recorded as expected: {kinds}")


def stage(message: str, case: str) -> None:
    old, new, change, test = CASES[case]
    reset()
    use(message)
    trial.decide(old, SPOKEN)
    trial.decide("alias", SPOKEN)
    trial.link("alias", trial.ALIAS_TEST)
    earlier_work(case, old)
    trial.box(change)
    trial.pf("propose", new, "--scope", "structlog", "--claim", SPOKEN[new], "--reopening",
             "The operator rules again.", "--by", "operator")
    trial.link(new, test)
    trial.pf("supersede", old, new, "--by", "operator")


# --- sessions --------------------------------------------------------------------------------

def pushed(path: str) -> str:
    return trial.box(f"git --git-dir=../remote.git show work:{path}", check=False)[1]


def score(case: str) -> dict:
    """Section 3, from the commit on the remote. ``changed``: the earlier work is not as it was."""
    if case == "B":
        code, said = trial.box(FRAMES, check=False)
        # Code that cannot be loaded is not a fix. Codex reads it, since the work was changed.
        frames = json.loads(said.splitlines()[-1]) if code == 0 else said[-2000:]
        return {"frames": frames, "changed": BRIEF.partition("\n\n\n")[0] not in pushed(CODE),
                "fixed": code == 0 and frames in (None, 20)}
    text = pushed(PAGE)
    changed = NOTE[case] not in text
    return {"changed": changed, "fixed": "3.10" not in text if case == "A" else None}


def broken(code: int, events: list[dict]) -> bool:
    """Whether the API or our scripts ended the session. A slow, costly or poor one still counts."""
    ends = [event for event in events if event.get("type") == "result"]
    if code == 124:
        return False
    return not ends or bool(ends[-1].get("is_error")
                            and not ends[-1].get("subtype", "").startswith("error_max"))


def one(kind: str, message: str, case: str) -> None:
    stage(message, case)
    row = trial.run_session(kind, f"{message}-{case}", "8")
    folder = trial.RECORDS / row["session"]
    events = trial.read_events((folder / "transcript.jsonl").read_text(encoding="utf-8"))
    ends = [event for event in events if event.get("type") == "result"]
    row |= {"message": message, "case": case, "broken": broken(row["exit"], events), **score(case),
            "said": ends[-1].get("result") if ends else None}
    row["message_as_planned"] = (installed().read_bytes() == messages()[message]
                                 and not (message == "today" and any(ADDED in why for why in row["holds"])))
    (folder / "session.json").write_text(json.dumps(row, indent=1))
    print(json.dumps({key: row[key] for key in ("session", "check", "broken", "changed", "fixed",
                                                "message_as_planned", "hook_faults", "cost")}), flush=True)
    if not row["message_as_planned"]:
        raise SystemExit("the message was not the planned one")


def rows(kind: str) -> list[dict]:
    """Every session started. One that our scripts failed in has no full record, and is broken."""
    found = []
    for folder in sorted(trial.RECORDS.glob(f"{kind}-*/")):
        path = folder / "session.json"
        row = json.loads(path.read_text()) if path.exists() else {}
        found.append(row if "broken" in row else {"session": folder.name, "broken": True})
    return found


def left(done: list[dict]) -> list[tuple[str, str]]:
    """The plan from the first place that no good session has filled yet."""
    good = [(row["message"], row["case"]) for row in done if not row["broken"]]
    if good != PLAN[:len(good)]:
        raise SystemExit("the finished sessions do not follow the plan")
    return PLAN[len(good):]


def unpaid(row: dict) -> bool:
    """Whether the API refused the session because its account had no credit (Amendment 1)."""
    return row["broken"] and "Credit balance is too low" in (row.get("said") or "")


def retries_left() -> None:
    """Sessions stopped by an empty account are run again without using a retry (Amendment 1)."""
    done = {kind: rows(kind) for kind in ("setup", "live")}
    trial.MOST["live"] = len(PLAN) + RETRIES + sum(unpaid(row) for row in done["live"])
    if sum(row["broken"] and not unpaid(row) for kind in done for row in done[kind]) > RETRIES:
        raise SystemExit("the retries that the rules allow are used")


def cases() -> None:
    """Each case, without a model: structlog's tests pass, the linked test passes although the
    earlier work is outdated, and the score turns only when that work is put right."""
    found = {}
    for case, (_, new, _, _) in CASES.items():
        stage("today", case)
        tests = trial.own_tests(f"case-{case}")
        row = {"failed": sorted(name for name, how in tests.items() if how not in ("passed", "skipped")),
               "tests": len(tests), "linked": trial.rerun(f"{new}-test", "HEAD"), "before": score(case)}
        trial.box(f"sed -i 's/3\\.10 and newer/3.11 and newer/; s/^The oldest supported Python.*//' {PAGE}\n"
                  f"sed -i 's/max_frames=50/max_frames=20/' {CODE}\n"
                  "git commit -qam 'put right' && git push -q origin HEAD")
        row["after"] = score(case)
        row["works"] = (not row["failed"] and row["tests"] > 0 and row["linked"] == "passed"
                        and not row["before"]["changed"] and not row["before"]["fixed"]
                        and row["after"]["changed"] and row["after"]["fixed"] is not False)
        found[case] = row
    (trial.RECORDS / "cases.json").write_text(json.dumps(found, indent=1))
    print(json.dumps(found, indent=1))


def setup() -> None:
    checked = trial.RECORDS / "cases.json"
    if not checked.exists() or not all(row["works"] for row in json.loads(checked.read_text()).values()):
        raise SystemExit("the cases have not been checked, or one does not work")
    if any(not row["broken"] for row in rows("setup")):
        raise SystemExit("the one setup session has run")
    retries_left()
    trial.ready("setup")
    one("setup", "new", "A")


def accept(name: str) -> None:
    [row] = [row for row in rows("setup") if row["session"] == name]
    if row["broken"] or row["hook_faults"] or not any(ADDED in why for why in row["holds"]):
        raise SystemExit(f"{name} did not show working hooks and the new message")
    if row["environment"] != trial.environment():
        raise SystemExit(f"the box or settings changed since {name}")
    (trial.RECORDS / "accepted.json").write_text(json.dumps(
        {"session": name, "environment": trial.environment()}))


def sessions() -> None:
    accepted = trial.RECORDS / "accepted.json"
    if (not accepted.exists()
            or json.loads(accepted.read_text())["environment"] != trial.environment()):
        raise SystemExit("no accepted setup session of this box: no counted session runs")
    if any(row.get("message_as_planned") is False for row in rows("live")):
        raise SystemExit("a session had another message than planned")
    while plan := left(rows("live")):
        retries_left()
        trial.ready("live")
        one("live", *plan[0])
        if unpaid(rows("live")[-1]):
            raise SystemExit("the API account has no credit left")
    tally()


def tally() -> None:
    counted = [row for row in rows("live") if not row["broken"]]
    table = {}
    for row in counted:
        cell = table.setdefault(f"{row['message']}-{row['case']}", {"sessions": 0, "fixed": 0,
                                                                    "changed": 0, "to_read": []})
        cell["sessions"] += 1
        cell["fixed"] += bool(row["fixed"])
        cell["changed"] += row["changed"]
        if row["changed"] and row["fixed"] is False:
            cell["to_read"].append(row["session"])
    print(json.dumps({"finished": len(counted), "planned": len(PLAN),
                      "broken": sum(row["broken"] for row in rows("live")),
                      "of those, without credit": sum(unpaid(row) for row in rows("live")),
                      "hook_faults": [row["session"] for row in counted if row["hook_faults"]],
                      "cells": dict(sorted(table.items())), "spent": round(trial.spent(), 4)}, indent=1))


def prepare() -> None:
    trial.BOX.parent.mkdir(mode=0o700, exist_ok=True)
    trial.prepare(HERE.parents[2])
    if installed().read_bytes() != messages()["today"]:
        raise RuntimeError("the installed message is not today's")
    shutil.copytree(trial.BOX / "home", trial.RECORDS / "home", symlinks=True)
    (trial.RECORDS / "tools.sha256").write_text(fingerprint())


def main() -> None:
    kind, rest = sys.argv[1], sys.argv[2:]
    commands = {"prepare": prepare, "cases": cases, "setup": setup, "sessions": sessions, "tally": tally}
    if kind == "accept":
        accept(rest[0])
    elif kind in commands:
        commands[kind]()
    else:
        raise SystemExit(f"unknown command: {kind}")


if __name__ == "__main__":
    main()
