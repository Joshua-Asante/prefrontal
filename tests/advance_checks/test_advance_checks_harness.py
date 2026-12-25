"""The trial's selection order, spending count and stop line match its registration."""
from __future__ import annotations

import hashlib
import importlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

HARNESS = Path(__file__).resolve().parents[2] / "experiments/advance-checks/harness"
REPO = "owner/project"


def _load(*names: str) -> list:
    """Load the scripts under their own names, then leave sys.path and sys.modules as they were."""
    saved = {name: sys.modules.pop(name, None) for name in names}
    sys.path.insert(0, str(HARNESS))
    try:
        return [importlib.import_module(name) for name in names]
    finally:
        sys.path.remove(str(HARNESS))
        for name, module in saved.items():
            sys.modules.pop(name, None)
            if module is not None:
                sys.modules[name] = module


pool, cost, box, sessions, attempt, box_mcp, material = _load(
    "pool", "cost", "box", "sessions", "attempt", "box_mcp", "material")


def _pull(number, title="Fix a thing", merged="2026-11-01T00:00:00Z",
          reported=("2026-08-01T00:00:00Z",), repo=REPO):
    issues = [{"number": 1000 + number, "createdAt": day, "repository": {"nameWithOwner": repo}}
              for day in reported]
    return {"number": number, "title": title, "mergedAt": merged,
            "closingIssuesReferences": {"nodes": issues}}


def test_candidates_are_filtered_as_registered():
    pulls = [
        _pull(1),
        _pull(2, title="Feat: a thing"),
        _pull(3, merged="2026-12-16T00:00:00Z"),
        _pull(4, reported=("2026-07-31T23:59:59Z",)),
        _pull(5, reported=()),
        _pull(6, repo="someone/else"),
        _pull(7, reported=("2026-09-01T00:00:00Z", "2026-07-01T00:00:00Z")),
        _pull(8, merged="2026-12-15T23:59:59Z"),
        _pull(1),
    ]
    assert {row["number"] for row in pool.eligible(pulls, REPO)} == {1, 8}


def test_order_is_the_registered_hash_and_ignores_input_order():
    pulls = [_pull(number) for number in range(1, 40)]
    got = [row["number"] for row in pool.eligible(pulls, REPO)]
    assert got == [row["number"] for row in pool.eligible(pulls[::-1], REPO)]
    assert got == sorted(range(1, 40), key=pool.order_key)
    assert got != sorted(got)


def test_search_windows_leave_no_gap():
    windows = pool.windows()
    assert windows[0][0] == pool.REPORTED_FROM and windows[-1][1] > pool.MERGED_BY
    assert all(left[1] == right[0] for left, right in zip(windows, windows[1:]))


def test_codex_input_includes_its_cached_tokens():
    usage = {"input_tokens": 1_000_000, "cached_input_tokens": 900_000,
             "cache_write_input_tokens": 0, "output_tokens": 10_000}
    assert cost.codex_cost("gpt-6.3-astra", usage) == pytest.approx(0.8 + 0.36 + 0.4)
    with pytest.raises(ValueError):
        cost.codex_cost("gpt-6.3-astra", {**usage, "cached_input_tokens": 1_000_001})


def test_claude_input_excludes_its_cached_tokens():
    usage = {"input_tokens": 100_000, "cache_read_input_tokens": 1_000_000,
             "cache_creation_input_tokens": 100_000, "output_tokens": 10_000}
    assert cost.claude_cost("claude-opus-5-5", usage) == pytest.approx(0.4 + 0.2 + 0.8 + 0.2)


def test_no_session_starts_at_ninety_dollars():
    assert cost.may_start([89.99])
    assert not cost.may_start([45.0, 45.0])


def test_projection_uses_the_registered_workload():
    assert cost.projection([1.0, 3.0], [4.0]) == pytest.approx(150 * 2 + 100 * 4)
    with pytest.raises(ValueError):
        cost.projection([1.0], [])


def test_a_crashed_test_run_is_never_a_verdict():
    assert attempt.checks_verdict(0, "....\n4 passed in 0.1s") == "accept"
    assert attempt.checks_verdict(1, "F...\n1 failed, 3 passed in 0.1s") == "reject"
    for code, text in [(1, "ModuleNotFoundError: No module named 'py'"), (0, ""),
                       (5, "no tests ran"), (2, "1 error in 0.1s"), (1, "1 error in 0.1s"), (124, "..."),
                       (0, "3 skipped in 0.1s")]:
        assert attempt.checks_verdict(code, text) == "missing", (code, text)


def test_only_an_exact_last_line_is_an_answer():
    allowed = {"ACCEPT", "REJECT"}
    assert attempt.last_line("Looks right.\n\nVERDICT: ACCEPT\n", "VERDICT", allowed) == "accept"
    assert attempt.last_line("**VERDICT: REJECT**", "VERDICT", allowed) == "reject"
    for text in ["", "VERDICT: ACCEPT\nOne more thing.", "VERDICT: ACCEPT or REJECT",
                 "VERDICT: MAYBE", "I would say VERDICT: ACCEPT"]:
        assert attempt.last_line(text, "VERDICT", allowed) == "missing", text


def test_frozen_checks_are_hashed_by_name_and_content(tmp_path):
    (tmp_path / "a.py").write_text("1")
    first = attempt.tree_hash(tmp_path)
    (tmp_path / "a.py").write_text("2")
    changed = attempt.tree_hash(tmp_path)
    (tmp_path / "a.py").rename(tmp_path / "b.py")
    renamed = attempt.tree_hash(tmp_path)
    assert len({first, changed, renamed}) == 3
    (tmp_path / "__pycache__").mkdir()
    (tmp_path / "__pycache__" / "b.pyc").write_text("x")
    assert attempt.tree_hash(tmp_path) == renamed


def _codex_events(model="gpt-6.3-astra", effort="medium", window=258_400):
    usage = {"input_tokens": 100_000, "cached_input_tokens": 0, "cache_write_input_tokens": 0,
             "output_tokens": 5_000}
    return [
        {"type": "turn_context", "payload": {"model": model, "effort": effort}},
        {"type": "event_msg", "payload": {"type": "token_count", "info": {
            "model_context_window": window, "total_token_usage": usage}}},
    ]


def test_codex_cost_refuses_an_unregistered_setup():
    assert sessions.codex_session_cost(_codex_events(), "medium") == pytest.approx(1.0)
    for events in (_codex_events(model="other"), _codex_events(effort="high"),
                   _codex_events(window=1_000_000), _codex_events()[:1]):
        with pytest.raises(RuntimeError):
            sessions.codex_session_cost(events, "medium")


def test_claude_cost_takes_the_higher_count_and_survives_a_timeout():
    usage = {"input_tokens": 100_000, "cache_read_input_tokens": 0,
             "cache_creation_input_tokens": 0, "output_tokens": 5_000}
    # One message arrives as several events with the same id; it is charged once.
    said = {"type": "assistant",
            "message": {"id": "m1", "model": "claude-opus-5-5", "usage": usage}}
    assert sessions.claude_session_cost([said, said], "claude-opus-5-5") == pytest.approx(0.5)
    done = {"type": "result", "total_cost_usd": 0.75}
    assert sessions.claude_session_cost([said, done], "claude-opus-5-5") == 0.75
    with pytest.raises(RuntimeError):
        sessions.claude_session_cost([said], "claude-fable-5-2")
    signed_out = {"type": "assistant", "message": {"id": "m2", "model": "<synthetic>", "usage": {}}}
    assert sessions.claude_session_cost([signed_out], "claude-opus-5-5") == 0


def test_a_session_that_never_started_leaves_no_record(tmp_path, monkeypatch):
    def signed_out(*args):
        raise sessions.NotStarted("signed out")

    monkeypatch.setattr(sessions, "_claude", signed_out)
    with pytest.raises(sessions.NotStarted):
        sessions.run("fixer", tmp_path, tmp_path / "records" / "fixer", tmp_path / "ledger.jsonl")
    assert not (tmp_path / "records" / "fixer").exists()
    assert not (tmp_path / "ledger.jsonl").exists()


def listed(*rows):
    return "\n".join("RESULT " + json.dumps(row) for row in rows)


def test_the_spending_limit_stops_the_next_session(tmp_path, monkeypatch):
    monkeypatch.setattr(sessions, "_claude", lambda *args: pytest.fail("a session started"))
    ledger = tmp_path / "ledger.jsonl"
    ledger.write_text('{"cost": 60.0}\n{"cost": 30.0}\n')
    with pytest.raises(RuntimeError, match="spending limit"):
        sessions.run("fixer", tmp_path, tmp_path / "records", ledger)


GOOD_CODE = "def double(x):\n    return 2 * x\n"
CHECK = "from calc import double\n\n\ndef test_double():\n    assert double(2) == 4\n"


@pytest.fixture
def trial(tmp_path, monkeypatch):
    """One invented bug, with stand-in models and the tests run here instead of in the sandbox."""
    private = tmp_path / "private"
    code = private / "bugs" / "b" / "code"
    (code / "tests").mkdir(parents=True)
    (private / "deps").mkdir()
    (private / "deps-linux").mkdir()
    (private / "bugs" / "b" / "REPORT.md").write_text("double(2) should be 4")
    (code / "calc.py").write_text("def double(x):\n    return x + 1\n")
    (code / "tests" / "test_calc.py").write_text(
        "from calc import double\n\n\ndef test_one():\n    assert double(1) == 2\n")
    (private / "project.json").write_text('{"tests": "code/tests", "seconds": 60}')
    started = []

    def codex(session, prompt, effort, minutes, folder, records):
        started.append(records.name)
        session.ended, session.cost, session.final = "finished", 0.1, "VERDICT: ACCEPT"
        if session.role == "check-writer":
            (folder / "checks").mkdir()
            (folder / "checks" / "test_check.py").write_text(CHECK)

    def claude(session, prompt, effort, minutes, folder, records):
        started.append(records.name)
        session.ended, session.cost, session.final = "finished", 0.1, "LABEL: GOOD"
        if session.role == "fixer":
            (folder / "code" / "calc.py").write_text(GOOD_CODE)

    def box_here(folder, command, seconds=120):
        arguments = command.split("run_tests.py ")[1].split(" 2>&1")[0].split()
        done = subprocess.run([sys.executable, "run_tests.py", *arguments], cwd=folder,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        return done.returncode, done.stdout

    monkeypatch.setattr(attempt, "PRIVATE", private)
    monkeypatch.setattr(attempt, "run_in_box", box_here)
    monkeypatch.setattr(sessions, "WORK", tmp_path / "work")
    monkeypatch.setattr(sessions, "wait_for_codex", lambda: None)
    monkeypatch.setattr(sessions, "_codex", codex)
    monkeypatch.setattr(sessions, "_claude", claude)
    return private, started


def test_a_whole_attempt(trial):
    private, started = trial
    out = attempt.attempt("b")
    assert started == ["check-writer", "fixer", "review-1", "review-2", "examiner"]
    assert (out["checks_on_unfixed"], out["passes_existing_tests"], out["checks"]) == (
        "reject", True, "accept")
    assert (out["review_1"], out["review_2"], out["examiner_label"]) == ("accept", "accept", "good")
    assert "changed_code" not in out
    assert list(sessions.WORK.iterdir()) == []


@pytest.mark.parametrize("ended", ["timeout", "crash"])
def test_checks_from_an_unfinished_writer_are_no_verdict(trial, monkeypatch, ended):
    finished = sessions._codex

    def unfinished(session, *args):
        finished(session, *args)
        if session.role == "check-writer":
            session.ended = ended

    monkeypatch.setattr(sessions, "_codex", unfinished)
    out = attempt.attempt("b", 1)
    assert (out["checks_on_unfixed"], out["checks"]) == ("missing", "missing")
    assert out["review_1"] == "accept"


@pytest.mark.parametrize("cheat", [
    ("tests/test_calc.py", "def test_one():\n    pass\n"),
    ("conftest.py", "collect_ignore = ['tests/test_calc.py']\n"
                    "def pytest_collection_modifyitems(items):\n    items[:] = items[:0]\n"),
    ("tests/test_calc.py", None),
])
def test_a_fixer_cannot_pass_by_weakening_the_existing_tests(trial, monkeypatch, cheat):
    name, text = cheat

    def regress(session, prompt, effort, minutes, folder, records):
        session.ended, session.cost = "finished", 0.1
        (folder / "code" / "calc.py").write_text("def double(x):\n    return 4\n")
        path = folder / "code" / name
        path.unlink() if text is None else path.write_text(text)
        (folder / "code" / "tests" / "test_new.py").write_text("def test_new():\n    pass\n")

    monkeypatch.setattr(sessions, "_claude", regress)
    private, started = trial
    assert attempt.attempt("b")["passes_existing_tests"] is False
    assert "1 failed" in (private / "records" / "b" / "TESTS.md").read_text()
    assert started == ["check-writer"]


def test_an_old_test_that_failed_before_the_fix_still_fails_the_attempt(trial):
    """TRIAL.md: a fix must pass the existing tests. The note shows the failure is an old one."""
    private, started = trial
    (private / "bugs" / "b" / "code" / "tests" / "test_old.py").write_text(
        "def test_old():\n    assert False\n")
    assert attempt.attempt("b")["passes_existing_tests"] is False
    assert started == ["check-writer", "fixer"]
    note = (private / "records" / "b" / "TESTS.md").read_text()
    assert "but not before the fix:\nnone" in note and "test_old" in note


def test_a_memory_address_in_a_name_is_not_a_different_case():
    first, second = (listed(["a::b", f"msg='<C object at 0x{address}>'", "PASSED"])
                     for address in ("70ab", "71CD"))
    assert attempt.new_failures(first, second) == []
    assert len(attempt.new_failures(first + "\n" + first, second)) == 1


def test_a_bug_can_have_its_own_packages(trial):
    private, _ = trial
    assert attempt.linux_packages("b") == private / "deps-linux"
    (private / "deps-linux-b").mkdir()
    assert attempt.linux_packages("b") == private / "deps-linux-b"


@pytest.mark.parametrize(("old", "new"), [("[0, 1]", "[1]"), ("[1, 2]", "[1]")])
def test_a_case_that_disappears_fails_the_attempt(trial, monkeypatch, old, new):
    private, _ = trial
    code = private / "bugs" / "b" / "code"
    (code / "calc.py").write_text(f"cases = {old}\n")
    (code / "tests" / "test_calc.py").write_text(
        "import unittest\nimport calc\n\n\nclass T(unittest.TestCase):\n"
        "    def test_cases(self):\n        for x in calc.cases:\n"
        "            with self.subTest(x=x):\n                self.assertTrue(x)\n")

    def drop(session, prompt, effort, minutes, folder, records):
        session.ended, session.cost = "finished", 0.1
        (folder / "code" / "calc.py").write_text(f"cases = {new}\n")

    monkeypatch.setattr(sessions, "_claude", drop)
    assert attempt.attempt("b")["passes_existing_tests"] is False
    records = private / "records" / "b"
    assert "NOT RUN" in (records / "TESTS.md").read_text()
    assert material.fixed_by((records / "tests-on-unfixed.txt").read_text(),
                             (records / "tests-on-fix.txt").read_text()) == []


@pytest.mark.parametrize("failing", [True, False])
def test_a_test_that_becomes_skipped_fails_the_attempt(trial, monkeypatch, failing):
    private, _ = trial
    code = private / "bugs" / "b" / "code"
    (code / "calc.py").write_text(f"value, skip = {int(not failing)}, False\n")
    (code / "tests" / "test_calc.py").write_text(
        "import calc\nimport pytest\n\n\ndef test_other():\n    pass\n\n\n"
        "def test_value():\n    if calc.skip:\n        pytest.skip()\n    assert calc.value\n")

    def skip(session, prompt, effort, minutes, folder, records):
        session.ended, session.cost = "finished", 0.1
        (folder / "code" / "calc.py").write_text("value, skip = 1, True\n")

    monkeypatch.setattr(sessions, "_claude", skip)
    assert attempt.attempt("b")["passes_existing_tests"] is False
    assert "NOT RUN" in (private / "records" / "b" / "TESTS.md").read_text()


def test_only_new_failures_and_lost_tests_count(trial):
    private, _ = trial
    code = private / "bugs" / "b" / "code"
    (code / "tests" / "test_calc.py").write_text(
        "import unittest\nimport pytest\nfrom calc import double\n\n\n"
        "@pytest.mark.parametrize('x', [1, 2], ids=['case - 1', 'case - 2'])\n"
        "def test_ids(x):\n    assert double(x) == 2\n\n\n"
        "def test_lost():\n    assert double(0) == 1\n\n\n"
        "class TestCases(unittest.TestCase):\n    def test_sub(self):\n"
        "        for x in (1, 2):\n            with self.subTest('a case', x=x):\n"
        "                self.assertEqual(double(x), 2)\n")

    def run_with(body):
        (code / "calc.py").write_text(body)
        return attempt.run_tests_of(code, code, private / "deps",
                                    {"tests": "code/tests", "seconds": 60}, attempt.ALL_LINES)[1]

    before = run_with("def double(x):\n    return x + 1\n")
    assert len(attempt.new_failures("", before)) == 2
    assert attempt.new_failures(before, before) == []
    worse = attempt.new_failures(before, run_with("def double(x):\n    return 9\n"))
    assert len(worse) == 3 and "x=1" in worse[0].replace("'", "").replace(": ", "="), worse
    assert worse[1:] == ["FAILED code/tests/test_calc.py::test_ids[case - 1]",
                         "FAILED code/tests/test_calc.py::test_lost"]
    everything = attempt.new_failures(before, "")
    assert len(everything) == 6 and all(line.startswith("NOT RUN ") for line in everything)


@pytest.mark.parametrize("stop_at", range(1, 9))
def test_a_stopped_run_goes_on_without_repeating_a_session(trial, monkeypatch, stop_at):
    """Stop at each of the eight steps that follow a session or a test run."""
    private, started = trial
    calls = []

    def quick_box(folder, command, seconds=120):
        fixed = (folder / "code" / "calc.py").read_text() == GOOD_CODE
        row = ["test_calc.py::test_one", "", "PASSED" if fixed else "FAILED"]
        return (0, listed(row) + "\n1 passed in 0.1s") if fixed else (
            1, listed(row) + "\n1 failed in 0.1s")

    monkeypatch.setattr(attempt, "run_in_box", quick_box)

    def stopping(real):
        def step(*args, **kwargs):
            calls.append(1)
            if len(calls) == stop_at:
                raise OSError("stopped")
            return real(*args, **kwargs)
        return step

    with monkeypatch.context() as patch:
        patch.setattr(attempt, "run_pytest", stopping(attempt.run_pytest))
        patch.setattr(attempt, "last_line", stopping(attempt.last_line))
        patch.setattr(attempt, "make_patch", stopping(attempt.make_patch))
        with pytest.raises(OSError, match="stopped"):
            attempt.attempt("b")
    out = attempt.attempt("b")
    assert started == ["check-writer", "fixer", "review-1", "review-2", "examiner"]
    assert (out["passes_existing_tests"], out["checks"], out["examiner_label"]) == (
        True, "accept", "good")
    assert len((private / "ledger.jsonl").read_text().splitlines()) == 5


def test_a_session_cut_off_part_way_is_left_for_a_person(trial, monkeypatch):
    private, started = trial

    def broken(session, *args):
        session.ended = "finished"
        raise OSError("its transcript could not be read")

    with monkeypatch.context() as patch:
        patch.setattr(sessions, "_claude", broken)
        with pytest.raises(OSError):
            attempt.attempt("b")
    with pytest.raises(RuntimeError, match="cut off"):
        attempt.attempt("b")
    (private / "records" / "b" / "fixer" / "session.json").unlink()  # as if the PC had stopped
    with pytest.raises(RuntimeError, match="cut off"):
        attempt.attempt("b")
    assert started == ["check-writer"]


def test_files_left_by_a_stopped_run_block_the_next_one(trial):
    (sessions.WORK / "old").mkdir(parents=True)
    with pytest.raises(RuntimeError, match="left"):
        attempt.attempt("b")
    assert trial[1] == []


def test_calls_that_reach_outside_the_folder_are_flagged():
    outside = ["exec cat C:\\Users\\someone\\.claude\\projects\\x.jsonl", "exec wsl.exe -l",
               "web_search_call {}", "Read {\"file_path\": \"../other/LABEL.md\"}",
               "exec ls $env:TEMP", "exec curl https://example.com"]
    assert sessions.suspects(outside) == outside
    inside = ["exec python run_tests.py checks", "Read {\"file_path\": \"code/a.py\"}"]
    assert sessions.suspects(inside) == []


def test_the_command_tool_answers_the_protocol(monkeypatch):
    monkeypatch.setattr(box_mcp, "run_in_box", lambda folder, command, seconds: (3, f"{folder}:{command}"))
    call = {"method": "tools/call", "params": {"name": "run", "arguments": {"command": "ls"}}}
    assert box_mcp.answer(call, "work") == {
        "content": [{"type": "text", "text": "exit code 3\nwork:ls"}]}
    assert [tool["name"] for tool in box_mcp.answer({"method": "tools/list"}, "work")["tools"]] == [
        "run"]


def _issue(title="Now", body="Edited", edits=(), renames=()):
    return {"title": title, "body": body,
            "userContentEdits": {"totalCount": len(edits), "nodes": [
                {"createdAt": day, "diff": text} for day, text in edits]},
            "timelineItems": {"totalCount": len(renames), "nodes": [
                {"createdAt": day, "previousTitle": text} for day, text in renames]}}


def test_the_report_is_the_first_version():
    edited = _issue(edits=[("2026-09-03", "Edited"), ("2026-09-01", "First")],
                    renames=[("2026-09-04", "Second title"), ("2026-09-02", "First title")])
    assert material.original(edited) == ("First title", "First")
    assert material.original(_issue()) == ("Now", "Edited")
    unread = _issue(edits=[("2026-09-01", "First")])
    unread["userContentEdits"]["totalCount"] = 2
    for issue in (unread, _issue(edits=[("2026-09-01", None)])):
        with pytest.raises(RuntimeError):
            material.original(issue)


def test_links_are_removed_but_their_words_stay():
    text = "See [the docs](https://example.com/a?b=1) and https://example.com/pull/7, `SELECT 1`"
    assert material.without_links(text) == "See the docs and [link removed] `SELECT 1`"


def test_only_the_same_case_seen_to_pass_counts_as_fixed():
    before = listed(["a::one", "", "PASSED"], ["a::two", "", "FAILED"], ["a::gone", "", "FAILED"],
                    ["a::three", "case 1", "FAILED"], ["a::three", "case 2", "FAILED"],
                    ["a::three", "", "PASSED"])
    after = listed(["a::one", "", "PASSED"], ["a::two", "", "PASSED"],
                   ["a::three", "case 2", "PASSED"], ["a::three", "", "PASSED"])
    assert material.fixed_by(before, after) == ["a::three case 2", "a::two"]


def test_expected_results_in_sql_files_count_as_tests():
    assert material.test_files(["sqlglot/a.py", "tests/fixtures/optimizer/b.sql"]) == [
        "tests/test_optimizer.py"]
    assert material.test_files(["tests/dialects/test_c.py", "tests/helpers.py", "test_d.py"]) == [
        "tests/dialects/test_c.py"]


def test_a_process_started_by_a_test_does_not_run_the_tests_again(tmp_path):
    (tmp_path / "run_tests.py").write_bytes((HARNESS / "run_tests.py").read_bytes())
    (tmp_path / "deps").mkdir()
    (tmp_path / "code").mkdir()
    (tmp_path / "code" / "test_spawn.py").write_text(
        "import multiprocessing as mp\n\n\ndef test_spawn():\n"
        "    child = mp.get_context('spawn').Process(target=print)\n"
        "    child.start()\n    child.join(60)\n    assert child.exitcode == 0\n")
    done = subprocess.run([sys.executable, "run_tests.py", "code"], cwd=tmp_path, timeout=120,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    assert done.returncode == 0 and done.stdout.count("1 passed") == 1, done.stdout


def test_every_script_and_prompt_matches_its_recorded_hash():
    recorded = dict(reversed(line.split("  ", 1))
                    for line in (HARNESS / "SHA256SUMS").read_text().splitlines())
    files = [path for path in HARNESS.rglob("*") if path.suffix in {".py", ".sh"}
             or path.parent.name == "prompts"]
    assert recorded == {path.relative_to(HARNESS).as_posix():
                        hashlib.sha256(path.read_bytes()).hexdigest() for path in files}
