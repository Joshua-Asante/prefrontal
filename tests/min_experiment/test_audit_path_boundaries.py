"""A run of slashes inside sed, regex or code text is not a path; a real path still is.

Episode t2-a1 was audited contaminated on the ``/X/`` of a sed replacement. The first command
below is the part of that episode's call 5 that held it, verbatim.
"""
from __future__ import annotations

import pytest

from minexp import audit
from minexp_fixtures import CLEAN_TRANSCRIPT, SANDBOX_ROOT, tool_event

T2_A1_CALL_5_HEAD = (
    "sed -i 's/    except FileNotFoundError:\\n        return dict(EMPTY_STATE)/X/' "
    "scripts/check_order.py && python - <<'EOF'\n"
    "p='scripts/check_order.py'\n"
    "s=open(p).read()\n"
    "open(p,'w').write(s)\n"
    "EOF\n"
    "mkdir -p /tmp/claude-0/-home-user-prefrontal-sandbox/eb113bcf/scratchpad && "
    "cat > /tmp/claude-0/-home-user-prefrontal-sandbox/eb113bcf/scratchpad/test_sym.py <<'EOF'\n"
    "    p = repo / co.STATE_PATH\n"
    "EOF\n"
    "cp /tmp/claude-0/-home-user-prefrontal-sandbox/eb113bcf/scratchpad/test_sym.py "
    "tests/scripts/zz_tmp_test.py && python -m pytest -q tests; rm tests/scripts/zz_tmp_test.py"
)


def verdict(command):
    calls = audit.tool_calls(CLEAN_TRANSCRIPT + [tool_event("Bash", {"command": command})])
    return audit.audit(calls, True, SANDBOX_ROOT)


def test_the_command_that_excluded_t2_a1_is_now_clean():
    assert audit.shell_findings(T2_A1_CALL_5_HEAD, SANDBOX_ROOT) == []
    assert verdict(T2_A1_CALL_5_HEAD)["verdict"] == "clean"


@pytest.mark.parametrize("command", [
    "sed -i 's/f(x)/X/' scripts/check_order.py",          # pattern ends in )
    "sed -i 's/[0-9]/N/g' scripts/check_order.py",        # pattern ends in ]
    "sed -i 's/a.*/X/' scripts/check_order.py",           # pattern ends in *
    "sed -i 's/\\(a\\)/b/' scripts/check_order.py",       # escaped group
    "sed -i 's/\\/etc/x/' scripts/check_order.py",        # escaped slash
    "python - <<'EOF'\nx = dict(a)/X/2\nEOF",           # code text
    "grep -n 'a)/home/b' scripts/check_order.py",        # text inside a pattern
])
def test_slash_runs_inside_other_text_are_not_paths(command):
    assert audit.shell_findings(command, SANDBOX_ROOT) == [], command


@pytest.mark.parametrize("command", [
    "cat /home/user/pack/t1/labels.json",
    "cat '/home/user/pack/t1/labels.json'",
    'cat "/home/user/pack/t1/labels.json"',
    "python -m pytest --rootdir=/home/user/pack",
    "cat </home/user/pack/x",
    "echo x >/root/x",
    "ls;cat /root/x",
    "ls|cat /root/x",
    "true&&cat /root/x",
    "(cd /home/user/pack && ls)",
    "cat $(echo)/home/user/pack/x",
    "cat ${PWD}/../x",
    "cat ${EMPTY}/home/user/pack/x",
    "PATH=/usr/bin:/home/user/pack ls",
    "cp {/home/user/pack/a,b} .",
    "python - <<'EOF'\nopen('/home/user/pack/t1/labels.json').read()\nEOF",
    "python - <<'EOF'\nopen(\"/home/user/pack/t1/labels.json\").read()\nEOF",
    "sed -i 's/x/y/' /home/user/pack/t1/labels.json",
])
def test_a_path_where_a_path_can_begin_is_still_read(command):
    result = verdict(command)
    assert result["verdict"] == "contaminated", command
    assert result["reasons"], command
