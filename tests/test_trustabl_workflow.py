""".github/workflows/trustabl.yml stays an advisory, least-privilege scan.

Joshua asked for Trustabl in this repository as it is in First Passage, and ruled it
advisory (2026-11-21, docs/security-review.md once PR #32 lands). The workflow runs
third-party code on every pull request, so what it may touch is the risk: a floating
action tag, a write permission or a kept checkout credential would widen it without
anyone deciding to. CI installs only pytest, so this reads the file as text.
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXT = (ROOT / ".github/workflows/trustabl.yml").read_text(encoding="utf-8")
CODE = "\n".join(line for line in TEXT.splitlines() if not line.lstrip().startswith("#"))


def test_every_action_is_pinned_to_a_full_commit():
    uses = re.findall(r"^\s*(?:- )?uses:\s*(\S+)", CODE, re.M)
    assert len(uses) == 2, uses
    for ref in uses:
        assert re.fullmatch(r"[\w.-]+/[\w.-]+@[0-9a-f]{40}", ref), ref


def test_the_token_can_only_read_the_repository():
    assert re.findall(r"^permissions:\n((?:  .*\n)+)", CODE, re.M) == ["  contents: read\n"]
    assert CODE.count("permissions:") == 1  # no job-level block widening it
    assert not re.search(r":\s*write\b", CODE)
    assert "persist-credentials: false" in CODE


def test_it_uses_no_secret_and_posts_nothing():
    assert "secrets." not in CODE and "pull_request_target" not in CODE
    assert 'upload-sarif: "false"' in CODE
    assert 'comment-on-pr: "false"' in CODE
    for off in ("enrich", "llm-key", "create-fix-pr", "auto-enrich"):
        assert off not in CODE, off


def test_the_scan_is_a_baseline_not_a_gate():
    assert "continue-on-error: true" in CODE
    for gate in ("severity-threshold", "risk-score-threshold", "strict:"):
        assert gate not in CODE, gate


def test_only_new_findings_are_annotated():
    """The standing findings are triaged in .github/trustabl-baseline.toml. The action's own
    annotations would repeat them on every pull request, so they are off and the compare
    script annotates what is not in the baseline."""
    assert 'annotations: "false"' in CODE
    assert "python3 scripts/trustabl_new_findings.py --scan trustabl.json" in CODE
    assert "json-file" not in CODE  # the action's default output name is what the script reads
    assert (ROOT / "scripts/trustabl_new_findings.py").is_file()
    assert (ROOT / ".github/trustabl-baseline.toml").is_file()


def test_a_scan_that_did_not_complete_fails_the_job():
    """Only exit code 0 (clean) or 1 (findings) reaches the comparison. Any other code, or
    none, is an error: never a quiet run that reads as "nothing new"."""
    step = CODE[CODE.index("- name: Report new findings"):]
    assert "if: ${{ always() }}" in step
    assert "SCAN_EXIT: ${{ steps.trustabl.outputs.exit-code }}" in step
    assert 'if [[ "$SCAN_EXIT" == "0" || "$SCAN_EXIT" == "1" ]]; then' in step
    then, otherwise = step.split("else\n", 1)
    assert "trustabl_new_findings.py" in then and "trustabl_new_findings.py" not in otherwise
    assert "::error::" in otherwise and "exit 1" in otherwise
    assert "continue-on-error" not in step and "|| true" not in step


def test_the_scanner_and_its_rules_are_pinned_versions():
    assert re.search(r"^\s*version: v\d+\.\d+\.\d+$", CODE, re.M)
    assert re.search(r"^\s*rules-ref: v\d+\.\d+\.\d+$", CODE, re.M)
    assert "latest" not in CODE
