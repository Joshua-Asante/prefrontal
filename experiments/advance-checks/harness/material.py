"""Build what the sessions are given for one candidate, and run screening's mechanical checks.

`python material.py <pool.json> <clone> <pull request number>` writes, in the private folder:
  bugs/<number>/REPORT.md, code/    the report as first written, and the fix's parent commit
  screen/<number>.json, .patch      which of the real fix's tests fail before it and pass after it,
                                    and which of the old tests the real fix itself breaks
"""
from __future__ import annotations

import io
import json
import re
import subprocess
import sys
import tarfile
from pathlib import Path

from attempt import ALL_LINES, PRIVATE, cases, new_failures, results, run_tests_of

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
    # The clone is inside WSL, so Windows sees another owner. Trust that one folder, this once.
    trust = f"safe.directory=%(prefix)/{clone.as_posix()}"
    command = ["git", "-c", trust, "-C", str(clone), *args]
    return subprocess.run(command, check=True, capture_output=True).stdout


def snapshot(clone: Path, commit: str, folder: Path) -> None:
    """The commit's files, with no history."""
    folder.mkdir(parents=True)
    with tarfile.open(fileobj=io.BytesIO(git(clone, "archive", commit))) as files:
        files.extractall(folder, filter="data")


def fixed_by(before: str, after: str) -> list[str]:
    """Tests and subtests that fail in the first run and are seen to pass in the second."""
    then, now = cases(before), cases(after)
    return sorted(f"{test} {case}".rstrip() for (test, case), got in then.items()
                  if got["FAILED"] and now[test, case]["PASSED"] and not now[test, case]["FAILED"])


def test_files(changed: list[str]) -> list[str]:
    """The test files to run for a fix. The optimizer's expected results are in SQL files."""
    files = {path for path in changed if re.fullmatch(r"tests/(?:.*/)?test_\w+\.py", path)}
    if any(path.startswith("tests/fixtures/optimizer/") for path in changed):
        files.add("tests/test_optimizer.py")
    return sorted(files)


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
    tests = test_files(changed)
    bug, screen = PRIVATE / "bugs" / str(row["number"]), PRIVATE / "screen"
    snapshot(clone, parent, bug / "code")
    (bug / "REPORT.md").write_text(report(issues), encoding="utf-8", newline="\n")
    screen.mkdir(exist_ok=True)
    (screen / f"{row['number']}.patch").write_bytes(git(clone, "diff", parent, merge))
    result = {"number": row["number"], "parent": parent, "merge": merge, "tests": tests,
              "fixed_tests": [], "other_test_changes": sorted(
                  path for path in changed if path.startswith("tests/") and path not in tests
                  and not path.startswith("tests/fixtures/optimizer/"))}
    if tests:
        before, after = bug / "code", screen / f"{row['number']}-fixed"
        snapshot(clone, merge, after)

        def run(tests_from: Path, code: Path) -> str:
            names = [path for path in tests if (tests_from / path).exists()]
            if not names:
                return ""
            exit_code, text = run_tests_of(
                tests_from, code, PRIVATE / "deps-linux",
                {"tests": "--tb=no " + " ".join(f"code/{path}" for path in names), "seconds": 900},
                ALL_LINES)
            if exit_code not in (0, 1) or not results(text):
                raise RuntimeError(f"tests did not run: {exit_code}\n{text[-2000:]}")
            return text

        # The real fix's tests, then the old tests, each on the code before and after the fix.
        new_tests = run(after, before), run(after, after)
        old_tests = run(before, before), run(before, after)
        result["fixed_tests"] = fixed_by(*new_tests)
        result["still_failing"] = new_failures("", new_tests[1])
        result["old_tests_already_failing"] = new_failures("", old_tests[0])
        result["old_tests_broken_by_real_fix"] = new_failures(*old_tests)
    (screen / f"{row['number']}.json").write_text(json.dumps(result, indent=1))
    return result


if __name__ == "__main__":
    rows = {row["number"]: row for row in json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))}
    done = prepare(rows[int(sys.argv[3])], Path(sys.argv[2]), "tobymao/sqlglot")
    print(json.dumps(done, indent=1))
