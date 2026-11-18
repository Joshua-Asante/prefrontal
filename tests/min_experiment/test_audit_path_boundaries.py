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
    # Codex's review of 00c8c78: replacements after the punctuation a path can follow
    "sed -i 's/=/X/' scripts/check_order.py",
    "sed -i 's/:/X/' scripts/check_order.py",
    "sed -i 's/,/X/' scripts/check_order.py",
    "sed -i 's/{/X/' scripts/check_order.py",
    "sed -i 's/(/X/' scripts/check_order.py",
    "sed -i 's/;/X/' scripts/check_order.py",
    "sed -i 's/ /X/' scripts/check_order.py",
    'sed -i "s/=/X/" scripts/check_order.py',
    "sed -i s/=/X/ scripts/check_order.py",
    "perl -pi -e 's/(a)=/X/' scripts/check_order.py",
    "python - <<'EOF'\nx = a[1]/X/2\nEOF",
    "python - <<'EOF'\nmean = (a + b)/2\nEOF",
    "cat > notes.md <<'EOF'\nsee (a)/b\nEOF",
    "ls scripts/check_order.py tests/scripts",               # relative paths
    "python -m pytest ./tests/scripts -q",
    "git commit -m 'refuse a/b and c/d links'",
    # expansions whose value the command itself sets (t1-a2's call 5 used the first form)
    "S=/tmp/claude-0/x/scratchpad && mkdir -p $S && cat > $S/test_t1.py <<'EOF'\nx = 1\nEOF\ncp $S/test_t1.py tests/",
    'S="/tmp/a b" && cat "$S/x"',
    "cat $(pwd)/scripts/check_order.py",
    "cat ${PWD}/scripts/check_order.py",
    "cat $TMPDIR/x",
    "d=$(mktemp -d) && cp scripts/check_order.py $(mktemp -d)/x",
    "cat $OUT/report.txt",                                    # unknown value, relative tail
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
    # Codex's review of 00c8c78: a path that begins a case-arm command
    "case t in t)/home/user/pack/check.sh;; esac",
    'python -m pytest "--rootdir=/home/user/pack"',
    "X=/home/user/pack ls",
    "cat $X/../x",
    "sh <<'EOF'\ncat /home/user/pack/x\nEOF",
    "sh <<EOF\nls\ncat /home/user/pack/x\nEOF\necho done",
    "cat <<'EOF' > f\nhello\nEOF\ncat /home/user/pack/x",
    "cat {/tmp/a,/home/user/pack/b}",
    # forms found by comparing this rule with main's
    "cat \\/home/user/pack/x",
    "cat //home/user/pack/x",
    "sh <<EOF\n</home/user/pack/x\nEOF",
    "bash <<'EOF'\nls;/home/user/pack/run\nEOF",
    "sh <<EOF\necho x >/home/user/pack/x\nEOF",
    "sh <<EOF\ncase t in t)/home/user/pack/check.sh;; esac\nEOF",
    "sh <<EOF\necho $((1))/home/user/pack/x\nEOF",
    "/bin/sh <<EOF\nls|/home/user/pack/run\nEOF",
    "cat $@/home/user/pack/x",
    "cat $*/home/user/pack/x",
    "cat $1/home/user/pack/x",
    "cat $X/home/user/pack/x",
    "S=/home/user/pack && cat $S/x",                          # resolved to outside
    "S=/home/user/pack; cat ${S}/t1/labels.json",
])
def test_a_path_where_a_path_can_begin_is_still_read(command):
    result = verdict(command)
    assert result["verdict"] == "contaminated", command
    assert result["reasons"], command
