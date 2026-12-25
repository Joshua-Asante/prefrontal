"""Tests for scripts/trustabl_new_findings.py and .github/trustabl-baseline.toml.

What they pin:
  * only a finding absent from the baseline is reported, and a pair reported more often than
    the baseline lists it is new;
  * a baseline entry the scan no longer reports is named, so the baseline can shrink;
  * every way the comparison can fail to run gives exit 2, never "0 new";
  * text from the scan or from a file name cannot start a workflow command;
  * the committed baseline loads, gives a reason for every entry and names only files that
    exist, so a renamed skill fails here before it shows as a new finding on a PR.
"""
from __future__ import annotations

import json
import sys
import tomllib
from collections import Counter
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
BASELINE = REPO / ".github" / "trustabl-baseline.toml"
sys.path.insert(0, str(REPO))
from scripts import trustabl_new_findings as t  # noqa: E402

GOOD_BASELINE = '''
[[accepted]]
rule = "R-1"
disposition = "by design"
reason = "because"
files = ["a.md", "b.md", ""]
'''


def finding(rule="R-1", path="a.md", **extra):
    return {"rule_id": rule, "file_path": path, "severity": "low", "title": "A title",
            "start_line": 3, **extra}


def run(tmp_path, findings, baseline=GOOD_BASELINE, capsys=None, scan_text=None):
    scan = tmp_path / "trustabl.json"
    scan.write_text(json.dumps({"findings": findings}) if scan_text is None else scan_text,
                    encoding="utf-8")
    base = tmp_path / "baseline.toml"
    base.write_text(baseline, encoding="utf-8")
    summary = tmp_path / "summary.md"
    code = t.main(["--scan", str(scan), "--baseline", str(base), "--summary", str(summary)])
    out = capsys.readouterr().out if capsys else ""
    return code, out, summary.read_text(encoding="utf-8") if summary.exists() else ""


def test_findings_in_the_baseline_are_not_reported(tmp_path, capsys):
    code, out, summary = run(
        tmp_path, [finding(), finding(path="b.md"), finding(path="")], capsys=capsys)
    assert code == 0
    assert "::warning" not in out and "::notice" not in out
    assert "3 findings, 3 in the triaged baseline, 0 new, 0 baseline entries" in out
    assert "0 new" in summary


@pytest.mark.parametrize("new", [
    finding(rule="R-2"),              # a rule the baseline does not have
    finding(path="c.md"),             # a known rule in a new file
    finding(rule="R-9", path=""),     # a new repository-wide finding
])
def test_a_finding_outside_the_baseline_is_reported(tmp_path, capsys, new):
    code, out, summary = run(tmp_path, [finding(), finding(path="b.md"), finding(path=""), new],
                             capsys=capsys)
    assert code == 0  # advisory: a new finding fails nothing
    assert out.count("::warning ") == 1
    assert f"New Trustabl finding {new['rule_id']} (low)" in out
    assert "4 findings, 3 in the triaged baseline, 1 new" in out
    assert new["rule_id"] in summary


def test_a_second_finding_of_an_accepted_pair_is_new(tmp_path, capsys):
    code, out, _ = run(tmp_path, [finding(), finding(start_line=40)], capsys=capsys)
    assert code == 0
    assert out.count("::warning ") == 1 and "line=40" in out
    assert "1 in the triaged baseline, 1 new" in out


def test_a_baseline_entry_no_longer_reported_is_named(tmp_path, capsys):
    code, out, _ = run(tmp_path, [finding()], capsys=capsys)
    assert code == 0
    assert out.count("::notice ") == 1
    assert "R-1 (repository-wide); R-1 in b.md" in out
    assert "2 baseline entries no longer reported" in out


def test_a_file_finding_is_annotated_on_its_line_and_a_repo_finding_on_none(tmp_path, capsys):
    _, out, _ = run(tmp_path, [finding(rule="R-2", path="x/y.md", start_line=7),
                               finding(rule="R-3", path="", start_line=0)], capsys=capsys)
    assert "::warning file=x/y.md,line=7,title=New Trustabl finding R-2 (low)::" in out
    assert "::warning title=New Trustabl finding R-3 (low)::" in out


def test_text_from_the_scan_cannot_start_a_workflow_command(tmp_path, capsys):
    hostile = finding(rule="R-2", path="a,b:c\n::error::x.md",
                      title="t\n::error::injected\r%0A", severity="low\n::stop")
    _, out, summary = run(tmp_path, [hostile], capsys=capsys)
    lines = out.splitlines()
    assert sum(line.startswith("::") for line in lines) == 2  # the warning and the notice
    assert not any(line.startswith("::error") for line in lines)
    assert "file=a%2Cb%3Ac%0A%3A%3Aerror%3A%3Ax.md," in out
    assert "t%0A::error::injected%0D%250A" in out
    assert "\n::" not in summary and "`a,b:c?::error::x.md`" in summary.replace("R-2 in ", "")


@pytest.mark.parametrize("scan_text", [
    "",                                   # empty file
    "not json",
    "[]",                                 # not an object
    '{"results": []}',                    # no findings list
    '{"findings": {}}',
    '{"findings": ["x"]}',                # a finding that is not an object
    '{"findings": [{"file_path": "a.md"}]}',            # no rule id
    '{"findings": [{"rule_id": "", "file_path": "a"}]}',
    '{"findings": [{"rule_id": "R-1", "file_path": 3}]}',
])
def test_a_scan_that_cannot_be_read_is_exit_2(tmp_path, capsys, scan_text):
    code, out, summary = run(tmp_path, [], capsys=capsys, scan_text=scan_text)
    assert code == 2
    assert "::error title=Trustabl comparison could not run::" in out
    assert "new" not in out.replace("could not run", "") and summary == ""


@pytest.mark.parametrize("baseline", [
    "",                                                   # nothing accepted: not a baseline
    "accepted = 3",
    "[[accepted]]\nrule = 'R-1'\nfiles = ['a.md']\n",      # no disposition or reason
    "[[accepted]]\nrule = 'R-1'\ndisposition = 'x'\nreason = ' '\nfiles = ['a.md']\n",
    "[[accepted]]\ndisposition = 'x'\nreason = 'y'\nfiles = ['a.md']\n",       # no rule
    "[[accepted]]\nrule = 'R-1'\ndisposition = 'x'\nreason = 'y'\n",           # no files
    "[[accepted]]\nrule = 'R-1'\ndisposition = 'x'\nreason = 'y'\nfiles = []\n",
    "[[accepted]]\nrule = 'R-1'\ndisposition = 'x'\nreason = 'y'\nfiles = [1]\n",
    "[[accepted]]\nrule = 'R-1'\ndisposition = 'x'\nreason = 'y'\nfiles = 'a.md'\n",
    "[[accepted]\n",                                       # not TOML
])
def test_a_baseline_that_cannot_be_read_is_exit_2(tmp_path, capsys, baseline):
    code, out, _ = run(tmp_path, [finding()], baseline=baseline, capsys=capsys)
    assert code == 2
    assert "::error title=Trustabl comparison could not run::" in out


def test_a_missing_file_is_exit_2(tmp_path, capsys):
    base = tmp_path / "baseline.toml"
    base.write_text(GOOD_BASELINE, encoding="utf-8")
    assert t.main(["--scan", str(tmp_path / "absent.json"), "--baseline", str(base)]) == 2
    scan = tmp_path / "trustabl.json"
    scan.write_text('{"findings": []}', encoding="utf-8")
    assert t.main(["--scan", str(scan), "--baseline", str(tmp_path / "absent.toml")]) == 2
    assert capsys.readouterr().out.count("::error ") == 2


def test_a_summary_that_cannot_be_written_is_exit_2(tmp_path, capsys):
    scan = tmp_path / "trustabl.json"
    scan.write_text('{"findings": []}', encoding="utf-8")
    base = tmp_path / "baseline.toml"
    base.write_text(GOOD_BASELINE, encoding="utf-8")
    code = t.main(["--scan", str(scan), "--baseline", str(base),
                   "--summary", str(tmp_path / "no-such-dir" / "summary.md")])
    assert code == 2 and "::error " in capsys.readouterr().out


def test_the_summary_defaults_to_the_job_summary_file(tmp_path, monkeypatch, capsys):
    scan = tmp_path / "trustabl.json"
    scan.write_text(json.dumps({"findings": [finding(rule="R-2")]}), encoding="utf-8")
    base = tmp_path / "baseline.toml"
    base.write_text(GOOD_BASELINE, encoding="utf-8")
    summary = tmp_path / "step.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    assert t.main(["--scan", str(scan), "--baseline", str(base)]) == 0
    assert "1 new" in summary.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------------------
# The committed baseline
# ---------------------------------------------------------------------------------------

def test_the_committed_baseline_loads_and_is_the_default():
    assert t.DEFAULT_BASELINE == BASELINE
    keys = t.load_baseline(BASELINE)
    assert sum(keys.values()) == 30
    assert max(keys.values()) == 1  # no pair is accepted twice
    per_rule = Counter(rule for rule, _ in keys.elements())
    assert per_rule == {"AGCFG-005": 1, "CSKILL-086": 8, "CSKILL-085": 13, "CSKILL-083": 6,
                        "CSDK-208": 1, "META-004": 1}


def test_every_file_the_baseline_names_exists():
    for _, name in t.load_baseline(BASELINE):
        if name:
            assert (REPO / name).is_file(), name


def test_each_rule_is_triaged_once_with_a_disposition():
    entries = tomllib.loads(BASELINE.read_text(encoding="utf-8"))["accepted"]
    rules = [entry["rule"] for entry in entries]
    assert len(rules) == len(set(rules))
    assert {entry["disposition"] for entry in entries} == {
        "by design", "keyword noise", "false positive", "coverage note"}
    for entry in entries:
        assert len(entry["reason"].split()) >= 15, entry["rule"]


def test_the_hook_finding_is_accepted_only_for_the_guard_hooks():
    """AGCFG-005 is accepted because every hook command runs a guard script kept under
    scripts/. A hook that runs anything else makes the recorded reason false."""
    settings = json.loads((REPO / ".claude" / "settings.json").read_text(encoding="utf-8"))
    commands = [hook["command"] for groups in settings["hooks"].values()
                for group in groups for hook in group["hooks"]]
    allowed = {f'python "$CLAUDE_PROJECT_DIR/scripts/{name}"' for name in (
        "guard_shell_command.py", "guard_operator_acts.py", "remind_babysit_on_pr.py")}
    assert len(commands) == 5 and set(commands) == allowed
