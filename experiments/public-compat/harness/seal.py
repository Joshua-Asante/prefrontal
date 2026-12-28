"""python3 seal.py <command...>: run a command that cannot open a socket the box does not need.

A network namespace does not cover vsock, WSL's direct line to Windows, over which WSL starts Windows
programs. This filter leaves Unix, internet and netlink sockets, and no way around the filter: 32-bit
and x32 calls and io_uring are refused. Everything the command starts inherits it.
"""
import ctypes
import os
import struct
import sys

X86_64 = 0xC000003E
SOCKET, SOCKETPAIR = 41, 53
REFUSED = (425, 426, 427, 103)  # io_uring, and the kernel's log
FAMILIES = (1, 2, 10, 16)  # Unix, IPv4, IPv6, netlink
LOAD, EQUAL, AT_LEAST, RETURN = 0x20, 0x15, 0x35, 0x06
ALLOW, NO_SUCH_CALL, NO_SUCH_FAMILY = 0x7FFF0000, 0x00050000 | 38, 0x00050000 | 97


def program() -> list[tuple[int, int, int, int]]:
    """Steps of (operation, skip if true, skip if false, value)."""
    refuse = (RETURN, 0, 0, NO_SUCH_CALL)
    steps = [(LOAD, 0, 0, 4), (EQUAL, 1, 0, X86_64), refuse,
             (LOAD, 0, 0, 0), (AT_LEAST, 0, 1, 0x40000000), refuse]
    for call in REFUSED:
        steps += [(EQUAL, 0, 1, call), refuse]
    steps += [(EQUAL, 2, 0, SOCKET), (EQUAL, 1, 0, SOCKETPAIR), (RETURN, 0, 0, ALLOW),
              (LOAD, 0, 0, 16)]
    for family in FAMILIES:
        steps += [(EQUAL, 0, 1, family), (RETURN, 0, 0, ALLOW)]
    return [*steps, (RETURN, 0, 0, NO_SUCH_FAMILY)]


def seal() -> None:
    if os.uname().machine != "x86_64":
        raise SystemExit("the filter is written for x86_64 only")
    steps = program()
    code = ctypes.create_string_buffer(b"".join(struct.pack("HBBI", *step) for step in steps))
    header = ctypes.create_string_buffer(struct.pack("HxxxxxxQ", len(steps), ctypes.addressof(code)))
    libc = ctypes.CDLL(None, use_errno=True)
    # PR_SET_SECCOMP, SECCOMP_MODE_FILTER
    if libc.prctl(22, ctypes.c_ulong(2), ctypes.c_ulong(ctypes.addressof(header)), 0, 0):
        raise OSError(ctypes.get_errno(), "the filter was not accepted")


if __name__ == "__main__":
    seal()
    os.closerange(3, os.sysconf("SC_OPEN_MAX"))  # what the caller had open
    os.execvp(sys.argv[1], sys.argv[1:])
