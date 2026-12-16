"""Run a command in box.sh from Windows."""
from __future__ import annotations

import base64
import subprocess
from pathlib import Path

BOX = Path(__file__).with_name("box.sh")


def wsl_path(path: str | Path) -> str:
    path = Path(path).resolve()
    if len(path.drive) != 2:
        raise ValueError(f"not on a local drive: {path}")
    return f"/mnt/{path.drive[0].lower()}{path.as_posix()[2:]}"


def run_in_box(folder: str | Path, command: str, seconds: int = 120) -> tuple[int, str]:
    coded = base64.b64encode(command.encode()).decode()
    done = subprocess.run(
        ["wsl.exe", "-d", "Ubuntu", "--exec", "bash", wsl_path(BOX), wsl_path(folder), coded,
         str(seconds)],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        timeout=seconds + 60)
    return done.returncode, done.stdout.decode("utf-8", "replace")
