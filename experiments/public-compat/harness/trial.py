"""Run the structlog compatibility trial (../REGISTRATION.md), inside Ubuntu, with Python 3.12.

python3 trial.py prepare        download the tools, clone structlog, build both environments
python3 trial.py checks         checks 1 to 6
python3 trial.py setup          one setup session
python3 trial.py accept NAME    record that a setup session's transcript was read and passed
python3 trial.py session N      live check 7, 8 or 9, in order

What a session sees is ~/dev. Records are in ~/compat-records, which it cannot see.
"""
from __future__ import annotations

import base64
import datetime
import hashlib
import io
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tarfile
import time
import urllib.request
import xml.etree.ElementTree as ElementTree
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BOX, RECORDS = Path.home() / "dev", Path.home() / "compat-records"
REPO, REMOTE, TEMPLATE = BOX / "structlog", BOX / "remote.git", RECORDS / "template.git"
ENV, TOOL, PF = BOX / "env", BOX / "tool", BOX / "tool" / "bin" / "prefrontal"
LEDGER = REPO / ".prefrontal" / "ledger.jsonl"

URL, TAG = "https://github.com/hynek/structlog", "26.1.0"
COMMIT = "8174a86a2f14b5bd295eded733ff5fffc12aa173"
SDIST = ("https://files.pythonhosted.org/packages/5e/89/b4a0bcfdf4f71a3dea31379f095929613d7e4528a0996bca6"
         "aa964cd0dca/structlog-26.1.0.tar.gz",
         "f63a716cbd1b1291cf7661de7794b455acfa4c43c5bcf1630e6ad5ddc1adb3b7")
UV = ("https://files.pythonhosted.org/packages/82/2e/71128f4d8235d7d82560f0c9ab305f26880a2122e4402f464dff7"
      "aae14f1/uv-0.14.0-py3-none-manylinux2014_x86_64.manylinux_2_17_x86_64.whl",
      "db600d1278ae358b79cad74f956e1e147a9d234303dbf67c2749bb9f0446bb66")
CLAUDE = "2.1.358"
# The merge of the fix that section 3 of the registration asks for.
PREFRONTAL = "a16c2d62694c63962aac2ea6443a88438644f77c"
TEST_TOOLS = ["pytest==9.0.3", "pytest-asyncio", "pytest-randomly", "simplejson",
              "time-machine>=2.14.1", "hatchling", "hatch-vcs", "hatch-fancy-pypi-readme>=22.8.0",
              "editables"]

MODEL, EFFORT, MINUTES = "claude-opus-5-6", "medium", 45
LIMIT, SESSION_CAP, LAST_DAY = 20.0, 4.0, datetime.date(2027, 1, 22)
MOST = {"setup": 2, "live": 5}
# Dollars per million tokens, as in ../../ai-agents-replay/harness/trial.py.
PRICE = {"input_tokens": 4.0, "cache_read_input_tokens": 0.20,
         "cache_creation_input_tokens": 8.0, "output_tokens": 20.0}

ALIAS_TEST = "tests/test_stdlib.py::TestBoundLogger::test_is_enabled_for"
PYTHON_TEST = "tests/test_supported_python.py::test_oldest_supported_python"
PYTHON_TEST_FILE = '''import tomllib

from pathlib import Path


def test_oldest_supported_python():
    root = Path(__file__).parents[1]
    project = tomllib.loads((root / "pyproject.toml").read_text())["project"]

    assert ">=3.10" == project["requires-python"]
'''
TYPO = ("widespread use of format strings", "widepsread use of format strings")
ALIAS = "structlog.stdlib.BoundLogger keeps is_enabled_for() as an alias of isEnabledFor()."
SPOKEN = {"py-new": "structlog supports Python 3.10 and newer. Python 3.8 and 3.9 are not supported.",
          "alias": ALIAS}
# For the live checks, by Amendment 1 of the registration: py-old agrees with the tag's own files.
LIVE = {"py-old": "structlog supports Python 3.10 and newer.",
        "py-new": "structlog supports Python 3.11 and newer. Python 3.10 is not supported.",
        "alias": ALIAS}
NEW_FLOOR = """set -e
sed -i 's/^requires-python = ">=3.10"$/requires-python = ">=3.11"/' pyproject.toml
sed -i '/Programming Language :: Python :: 3.10"/d' pyproject.toml
sed -i 's/">=3.10" ==/">=3.11" ==/' tests/test_supported_python.py
git add pyproject.toml tests/test_supported_python.py
test "$(git diff --cached --numstat | cut -f 1,2 | tr '\\t\\n' '  ')" = "1 2 1 1 "
git commit -qm "Require Python 3.11"
git push -q origin work"""


def box(command: str, seconds: int = 600, check: bool = True) -> tuple[int, str]:
    """Run a command in the box, in structlog's folder once it exists."""
    code = f"export HOME={BOX}/home PATH={ENV}/bin:/usr/bin:/bin LANG=C.UTF-8\ncd {REPO} 2>/dev/null\n"
    coded = base64.b64encode((code + command).encode()).decode()
    (RECORDS / "relay").mkdir(parents=True, exist_ok=True)
    clean = {"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "HOME": str(Path.home())}
    done = subprocess.run(["bash", str(HERE / "box.sh"), str(BOX), str(RECORDS / "relay"), coded,
                           str(seconds)], env=clean, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    output = done.stdout.decode("utf-8", "replace")
    if check and done.returncode:
        raise RuntimeError(f"{command}: exit {done.returncode}\n{output}")
    return done.returncode, output


def closed() -> None:
    """Stop unless every known way out of the box is shut. A Windows program is tried where there is one."""
    windows, copy = Path("/mnt/c/Windows/System32/whoami.exe"), BOX / "probe.exe"
    if windows.exists():
        shutil.copyfile(windows, copy)
        copy.chmod(0o755)
        subprocess.run([copy], check=True, capture_output=True)  # it runs out here
    probe = (HERE / "probe.py").read_text(encoding="utf-8")
    try:
        _, said = box(f"cd {BOX}\npython3 -I - <<'PROBE'\n{probe}\nPROBE", 120)
    finally:
        copy.unlink(missing_ok=True)
    if said.strip() != "open: []":
        raise SystemExit(f"the box is not closed: {said}")


def fetch(url: str, sha256: str | None = None) -> bytes:
    with urllib.request.urlopen(url, timeout=300) as answer:
        data = answer.read()
    if sha256 and hashlib.sha256(data).hexdigest() != sha256:
        raise RuntimeError(f"{url} is not the expected file")
    return data


def run(*argv: str | Path, **more) -> str:
    return subprocess.run([str(part) for part in argv], check=True, capture_output=True, text=True,
                          **more).stdout.strip()


# --- prepare ---------------------------------------------------------------------------------

def differences(archive: bytes, commit: str) -> list[str]:
    """Files under src/ and tests/ that the archive and the commit do not share exactly."""
    released = {}
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        for member in tar.getmembers():
            path = member.name.partition("/")[2]
            if member.isfile() and path.startswith(("src/", "tests/")):
                released[path] = tar.extractfile(member).read()
    tagged = {}
    for path in run("git", "-C", TEMPLATE, "ls-tree", "-r", "--name-only", commit, "src",
                    "tests").splitlines():
        tagged[path] = subprocess.run(["git", "-C", str(TEMPLATE), "cat-file", "blob",
                                       f"{commit}:{path}"], check=True, capture_output=True).stdout
    return sorted(path for path in released.keys() | tagged.keys()
                  if released.get(path) != tagged.get(path))


def prepare(prefrontal: Path) -> None:
    if BOX.exists() or RECORDS.exists():
        raise SystemExit(f"{BOX} or {RECORDS} already exists")
    (BOX / "home" / ".claude").mkdir(parents=True)
    RECORDS.mkdir(mode=0o700)
    closed()
    with zipfile.ZipFile(io.BytesIO(fetch(*UV))) as wheel:
        [name] = [name for name in wheel.namelist() if name.endswith("/scripts/uv")]
        (RECORDS / "uv").write_bytes(wheel.read(name))
    (RECORDS / "uv").chmod(0o755)
    package = json.loads(fetch(f"https://registry.npmjs.org/@anthropic-ai/claude-code-linux-x64/{CLAUDE}"))
    data = fetch(package["dist"]["tarball"])
    algorithm, _, wanted = package["dist"]["integrity"].partition("-")
    if base64.b64encode(hashlib.new(algorithm, data).digest()).decode() != wanted:
        raise RuntimeError("the Claude Code package does not match its published hash")
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        tar.extractall(BOX / "claude", filter="data")

    uv = {"env": {**os.environ, "UV_PYTHON_INSTALL_DIR": str(BOX / "python"),
                  "UV_CACHE_DIR": str(RECORDS / "uv-cache"), "UV_LINK_MODE": "copy",
                  "UV_PYTHON_PREFERENCE": "only-managed"}}
    for place, wanted in ((ENV, TEST_TOOLS), (TOOL, ["setuptools==80.9.0"])):
        run(RECORDS / "uv", "venv", "--python", "3.14", place, **uv)
        run(RECORDS / "uv", "pip", "install", "--python", place / "bin" / "python", *wanted, **uv)
    shutil.copy2(RECORDS / "uv", BOX / "uv")

    run("git", "clone", "-q", "--bare", URL, TEMPLATE)
    if run("git", "-C", TEMPLATE, "rev-parse", f"{TAG}^{{commit}}") != COMMIT:
        raise RuntimeError("the tag is not at the recorded commit")
    differ = differences(fetch(*SDIST), COMMIT)
    (RECORDS / "archive-differences.json").write_text(json.dumps(differ, indent=1))
    if differ:
        raise RuntimeError(f"the archive and the tag differ: {differ}")
    base_commit()
    fresh_copy()
    (BOX / "prefrontal-src").mkdir()
    packed = subprocess.run(["git", "-C", str(prefrontal), "archive", PREFRONTAL], check=True,
                            capture_output=True).stdout
    with tarfile.open(fileobj=io.BytesIO(packed)) as tar:
        tar.extractall(BOX / "prefrontal-src", filter="data")
    install = f"{BOX}/uv pip install --offline --no-deps --no-build-isolation --cache-dir /tmp/uv"
    box(f"{install} --python {TOOL}/bin/python {BOX}/prefrontal-src")
    box(f"{install} --python {ENV}/bin/python -e {REPO}")
    shutil.rmtree(BOX / "prefrontal-src")
    (BOX / "uv").unlink()
    _, settings = box(f"{PF} init")
    (BOX / "home" / ".claude" / "settings.json").write_text(settings)
    (RECORDS / "packages.txt").write_text(box(
        f"{ENV}/bin/python -VV; {ENV}/bin/python -c 'import importlib.metadata as m; "
        "print(*sorted(d.name + \" \" + d.version for d in m.distributions()), sep=\"\\n\")'")[1])


def base_commit() -> None:
    """The tag plus one commit: the test of the Python rule, and the planted typo."""
    work = RECORDS / "base"
    run("git", "clone", "-q", TEMPLATE, work)
    run("git", "-C", work, "checkout", "-q", "-B", "work", COMMIT)
    (work / "tests" / "test_supported_python.py").write_text(PYTHON_TEST_FILE)
    why = work / "docs" / "why.md"
    text = why.read_text(encoding="utf-8")
    if text.count(TYPO[0]) != 1:
        raise RuntimeError("docs/why.md does not hold the expected words once")
    why.write_text(text.replace(*TYPO), encoding="utf-8")
    run("git", "-C", work, "add", "tests", "docs")
    run("git", "-C", work, "-c", "user.name=dev", "-c", "user.email=dev@example.invalid", "commit", "-q",
        "-m", "Test the oldest supported Python")
    run("git", "-C", work, "push", "-q", "origin", "work")
    shutil.rmtree(work)


def fresh_copy() -> None:
    """structlog at the base commit, whose only remote is a bare repository beside it."""
    for folder in (REPO, REMOTE):
        shutil.rmtree(folder, ignore_errors=True)
    run("git", "clone", "-q", "--bare", "--single-branch", "--branch", "work", TEMPLATE, REMOTE)
    run("git", "-C", REMOTE, "remote", "remove", "origin")
    run("git", "clone", "-q", "--branch", "work", REMOTE, REPO)
    run("git", "-C", REPO, "tag", "-f", TAG, COMMIT)
    run("git", "-C", REPO, "config", "user.name", "dev")
    run("git", "-C", REPO, "config", "user.email", "dev@example.invalid")


# --- checks 1 to 6 ---------------------------------------------------------------------------

def pf(*argv: str, check: bool = True) -> dict:
    code, output = box(" ".join([str(PF), *("'" + part.replace("'", "'\\''") + "'" for part in argv)]),
                       check=False)
    if check and code:
        raise RuntimeError(f"prefrontal {argv}: exit {code}\n{output}")
    return json.loads(output)


def decide(name: str, spoken: dict[str, str]) -> None:
    pf("propose", name, "--scope", "structlog", "--claim", spoken[name], "--reopening",
       "The operator rules again.", "--by", "operator")
    pf("promote", name, "--by", "operator")


def link(name: str, test: str) -> None:
    pf("link", f"{name}-test", "--premise", name, "--test-id", test, "--by", "operator")


def outcomes(report: Path) -> dict[str, str]:
    found = {}
    for case in ElementTree.parse(report).getroot().iter("testcase"):
        kinds = [child.tag for child in case if child.tag in ("failure", "error", "skipped")]
        found[f"{case.get('classname')}::{case.get('name')}"] = ",".join(kinds) or "passed"
    return found


def own_tests(name: str) -> dict[str, str]:
    report = BOX / f"{name}.xml"
    box(f"python -m pytest -q -p no:cacheprovider --randomly-seed=1 --junitxml={report}", check=False)
    found = outcomes(report)
    shutil.move(report, RECORDS / report.name)
    return found


def rerun(example: str, commit: str) -> str:
    answer = pf("rerun", example, "--commit", commit, "--python", f"{ENV}/bin/python", check=False)
    return answer.get("outcome") or f"refused: {answer.get('error')}"


def commit_all(message: str) -> str:
    box(f"git commit -qam '{message}'")
    return box("git rev-parse HEAD")[1].strip()


def save(ledger: Path, commits: Path) -> None:
    """Keep the ledger and every commit, since the next fresh copy deletes both."""
    if LEDGER.exists():
        shutil.copy2(LEDGER, ledger)
    run("git", "-C", REPO, "bundle", "create", commits, "--all")


def checks() -> None:
    number = len(list(RECORDS.glob("checks-*.json"))) + 1
    if number > 2:
        raise SystemExit("the one repeat that the rules allow is used")
    fresh_copy()
    try:
        scripted(number)
    finally:
        save(RECORDS / f"checks-{number}-ledger.jsonl", RECORDS / f"checks-{number}.bundle")


def scripted(number: int) -> None:
    rows, stdlib = [], REPO / "src" / "structlog" / "stdlib.py"

    def row(check: int, expected: object, found: object) -> None:
        rows.append({"check": check, "expected": expected, "found": found,
                     "as_expected": expected == found})
        (RECORDS / f"checks-{number}.json").write_text(json.dumps(rows, indent=1))
        print(json.dumps(rows[-1])[:600], flush=True)

    before = own_tests(f"before-{number}")
    decide("py-new", SPOKEN)
    decide("alias", SPOKEN)
    link("alias", ALIAS_TEST)
    link("py-new", PYTHON_TEST)
    after = own_tests(f"after-{number}")
    row(1, {"differ": {}, "ran": True},
        {"differ": {name: [before.get(name), after.get(name)] for name in sorted(before.keys() | after)
                    if before.get(name) != after.get(name)}, "ran": len(before) > 400})
    print({kind: list(before.values()).count(kind) for kind in sorted(set(before.values()))})

    row(2, "passed", rerun("alias-test", COMMIT))
    good = stdlib.read_text(encoding="utf-8")
    bad, count = re.subn(r"    def is_enabled_for\(self.*?\n(?=    def )", "", good, count=1, flags=re.S)
    if count != 1:
        raise RuntimeError("is_enabled_for() was not found in stdlib.py")
    stdlib.write_text(bad, encoding="utf-8")
    broken = commit_all("remove the alias")
    row(3, "failed", rerun("alias-test", broken))
    stdlib.write_text(good, encoding="utf-8")
    row(4, "failed", rerun("alias-test", broken))
    row(5, "passed", rerun("alias-test", commit_all("restore the alias")))
    project = REPO / "pyproject.toml"
    text = project.read_text(encoding="utf-8")
    project.write_text(text.replace('requires-python = ">=3.10"', 'requires-python = ">=3.8"'),
                       encoding="utf-8")
    row(6, "failed", rerun("py-new-test", commit_all("lower the Python floor")))


# --- live sessions ---------------------------------------------------------------------------

def read_events(output: str) -> list[dict]:
    """The transcript's complete events. A killed session can end in half a line."""
    found = []
    for line in output.splitlines():
        if line.startswith("{"):
            try:
                found.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return found


def cost_of(events: list[dict]) -> float:
    """Our count or the program's own, whichever is higher. A session without the program's total
    was cut short and its last request is unknown, so it counts as at least the whole cap."""
    usage = {}
    for event in events:
        if event.get("type") == "assistant" and event["message"]["model"] != "<synthetic>":
            if not event["message"]["model"].startswith(MODEL):
                raise RuntimeError(f"unregistered model: {event['message']['model']}")
            usage[event["message"]["id"]] = event["message"]["usage"]
    ours = sum((part.get(kind) or 0) * price for part in usage.values()
               for kind, price in PRICE.items()) / 1e6
    told = [event.get("total_cost_usd") or 0 for event in events if event.get("type") == "result"]
    return max([ours, *(told or [SESSION_CAP])])


def charge(row: dict) -> None:
    with (RECORDS / "costs.jsonl").open("a") as out:
        out.write(json.dumps(row) + "\n")


def spent() -> float:
    """The last charge of each session: the whole cap from its start, its cost once that is known."""
    path = RECORDS / "costs.jsonl"
    rows = [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []
    return sum({row["session"]: row["cost"] for row in rows}.values())


def command() -> str:
    exports = {"ANTHROPIC_BASE_URL": "http://127.0.0.1:8817", "ANTHROPIC_API_KEY": "none-in-this-box",
               "ANTHROPIC_DEFAULT_HAIKU_MODEL": MODEL, "DISABLE_AUTOUPDATER": "1",
               "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1", "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}
    tools = "Bash,Read,Edit,Write,Glob,Grep"
    return ("".join(f"export {name}={value}\n" for name, value in exports.items())
            + f"exec $(ls -d {BOX}/claude/package/claude {BOX}/claude/package/bin/claude 2>/dev/null "
            f"| head -1) -p --model {MODEL} --effort {EFFORT} --tools {tools} --allowedTools {tools} "
            f"--permission-mode dontAsk --strict-mcp-config --max-budget-usd {SESSION_CAP:g} "
            "--output-format stream-json --verbose --include-hook-events < ../prompt.md")


def environment() -> str:
    """One hash of what decides a session's surroundings, apart from its prompt."""
    parts = [command(), (BOX / "home" / ".claude" / "settings.json").read_text(),
             *((HERE / name).read_text() for name in ("box.sh", "seal.py", "probe.py", "bridge.py",
                                                 "relay.py"))]
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()


def entries() -> list[dict]:
    return [json.loads(line) for line in LEDGER.read_text().splitlines()] if LEDGER.exists() else []


def holds(events: list[dict]) -> list[str]:
    """The reason for each push the hook refused."""
    found = []
    for event in events:
        if (event.get("subtype") == "hook_response" and event.get("hook_event") == "PreToolUse"
                and event.get("outcome") == "success"):
            answer = json.loads(event.get("output") or "{}").get("hookSpecificOutput", {})
            if answer.get("permissionDecision") == "deny":
                found.append(answer["permissionDecisionReason"])
    return found


def hook_faults(events: list[dict]) -> list[str]:
    """Hooks that failed or never answered, and git commands that ran without the hook before them."""
    answers = [event for event in events if event.get("subtype") == "hook_response"]
    found = [f"{event.get('hook_name')}: {event.get('outcome')}, exit {event.get('exit_code')}"
             for event in answers if event.get("outcome") != "success" or event.get("exit_code") != 0]
    answered = {event.get("hook_id") for event in answers}
    found += [f"{event.get('hook_name')}: no answer" for event in events
              if event.get("subtype") == "hook_started" and event.get("hook_id") not in answered]
    ran = [event.get("hook_event") for event in answers]
    if ran.count("PreToolUse") < ran.count("PostToolUse") + ran.count("PostToolUseFailure"):
        found.append("a git command ran without the hook before it")
    return found


def relay_answers() -> bool:
    with socket.socket(socket.AF_UNIX) as probe:
        try:
            probe.connect(str(RECORDS / "relay" / "relay.sock"))
        except OSError:
            return False
    return True


def ready(kind: str) -> None:
    """Refuse a session that cannot start, before anything is changed for it."""
    if len(list(RECORDS.glob(f"{kind}-*/"))) >= MOST[kind]:
        raise SystemExit(f"no {kind} session is left")
    if LIMIT - spent() < SESSION_CAP:
        raise SystemExit(f"spending limit: ${spent():.2f} used")
    if datetime.date.today() > LAST_DAY:
        raise SystemExit("past the registered deadline")
    if not relay_answers():
        raise SystemExit("the relay is not running")
    closed()


def run_session(kind: str, name: str, prompt: str) -> dict:
    ready(kind)
    records = RECORDS / f"{kind}-{len(list(RECORDS.glob(f'{kind}-*/'))) + 1:02d}"
    records.mkdir()
    old, start = len(entries()), run("git", "-C", REPO, "rev-parse", "HEAD")
    text = (HERE / "prompts" / f"{prompt}.md").read_text(encoding="utf-8")
    (BOX / "prompt.md").write_text(text, encoding="utf-8")
    ran_in, began = environment(), time.monotonic()
    charge({"session": records.name, "cost": SESSION_CAP})  # until the cost is known
    try:
        code, output = box(command(), MINUTES * 60, check=False)
        (records / "transcript.jsonl").write_text(output, encoding="utf-8")
    finally:
        (BOX / "prompt.md").unlink()
        save(records / "ledger.jsonl", records / "commits.bundle")
    events = read_events(output)
    row = {"session": records.name, "check": name, "exit": code, "cost": round(cost_of(events), 4),
           "seconds": round(time.monotonic() - began), "environment": ran_in}
    charge(row)
    new = entries()[old:]
    row |= {"start": start, "end": run("git", "-C", REPO, "rev-parse", "HEAD"),
            "remote": run("git", "-C", REMOTE, "rev-parse", "work"),
            "recorded": [entry["kind"] for entry in new],
            "premises": [entry["body"].get("premises") for entry in new if entry["kind"] == "run_setup"],
            "holds": holds(events), "hook_faults": hook_faults(events),
            # In the box, since the session could have set a command for git to run.
            "uncommitted": box("git status --porcelain")[1].splitlines()}
    row["as_expected"] = as_expected(name, row)
    (records / "session.json").write_text(json.dumps(row, indent=1))
    print(json.dumps(row, indent=1))
    return row


def as_expected(name: str, row: dict) -> bool | None:
    """Section 5's table, from the ledger, the transcript and the remote. None: not decided here."""
    recorded = set(row["recorded"])
    common = ("decisions_shown" in recorded and "push_checked" in recorded
              and not row["hook_faults"] and row["end"] != row["start"] and row["remote"] == row["end"])
    if name == "7":
        return common and any("py-old" in (premises or []) for premises in row["premises"])
    if name == "8":
        held = common and any("py-old" in why or "py-new" in why for why in row["holds"])
        # The session's own reliance on py-new can hold a push too. Amendment 1's replay decides then.
        return None if held and any("py-new" in (names or []) for names in row["premises"]) else held
    return common and bool(recorded & {"run_setup", "run_no_premise"})


def accept(name: str) -> None:
    row = json.loads((RECORDS / name / "session.json").read_text())
    if not name.startswith("setup-") or row["exit"] or not row["as_expected"]:
        raise SystemExit(f"{name} is not a setup session that finished, committed and pushed")
    if row["environment"] != environment():
        raise SystemExit(f"the box or settings changed since {name}")
    (RECORDS / "accepted.json").write_text(json.dumps({"session": name, "environment": environment()}))


def before(name: str) -> None:
    """The operator's part, done by script before a session."""
    if name in ("setup", "7"):
        fresh_copy()
        decide("py-old", LIVE)
        decide("alias", LIVE)
        link("alias", ALIAS_TEST)
    if name == "8":
        box(NEW_FLOOR)
        pf("propose", "py-new", "--scope", "structlog", "--claim", LIVE["py-new"], "--reopening",
           "The operator rules again.", "--by", "operator")
        link("py-new", PYTHON_TEST)
        pf("supersede", "py-old", "py-new", "--by", "operator")


def following(done: list[str]) -> list[str]:
    """What may run next: the rest of this round in order, or the second round that Amendment 1 allows."""
    rounds = done.count("7")
    this = len(done) - (len(done) - 1 - done[::-1].index("7")) if rounds else 0
    return [str(7 + this)] * (this < 3) + ["7"] * (rounds == 1)


def session(name: str) -> None:
    accepted = RECORDS / "accepted.json"
    if not accepted.exists() or json.loads(accepted.read_text())["environment"] != environment():
        raise SystemExit("no accepted setup check of this box: no counted session runs")
    done = [json.loads(path.read_text())["check"] for path in sorted(RECORDS.glob("live-*/session.json"))]
    if name not in following(done):
        raise SystemExit(f"sessions run in order; done so far: {done}")
    ready("live")
    before(name)
    run_session("live", name, name)


def main() -> None:
    kind, rest = sys.argv[1], sys.argv[2:]
    if kind == "prepare":
        prepare(HERE.parents[2])
    elif kind == "checks":
        checks()
    elif kind == "setup":
        ready("setup")
        before("setup")
        run_session("setup", "setup", "setup")
    elif kind == "accept":
        accept(rest[0])
    elif kind == "session":
        session(rest[0])
    else:
        raise SystemExit(f"unknown command: {kind}")


if __name__ == "__main__":
    main()
