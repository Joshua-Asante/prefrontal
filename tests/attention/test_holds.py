"""The operator's rulings on holds (plan 10, PR E).

Joshua, 2026-12-18 (``docs/rulings.md``): a ruling names any hold as text (the attempt, the gate
and the rule), so it covers audit exclusions, needs-review, refused scope and the slice's own
receipts. The verdict is ``wrong_hold`` or ``right_catch``, his words are required, and it is
recorded as his. Recording it changes nothing: a held run is released only mechanically, and no
pattern is learned from the rulings (decision 2 of 2026-12-07).
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from attention import __main__ as cli  # noqa: E402
from attention import stale  # noqa: E402
from worldview import model  # noqa: E402

SETUP = "a" * 40
BUILT = "b" * 40
BLOB = "d" * 40


def add(entries: list[dict], kind: str, **body) -> dict:
    if kind in stale.KINDS:
        stale.check_next(entries, kind, body)
    else:
        model.check_next(entries, kind, body)
    entry = {"seq": len(entries) + 1, "kind": kind, "body": body}
    entries.append(entry)
    return entry


def premise(entries, belief_id, claim, promote=True):
    add(entries, model.PROPOSED, id=belief_id, scope="t2", claim=claim, evidence=[],
        reopening="a later operator ruling in the same scope", by=model.OPERATOR)
    if promote:
        add(entries, model.PROMOTED, id=belief_id, by=model.OPERATOR, simulated=True)


def setup(entries, run, premises):
    add(entries, stale.RUN_SETUP, run=run, premises=premises, commit=SETUP, by="claude")


def dispatch(entries, run):
    add(entries, stale.RUN_DISPATCHED, run=run, commit=BUILT, by="claude")

RULING = {"attempt": "p4", "gate": "dispatch", "rule": "stale premise rule-a",
          "verdict": "wrong_hold", "words": "that hold was wrong, the cutoff did not matter",
          "by": model.OPERATOR}


def rule(entries, **changes) -> dict:
    return add(entries, stale.HOLD_RULING, **{**RULING, **changes})


def held_run() -> list[dict]:
    """Run p4 relied on rule-a, which the operator superseded: its dispatch receipt holds."""
    entries: list[dict] = []
    premise(entries, "rule-a", "16:00 ET")
    setup(entries, "p4", ["rule-a"])
    premise(entries, "rule-b", "17:00 ET", promote=False)
    add(entries, model.SUPERSEDED, id="rule-a", successor="rule-b", by=model.OPERATOR,
        simulated=True)
    return entries


def test_a_ruling_is_recorded_and_read_back_in_order():
    entries: list[dict] = []
    rule(entries)
    rule(entries, attempt="PR #49 audit", gate="audit exclusion", rule="frozen case NOT RUN",
         verdict="right_catch", words="right to exclude it")
    rulings = stale.hold_rulings(entries)
    assert [(r.seq, r.attempt, r.verdict) for r in rulings] == [
        (1, "p4", "wrong_hold"), (2, "PR #49 audit", "right_catch")]
    assert rulings[0].words == RULING["words"] and rulings[0].gate == "dispatch"


def test_any_hold_may_be_ruled_on_as_text_with_no_recorded_run():
    # E1: audit exclusions, needs-review and refused scope are not slice runs.
    entries: list[dict] = []
    for gate in ("needs-review", "refused scope", "audit exclusion"):
        rule(entries, attempt=f"attempt under {gate}", gate=gate)
    assert len(stale.hold_rulings(entries)) == 3
    assert stale.runs(entries) == []


@pytest.mark.parametrize("changes, message", [
    ({"by": "claude"}, "recorded as the operator's"),
    ({"verdict": "approve"}, "'verdict' must be one of"),
    ({"words": "   "}, "'words' is empty"),
    ({"attempt": ""}, "'attempt' is empty"),
    ({"gate": 3}, "'gate' must be str"),
    ({"note": "x"}, "unknown fields"),
])
def test_a_malformed_ruling_is_refused(changes, message):
    with pytest.raises(stale.StaleContextError, match=message):
        rule([], **changes)


def test_a_ruling_needs_his_words():
    body = {name: value for name, value in RULING.items() if name != "words"}
    with pytest.raises(stale.StaleContextError, match="missing 'words'"):
        stale.check_next([], stale.HOLD_RULING, body)


def test_a_ruling_changes_no_receipt():
    # E2: record only. A wrong_hold ruling on p4 does not release it.
    entries = held_run()
    before = stale.checkpoint(entries, "p4", stale.DISPATCH, BUILT)
    affected = stale.after_supersession(entries, "rule-a")
    assert before.disposition == stale.HOLD
    rule(entries)
    assert stale.checkpoint(entries, "p4", stale.DISPATCH, BUILT) == before
    assert stale.after_supersession(entries, "rule-a") == affected
    with pytest.raises(stale.StaleContextError, match="held at dispatch"):
        dispatch(entries, "p4")


def test_a_held_run_is_released_only_mechanically():
    # Set up again on the successor, whose linked example passed on the commit handed on.
    entries = held_run()
    rule(entries)
    add(entries, stale.EXAMPLE_LINKED, id="ex-b", premise="rule-b", path="tests/test_deadline.py",
        blob=BLOB, test_id="tests/test_deadline.py::test_flat_deadline", by="claude")
    add(entries, stale.EXAMPLE_RERUN, example="ex-b", commit=BUILT, outcome="passed",
        exit_code=0)
    setup(entries, "p4-again", ["rule-b"])
    assert stale.checkpoint(entries, "p4-again", stale.DISPATCH, BUILT).disposition == \
        stale.CONTINUE
    dispatch(entries, "p4-again")


# command line ---------------------------------------------------------------------------------


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    subprocess.run(["git", "-C", str(tmp_path), "init", "-q"], check=True)
    return tmp_path


def run(repo: Path, capsys, *argv: str) -> tuple[int, object]:
    code = cli.main(["--repo", str(repo), *argv])
    return code, json.loads(capsys.readouterr().out)


def cli_ruling(*extra: str) -> list[str]:
    return ["rule-hold", "--attempt", "p4", "--gate", "dispatch", "--rule",
            "stale premise rule-a", "--verdict", "wrong_hold", "--words",
            "that hold was wrong", *extra]


def test_the_command_line_records_and_lists_rulings(repo, capsys):
    code, out = run(repo, capsys, *cli_ruling("--by", "operator"))
    assert (code, out["recorded"], out["kind"], out["seq"]) == (0, True, "hold_ruling", 1)
    code, out = run(repo, capsys, "hold-rulings")
    assert code == 0
    assert [(r["attempt"], r["verdict"], r["words"]) for r in out] == [
        ("p4", "wrong_hold", "that hold was wrong")]


def test_the_command_line_refuses_a_ruling_not_by_the_operator(repo, capsys):
    code, out = run(repo, capsys, *cli_ruling("--by", "claude"))
    assert (code, out["recorded"]) == (1, False)
    assert "recorded as the operator's" in out["error"]
    assert run(repo, capsys, "hold-rulings") == (0, [])


def test_the_command_line_offers_only_the_two_verdicts(repo, capsys):
    argv = cli_ruling("--by", "operator")
    argv[argv.index("wrong_hold")] = "approve"
    assert cli.main(["--repo", str(repo), *argv]) == 2
