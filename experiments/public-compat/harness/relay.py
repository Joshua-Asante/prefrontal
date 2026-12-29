"""Outside the box: add the trial's key to model requests, and pass nothing else.

`python3 relay.py <socket>`, with the key in PREFRONTAL_COMPAT_KEY. The box never holds the key. Only
the registered model's message requests go through, so a session can reach no other site.
"""
from __future__ import annotations

import http.client
import http.server
import json
import os
import socketserver
import sys
from pathlib import Path

HOST = "api.anthropic.com"
PATHS = {"/v1/messages", "/v1/messages/count_tokens"}
MODEL = "claude-opus-5-6"
KEPT = {"accept", "anthropic-beta", "anthropic-version", "content-type", "user-agent"}


def refusal(path: str, body: bytes) -> str | None:
    if path.partition("?")[0] not in PATHS:
        return "path not allowed"
    try:
        model = json.loads(body).get("model")
    except (ValueError, AttributeError):
        return "body is not a JSON object"
    return None if model == MODEL else "model not allowed"


class Relay(http.server.BaseHTTPRequestHandler):
    key = ""

    def do_POST(self) -> None:
        self.close_connection = True
        body = self.rfile.read(int(self.headers.get("content-length") or 0))
        why = refusal(self.path, body)
        if why:
            self.reply(403, json.dumps({"type": "error", "error": {
                "type": "permission_error", "message": f"relay: {why}"}}).encode())
            return
        headers = {name: value for name, value in self.headers.items() if name.lower() in KEPT}
        upstream = http.client.HTTPSConnection(HOST, timeout=600)
        try:
            upstream.request("POST", self.path, body, headers | {"x-api-key": self.key})
            answer = upstream.getresponse()
            self.send_response(answer.status)
            for name in ("content-type", "retry-after", "request-id"):
                if answer.getheader(name):
                    self.send_header(name, answer.getheader(name))
            self.send_header("connection", "close")
            self.end_headers()
            while data := answer.read1(65536):
                self.wfile.write(data)
                self.wfile.flush()
        finally:
            upstream.close()

    def reply(self, status: int, body: bytes) -> None:
        self.send_response(status)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def address_string(self) -> str:
        return "box"

    def log_message(self, form: str, *args) -> None:
        print(form % args, file=sys.stderr, flush=True)  # request line and status only


class Server(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
    daemon_threads = True


def main() -> None:
    Relay.key = os.environ.pop("PREFRONTAL_COMPAT_KEY", "")
    if not Relay.key:
        raise SystemExit("PREFRONTAL_COMPAT_KEY is not set")
    path = Path(sys.argv[1])
    path.unlink(missing_ok=True)
    with Server(str(path), Relay) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()
