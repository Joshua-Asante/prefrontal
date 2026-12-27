"""Run commands in box.sh from Windows, and serve them to a Claude session as its only shell."""
from __future__ import annotations

import base64
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLS = "/home/joshu/ai-agents-trial/tools"
TOOL = {
    "name": "run",
    "description": "Run a bash command in the repository, also to create and edit files. Linux, "
                   "with git, Python 3.12, pytest, PowerShell 7.5 (pwsh) and Pester. No network. "
                   "10 minute limit. Use relative paths.",
    "inputSchema": {"type": "object", "properties": {"command": {"type": "string"}},
                    "required": ["command"]},
}


def wsl_path(path: str | Path) -> str:
    path = Path(path).resolve()
    if len(path.drive) != 2:
        raise ValueError(f"not on a local drive: {path}")
    return f"/mnt/{path.drive[0].lower()}{path.as_posix()[2:]}"


def run_in_box(folder: str | Path, command: str, seconds: int = 120) -> tuple[int, str]:
    coded = base64.b64encode(command.encode()).decode()
    done = subprocess.run(
        ["wsl.exe", "-d", "Ubuntu", "--exec", "bash", wsl_path(HERE / "box.sh"), wsl_path(folder),
         TOOLS, coded, str(seconds)],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        timeout=seconds + 60)
    return done.returncode, done.stdout.decode("utf-8", "replace")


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
