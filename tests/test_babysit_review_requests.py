"""The babysit skill, AGENTS.md and docs/security-review.md say the same thing about review
requests and agent merges.

Joshua ruled on 2026-11-21 that the PR's owning session posts the Codex review requests and
may merge its own PR when every review is clean on the exact head
(docs/security-review.md). Three texts carry that rule. If one drifts, a session following
it either never requests a review, requests one Codex reads as a code review, counts a
review of an older head, or merges a PR it should have left to Joshua.
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MENTION = "@" + "codex"


def text(rel: str) -> str:
    return " ".join((ROOT / rel).read_text(encoding="utf-8").split())


SKILL = text(".claude/skills/babysit/SKILL.md")
AGENTS = text("AGENTS.md")
DOC = text("docs/security-review.md")


def test_the_skill_posts_both_requests_as_bare_comments():
    for phrase in (f"one comment holding only `{MENTION} review`",
                   f"a separate comment holding only `{MENTION} security review`",
                   "Any other text in a comment with the mention gets a code review instead",
                   "in words and without the mention"):
        assert phrase in SKILL, phrase


def test_the_skill_requests_only_on_a_settled_head_and_again_on_each_new_one():
    for phrase in ("CI is green on it and you plan no further push",
                   "and again on every new one",
                   "a review of an older head counts for nothing",
                   "Do not request reviews on a head you are about to replace"):
        assert phrase in SKILL, phrase


def test_the_skill_merges_only_pinned_and_only_claude_owned_prs():
    for phrase in ("every condition under \"Agent merge eligibility\" in "
                   "`docs/security-review.md` holds for the exact current head",
                   "Merge pinned to that head SHA",
                   "never auto-merge, never `--admin`, never a ruleset bypass",
                   "If any condition cannot be shown, do not merge",
                   "Codex's PRs are merged by Joshua"):
        assert phrase in SKILL, phrase


def test_the_document_lists_the_conditions_the_skill_points_at():
    assert "## Agent merge eligibility (in force for Claude's own PRs" in (
        ROOT / "docs/security-review.md").read_text(encoding="utf-8")
    for phrase in ("`tests / pytest` finished successfully on that SHA",
                   "Codex's code review is clean on that SHA",
                   "Codex's security review is clean on that SHA, when one is needed",
                   "Nothing was pushed after the reviewed SHA",
                   "Every review thread is **resolved**",
                   "chatgpt-codex-connector[bot]",
                   "Codex's PRs (Joshua merges them)"):
        assert phrase in DOC, phrase


def test_all_three_texts_keep_codex_prs_and_advisory_apps_out_of_agent_merges():
    assert "Codex's PRs stay with Joshua" in AGENTS
    assert "Codex's PRs stay with Joshua" in DOC
    for doc in (AGENTS, DOC):
        assert "CodeRabbit, Greptile and Trustabl" in doc
        assert "advisory" in doc


def test_the_codex_copy_of_the_skill_still_defers_to_the_canonical_one():
    assert "`.claude/skills/babysit/SKILL.md`" in text(".agents/skills/babysit/SKILL.md")
