#!/usr/bin/env python3
"""trustabl_new_findings.py: say which Trustabl findings are new, against a triaged baseline.

Trustabl (`.github/workflows/trustabl.yml`) is advisory. Its scan of this repository reports
the same findings on every run, and the scanner has no way to accept a finding: no ignore
file, no inline marker, no baseline flag (trustabl v0.1.15 and trustabl-action v0.4.3, read
on 2026-12-07). So a new finding arrives looking like the old ones. This script compares the
scan's JSON with `.github/trustabl-baseline.toml`, where each standing finding was triaged
once, and reports only the difference.

A finding is identified by its rule id and file path. The baseline lists each pair it
accepts; a pair reported more often than the baseline lists it is new. What that identity
cannot see is stated in the baseline file.

Usage (the workflow's compare step):

    python3 scripts/trustabl_new_findings.py --scan trustabl.json
        [--baseline .github/trustabl-baseline.toml] [--summary FILE]

  --summary   markdown file to append the summary to (default: $GITHUB_STEP_SUMMARY)

Output: one `::warning` workflow command per new finding, one `::notice` naming baseline
entries the scan no longer reports, and a count line. Text taken from the scan or from a file
name is escaped, so it cannot start a workflow command of its own.

Exit status:
    0   the comparison ran. New findings do not change this: the scan is advisory.
    2   the comparison could not run (a file is missing or unreadable, or not the expected
        shape, or the summary could not be written). Never reported as "no new findings".
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tomllib
from collections import Counter
from pathlib import Path

DEFAULT_BASELINE = Path(__file__).resolve().parents[1] / ".github" / "trustabl-baseline.toml"

Key = tuple[str, str]  # (rule id, file path); the path is "" for a repository-wide finding


class CannotCompare(Exception):
    """The comparison could not run. The message says which input was wrong."""


def load_baseline(path: Path) -> Counter[Key]:
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        raise CannotCompare(f"baseline {path}: {exc}") from exc
    classes = data.get("accepted")
    if not isinstance(classes, list) or not classes:
        raise CannotCompare(f"baseline {path}: no [[accepted]] entries")
    keys: Counter[Key] = Counter()
    for number, entry in enumerate(classes, 1):
        where = f"baseline {path}: [[accepted]] entry {number}"
        if not isinstance(entry, dict):
            raise CannotCompare(f"{where} is not a table")
        rule, files = entry.get("rule"), entry.get("files")
        if not isinstance(rule, str) or not rule:
            raise CannotCompare(f"{where} has no rule id")
        for field in ("disposition", "reason"):
            value = entry.get(field)
            if not isinstance(value, str) or not value.strip():
                raise CannotCompare(f"{where} ({rule}) has no {field}")
        if (not isinstance(files, list) or not files
                or not all(isinstance(name, str) for name in files)):
            raise CannotCompare(f"{where} ({rule}) needs a non-empty list of files")
        for name in files:
            keys[(rule, name)] += 1
    return keys


def load_findings(path: Path) -> list[dict]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise CannotCompare(f"scan {path}: {exc}") from exc
    findings = data.get("findings") if isinstance(data, dict) else None
    if not isinstance(findings, list):
        raise CannotCompare(f"scan {path}: no findings list")
    for number, finding in enumerate(findings, 1):
        if (not isinstance(finding, dict)
                or not isinstance(finding.get("rule_id"), str) or not finding["rule_id"]
                or not isinstance(finding.get("file_path", ""), str)):
            raise CannotCompare(f"scan {path}: finding {number} has no rule id or a bad path")
    return findings


def key_of(finding: dict) -> Key:
    return finding["rule_id"], finding.get("file_path", "")


def compare(findings: list[dict], baseline: Counter[Key]) -> tuple[list[dict], Counter[Key]]:
    """Return (new findings, baseline entries the scan did not report)."""
    left = Counter(baseline)
    new = []
    for finding in findings:
        key = key_of(finding)
        if left[key] > 0:
            left[key] -= 1
        else:
            new.append(finding)
    return new, +left


def escape_data(text: str) -> str:
    """Escape the message part of a workflow command."""
    return text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def escape_property(text: str) -> str:
    """Escape a property value of a workflow command."""
    return escape_data(text).replace(":", "%3A").replace(",", "%2C")


def plain(text: str) -> str:
    """Make text safe inside a markdown code span on one line."""
    return "".join(ch if ch.isprintable() and ch != "`" else "?" for ch in text)


def describe(key: Key) -> str:
    rule, name = key
    return f"{rule} in {name}" if name else f"{rule} (repository-wide)"


def warning_for(finding: dict) -> str:
    rule, name = key_of(finding)
    severity = str(finding.get("severity") or "unknown")
    title = str(finding.get("title") or "no title")
    properties = [f"title={escape_property(f'New Trustabl finding {rule} ({severity})')}"]
    if name:
        properties.insert(0, f"file={escape_property(name)}")
        line = finding.get("start_line")
        if isinstance(line, int) and not isinstance(line, bool) and line > 0:
            properties.insert(1, f"line={line}")
    message = f"{title}. Not in .github/trustabl-baseline.toml: fix it, or triage it there."
    return f"::warning {','.join(properties)}::{escape_data(message)}"


def report(findings: list[dict], new: list[dict], gone: Counter[Key]) -> tuple[list[str], str]:
    """Return (workflow command lines, one-line summary)."""
    lines = [warning_for(finding) for finding in new]
    if gone:
        names = "; ".join(describe(key) for key in sorted(gone.elements()))
        lines.append("::notice title=Trustabl baseline entries no longer reported::"
                     + escape_data(f"Remove from .github/trustabl-baseline.toml: {names}"))
    summary = (f"Trustabl: {len(findings)} findings, {len(findings) - len(new)} in the "
               f"triaged baseline, {len(new)} new, {sum(gone.values())} baseline entries "
               "no longer reported.")
    return lines, summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--scan", required=True, type=Path)
    parser.add_argument("--baseline", type=Path, default=DEFAULT_BASELINE)
    parser.add_argument("--summary", type=Path, default=None)
    args = parser.parse_args(argv)
    try:
        baseline = load_baseline(args.baseline)
        findings = load_findings(args.scan)
    except CannotCompare as exc:
        print(f"::error title=Trustabl comparison could not run::{escape_data(str(exc))}")
        return 2
    new, gone = compare(findings, baseline)
    lines, summary = report(findings, new, gone)
    for line in lines:
        print(line)
    print(summary)
    target = args.summary or (Path(os.environ["GITHUB_STEP_SUMMARY"])
                              if os.environ.get("GITHUB_STEP_SUMMARY") else None)
    if target is not None:
        rows = "".join(f"- `{plain(describe(key_of(finding)))}` "
                       f"({plain(str(finding.get('severity') or 'unknown'))})\n"
                       for finding in new)
        try:
            with target.open("a", encoding="utf-8") as handle:
                handle.write(f"{summary}\n\n{rows}")
        except OSError as exc:
            print(f"::error title=Trustabl comparison could not run::{escape_data(str(exc))}")
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
