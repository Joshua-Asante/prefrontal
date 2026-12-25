"""The built package runs outside this checkout (plan 11, PR 11C).

The other tests import from the checkout, so they would pass with a package left out of the
build. This one installs into a clean virtual environment and runs the installed command from
another directory, on the T2 case (run ledger seq 25). It needs network access: pip fetches the
build backend named in pyproject.toml.
"""
from __future__ import annotations

import json
import os
import shlex
import shutil
import subprocess
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_the_installed_command_flags_the_superseded_table(tmp_path: Path):
    source = tmp_path / "source"  # a copy: a build writes into its source directory
    source.mkdir()
    shutil.copy(ROOT / "pyproject.toml", source)
    for package in ("attention", "worldview"):
        shutil.copytree(ROOT / package, source / package,
                        ignore=shutil.ignore_patterns("__pycache__"))
    venv.create(tmp_path / "env", with_pip=True)
    scripts = tmp_path / "env" / ("Scripts" if os.name == "nt" else "bin")
    suffix = ".exe" if os.name == "nt" else ""
    environment = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "PIP_"))}
    built = subprocess.run([scripts / f"python{suffix}", "-m", "pip", "install", "-q",
                            "--disable-pip-version-check", source],
                           capture_output=True, text=True, env=environment, cwd=tmp_path)
    assert built.returncode == 0, built.stderr

    target = tmp_path / "target"
    target.mkdir()
    for args in (["init", "-q"], ["-c", "user.name=t", "-c", "user.email=t@example.invalid",
                                  "commit", "-q", "--allow-empty", "-m", "start"]):
        subprocess.run(["git", "-C", target, *args], check=True)

    def prefrontal(*argv: str) -> tuple[int, dict]:
        done = subprocess.run([scripts / f"prefrontal{suffix}", *argv], capture_output=True,
                              text=True, env=environment, cwd=target)
        assert done.stdout, done.stderr
        return done.returncode, json.loads(done.stdout)

    for belief, claim in (("table-1", "the Request 2 table"), ("table-2", "the D24 table")):
        assert prefrontal("propose", belief, "--scope", "t2", "--claim", claim,
                          "--reopening", "a later ruling")[0] == 0
        assert prefrontal("promote", belief, "--by", "operator")[0] == 0
    assert prefrontal("supersede", "table-1", "table-2", "--by", "operator")[0] == 0

    code, out = prefrontal("setup", "t2", "--premise", "table-1", "--by", "claude")
    assert code == 1 and out["recorded"] is False
    assert out["flags"] == [{"premise": "table-1", "status": "superseded",
                             "successor": "table-2"}]
    assert prefrontal("setup", "t2", "--premise", "table-2", "--by", "claude")[0] == 0

    # The settings name this installed command, and running it as Claude Code would works.
    [group] = prefrontal("init")[1]["hooks"]["SessionStart"]
    hook = group["hooks"][0]
    assert Path(hook["command"]).samefile(scripts / f"prefrontal{suffix}")
    payload = json.dumps({"cwd": str(target), "session_id": "s", "source": "startup"})
    answer = subprocess.run([hook["command"], *hook["args"]], input=payload, capture_output=True,
                            text=True, env=environment, cwd=tmp_path)
    assert answer.returncode == 0, answer.stderr
    text = json.loads(answer.stdout)["hookSpecificOutput"]["additionalContext"]
    assert "the D24 table" in text

    # The command it tells the agent to type runs from the repository, with nothing on PATH.
    [line] = [line for line in text.splitlines() if " no-premise s:1 " in line]
    typed = subprocess.run(shlex.split(line), capture_output=True, text=True, env=environment,
                           cwd=target)
    assert typed.returncode == 0, typed.stdout + typed.stderr
