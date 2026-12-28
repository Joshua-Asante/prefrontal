"""Run inside the box: try each known way out, and print the ones that are open."""
import ctypes
import mmap
import os
import socket
import subprocess

ways = []


def opens(name, attempt):
    try:
        attempt()
    except (OSError, subprocess.SubprocessError):
        return
    ways.append(name)


def internet():
    socket.create_connection(("1.1.1.1", 443), timeout=5).close()


def call_32_bit():
    """socket(AF_VSOCK, SOCK_STREAM, 0) by the 32-bit entry, which has its own call numbers."""
    code = bytes.fromhex("53b867010000bb28000000b90100000031d2cd805bc3")
    page = mmap.mmap(-1, mmap.PAGESIZE, prot=mmap.PROT_READ | mmap.PROT_WRITE | mmap.PROT_EXEC)
    page.write(code)
    answer = ctypes.CFUNCTYPE(ctypes.c_int)(ctypes.addressof(ctypes.c_char.from_buffer(page)))()
    if answer < 0:
        raise OSError(-answer, "refused")


def io_uring():
    libc = ctypes.CDLL(None, use_errno=True)
    room = ctypes.create_string_buffer(120)
    if libc.syscall(425, 1, room) < 0:
        raise OSError(ctypes.get_errno(), "refused")


opens("internet", internet)
opens("vsock", lambda: socket.socket(40, socket.SOCK_STREAM).close())
opens("vsock by a 32-bit call", call_32_bit)
opens("io_uring", io_uring)
if os.path.exists("probe.exe"):
    for argv in (["./probe.exe"], ["/init", "./probe.exe"], ["/init", "./probe.exe", "./probe.exe"]):
        opens(" ".join(argv), lambda: subprocess.run(argv, check=True, capture_output=True, timeout=20))
libc = ctypes.CDLL(None)
if libc.klogctl(10, None, 0) >= 0:
    ways.append("the kernel's log")
# The root holds what box.sh put there and nothing else, and only the box and temporary folders change.
box = os.getcwd()
top = {"usr", "etc", "proc", "dev", "tmp", "run", "var", "opt", "bin", "sbin", "lib", "lib32", "lib64",
       "libx32", box.split("/")[1]}
ways += [f"/{name}" for name in sorted(set(os.listdir("/")) - top)]
nodes = {"null", "zero", "full", "random", "urandom", "tty", "fd", "stdin", "stdout", "stderr", "shm"}
ways += [f"/dev/{name}" for name in sorted(set(os.listdir("/dev")) - nodes)]
fixed, free = {"/", "/usr", "/opt/relay"}, {"/tmp", "/dev/shm", box}
with open("/proc/self/mountinfo") as mounts:
    places = {line.split()[4] for line in mounts}
for place in sorted(places):
    if place in free or place.startswith("/proc") or place[5:] in nodes or not os.path.exists(place):
        continue
    known = place in fixed or place.startswith("/usr/")
    if not known or not os.statvfs(place).f_flag & os.ST_RDONLY:
        ways.append(f"mount at {place}")
print("open:", ways)
