"""Supervisor only. Run one reviewed Python role per disposable Linux container."""

import ctypes
import io
import json
import os
import sys
from contextlib import contextmanager
import re
import selectors
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import handoff

INPUTS = {
    "identify": (), "notice": ("identify",), "gate": ("notice",),
    "question": ("notice", "gate"), "hypothesize": ("question",),
    "plan": ("question", "hypothesize"), "plan-check": ("plan",),
    "investigation": ("plan", "authorization"), "observation": ("investigation",),
    "reflection": ("plan", "observation"), "integrate": ("reflection",),
}
MAX_REPLY = 65536
IMAGE = "python:3.12-slim"
DOCKER = ["docker", "--host=unix:///var/run/docker.sock"]
# These are protocol instructions. The role module is trusted deployment code.
# No source, response, packet or case identifier is interpolated into the program.
BOOT = """
import json, os
os.environ.clear()
def _worker_main():
    data = json.loads(input())
    print('{"ready":true}', flush=True)
    if input() != 'go':
        raise ValueError("no start signal")
    if "targets" in data:
        print(json.dumps(tally(data), allow_nan=False), flush=True)
        data.update(json.loads(input()))
        print('{"loaded":true}', flush=True)
        if input() != 'compare':
            raise ValueError("missing comparison signal")
    print(json.dumps(run(data), allow_nan=False), flush=True)
"""


class PrivateCase:
    """Single-writer, memory-only case for handoff.record on a shared host.

    Supply an append-only archive callback. Stop on process loss. Never reconstruct
    a fresh case to retry a lost run.
    """

    def __init__(self, name, archive):
        libc = ctypes.CDLL(None)
        if sys.platform != "linux" or libc.prctl(4, 0, 0, 0, 0) or libc.prctl(3, 0, 0, 0, 0):
            raise RuntimeError("cannot protect supervisor memory")
        self.name, self.archive, self.entries = name, archive, {}

    def __str__(self):
        return self.name

    def resolve(self):
        return self

    def mkdir(self, **kwargs):
        pass

    def iterdir(self):
        return iter(self.entries)

    def __truediv__(self, name):
        return Entry(self, name)


class Entry:
    def __init__(self, case, key):
        self.case, self.key = case, key

    def exists(self):
        return self.key in self.case.entries

    def read_text(self, encoding):
        return self.case.entries[self.key].decode(encoding)

    @contextmanager
    def open(self, mode, encoding):
        if self.exists() or mode != "x":
            raise FileExistsError(self.key)
        with io.StringIO() as stream:
            yield stream
            data = stream.getvalue().encode(encoding)
        self.case.archive(self.key, data)
        self.case.entries[self.key] = data


def event(log, kind, **values):
    return log(dict(event=kind, utc=datetime.now(timezone.utc).isoformat(),
                    monotonic_ns=time.monotonic_ns(), **values))


def docker(*args, seconds=20):
    return subprocess.run([*DOCKER, *args], stdin=subprocess.DEVNULL, capture_output=True,
                          check=True, timeout=seconds, text=True).stdout.strip()


def expected_policy(container, uid, memory, cpus):
    return (f"{container} none true {uid}:{uid} {memory * 2**20} {cpus * 10**9} 16 [ALL] "
            "[no-new-privileges] none 0 false private private")


def inspect_worker(container, uid, memory=128, cpus=1):
    # Ask only for the assigned isolation properties. Keep the environment private.
    template = ("{{.Id}} {{.HostConfig.NetworkMode}} {{.HostConfig.ReadonlyRootfs}} "
                "{{.Config.User}} {{.HostConfig.Memory}} {{.HostConfig.NanoCpus}} "
                "{{.HostConfig.PidsLimit}} {{.HostConfig.CapDrop}} {{.HostConfig.SecurityOpt}} "
                "{{.HostConfig.LogConfig.Type}} {{len .Mounts}} {{.HostConfig.Privileged}} "
                "{{.HostConfig.IpcMode}} {{if .HostConfig.PidMode}}shared{{else}}private{{end}}")
    policy = docker("inspect", "-f", template, container)
    handoff.require(policy == expected_policy(container, uid, memory, cpus), "worker isolation policy unavailable")
    return policy


def exchange(proc, request, deadline):
    """Send one line and read one bounded response. EOF and expiry are terminal."""
    wire = request if isinstance(request, str) else json.dumps(request, allow_nan=False)
    pending = memoryview((wire + "\n").encode())
    response = bytearray()
    with selectors.DefaultSelector() as sel:
        os.set_blocking(proc.stdin.fileno(), False)
        sel.register(proc.stdin, selectors.EVENT_WRITE)
        sel.register(proc.stdout, selectors.EVENT_READ)
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0 or not (available := sel.select(remaining)):
                raise TimeoutError("worker expired")
            for key, _ in available:
                if key.fileobj is proc.stdin:
                    pending = pending[os.write(proc.stdin.fileno(), pending[:4096]):]
                    if not pending:
                        sel.unregister(proc.stdin)
                else:
                    block = os.read(proc.stdout.fileno(), 8192)
                    if not block:
                        raise EOFError("worker exited before reply")
                    response.extend(block)
                    handoff.require(len(response) <= MAX_REPLY, "oversized response")
                    if b"\n" in response:
                        handoff.require(not pending and response.count(b"\n") == 1
                                        and response.endswith(b"\n"), "unexpected worker framing")
                        return bytes(response)


def worker_memory(mib):
    """The launcher selects one bounded profile before dispatch."""
    handoff.require(type(mib) is int and mib in (2048, 4608, 6656), "unapproved worker memory limit")
    return mib


def isolated(program, bundle, log, on_start, on_tally, on_reply, *, timeout=60, live=None):
    """No shell, forwarded credentials, bind mounts, network or shared IPC."""
    uid = 10000 + uuid4().int % 50000
    name = "inq-" + uuid4().hex
    memory, cpus = (worker_memory(getattr(live, "memory_mib", 2048)), 3) if live else (128, 1)
    options = ["--name", name, "--pull=never", "--network=none", "--read-only",
               "--user", f"{uid}:{uid}", "--cap-drop=ALL", "--security-opt=no-new-privileges",
               "--pids-limit=16", f"--memory={memory}m", f"--cpus={cpus}", "--ipc=private",
               "--log-driver=none", "--interactive", "--entrypoint", "python3"]
    for key in ("HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY", "ALL_PROXY"):
        options.extend(["--env", key + "=", "--env", key.lower() + "="])
    # Resolve the preinstalled runtime once per dispatch. Refuse automatic pulls.
    image = live.image if live else docker("image", "inspect", "-f", "{{.Id}}", IMAGE)
    code = program if live else BOOT + "\n" + program + "\n_worker_main()\n"
    proc = None
    if live:
        event(log, "launch", worker=name, session=live.scope["session"])
    create_timeout = {"seconds": 90} if memory >= 4608 else {}
    container = docker("create", *options, image, "-I", "-B", "-u", "-c", code, **create_timeout)
    handoff.require(re.fullmatch("[0-9a-f]{64}", container), "invalid container id")
    try:
        policy = inspect_worker(container, uid, memory, cpus)
        event(log, "created", worker=name, uid=uid, policy=policy)
        deadline = time.monotonic() + timeout
        if live:
            deadline = min(deadline, live.scope["expires_ns"] / 1e9)
        proc = subprocess.Popen([*DOCKER, "start", "--attach", "--interactive", container],
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, bufsize=0)
        handoff.require(json.loads(exchange(proc, bundle, deadline)) == {"ready": True},
                        "worker did not acknowledge input")
        event(log, "ready", worker=name)
        on_start()
        raw = exchange(proc, "go", deadline)
        if live:
            raw = exchange(proc, live.read(raw), deadline)
            raw = live.answer(raw, "tally" if "targets" in bundle else "packet")
        if "targets" in bundle:
            followup = on_tally(raw)
            event(log, "tally_accepted", worker=name)
            if live:
                live.check("counted")
            handoff.require(json.loads(exchange(proc, followup, deadline)) == {"loaded": True},
                            "E delivery failed")
            event(log, "packet_loaded", worker=name)
            raw = exchange(proc, "compare", deadline)
            if live:
                raw = live.answer(raw, "packet")
        end = handoff.monotonic_ns()
        event(log, "received", worker=name, size=len(raw))
        proc.stdin.close()
        handoff.require(proc.wait(timeout=max(0, deadline - time.monotonic())) == 0
                        and not proc.stdout.read(1), "unclean worker exit")
    finally:
        try:
            docker("rm", "--force", container)
            event(log, "removed", worker=name)
        finally:
            if proc is not None:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait()
                proc.stdin.close()
                proc.stdout.close()
    return on_reply(raw, end)


def prepare_live(session, bundle, packets, text):
    """Share the live grant and row selection with the exposed-case runner."""
    if session.instructions["form"]:
        text = re.sub(r"`{3}json.*?`{3}", "", text, flags=re.S)
    bundle["role"] = session.prepare(packets) or text
    del bundle["originals"]
    bundle.update(session.instructions)


def comparison(tally, packets, originals, session):
    followup = dict(tally=tally, packets=packets, originals=originals,
                    role=handoff.measurement_role("observation"))
    if session:
        followup["form"] = handoff.comparison_form(session.compare_form, packets["investigation"])
    return followup


def dispatch(case, programs, originals, grants, log, *, timeout=60, _live=None, recount=None):
    """The coordinator owns all inputs. No role chooses a phase, source or executable."""
    history = handoff.history_for(case)
    phase, _, attempt, accepted = handoff.next_step(case, history)
    handoff.require(phase != "observation", "interrupted blind review requires closure")
    if phase == "tally":
        phase = "observation"
    handoff.require(phase in INPUTS, "supervisor step or closed case")
    handoff.require(set(originals) == set(grants[phase]) and
                    all(isinstance(s, str) for s in originals.values()), "source grant mismatch")
    if phase in ("investigation", "observation", "reflection", "integrate"):
        reserved = handoff.span(accepted["plan"]["results_pointer"])[0]
        if accepted["receipt"]["permission"] == "WITHHOLD":
            handoff.require(reserved not in originals, "withheld source")
    role = "investigation" if phase == "plan" else phase
    text = Path(__file__).resolve().parents[1].joinpath(role + ".md").read_text(encoding="utf-8")
    packets = {key: accepted[key] for key in INPUTS[phase]}
    bundle = {"role": text, "originals": originals}
    if phase == "observation":
        bundle.update(handoff.tally_request(packets["investigation"]))
        bundle["role"] = handoff.measurement_role("tally")
        bundle["originals"] = handoff.blind_sources(originals, packets["investigation"])
    else:
        bundle["packets"] = packets
    if phase == "question" and "constraint" in history:
        bundle["constraint"] = history["constraint"]
    if attempt == 2 and phase in handoff.MAKERS:
        checker = next(pair[1] for pair in handoff.PAIRS if pair[0] == phase)
        bundle["correction"] = accepted[checker]["disposition_reason"]
    if phase == "plan" and attempt == 2:
        bundle["correction"] = handoff.read(case / "plan-check.json")["source_check"]
    if phase == "gate":
        bundle["allowance_seconds"] = handoff.gate_budget(case) / 1e10
    if _live:
        # With a structural grammar, omit example replies that small models copy.
        # All role instructions and the actual text dispatched stay in the log.
        prepare_live(_live, bundle, packets, text)
    event(log, "dispatch", case=history["case_id"], phase=phase, attempt=attempt, bundle=bundle)

    def begin():
        if phase in ("identify", "notice", "gate") and history["tier"] == "full":
            handoff.record(case, "begin", None)

    def commit_tally(raw):
        reference = _live.recount if _live else recount
        tally = handoff.record(case, "tally", raw, sources=originals, recount=reference)
        followup = comparison(json.loads(tally), packets, originals, _live)
        event(log, "tally_recorded", followup=followup)
        return followup

    def finish(raw, end):
        event(log, "submission", phase=phase, raw=raw.decode())
        windows = _live.scope["windows"] if _live and phase == "notice" else None
        return json.loads(handoff.record(case, phase, raw, sources=originals, _received_ns=end,
                                         windows=windows))

    if _live:
        return isolated(_live.worker, bundle, log, begin, commit_tally, finish, timeout=timeout, live=_live)
    return isolated(programs[phase], bundle, log, begin, commit_tally, finish, timeout=timeout)
