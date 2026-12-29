"""Exercise the branch actually recorded by the hooks, including pre-fix ledgers."""
from __future__ import annotations

import pytest

from test_earlier_work import ledger
from test_push import git, project, stale_work  # noqa: F401
from attention import hooks, place, push, stale


def test_a_tag_cannot_drop_a_hold_or_rename_the_checked_push(project):
    stale_work(project)
    project.start("later")
    project.rely("later:1", "d2")
    assert "--ended d1" in (project.held("later") or "")
    git(project.repo, "tag", "feature")
    assert "--ended d1" in (project.held("later") or "")
    project.ok("reassess", "later:1", "--ended", "d1", "--reason", "checked", "--by", "c")
    project.push("later")
    [check] = stale.push_checks(project.entries())
    assert check.branch == "feature"
    git(project.repo, "tag", "-d", "feature")
    project.commit("later", "later.txt")
    assert project.held("later") is None


def test_a_tag_before_the_briefing_cannot_split_one_branch_in_two(project):
    git(project.repo, "tag", "main")
    project.start("first")
    project.ok("no-premise", "first:1", "--reason", "typo", "--by", "claude")
    commit = project.commit("first")
    project.rely("first:1", "d1")  # The run also repaired earlier work.
    git(project.repo, "tag", "-d", "main")
    project.decide("d2", old="d1")
    project.start("later")
    project.rely("later:1", "d2")
    assert "--ended d1" in (project.held("later") or "")
    [first, later] = stale.shown(project.entries())
    [work] = stale.work(project.entries())
    assert first.branch == later.branch == work.branch == "main"
    assert work.commit == commit


@pytest.mark.parametrize("literal", ["heads/main", "refs/heads/main"])
def test_a_real_nested_branch_does_not_lend_work_to_main(project, literal):
    git(project.repo, "switch", "-q", "-c", literal)
    project.start("nested")
    project.rely("nested:1", "d1")
    project.commit("nested")
    project.decide("d2", old="d1")
    project.start("later")
    project.rely("later:1", "d2")
    assert "--ended d1" in (project.held("later") or "")
    assert stale.work(project.entries())[0].branch == literal
    # Here the bare branch name is also a spelling of another branch.
    assert "not the checked-out branch" in project.held("later", f"git push origin {literal}")
    git(project.repo, "switch", "-q", "main")
    git(project.repo, "tag", "main")
    if literal.startswith("refs/"):
        git(project.repo, "tag", "heads/main")
    assert project.held("later") is None
    # Even with the same name in another namespace, only the actual checked-out ref is allowed.
    other = project.held("later", f"git push origin refs/heads/{literal}")
    assert other is not None and "not the checked-out branch" in other


@pytest.mark.parametrize("label", ["heads/main", "refs/heads/main"])
def test_legacy_work_is_uncertain_on_either_candidate_but_not_on_a_third(project, label):
    project.start("old")
    project.rely("old:1", "d1")
    commit = git(project.repo, "rev-parse", "HEAD")
    hooks._record(project.repo, stale.WORK_COMMITTED,
                  {"session": "old", "branch": label, "commit": commit})
    original = project.entries()
    project.decide("d2", old="d1")
    project.start("later")
    project.rely("later:1", "d2")
    for name in ("main", label):
        if name != "main":
            git(project.repo, "switch", "-q", "-c", name)
        reason = project.held("later")
        assert reason is not None
        assert label in reason and "ambiguous" in reason and "--ended d1" in reason
    git(project.repo, "switch", "-q", "-c", "other")
    assert project.held("later") is None
    assert project.entries()[:len(original)] == original


def test_a_linked_hold_names_legacy_work_and_still_releases_on_a_pass():
    entries = ledger()
    entries[7]["body"]["branch"] = "heads/work"  # Change only this in-memory copy.
    session, head = entries[13]["body"]["session"], entries[15]["body"]["commit"]
    [reason] = push.refusals(entries[:16], session, "work", head, set)
    assert "ambiguous" in reason and "heads/work" in reason and "py-new-test" in reason
    assert entries[5]["body"]["run"] in reason and entries[7]["body"]["commit"][:12] in reason
    assert push.refusals(entries[:17], session, "work", head, set) == []


def test_an_uncertain_commit_cannot_hide_the_first_known_one_after_a_new_setup():
    # Either commit could carry work left uncommitted when the decision changed.
    saved = ledger()
    first = saved[5]["body"]
    session, run = first["session"], first["session"] + ":2"
    later = [("decisions_shown", {**saved[13]["body"], "session": session, "run": run}),
             ("run_no_premise", {**saved[14]["body"], "run": run})]
    for branch, char in (("heads/work", "a"), ("work", "b"), ("work", "c")):
        later.append(("work_committed", {"session": session, "branch": branch, "commit": char * 40}))
    rows = [*saved[:7], *saved[10:13], *({"kind": k, "body": v} for k, v in later)]
    entries = [{**row, "seq": i} for i, row in enumerate(rows, 1)]
    [reason] = push.refusals(entries, session, "work", "c" * 40, set)
    assert "ambiguous" in reason and "a" * 12 in reason and "b" * 12 in reason
    assert "c" * 12 not in reason


def test_ambiguous_old_check_does_not_cover_or_suppress_a_new_exact_check(project):
    git(project.repo, "switch", "-q", "-c", "heads/main")
    project.start("old")
    project.rely("old:1", "d1")
    commit = project.commit("old")
    project.decide("d2", old="d1")
    project.start("later")
    project.rely("later:1", "d2")
    project.ok("dispatch", "later:1", "--by", "c")
    hooks._record(project.repo, stale.PUSH_CHECKED,
                  {"run": "later:1", "branch": "heads/main", "commit": commit})
    assert "--ended d1" in (project.held("later") or "")
    project.ok("reassess", "later:1", "--ended", "d1", "--reason", "checked", "--by", "c")
    project.push("later")
    project.commit("later", "other.txt")
    assert project.held("later") is None


def test_old_push_only_covers_work_the_old_lookup_could_see(project):
    # A pre-fix push on main looked up main alone. It could miss older work under heads/main.
    project.decide("e1")
    project.start("known")
    project.rely("known:1", "e1")
    project.commit("known")
    project.start("unsure")
    project.rely("unsure:1", "d1")
    commit = git(project.repo, "rev-parse", "HEAD")
    hooks._record(project.repo, stale.WORK_COMMITTED,
                  {"session": "unsure", "branch": "heads/main", "commit": commit})
    project.decide("d2", old="d1")
    project.decide("e2", old="e1")
    project.start("later")
    project.rely("later:1", "d2", "e2")
    project.ok("dispatch", "later:1", "--by", "c")
    hooks._record(project.repo, stale.PUSH_CHECKED,
                  {"run": "later:1", "branch": "main", "commit": commit})
    reason = project.held("later")
    assert reason is not None and "unsure:1" in reason and "known:1" not in reason
    project.ok("reassess", "later:1", "--ended", "d1", "--reason", "checked", "--by", "c")
    project.push("later")  # The updated check must be recorded even on the same commit.
    project.commit("later", "more.txt")
    assert project.held("later") is None


def test_a_legacy_label_is_not_a_claim_about_a_new_literal_branch(project):
    git(project.repo, "switch", "-q", "-c", "heads/main")
    project.start("old")
    project.rely("old:1", "d1")
    commit = git(project.repo, "rev-parse", "HEAD")
    body = {"session": "old", "branch": "heads/main", "commit": commit}
    # The explicit ref must bind exactly the name on this event.
    with pytest.raises(stale.StaleContextError, match="branch_ref"):
        stale.check_next(project.entries(), stale.WORK_COMMITTED,
                         {**body, "branch_ref": "refs/heads/main"})
    stale.check_next(project.entries(), stale.WORK_COMMITTED,
                     {**body, "branch_ref": "refs/heads/heads/main"})


@pytest.mark.parametrize("name", ["refs/misc", "refs/heads/unrelated"])
def test_a_unique_literal_ref_name_can_still_be_pushed(project, name):
    git(project.repo, "switch", "-q", "-c", name)
    project.start("literal")
    project.rely("literal:1", "d1")
    for source in (name, f"refs/heads/{name}", "HEAD"):
        assert project.held("literal", f"git push origin {source}") is None


@pytest.mark.parametrize("name", ["main\u00a0", "\u00a0main"])
def test_edge_whitespace_cannot_silently_lose_old_work(project, name):
    project.start("working")
    project.rely("working:1", "d1")
    git(project.repo, "switch", "-q", "-c", name)
    # The old reader stripped both spellings down to 'main'.
    assert place.git(project.repo, "symbolic-ref", "--short", "HEAD") == "main"
    reason = project.held("working")
    assert reason is not None and "whitespace" in reason


def test_invalid_utf8_is_a_structured_refusal_without_a_ledger_write(project):
    # Git can return raw bytes for a local ref. Use the disposable HEAD to exercise
    # that boundary even where the filesystem cannot create such a branch name.
    before = project.entries()
    (project.repo / ".git" / "HEAD").write_bytes(b"ref: refs/heads/work\xff\n")
    code, reply = project.run("show", "--session", "new")
    assert code == 2 and reply["recorded"] is False
    assert "UTF-8" in reply["error"]
    assert reply["error"] in (project.held("new") or "")
    assert project.entries() == before


def test_detached_head_and_non_branch_targets_are_different(project):
    git(project.repo, "switch", "-q", "--detach")
    assert place.branch(project.repo) is None
    git(project.repo, "tag", "release")
    git(project.repo, "symbolic-ref", "HEAD", "refs/tags/release")
    with pytest.raises(place.PlaceError):
        place.branch(project.repo)


def test_git_errors_are_not_detached_heads(tmp_path):
    with pytest.raises(place.PlaceError):
        place.branch(tmp_path / "absent")
