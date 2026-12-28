from __future__ import annotations

import json
from datetime import datetime, timezone

import pytest

from scripts import merge_train as mt

HEAD = "a1943a3ed9708e00716374cd56313bbf978ced7c"
BOT = mt.CODEX_BOT


def card(sha: str, status: str, findings, since: str = "2026-10-25T03:25:05Z", any_=None) -> str:
    review = {"commit_sha": sha, "status": status, "has_unresolved_findings": findings}
    if any_ is not None:
        review["has_any_findings"] = any_
    running = (f'| **Running** since <relative-time datetime="{since}">x</relative-time> |'
               if status == "running" else "")
    return (f"<!-- codex-review-state:v1 {json.dumps({'code_review': review})} -->\n"
            f"## Codex Review Summary\n{running}")


def green(*names: str) -> list[dict]:
    return [{"name": n, "status": "COMPLETED", "conclusion": "SUCCESS"} for n in names]


class FakeGh:
    """Answers the calls fetch_gate makes, per PR number. A bot entry is a card body that
    was never edited, a plain comment body, or {"history": [(time, body), ...]}, whose last
    version is the current text; GitHub returns edit versions newest first."""

    def __init__(self, prs: dict[int, dict], thread_pages: int = 1, edit_page: int = 100,
                 refuse_graphql: bool = False):
        self.prs, self.thread_pages, self.edit_page, self.edits = prs, thread_pages, edit_page, {}
        self.refuse_graphql = refuse_graphql

    def _by_head(self, path: str) -> int:
        sha = path.split("/commits/")[1].split("/")[0]
        return next(n for n, p in self.prs.items() if p.get("head", HEAD) == sha)

    def _rest_pr(self, n: int) -> dict:
        p = self.prs[n]
        state = p.get("state", "OPEN")
        return {"number": n, "title": p.get("title", "t"), "draft": p.get("draft", False),
                "body": p.get("body", ""),
                "state": "open" if state == "OPEN" else "closed", "merged": state == "MERGED",
                "base": {"ref": p.get("base", "main")}, "head": {"sha": p.get("head", HEAD)},
                "mergeable_state": p.get("merge", "CLEAN").lower()}

    def _comments(self, n: int) -> list[dict]:
        out = []
        for j, entry in enumerate(self.prs[n].get("bot", [])):
            versions = entry["history"] if isinstance(entry, dict) else [("2026-10-25T03:00:00Z", entry)]
            node = f"IC_{n}_{j}"
            self.edits[node] = versions if len(versions) > 1 else []
            rest = versions[entry.get("rest", -1)] if isinstance(entry, dict) else versions[-1]
            out.append({"id": 100 + j, "user": {"login": BOT}, "node_id": node, "body": rest[1],
                        "created_at": versions[0][0], "updated_at": rest[0]})
        for j, entry in enumerate(self.prs[n].get("human", [])):
            who, body, at, edited = (*entry, *("2026-10-25T03:00:00Z", None)[len(entry) - 2:])
            out.append({"id": 200 + j, "user": {"login": who}, "body": body, "created_at": at,
                        "updated_at": edited or at})
        return out

    def __call__(self, args: list[str]) -> str:
        if self.refuse_graphql and (args[0] == "pr" or args[:2] == ["api", "graphql"]):
            raise RuntimeError(f"gh {' '.join(args[:3])} failed: " + REFUSED)
        if args[0] == "api" and args[-1].startswith("repos/") and "/pulls/" in args[-1] \
                and args[-1].split("/")[-1].isdigit():
            return json.dumps(self._rest_pr(int(args[-1].split("/")[-1])))
        if args[0] == "api" and "/check-runs?" in args[-1]:
            n = self._by_head(args[-1])
            return json.dumps([{"check_runs": [
                {"name": c["name"], "status": c["status"].lower(), "conclusion": (c.get("conclusion") or None)
                 and c["conclusion"].lower()} for c in self.prs[n].get("checks", green("skills (3.12)", "build (3.11)"))
                if "context" not in c]}])
        if args[0] == "api" and "/status?" in args[-1]:
            n = self._by_head(args[-1])
            return json.dumps([{"statuses": [{"context": c["context"], "state": c["state"].lower()}
                                             for c in self.prs[n].get("checks", []) if "context" in c]}])
        if args[0] == "api" and args[-1].endswith("/ccr/review_threads"):
            n = int(args[-1].split("/")[-3])
            return json.dumps([[{}] * self.prs[n].get("threads", 0) + [{"resolved": True}]])
        if args[0] == "api" and "/pulls?state=open" in args[-1]:
            return json.dumps([[{"number": n} for n in self.prs]])
        if args[:2] == ["pr", "list"]:
            return json.dumps([{"number": n} for n in self.prs])
        if args[:2] == ["pr", "view"]:
            p = self.prs[int(args[2])]
            if p.get("raise"):
                raise RuntimeError("gh pr view failed: boom")
            return json.dumps({
                "number": int(args[2]), "title": p.get("title", "t"),
                "state": p.get("state", "OPEN"), "isDraft": p.get("draft", False),
                "body": p.get("body", ""),
                "baseRefName": p.get("base", "main"),
                "headRefOid": p.get("head", HEAD), "mergeStateStatus": p.get("merge", "CLEAN"),
                "statusCheckRollup": p.get("checks", green("skills (3.12)", "build (3.11)")),
            })
        if args[0] == "api" and args[-1].endswith("/comments"):
            return json.dumps([self._comments(int(args[-1].split("/")[-2]))])
        if args[0] == "api" and args[-1].endswith("/reviews"):
            return json.dumps([self.prs[int(args[-1].split("/")[-2])].get("reviews", [])])
        if args[:2] == ["api", "graphql"]:
            cursor = next((a.split("=", 1)[1] for a in args if a.startswith("c=")), None)
            page = int(cursor or 0)
            node = next((a.split("=", 1)[1] for a in args if a.startswith("id=")), None)
            if node:
                newest_first = [{"editedAt": v[0], "diff": v[1], "deletedAt": None,
                                 "editor": {"login": mt.CODEX_LOGIN}, **(v[2] if len(v) > 2 else {})}
                                for v in reversed(self.edits[node])]
                chunk = newest_first[page * self.edit_page:(page + 1) * self.edit_page]
                more = (page + 1) * self.edit_page < len(newest_first)
                return json.dumps({"data": {"node": {"userContentEdits": {
                    "nodes": chunk, "pageInfo": {"hasNextPage": more, "endCursor": str(page + 1)}}}}})
            n = int(next(a for a in args if a.startswith("p=")).split("=")[1])
            unresolved = self.prs[n].get("threads", 0) if page == self.thread_pages - 1 else 0
            nodes = [{"isResolved": False}] * unresolved + [{"isResolved": True}]
            more = page < self.thread_pages - 1
            return json.dumps({"data": {"repository": {"pullRequest": {"reviewThreads": {
                "nodes": nodes, "pageInfo": {"hasNextPage": more, "endCursor": str(page + 1)}}}}}})
        raise AssertionError(f"unexpected gh call {args}")


REFUSED = ("HTTP 403: GitHub GraphQL is not available from Claude Code sessions; "
           "use the REST API (gh api repos/{owner}/{repo}/...).")


@pytest.mark.parametrize("body", [
    "Merge on or after 2026-11-08 ET, not before.\n\nRecords rulings.",
    "**Merge on or after 2026-11-08 ET, not before, and after the program PR.**",
    "Merge LAST, on 2026-11-08 ET, after the five owner-record PRs.",
    "## Summary\n\n- merge on or after 2026-11-08",
])
def test_date_gate_holds_until_the_stated_et_date(body):
    # #1030, #1031 and #1034 merged five days before their "Merge on or after" line (2026-11-03).
    clean = {"bot": [card(HEAD, "completed", False)], "body": body}
    before = mt.fetch_gate(1, mt.DEFAULT_REPO, FakeGh({1: clean}),
                           now=datetime(2026, 11, 8, 4, 59, tzinfo=timezone.utc))
    assert before.verdict == "HOLD" and before.not_before == "2026-11-08"
    assert "on or after 2026-11-08 ET" in " ".join(before.reasons)
    # ET midnight is 04:00 or 05:00 UTC; the gate opens at the later, so never early.
    after = mt.fetch_gate(1, mt.DEFAULT_REPO, FakeGh({1: clean}),
                          now=datetime(2026, 11, 8, 5, 0, tzinfo=timezone.utc))
    assert after.verdict == "READY", after.reasons
