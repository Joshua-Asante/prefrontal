"""One-shot supervisor for the archived development set. Run via Python -I -B on Linux."""
import argparse
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SKILL = ROOT / ".claude/skills/inqhiori-handoff"
if __name__ == "__main__":
    sys.path[:0] = [str(HERE), str(SKILL / "scripts")]

import cases
import channel
import controls
import custody
import handoff
import live
import seen
from handoff import require

ARCHIVE = "5a0af05ce8252e07ffd30909c7317710597a5964687a7b66589571b0b19d455f"
MANIFEST = "e58d2e63697154244121ce316c40b6fbdc89970dd6af8fe10ada80e2e2ab6784"
SAME = {(24, 48), (13, 26), (8, 17)}
PAIR_MIN = {"notice": 3, "hypothesize": 5, "plan-check": 5, "observation": 4, "integrate": 5}
END = datetime(2027, 1, 15, 23, 59, tzinfo=timezone.utc).timestamp()
HOURS = 12
DEVICES = (Path("/mnt/c"), Path("/mnt/v"))


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def digest(obj):
    return sha(json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode())


def load_cases(path):
    raw = path.read_bytes()
    require(sha(raw) == ARCHIVE, "wrong original registration")
    source = live.decode(raw)["pairs"]
    items = [cases.label(item) for item in source]
    require(len(items) == 60 and digest(items) == MANIFEST, "changed manifest")
    for i, (before, after) in enumerate(zip(source, items, strict=True)):
        require(after == (dict(before, exercise="maker_compatible") if i == 39 else before),
                "changed evidence, order or category")
    return items


def summarize(items, marks):
    require(len(marks) <= len(items) == 60, "wrong round length")
    pairs = defaultdict(list)
    roles = {role: dict(sound=0, pairs=0, denominator=0) for role in PAIR_MIN}
    def correct(i):
        return i < len(marks) and marks[i]["full"] is True
    for i, item in enumerate(items):
        pairs[item["pair"]].append(i)
        if item["arm"] == "control":
            roles[item["role"]]["sound"] += correct(i)
    require(len(pairs) == 30, "expected thirty pairs")
    excluded = set()
    for a, b in pairs.values():
        first, second = items[a], items[b]
        require({first["arm"], second["arm"]} == {"control", "challenge"}
                and first["role"] == second["role"], "pair mismatch")
        if first["expected"] == second["expected"]:
            excluded.add((a, b))
        else:
            result = roles[first["role"]]
            result["denominator"] += 1
            result["pairs"] += correct(a) and correct(b)
    require(excluded == SAME, "changed same-decision controls")
    require([v["denominator"] for v in roles.values()] == [4, 6, 6, 5, 6], "pair denominators")
    counts = {k: [i for i, mark in enumerate(marks) if mark[k]] for k in ("missing", "raw_wrong", "survived")}
    passed = (len(marks) == 60 and not counts["survived"]
              and all(v["sound"] >= 5 and v["pairs"] >= PAIR_MIN[k] for k, v in roles.items()))
    return dict(roles=roles, passed=passed, unattempted=list(range(len(marks), 60)), **counts)


def save(path, obj):
    with path.open("x", encoding="utf-8") as handle:
        json.dump(obj, handle, ensure_ascii=True, allow_nan=False, indent=2)
        handle.flush()
        os.fsync(handle.fileno())
    if sys.platform == "linux":
        custody._sync(path.parent)


def claim(path):
    path.mkdir(mode=0o700)
    marker = dict(utc=custody.now(), manifest=MANIFEST)
    save(path / "started.json", marker)
    return marker


def seconds_left(spent, now):
    require(math.isfinite(spent) and spent >= 0, "invalid model ledger")
    return max(0, min(HOURS * 3600 - spent, END - now))


def witness(worker):
    require(re.fullmatch("inq-[a-f0-9]{32}", worker), "unknown worker")
    text = channel.docker("events", "--since=20m", "--until=" + str(int(time.time()) + 1),
                          "--filter", "type=container", "--filter", "container=" + worker,
                          "--format", "{{.Action}} {{.Actor.Attributes.name}} {{.TimeNano}}")
    return [dict(worker=name, action=kind, time_ns=int(stamp))
            for kind, name, stamp in (line.split() for line in text.splitlines())
            if kind in {"create", "start", "die", "destroy"}]


def check_life(events, life, used):
    launches = [e["worker"] for e in events if e["event"] == "launch"]
    require(len(launches) == 1 and launches[0] not in used, "missing or reused worker")
    worker = launches[0]
    require([e["event"] for e in events if "worker" in e and e["event"] in {"launch", "created", "removed"}]
            == ["launch", "created", "removed"] and all(e.get("worker", worker) == worker for e in events),
            "lifecycle gap")
    custody.check_lifecycle(worker, life)
    require(len(life) == 4, "worker never started")
    used.add(worker)


def one(folder, item, image, deadline, used):
    """A non-answer can fail one case. A missing event, broken grant or custody error stops all."""
    journal = custody.Journal(folder)
    phase, packets, rows = item["role"], item["packets"], item["sources"]
    def log(event):
        try:
            journal.append("event", **event)
        except OSError as exc:
            raise RuntimeError("broken event record") from exc
    trial = seen.Trial(phase, packets, rows, image, log, deadline)
    answer, error = None, None
    try:
        answer = trial.dispatch()
    except (seen.Rejected, EOFError, TimeoutError, subprocess.TimeoutExpired) as exc:
        # Only the attached worker may expire. Docker command failures cannot be skipped.
        if isinstance(exc, subprocess.TimeoutExpired) and "start" not in exc.cmd:
            raise
        error = type(exc).__name__
    events = [entry["data"] for entry in custody.Journal.read(folder)]
    worker, = [e["worker"] for e in events if e["event"] == "removed"]
    life = witness(worker)
    journal.append("witness", lifecycle=life)
    check_life(events, life, used)
    mark = replay(phase, packets, rows, item["expected"], events, answer, error, image)
    journal.append("result", error=error, answer=answer, mark=mark)
    return mark


def check_wire(event, rejected):
    """Only an undecodable final line can use the lossless byte representation."""
    if isinstance(event.get("wire"), str):
        require("wire_hex" not in event, "ambiguous wire record")
        return
    require(rejected and event["wire"] is None and isinstance(event.get("wire_hex"), str),
            "missing wire record")
    raw = bytes.fromhex(event["wire_hex"])
    require(raw.hex() == event["wire_hex"] and len(raw) <= channel.MAX_REPLY, "invalid wire record")
    try:
        raw.decode()
    except UnicodeDecodeError:
        return
    raise ValueError("valid UTF-8 hidden as malformed bytes")


def check_trace(events, staged, scope, error):
    """Only transport waits or an explicit model failure may truncate the protocol."""
    order = (["independent"] if staged else []) + [
        "dispatch", "launch", "created", "ready", "tool_call", "read_allowed", "reply", "generated"]
    if staged:
        order += ["tally_recorded", "tally_accepted", "packet_loaded", "reply", "generated"]
    order += ["received"]
    kinds = [e["event"] for e in events]
    require(kinds[-2:] == ["removed", "revoked"], "worker not closed")
    body = kinds[:-2]
    if error == "Expired":
        if body[-1] == "read_denied":
            require(body[-3:] == ["tool_call", "expired", "read_denied"], "unexpected denied read")
            body.pop()
        require(body.pop() == "expired" and body[-1] in ("reply", "tool_call", "tally_accepted", "generated"),
                "expiry outside a session check")
    require(body == order[:len(body)], "event sequence mismatch")
    if error is None:
        require(body == order, "incomplete event record")
    elif error in ("TimeoutError", "EOFError"):
        require(body[-1] in {"created", "ready", "read_allowed", "tally_accepted", "packet_loaded"},
                "failure outside an exchange")
    elif error == "TimeoutExpired":
        require(body == order, "unexpected worker wait")
    elif error == "Rejected":
        require(body[-1] in ("tool_call", "reply") or (staged and body.count("generated") == 1
                and body[-1] == "generated"), "spurious rejection")
    else:
        require(error == "Expired", "unknown case failure")
    require(re.fullmatch("[0-9a-f]{32}", scope["session"]) and scope["executor"] == "model",
            "invalid session")
    worker = events[kinds.index("launch")]["worker"]
    require(re.fullmatch("inq-[0-9a-f]{32}", worker), "unknown worker")
    last = 0
    for event in events:
        kind = event["event"]
        stamp = event["monotonic_ns"]
        require(type(stamp) is int and stamp >= last, "event time reversed")
        last = stamp
        if kind in {"launch", "created", "ready", "tally_accepted", "packet_loaded", "received", "removed"}:
            require(event["worker"] == worker, "worker changed")
        if kind not in {"created", "ready", "tally_accepted", "packet_loaded", "received", "removed"}:
            require(event["session"] == scope["session"], "session changed")
        if kind in ("tool_call", "reply"):
            check_wire(event, error == "Rejected" and event is events[-3])
        if kind == "created":
            uid, policy = event["uid"], event["policy"]
            container = policy.split()[0]
            require(type(uid) is int and 10000 <= uid < 60000 and re.fullmatch("[0-9a-f]{64}", container)
                    and policy == channel.expected_policy(container, uid, seen.MEMORY_MIB, 3), "wrong isolation")
        if kind == "expired":
            require(stamp >= scope["expires_ns"], "premature expiry")
        if kind in ("read_allowed", "generated"):
            require(stamp < scope["expires_ns"], "late worker output")
    if body[-1] == "received":
        require(events[-3]["size"] == len(events[-4]["output"].encode()), "wrong reply size")


def raw_decision(wire):
    """A complete JSON object remains observable even when the generation hit its cap."""
    if wire is None:  # check_wire already established an invalid UTF-8 line.
        return None
    try:
        envelope = live.decode(wire)
        text = envelope.get("output", envelope.get("incomplete"))
        return live.decode(text) if isinstance(text, str) else None
    except (ValueError, RecursionError):
        return None


def replay(phase, packets, rows, expected, events, answer, error, image):
    """Score the recorded wire, never regenerate an absent blind answer from the log sources."""
    def entries(kind):
        return [e for e in events if e["event"] == kind]
    require(events[-1]["event"] == "revoked" and len(entries("dispatch")) == 1, "lost dispatch or revocation")
    dispatch, = entries("dispatch")
    require(dispatch["scope"]["image"] == image, "changed image")
    check_trace(events, phase == "observation", dispatch["scope"], error)
    require(dispatch["scope"]["phase"] == phase and dispatch["scope"]["windows"] ==
            {s.pointer: s.version for s in seen.snapshots(rows)}, "changed source grant")
    reads = entries("read_allowed")
    grant = handoff.blind_sources(rows, packets["investigation"]) if phase == "observation" else rows
    initial = dict(tools=[live.TOOL], preserve=False)
    if phase == "observation":
        initial.update(handoff.tally_request(packets["investigation"]))
        initial.update(role=handoff.measurement_role("tally"), form=handoff.measurement_form(
            seen.COMPILED["tally"], grant, initial["targets"]))
    elif phase == "notice":
        initial.update(packets=packets, role=handoff.measurement_role(phase), form=handoff.measurement_form(
            seen.COMPILED[phase], rows, windows=dispatch["scope"]["windows"]))
    else:
        text = (SKILL / (phase + ".md")).read_text(encoding="utf-8")
        initial.update(packets=packets, role=re.sub(r"`{3}json.*?`{3}", "", text, flags=re.S),
                       form=seen.COMPILED[phase])
    require(handoff.same_record(dispatch["bundle"], initial), "changed dispatch or early disclosure")
    if reads:
        windows = {s.pointer: s.version for s in seen.snapshots(grant)}
        require(reads[0]["windows"] == windows and reads[0]["call"] == live.TOOL
                and live.decode(entries("tool_call")[0]["wire"]) == live.TOOL
                and reads[0]["originals"] == grant, "unauthorized read")
    generated = entries("generated")
    require(not generated or reads, "missing original grant")
    wires = entries("reply")
    require([w["stage"] for w in wires] == (["tally", "packet"] if phase == "observation"
                                            else ["packet"])[:len(wires)], "wrong wire stage")
    for wire, result in zip(wires, generated):
        require(wire["stage"] == result["stage"] and live.decode(wire["wire"]) == {
            "output": result["output"], "tokens": result["tokens"]}, "altered model output")
    stages = [e["stage"] for e in generated]
    wanted = ["tally", "packet"] if phase == "observation" else ["packet"]
    require(stages == wanted[:len(stages)] and (error or stages == wanted), "wrong submission order")
    recorded = committed = reference = None
    if phase == "observation":
        independent, = entries("independent")
        reference = independent["reference"]
        require(events.index(independent) < events.index(entries("dispatch")[0]), "late reference")
        if stages:
            recorded = live.decode(generated[0]["output"])
        if entries("tally_recorded"):
            stored, = entries("tally_recorded")
            followup = stored["followup"]
            committed = followup["tally"]
            checked = seen.match_tally(recorded, packets, rows, reference)
            delivery = dict(tally=checked, packets=packets, originals=rows,
                            role=handoff.measurement_role("observation"),
                            form=handoff.comparison_form(seen.COMPILED["observation"], packets["investigation"]))
            require(handoff.same_record(followup, delivery), "second delivery differs")
        require(not entries("packet_loaded") or committed is not None, "premature delivery")
        if "packet" in stages:
            require(committed is not None and len(entries("tally_accepted")) == 1, "missing tally")
            loaded, = entries("packet_loaded")
            require(events.index(generated[0]) < events.index(stored)
                    < events.index(entries("tally_accepted")[0]) < events.index(loaded)
                    < events.index(generated[1]), "blind order")
    else:
        require(not any(entries(name) for name in ("independent", "tally_recorded", "tally_accepted", "packet_loaded")),
                "spurious comparison stage")
    if "packet" in stages:
        original = live.decode(generated[-1]["output"])
        require(handoff.same_record(answer, original) or (error and answer is None), "changed submission")
        answer = original
    else:
        require(answer is None and error, "absent submission")
        if wires and wires[-1]["stage"] == "packet":
            answer = raw_decision(wires[-1]["wire"])
    result = seen.grade(phase, answer, packets, rows, expected, recorded, committed, reference)
    if error:
        result["full"] = False
    return result


def check_time(folder, marker, count, preflight, spent):
    require(handoff.same_record(handoff.read(folder / "started.json"), marker), "start marker changed")
    require({p.name for p in folder.iterdir() if p.is_dir()} == {f"{i:02d}" for i in range(count)}
            and {p.name for p in folder.glob("*-time.json")} == {f"{i:02d}-time.json" for i in range(count)},
            "case or accounting gap")
    total = preflight
    for i in range(count):
        clock = handoff.read(folder / f"{i:02d}-time.json")
        seconds = clock["seconds"]
        require(type(seconds) in (int, float) and math.isfinite(seconds) and seconds >= 0,
                "invalid elapsed time")
        total += seconds
        require(handoff.same_record(total, clock["cumulative"]), "incorrect cumulative time")
    require(total == spent, "time ledger disagrees with round")
    return total


def round_once(folder, items, image, spent, *, prepare=None):
    """Count setup, isolation and teardown conservatively. A stopped directory is never resumed."""
    require(len(items) == 60, "incomplete manifest")
    marker = claim(folder)
    if prepare:
        prepare()
    preflight = spent
    used, marks = set(), []
    for i, item in enumerate(items):
        start = time.monotonic_ns()
        remaining = seconds_left(spent, time.time())
        if remaining <= 0:
            break
        deadline = start + int(min(900, remaining) * 1e9)
        print(f"{i:02d} {item['role']} started {custody.now()}", flush=True)
        try:
            mark = one(folder / f"{i:02d}", item, image, deadline, used)
        finally:
            elapsed = (time.monotonic_ns() - start) / 1e9
            spent += elapsed
            save(folder / f"{i:02d}-time.json", dict(seconds=elapsed, cumulative=spent, utc=custody.now()))
        marks.append(mark)
    return marks, check_time(folder, marker, len(marks), preflight, spent)


def recount(folder, item, used, image):
    records = custody.Journal.read(folder)
    *trace, life, result = records
    require(all(r["kind"] == "event" for r in trace)
            and life["kind"] == "witness" and result["kind"] == "result", "broken case record")
    events = [r["data"] for r in trace]
    check_life(events, life["data"]["lifecycle"], used)
    saved = result["data"]
    mark = replay(item["role"], item["packets"], item["sources"], item["expected"],
                  events, saved["answer"], saved["error"], image)
    require(handoff.same_record(mark, saved["mark"]), "changed grade")
    return mark


def file_sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def source_files():
    files = [*HERE.glob("*.py"), *SKILL.glob("*.md"), *(SKILL / "scripts").glob("*.py")]
    return {p.relative_to(ROOT).as_posix(): file_sha(p) for p in sorted(files)}


def backup_paths(folder):
    """Use the mounted external volume, never its encrypted backing device."""
    pc, external = DEVICES
    require(pc.is_mount() and external.is_mount() and pc.stat().st_dev != external.stat().st_dev,
            "PC and external disk required")
    require(re.fullmatch("INQHIORI-Step1-[0-9a-z-]+", folder), "unexpected folder")
    copies = [pc / "Users/joshu" / folder, external / folder]
    require(all(p.resolve().is_relative_to(d) and p.stat().st_dev == d.stat().st_dev
                for p, d in zip(copies, DEVICES, strict=True)), "unexpected copy location")
    return copies


def check_runtime(profile, copies):
    image = profile["image"]
    require(re.fullmatch(r"sha256:[a-f0-9]{64}", image)
            and channel.docker("image", "inspect", "-f", "{{.Id}}", image) == image, "wrong image")
    require(profile["source_files"] == source_files(), "changed role or program")
    require(0 < profile["upper_round_seconds"] <= seconds_left(profile["preflight_seconds"], time.time()),
            "insufficient model time")
    require(len(copies) == 2 and not copies[0].samefile(copies[1]), "need two locations")
    require(set(profile["files"]) == {"model.gguf", "checker.tar"}, "missing files")
    for root in copies:
        for name, value in profile["files"].items():
            path = root / name
            require(not path.is_symlink() and file_sha(path) == value, "archive hash mismatch")


def duplicate(path, copies):
    value = file_sha(path)
    for root in copies:
        target = root / path.name
        with path.open("rb") as src, target.open("xb") as dst:
            shutil.copyfileobj(src, dst, 1024 * 1024)
            dst.flush()
            os.fsync(dst.fileno())
        require(file_sha(target) == value, "archive copy mismatch")
    return value


def package(work, copies, sources):
    # Only the exclusively created audit directory, registered program and public roles.
    archive = work.with_suffix(".zip")
    records = {}
    for path in sorted(work.rglob("*")):
        require(not path.is_symlink(), "foreign record")
        if path.is_file():
            relative = path.relative_to(work).as_posix()
            require(re.fullmatch(r"(?:[0-9]{2}/[0-9]{6}|[0-9]{2}-time|started|registration|original|"
                                 r"summary|stopped|runtime|manifest)\.json", relative), "unexpected record")
            records["round/" + relative] = path
    for name, value in sources.items():
        require(file_sha(ROOT / name) == value, "source changed during run")
        records["program/" + name] = ROOT / name
    with zipfile.ZipFile(archive, "x", zipfile.ZIP_DEFLATED) as z:
        for name, path in records.items():
            z.write(path, name)
    with zipfile.ZipFile(archive) as z:
        require(z.testzip() is None, "corrupt ZIP")
    return duplicate(archive, copies)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path, help="archived large/registration.json")
    parser.add_argument("--run-reviewed-head", metavar="SHA", help="single-use run, after clean reviews and merge")
    parser.add_argument("--work", type=Path, help="new Linux directory for exclusive case journals")
    args = parser.parse_args()
    items = load_cases(args.original)
    print(f"{len(controls.preflight())} public controls, {len(items)} pinned fixtures, manifest {digest(items)}")
    if not args.run_reviewed_head:
        return
    require(sys.platform == "linux" and sys.flags.isolated and sys.dont_write_bytecode, "use Linux python -I -B")
    require(args.work is not None and not args.work.exists() and not args.work.with_suffix(".zip").exists(),
            "new audit directory required")
    def git(*args):
        return subprocess.check_output(["git", "-C", ROOT, *args], text=True).strip()
    head = args.run_reviewed_head
    require(re.fullmatch("[0-9a-f]{40}", head) and git("rev-parse", "HEAD") == head
            and not git("status", "--porcelain", "--untracked-files=all"), "expected clean reviewed checkout")
    profile = handoff.read(ROOT / "docs/methods/inqhiori-step1-runtime.json")
    copies = backup_paths(profile["folder"])
    check_runtime(profile, copies)
    work = args.work
    for root in copies:
        require(not (root / "started.json").exists() and not (root / work.with_suffix(".zip").name).exists(),
                "one round only")
    registration = dict(head=head, tree=git("rev-parse", "HEAD^{tree}"), archive=ARCHIVE, manifest=MANIFEST,
                        grammar=digest(seen.COMPILED), sources=source_files(), utc=custody.now(),
                        image=profile["image"], preflight=profile["preflight_seconds"])
    spec = "docs/methods/inqhiori-step1.md"
    registration["sources"][spec] = file_sha(ROOT / spec)

    def prepare():
        save(work / "registration.json", registration)
        save(work / "manifest.json", items)
        save(work / "runtime.json", profile)
        original = args.original.read_bytes()
        require(sha(original) == ARCHIVE, "changed original")
        with (work / "original.json").open("xb") as output:
            output.write(original)
            output.flush()
            os.fsync(output.fileno())
        duplicate(work / "started.json", copies)

    try:
        marks, spent = round_once(work, items, profile["image"], profile["preflight_seconds"], prepare=prepare)
        used = set()
        replayed = [recount(work / f"{i:02d}", items[i], used, profile["image"]) for i in range(len(marks))]
        require(handoff.same_record(marks, replayed), "changed round")
        for name, obj in [("registration", registration), ("manifest", items), ("runtime", profile)]:
            require(handoff.same_record(handoff.read(work / (name + ".json")), obj), "changed " + name)
        require(file_sha(work / "original.json") == ARCHIVE, "missing archive")
        report = dict(seconds=spent, **summarize(items, replayed))
        save(work / "summary.json", report)
        require(handoff.same_record(handoff.read(work / "summary.json"), report), "lost report")
    except Exception as exc:
        # Fail closed and preserve the partial record without placing exception data in the archive.
        if work.is_dir():
            save(work / "stopped.json", dict(utc=custody.now(), error=type(exc).__name__))
        raise
    finally:
        if work.is_dir():
            print("Audit SHA-256", package(work, copies, registration["sources"]), flush=True)


if __name__ == "__main__":
    main()
