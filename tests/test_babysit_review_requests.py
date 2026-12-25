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
    for phrase in ("`tests / pytest` and `tests / pytest-windows` both finished successfully "
                   "on that SHA",
                   "Codex's code review is clean on that SHA",
                   "Codex's security review is clean on that SHA, when one is needed",
                   "Nothing was pushed after the reviewed SHA",
                   "Every review thread opened by the Codex app or by Joshua is **resolved**",
                   "an open advisory thread does not block the merge",
                   "chatgpt-codex-connector[bot]",
                   "Codex's PRs (Joshua merges them)"):
        assert phrase in DOC, phrase


def test_all_three_texts_keep_codex_prs_and_advisory_apps_out_of_agent_merges():
    assert "Codex's PRs stay with Joshua" in AGENTS
    assert "Codex's PRs stay with Joshua" in DOC
    for doc in (AGENTS, DOC):
        assert "CodeRabbit, Greptile, Trustabl and Qodo" in doc
        assert "advisory" in doc


def test_the_codex_copy_of_the_skill_still_defers_to_the_canonical_one():
    assert "`.claude/skills/babysit/SKILL.md`" in text(".agents/skills/babysit/SKILL.md")


CARVE_OUT = ("guards and hooks (rule A1), guard tests (A2), CI and test configuration (A3), "
             "the rules for agents (A4) or the gate itself (A6)")


def test_a_pr_that_changes_the_controls_is_never_agent_merged():
    # Fails if any of the three texts drops the carve-out. Without it a session could
    # merge, on clean reviews, a change that loosens the rules it is merging under.
    for doc in (SKILL, AGENTS, DOC):
        assert CARVE_OUT in doc
    assert "do not merge it, however clean its reviews" in SKILL
    assert "is Joshua's to merge, however clean its reviews" in AGENTS
    assert "the session does not merge it, however clean its reviews" in DOC
    # The operator's own sentence is on record beside the condition it sets.
    assert ("stays mine to merge, however clean its reviews" in DOC)


def test_a_security_marker_that_reports_findings_is_never_clean():
    # On PR #26 Codex set both booleans to true when it posted security findings. Fails
    # if condition 3 stops refusing that, or treats null as proof of a clean review.
    for phrase in ("`has_any_findings` is not true and its `has_unresolved_findings` is not true",
                   "null or false does not by itself mean clean",
                   "the Codex app has posted no security finding for that commit"):
        assert phrase in DOC, phrase


def test_no_text_still_says_the_checker_does_not_exist():
    for doc in (SKILL, AGENTS):
        assert "by hand until" not in doc and "once the checker exists" not in doc
    assert "by hand until the checker exists" not in DOC
    assert "scripts/security_review_check.py --base origin/main --head HEAD" in SKILL
