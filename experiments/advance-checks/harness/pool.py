"""List the trial's candidate bugs in their registered order (TRIAL.md, section 2).

Run only after TRIAL.md is merged: `python pool.py out.json`. Reads GitHub through `gh`.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys

SEED = "advance-checks-trial-1"
MERGED_BY = "2026-12-15"
REPORTED_FROM = "2026-08-01"
MERGED_FROM = ("2026-08-01", "2026-09-16", "2026-10-16", "2026-11-01", "2026-11-16", "2026-12-01")
QUERY = """
query($q: String!, $after: String) {
  search(query: $q, type: ISSUE, first: 50, after: $after) {
    issueCount
    pageInfo { hasNextPage endCursor }
    nodes { ... on PullRequest {
      number title mergedAt baseRefOid mergeCommit { oid }
      closingIssuesReferences(first: 10) { nodes { number createdAt repository { nameWithOwner } } }
    } }
  }
}
"""


def order_key(number: int) -> str:
    return hashlib.sha256(f"{SEED}:{number}".encode()).hexdigest()


def eligible(pulls: list[dict], repo: str) -> list[dict]:
    """Keep registered candidates, in registered order. One row per pull request."""
    rows = {}
    for pull in pulls:
        issues = [issue for issue in pull["closingIssuesReferences"]["nodes"]
                  if issue["repository"]["nameWithOwner"] == repo]
        if "fix" not in pull["title"].lower() or not issues:
            continue
        if pull["mergedAt"][:10] > MERGED_BY:
            continue
        # Every linked report must postdate the cut-off, or an old one could carry the answer.
        if any(issue["createdAt"][:10] < REPORTED_FROM for issue in issues):
            continue
        rows[pull["number"]] = {**pull, "issues": sorted(issue["number"] for issue in issues)}
    return sorted(rows.values(), key=lambda row: order_key(row["number"]))


def windows() -> list[tuple[str, str]]:
    ends = [*MERGED_FROM[1:], "2026-12-16"]
    return list(zip(MERGED_FROM, ends))


def fetch(repo: str) -> list[dict]:
    pulls = []
    for start, end in windows():
        # GitHub's range is inclusive at both ends; duplicates collapse in eligible().
        search = f"repo:{repo} is:pr is:merged linked:issue fix in:title merged:{start}..{end}"
        after, got = None, 0
        while True:
            args = ["gh", "api", "graphql", "-f", f"query={QUERY}", "-f", f"q={search}"]
            if after:
                args += ["-f", f"after={after}"]
            out = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", check=True)
            page = json.loads(out.stdout)["data"]["search"]
            pulls += page["nodes"]
            got += len(page["nodes"])
            if not page["pageInfo"]["hasNextPage"]:
                break
            after = page["pageInfo"]["endCursor"]
        if got != page["issueCount"]:
            raise RuntimeError(f"{search}: read {got} of {page['issueCount']}")
    return pulls


if __name__ == "__main__":
    repo = "tobymao/sqlglot"
    rows = eligible(fetch(repo), repo)
    with open(sys.argv[1], "x", encoding="utf-8", newline="\n") as handle:
        json.dump(rows, handle, indent=1)
    print(f"{len(rows)} candidates")
