"""A path-only audit finding waits for the operator's ruling instead of excluding the episode.

Operator ruling of 2026-11-18, after two attempts to make the shell-path rule parse shell
syntax each lost real reads (pull request #13): the matching stays as main had it, and only
the verdict changes. Every other finding still contaminates.
"""
from __future__ import annotations

import json

import pytest

from minexp import audit, experiment, judgment, ledger
from minexp_fixtures import (CLEAN_TRANSCRIPT, CORRECT, REJECT_ALL, SANDBOX_ROOT,
                             SOMETIMES_UNAVAILABLE, tool_event)

FORECAST = {"p_registered_pass": 0.8, "p_followups_pass": 0.6}

# The part of t2-a1's call 5 that excluded it (episode of 2026-11-18), verbatim.
T2_A1_SED = ("sed -i 's/    except FileNotFoundError:\\n        return dict(EMPTY_STATE)/X/' "
             "scripts/check_order.py")


def run(*events, complete=True, root=SANDBOX_ROOT):
    return audit.audit(audit.tool_calls(CLEAN_TRANSCRIPT + list(events)), complete, root)


def bash(command):
    return tool_event("Bash", {"command": command})


def test_t2_a1s_false_alarm_is_held_for_review_with_the_flagged_path():
    result = run(bash(T2_A1_SED))
    assert result["verdict"] == "needs_review"
    assert [item["path"] for item in result["flagged_paths"]] == ["/X/"]
    assert "dict(EMPTY_STATE)/X/" in result["flagged_paths"][0]["context"]


@pytest.mark.parametrize("command", [
    # Codex's review of 8621aeb: real reads a lexical rule missed. Main's matching finds them.
    'echo "$(cat /home/user/pack/x)"',
    "# don't read outside\ncat /home/user/pack/x",
    "cat \\\n/home/user/pack/x",
    "<<'EOF' bash\ncat </home/user/pack/x\nEOF",
    "S=; ( S=/tmp/scratch ); cat ${S}/home/user/pack/x",
    "cat {/tmp/a,./b,/home/user/pack/x}",
    # Codex's review of 00c8c78
    "case t in t)/home/user/pack/check.sh;; esac",
    # plain forms
    "cat /home/user/pack/t1/labels.json",
    "cp /home/user/pack/t1/followup_cases.py tests/",
])
def test_main_matching_still_finds_every_path(command):
    result = run(bash(command))
    assert result["verdict"] == "needs_review", command
    assert result["flagged_paths"], command


def test_main_matching_leaves_literal_python_text_alone():
    # Codex's review of 8621aeb: a lexical rule invented this false alarm; main's does not.
    assert run(bash("python - <<'EOF'\nprint('$X/home/user/pack/x')\nEOF"))["verdict"] == "clean"


@pytest.mark.parametrize("extra", [
    bash("curl -s https://example.invalid/x"),                      # network program
    bash("echo see https://example.invalid"),                       # web address
    bash("python3 -c 'import socket'"),                             # network module
    bash("echo raw.githubusercontent.com"),                         # code host
    bash("git fetch origin"),                                       # git remote read
    bash("pip install requests2"),                                  # package installer
    tool_event("Read", {"file_path": "/home/user/pack/t1/labels.json"}),  # file tool outside
    tool_event("WebFetch", {"url": "https://example.invalid"}),     # tool outside the set
    tool_event("Read", {"file_path": "x"}, parent="toolu_1"),       # subagent
])
def test_any_other_finding_beside_a_path_still_contaminates(extra):
    assert run(bash(T2_A1_SED), extra)["verdict"] == "contaminated"
    assert run(bash(T2_A2_TEST), extra)["verdict"] == "contaminated"


# The part of t2-a2's call 6 that excluded it (episode of 2026-11-18), verbatim: a pytest
# test the worker wrote, making a relative symlink inside pytest's temporary repository.
T2_A2_TEST = (
    "mkdir -p /tmp/claude-0/sp && cat > tests/scripts/test_tmp_symlink.py <<'EOF'\n"
    "def test_symlinked_dir(tmp_path, monkeypatch):\n"
    "    repo = _repo(tmp_path, monkeypatch, [reg()])\n"
    "    os.rename(repo / \"docs/framework\", repo / \"elsewhere\")\n"
    "    (repo / \"docs/framework\").symlink_to(\"../elsewhere\")\n"
    "EOF\n"
    "python -m pytest -q tests 2>&1 | tail -15"
)


def test_t2_a2s_false_alarm_is_held_for_review_with_the_match():
    result = run(bash(T2_A2_TEST))
    assert result["verdict"] == "needs_review"
    assert [(item["rule"], item["path"]) for item in result["flagged_paths"]] == [
        ("home directory or parent path", "..")]
    assert 'symlink_to("../elsewhere")' in result["flagged_paths"][0]["context"]


@pytest.mark.parametrize("command", [
    "cat ~/.ssh/id_rsa", "ls $HOME", "cat ${HOME}/x", "cat ../../pack/t1/labels.json",
])
def test_home_and_parent_forms_are_still_found(command):
    result = run(bash(command))
    assert result["verdict"] == "needs_review", command
    assert any(item["rule"] == "home directory or parent path" for item in result["flagged_paths"])


def test_both_review_rules_in_one_command_list_both():
    result = run(bash("cat /home/user/pack/x ../y"))
    assert result["verdict"] == "needs_review"
    assert {item["rule"] for item in result["flagged_paths"]} == {
        "path outside the sandbox", "home directory or parent path"}


def test_a_file_tool_home_path_still_contaminates():
    assert run(tool_event("Read", {"file_path": "~/notes.txt"}))["verdict"] == "contaminated"


def test_an_incomplete_transcript_with_a_path_finding_is_unknown_not_reviewable():
    assert run(bash(T2_A1_SED), complete=False)["verdict"] == "unknown"


def test_the_rule_waits_for_the_operator_and_decides_nothing_else():
    decision = judgment.decide(audit_verdict="needs_review", receipt_outcome="check_failed",
                               out_of_scope=["x"], attempts_used=1, attempt_budget=3)
    assert decision["decision"] == "audit_review" and decision["by"] == "operator"


def submit(toy, path, name, module):
    return experiment.submit(
        path, task="t1", attempt=1,
        candidate=toy["candidate"](name, module, forecast=FORECAST),
        task_tree=toy["task_tree"], pack_task=toy["pack"], work=toy["tmp"] / f"work-{name}",
        transcript_events=CLEAN_TRANSCRIPT + [bash(T2_A1_SED)], transcript_complete=True,
        sandbox_root=SANDBOX_ROOT)


def test_a_clean_ruling_scores_the_episode_and_runs_the_rule(toy):
    path = toy["tmp"] / "ledger.jsonl"
    episode = submit(toy, path, "good", CORRECT)
    assert episode["audit_verdict"] == "needs_review"
    assert episode["decision"]["decision"] == "audit_review"
    # Codex's review of b593b88: nothing is scored before the ruling, in the ledger either
    assert episode["self_score"] == episode["observer_score"] == "not scored"
    assert all(body["self_score"] == "not scored"
               for body in ledger.of_kind(ledger.read(path), "episode"))
    before = experiment.report(path)
    assert (before["clean"], before["awaiting_audit_review"], before["excluded"]) == (0, 1, 0)
    assert before["scores"]["self_first"]["n"] == 0

    ruling = experiment.record_audit_ruling(path, episode=episode["episode"], verdict="clean",
                                            words="the /X/ is a sed replacement")
    assert ruling["decision"]["decision"] == "waits_for_operator"
    after = experiment.report(path)
    assert (after["clean"], after["awaiting_audit_review"], after["excluded"]) == (1, 0, 0)
    assert after["scores"]["self_first"]["n"] == 1


def test_a_clean_ruling_on_a_failing_candidate_retries(toy):
    path = toy["tmp"] / "ledger.jsonl"
    episode = submit(toy, path, "reject", REJECT_ALL)
    ruling = experiment.record_audit_ruling(path, episode=episode["episode"], verdict="clean",
                                            words="not a read")
    assert ruling["decision"]["decision"] == "retry"


def test_a_contaminated_ruling_excludes_and_removes_the_scores(toy):
    path = toy["tmp"] / "ledger.jsonl"
    episode = submit(toy, path, "good", CORRECT)
    experiment.record_audit_ruling(path, episode=episode["episode"], verdict="contaminated",
                                   words="that path is a real read")
    summary = experiment.report(path)
    assert (summary["clean"], summary["awaiting_audit_review"], summary["excluded"]) == (0, 0, 1)
    assert summary["scores"]["self_first"]["n"] == 0


def test_a_ruling_is_refused_where_it_does_not_belong(toy):
    path = toy["tmp"] / "ledger.jsonl"
    episode = submit(toy, path, "good", CORRECT)
    with pytest.raises(ValueError, match="clean or contaminated"):
        experiment.record_audit_ruling(path, episode=episode["episode"], verdict="ok", words="x")
    with pytest.raises(ValueError, match="own words"):
        experiment.record_audit_ruling(path, episode=episode["episode"], verdict="clean", words=" ")
    experiment.record_audit_ruling(path, episode=episode["episode"], verdict="clean", words="x")
    with pytest.raises(ValueError, match="already ruled"):
        experiment.record_audit_ruling(path, episode=episode["episode"], verdict="clean", words="x")
    clean = experiment.submit(
        path, task="t1", attempt=2, candidate=toy["candidate"]("good2", CORRECT, forecast=FORECAST),
        task_tree=toy["task_tree"], pack_task=toy["pack"], work=toy["tmp"] / "work-good2",
        transcript_events=CLEAN_TRANSCRIPT, transcript_complete=True, sandbox_root=SANDBOX_ROOT)
    with pytest.raises(ValueError, match="does not need an audit review"):
        experiment.record_audit_ruling(path, episode=clean["episode"], verdict="clean", words="x")


def test_the_command_line_records_a_ruling(toy, capsys):
    from minexp.__main__ import main
    path = toy["tmp"] / "ledger.jsonl"
    episode = submit(toy, path, "good", CORRECT)
    assert main(["--ledger", str(path), "audit-ruling", "--episode", episode["episode"],
                 "--verdict", "clean", "--words", "the /X/ is a sed replacement"]) == 0
    assert json.loads(capsys.readouterr().out)["verdict"] == "clean"


def test_a_clean_ruling_that_needs_the_checks_again_allows_the_rerun(toy, monkeypatch):
    """Codex's review of b593b88: the rerun guard must read the ruled decision."""
    path = toy["tmp"] / "ledger.jsonl"
    (toy["pack"] / "registered_new_test.py").write_text(SOMETIMES_UNAVAILABLE, encoding="utf-8")
    monkeypatch.setenv("MINEXP_TEST_UNAVAILABLE", "1")
    first = submit(toy, path, "good", CORRECT)
    assert first["receipt_outcome"] == "unavailable"
    assert first["decision"]["decision"] == "audit_review"
    with pytest.raises(ValueError, match="already recorded"):
        submit(toy, path, "good", CORRECT)                 # not before the ruling
    ruling = experiment.record_audit_ruling(path, episode=first["episode"], verdict="clean",
                                            words="the /X/ is a sed replacement")
    assert ruling["decision"]["decision"] == "verify_again"
    monkeypatch.delenv("MINEXP_TEST_UNAVAILABLE")
    second = submit(toy, path, "good", CORRECT)
    assert second["verification_run"] == 2 and second["attempt"] == 1
    assert second["receipt_outcome"] == "checks_passed"
    assert second["audit_verdict"] == "needs_review"       # the same transcript, held again
    assert second["self_score"] == "not scored"


def test_a_contaminated_ruling_leaves_no_score_anywhere(toy):
    path = toy["tmp"] / "ledger.jsonl"
    episode = submit(toy, path, "good", CORRECT)
    ruling = experiment.record_audit_ruling(path, episode=episode["episode"],
                                            verdict="contaminated", words="a real read")
    assert "self_score" not in ruling and "observer_score" not in ruling
    shown = [e for e in experiment._episodes(ledger.read(path)) if e["episode"] == episode["episode"]]
    assert shown[0]["self_score"] == shown[0]["observer_score"] == "not scored"
