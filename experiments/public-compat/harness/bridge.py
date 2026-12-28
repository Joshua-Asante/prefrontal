"""Inside the box: bring loopback up and pass 127.0.0.1:PORT to the relay's socket."""
from __future__ import annotations

import fcntl
import socket
import struct
import sys
import threading


def loopback_up() -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as control:
        # SIOCSIFFLAGS with IFF_UP
        fcntl.ioctl(control, 0x8914, struct.pack("16sH14x", b"lo", 1))


def pump(source: socket.socket, target: socket.socket) -> None:
    try:
        while data := source.recv(65536):
            target.sendall(data)
    except OSError:
        pass
    try:
        target.shutdown(socket.SHUT_WR)
    except OSError:
        pass


def main() -> None:
    loopback_up()
    server = socket.create_server(("127.0.0.1", int(sys.argv[2])))
    while True:
        client, _ = server.accept()
        relay = socket.socket(socket.AF_UNIX)
        try:
            relay.connect(sys.argv[1])
        except OSError:
            client.close()
            continue
        for pair in ((client, relay), (relay, client)):
            threading.Thread(target=pump, args=pair, daemon=True).start()


if __name__ == "__main__":
    main()
