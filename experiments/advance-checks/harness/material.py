"""Build what the sessions are given for one candidate, and run screening's mechanical checks.

`python material.py <pool.json> <clone> <pull request number>` writes, in the private folder:
  bugs/<number>/REPORT.md, code/    the report as first written, and the fix's parent commit
  screen/<number>.json, .patch      which of the real fix's tests fail before it and pass after it
"""
from __future__ import annotations

import io
import json
import re
import subprocess
import sys
import tarfile
from pathlib import Path

from attempt import PRIVATE, run_pytest

QUERY = """
query($owner: String!, $name: String!, $number: Int!) {
  repository(owner: $owner, name: $name) { issue(number: $number) {
    title body
    userContentEdits(first: 100) { totalCount nodes { createdAt diff } }
    timelineItems(first: 100, itemTypes: [RENAMED_TITLE_EVENT]) {
      totalCount nodes { ... on RenamedTitleEvent { createdAt previousTitle } } }
  } }
}
"""


def original(issue: dict) -> tuple[str, str]:
    """The title and text as first posted. GitHub keeps the first text as the oldest edit."""
    edits, renames = issue["userContentEdits"], issue["timelineItems"]
    for found in (edits, renames):
        if found["totalCount"] != len(found["nodes"]):
            raise RuntimeError("not every edit was read")
    title, body = issue["title"], issue["body"]
    if renames["nodes"]:
        title = min(renames["nodes"], key=lambda node: node["createdAt"])["previousTitle"]
    if edits["nodes"]:
        body = min(edits["nodes"], key=lambda node: node["createdAt"])["diff"]
        if body is None:
            raise RuntimeError("the original text was deleted from GitHub's history")
    return title, body


def without_links(text: str) -> str:
    """Drop link targets and bare addresses, keeping a link's own words."""
    text = re.sub(r"!?\[([^\]]*)\]\(\s*<?https?://[^)]*\)", r"\1", text)
    text = re.sub(r"<(?:a|img)\b[^>]*>|</a>", "", text, flags=re.I)
    return re.sub(r"<?https?://[^\s>)\"'`]+>?", "[link removed]", text)


def report(issues: list[dict]) -> str:
    parts = []
    for issue in issues:
        title, body = original(issue)
        parts.append(f"# {without_links(title)}\n\n{without_links(body).strip()}\n")
    return "\n".join(parts).replace("\r\n", "\n")


def git(clone: Path, *args: str) -> bytes:
    return subprocess.run(["git", "-C", str(clone), *args], check=True, capture_output=True).stdout


def snapshot(clone: Path, commit: str, folder: Path) -> None:
    """The commit's files, with no history."""
    folder.mkdir(parents=True)
    with tarfile.open(fileobj=io.BytesIO(git(clone, "archive", commit))) as files:
        files.extractall(folder, filter="data")


def outcomes(text: str) -> dict[str, str]:
    """Pytest's `-rA` summary as {test: PASSED, FAILED or ERROR}."""
    found = re.findall(r"^(PASSED|FAILED|ERROR|SUBFAILED\S*) (\S+)", text, re.M)
    results: dict[str, str] = {}
    for outcome, test in found:
        if results.get(test, "PASSED") == "PASSED":
            results[test] = "FAILED" if outcome.startswith("SUB") else outcome
    return results


def fixed_by(before: dict[str, str], after: dict[str, str]) -> list[str]:
    """Criterion 4: tests of the real fix that do not pass before it and pass after it."""
    return sorted(test for test, outcome in after.items()
                  if outcome == "PASSED" and before.get(test) == "FAILED")


def prepare(row: dict, clone: Path, repo: str) -> dict:
    owner, name = repo.split("/")
    issues = []
    for number in row["issues"]:
        args = ["gh", "api", "graphql", "-f", f"query={QUERY}", "-f", f"owner={owner}",
                "-f", f"name={name}", "-F", f"number={number}"]
        out = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", check=True)
        issues.append(json.loads(out.stdout)["data"]["repository"]["issue"])
    merge = row["mergeCommit"]["oid"]
    parent = git(clone, "rev-parse", f"{merge}^1").decode().strip()
    changed = git(clone, "diff", "--name-only", "--diff-filter=d", parent, merge).decode().split()
    tests = [path for path in changed if re.fullmatch(r"tests/(?:.*/)?test_\w+\.py", path)]
    bug, screen = PRIVATE / "bugs" / str(row["number"]), PRIVATE / "screen"
    snapshot(clone, parent, bug / "code")
    (bug / "REPORT.md").write_text(report(issues), encoding="utf-8", newline="\n")
    screen.mkdir(exist_ok=True)
    (screen / f"{row['number']}.patch").write_bytes(git(clone, "diff", parent, merge))
    result = {"number": row["number"], "parent": parent, "merge": merge, "tests": tests,
              "fixed_tests": []}
    if tests:
        # The real fix's own test files, on the code before and after it.
        after = screen / f"{row['number']}-fixed"
        snapshot(clone, merge, after)
        runs = []
        for tree in (bug / "code", after):
            _, text = run_pytest(
                {"code": tree, "newtests": after / "tests", "deps": PRIVATE / "deps"},
                "-rA --tb=no " + " ".join(f"new{path}" for path in tests), 300, lines=100_000)
            runs.append(outcomes(text))
        result["fixed_tests"] = fixed_by(*runs)
        result["still_failing"] = sorted(t for t, outcome in runs[1].items() if outcome != "PASSED")
    (screen / f"{row['number']}.json").write_text(json.dumps(result, indent=1))
    return result


if __name__ == "__main__":
    rows = {row["number"]: row for row in json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))}
    done = prepare(rows[int(sys.argv[3])], Path(sys.argv[2]), "tobymao/sqlglot")
    print(json.dumps(done, indent=1))
