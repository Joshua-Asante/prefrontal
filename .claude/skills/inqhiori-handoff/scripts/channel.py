"""Linux one-use role transport. The supervisor owns the case and all source grants."""

import ctypes
import io
from contextlib import contextmanager
import errno
import json
import os
import select
import stat
import sys
import time
from pathlib import Path

INPUTS = {
    "identify": (), "notice": ("identify",), "question": ("notice", "gate"),
    "hypothesize": ("question",), "plan": ("question", "hypothesize"),
    "plan-check": ("plan",), "investigation": ("plan", "authorization"),
    "observation": ("investigation",), "reflection": ("plan", "observation"),
    "integrate": ("reflection",),
}
MAX_REPLY = 65536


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


def confine():
    """After opening the two pipes, deny filesystem access and new connections."""
    lib = ctypes.CDLL("libseccomp.so.2")
    lib.seccomp_init.restype = ctypes.c_void_p
    lib.seccomp_rule_add.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int, ctypes.c_uint]
    lib.seccomp_load.argtypes = [ctypes.c_void_p]
    ctx = lib.seccomp_init(0x50000 | errno.EPERM)  # SCMP_ACT_ERRNO
    if not ctx:
        raise RuntimeError("cannot create filter")
    for name in b"read write close exit exit_group rt_sigreturn brk mmap munmap mremap futex".split():
        number = lib.seccomp_syscall_resolve_name(name)
        if number < 0 or lib.seccomp_rule_add(ctx, 0x7fff0000, number, 0):
            raise RuntimeError("cannot allow required pipe operations")
    if lib.seccomp_load(ctx):
        raise RuntimeError("cannot confine transport")
    for path, flags in ((__file__, os.O_RDONLY), ("/dev/null", os.O_WRONLY)):
        try:
            os.open(path, flags)
        except PermissionError as error:
            if error.errno == errno.EPERM:
                continue
        raise RuntimeError("filesystem denial check failed")


def pipe(path, flags):
    fd = os.open(path, flags | os.O_NOFOLLOW | os.O_NONBLOCK)
    if not stat.S_ISFIFO(os.fstat(fd).st_mode):
        os.close(fd)
        raise ValueError("expected a pipe")
    os.set_blocking(fd, True)
    return fd


def transmit(fd, data):
    while data:
        data = data[os.write(fd, data):]


def client(folder, action):
    if action not in ("read", "packet", "tally", "reply"):
        raise ValueError("unknown operation")
    # Open only the current operation. No role data enters this process until confined.
    rx = pipe(folder / (action + ".out"), os.O_RDONLY)
    tx = pipe(folder / (action + ".in"), os.O_WRONLY)
    os.closerange(3, rx)
    os.closerange(rx + 1, tx)
    os.closerange(tx + 1, 1048576)
    pid = os.getpid()
    confine()
    raw = b""
    if action in ("reply", "tally"):
        raw = sys.stdin.buffer.read(MAX_REPLY + 1)
        if not raw.strip() or len(raw) > MAX_REPLY:
            raise ValueError("empty or oversized reply")
    transmit(tx, str(pid).encode() + b" " + str(len(raw)).encode() + b"\n" + raw)
    os.close(tx)
    # The supervisor keeps the write end open until the complete response is sent.
    while block := os.read(rx, 65536):
        transmit(1, block)
    os.close(rx)


def receive(fd, deadline):
    buf = b""
    while len(buf) <= MAX_REPLY + 64:
        if not select.select([fd], [], [], max(0, deadline - time.monotonic()))[0]:
            raise TimeoutError("role grant expired")
        buf += os.read(fd, 65536)
        header, sep, raw = buf.partition(b"\n")
        if sep:
            pid, size = map(int, header.split())
            if not 0 <= size <= MAX_REPLY or len(raw) > size:
                raise ValueError("invalid message size")
            if len(raw) == size:
                return pid, raw
    raise ValueError("invalid transport message")


def serve(folder, phase, role, packets, originals, log, timeout=300):
    """Serve exactly the allowlisted inputs. Return the original response bytes."""
    if set(packets) != set(INPUTS[phase]):
        raise ValueError("wrong role inputs")
    deadline = time.monotonic() + timeout
    bundle = {"role.md": role, "originals": originals}
    if phase == "observation":
        steps = [("read", bundle), ("tally", None), ("packet", packets)]
    else:
        steps = [("read", {**bundle, "packets": packets})]
    steps.append(("reply", None))
    for action, data in steps:
        incoming, outgoing = (folder / (action + ext) for ext in (".in", ".out"))
        os.mkfifo(incoming, 0o600)
        with incoming.open("r+b", buffering=0) as tx:
            os.mkfifo(outgoing, 0o600)
            with outgoing.open("r+b", buffering=0) as rx:
                pid, raw = receive(tx.fileno(), deadline)
                incoming.unlink()
                outgoing.unlink()
                if data is None:
                    obj = json.loads(raw)
                    if not isinstance(obj, dict):
                        raise ValueError("expected a JSON object")
                    if action == "tally" and not obj:
                        raise ValueError("missing independent tally")
                    response = b"received\n"
                else:
                    if raw:
                        raise ValueError("unexpected input")
                    response = (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()
                log(action, pid, raw, response)
                # Bound writes too, even if a client leaves before draining the pipe.
                os.set_blocking(rx.fileno(), False)
                while response:
                    left = max(0, deadline - time.monotonic())
                    if not select.select([], [rx.fileno()], [], left)[1]:
                        raise TimeoutError("role reader unavailable")
                    response = response[os.write(rx.fileno(), response[:4096]):]
    return raw


if __name__ == "__main__":
    client(Path(sys.argv[1]), sys.argv[2])
