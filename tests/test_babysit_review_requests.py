"""The babysit skill, AGENTS.md and docs/security-review.md say the same thing about Codex's
reviews and agent merges.

Joshua ruled on 2026-11-21 that he no longer posts the security review himself and that a
Claude session may merge its own PR when every review is clean on the exact head
(docs/security-review.md). Three texts carry that rule. If one drifts, a session following
it either never notices a missing review, asks for one in a form Codex reads as a code
review, counts a review of an older head, or merges a PR it should have left to Joshua.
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


def test_the_skill_waits_for_both_reviews_on_the_exact_head():
    for phrase in ("Codex starts a code review and a security review by itself on every push",
                   "Wait for both reviews on the current head",
                   "a review counts only for the head the marker names",
                   "a review of an older head counts for nothing",
                   "Do not push while a review of the current head is still wanted",
                   "in words and without the mention"):
        assert phrase in SKILL, phrase


def test_a_missing_security_review_is_asked_for_bare_or_reported():
    # Codex runs a security review only for a comment holding just the request. A Claude
    # cloud session's GitHub tool appends a footer, so its comment would get a code review
    # instead and the head would still lack a security review (seen on PR #29).
    for doc in (SKILL, AGENTS, DOC):
        assert f"`{MENTION} review` in a comment of its own" in doc
        assert f"`{MENTION} security review`" in doc
        assert "appends a footer" in doc
        assert "gets a code review instead" in doc or "runs a code review instead" in doc
    assert "works only as a comment holding nothing else" in SKILL
    assert "tell Joshua which head lacks a security review" in SKILL
    assert "tells Joshua which head lacks a security review, and does not merge" in DOC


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
