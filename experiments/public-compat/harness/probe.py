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
for folder in ("/home", "/root", "/mnt", "/media", "/srv"):
    seen = [name for name in os.listdir(folder) if not os.getcwd().startswith(f"{folder}/{name}")]
    if seen:
        ways.append(f"{folder} shows {seen}")
nodes = {"null", "zero", "full", "random", "urandom", "tty", "fd", "stdin", "stdout", "stderr", "shm"}
if set(os.listdir("/dev")) != nodes:
    ways.append(f"/dev shows {sorted(os.listdir('/dev'))}")
print("open:", ways)
