"""A one-tool MCP server: run a shell command in box.sh, so Claude sessions have no other shell."""
from __future__ import annotations

import json
import sys

from box import run_in_box

TOOL = {
    "name": "run",
    "description": "Run a bash command in the work folder. Linux, Python 3.12, no network, "
                   "10 minute limit. Use relative paths.",
    "inputSchema": {"type": "object", "properties": {"command": {"type": "string"}},
                    "required": ["command"]},
}


def answer(message: dict, folder: str) -> dict | None:
    method = message.get("method")
    if method == "initialize":
        return {"protocolVersion": message["params"]["protocolVersion"],
                "capabilities": {"tools": {}}, "serverInfo": {"name": "box", "version": "1"}}
    if method == "tools/list":
        return {"tools": [TOOL]}
    if method == "tools/call":
        code, output = run_in_box(folder, message["params"]["arguments"]["command"], 600)
        if len(output) > 20_000:
            output = output[:10_000] + "\n... cut ...\n" + output[-10_000:]
        return {"content": [{"type": "text", "text": f"exit code {code}\n{output}"}]}
    return {} if method == "ping" else None


def main() -> None:
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    for line in sys.stdin:
        message = json.loads(line)
        if "id" not in message:
            continue
        reply = {"jsonrpc": "2.0", "id": message["id"]}
        try:
            result = answer(message, sys.argv[1])
        except Exception as error:  # the session must see a tool error, not a dead server
            reply["error"] = {"code": -32000, "message": f"{type(error).__name__}: {error}"}
        else:
            if result is None:
                reply["error"] = {"code": -32601, "message": "unknown method"}
            else:
                reply["result"] = result
        print(json.dumps(reply), flush=True)


if __name__ == "__main__":
    main()
