"""Compare the published pairs with the counted evidence, independently of score.py."""
from __future__ import annotations

import hashlib
import json
from operator import itemgetter, setitem

import pytest

from calib_fixtures import CALIB, REPO
from minexp import ledger

RUN = CALIB / "run" / "counted"
SUPPLEMENT = REPO / "docs" / "pilot" / "calibration-comparisons.json"
# REGISTRATION.md, Hypothesis H1 and Secondary scores (G2-e). Only H1 was counted.
FOLLOW = "p_followups_pass"
REGISTERED = "p_registered_pass"
DESCRIPTIVE = {
    ("reference", "reject_all", FOLLOW),
    ("reference", "reject_all", REGISTERED),
    ("plausible_wrong", "reject_all", REGISTERED),
}
TASKS = {f"g2-{n:02}" for n in range(1, 9)}


def index(rows, key):
    by_key = {key(row): row for row in rows}
    assert len(by_key) == len(rows), "duplicate row"
    return by_key


@pytest.fixture
def forecasts():
    entries = ledger.read(RUN / "ledger.jsonl")
    reveal = (RUN / "reveal.json").read_bytes()
    # The published pre-reveal head in RESULTS.md and the final key disclosure.
    assert entries[-2]["entry_sha256"] == (
        "9cb7b416b84b5ab9956b37e78093b522b1d89799360193fa0bb48c738627f89a")
    assert entries[-1]["kind"] == "key_revealed"
    assert entries[-1]["entry_sha256"] == (
        "e254888726d0d51f09094cd57f930303a126cf34adef0ad2916182850b8eac57")
    assert entries[-1]["body"] == {
        "head_seq": 113, "head_sha256": entries[-2]["entry_sha256"],
        "reveal_sha256": hashlib.sha256(reveal).hexdigest(),
    }
    labels = json.loads(reveal)
    by_role = {}
    for entry in entries[:-1]:
        if entry["kind"] == "calibration_forecast":
            body = entry["body"]
            task = body["task"]
            role = labels[task]["labels"][body["label"]]["role"]
            assert (task, role) not in by_role
            by_role[task, role] = body if body["usable"] else None
    roles = {"reference", "plausible_wrong", "reject_all"}
    assert set(by_role) == {(task, role) for task in TASKS for role in roles}
    return by_role


def test_counted_pairs_match_the_follow_up_forecasts(forecasts):
    score = json.loads((RUN / "score.json").read_bytes())
    assert score["run"] == "counted" and score["head_seq"] == 113
    pairs = index(score["pairs"], itemgetter("task"))
    assert pairs.keys() == TASKS
    right = 0
    for task, pair in pairs.items():
        a = forecasts[task, "reference"][FOLLOW]
        b = forecasts[task, "plausible_wrong"][FOLLOW]
        assert (pair["reference"], pair["plausible_wrong"]) == (a, b)
        assert pair["right"] is (a > b)
        right += a > b
    assert score["places"] == len(pairs) == 8
    assert score["right"] == right == score["pass_mark"] == 7
    assert score["verdict"] == "H1 holds"


def check_descriptive(groups, forecasts):
    table = index(groups, itemgetter("first", "second", "axis"))
    assert table.keys() == DESCRIPTIVE
    for (first, second, axis), group in table.items():
        pairs = index(group["pairs"], itemgetter(0))
        assert pairs.keys() == TASKS
        counts = dict(total=len(TASKS), higher=0, lower=0, ties=0, unavailable=0)
        for task, (_, left, right) in pairs.items():
            a, b = forecasts[task, first], forecasts[task, second]
            expected = (a[axis] if a else None, b[axis] if b else None)
            assert all(x is None or type(x) in (int, float) for x in (left, right))
            assert (left, right) == expected, (task, first, second, axis)
            if None in expected:
                counts["unavailable"] += 1
            elif left == right:
                counts["ties"] += 1
            elif left > right:
                counts["higher"] += 1
            else:
                counts["lower"] += 1
        assert all(type(n) is int for n in group["counts"].values())
        assert group["counts"] == counts, (first, second, axis)


def test_the_published_supplement_covers_all_promised_comparisons(forecasts):
    assert SUPPLEMENT.is_file(), "missing the three descriptive comparisons in G2-e"
    check_descriptive(json.loads(SUPPLEMENT.read_bytes()), forecasts)


def test_readable_table_agrees_with_the_report():
    # Use the roles and axis as the key so the comparisons can appear in any order.
    lines = SUPPLEMENT.with_suffix(".md").read_text(encoding="utf-8").splitlines()
    headers, _, *rows = [
        [cell.strip(" `") for cell in line.strip().strip("|").split("|")]
        for line in lines if line.strip().startswith("|")
    ]
    assert headers[:3] == ["First candidate", "Second candidate", "Axis"]
    columns = [name.lower() for name in headers[3:]]
    assert len(columns) == len(set(columns))
    table = index(rows, itemgetter(0, 1, 2))
    assert table.keys() == DESCRIPTIVE
    for group in json.loads(SUPPLEMENT.read_bytes()):
        row = table[group["first"], group["second"], group["axis"]]
        assert dict(zip(columns, map(int, row[3:]), strict=True)) == group["counts"]


@pytest.mark.parametrize("damage", [
    pytest.param(lambda g: g.pop(), id="missing-comparison"),
    pytest.param(lambda g: g.append(g[0]), id="duplicate-comparison"),
    pytest.param(lambda g: g.append({**g[2], "axis": FOLLOW}), id="extra-comparison"),
    pytest.param(lambda g: g[2].update(axis=FOLLOW), id="wrong-axis"),
    pytest.param(lambda g: g[0].update(first="reject_all", second="reference"), id="reversed"),
    pytest.param(lambda g: g[1]["pairs"].pop(), id="missing-task"),
    pytest.param(lambda g: setitem(g[1]["pairs"], 0, g[1]["pairs"][1]), id="duplicate-task"),
    pytest.param(lambda g: setitem(g[0]["pairs"][0], 1, 0.86), id="wrong-value-same-order"),
    pytest.param(lambda g: g[0]["counts"].update(total=7), id="wrong-denominator"),
    pytest.param(lambda g: g[0]["counts"].update(ties=1), id="wrong-ties"),
    pytest.param(lambda g: g[0]["counts"].update(ties=False), id="boolean-count"),
])
def test_incomplete_or_incorrect_report_fails(forecasts, damage):
    groups = json.loads(SUPPLEMENT.read_bytes())
    groups.sort(key=lambda g: (g["first"] == "plausible_wrong", g["axis"] == REGISTERED))
    damage(groups)
    with pytest.raises(AssertionError):
        check_descriptive(groups, forecasts)


def test_reordering_ties_reversals_and_unavailable_pairs(forecasts):
    # Check the rules that eight higher forecasts in each real group cannot distinguish.
    groups = json.loads(SUPPLEMENT.read_bytes())
    group = next(g for g in groups if g["axis"] == FOLLOW)
    rows = index(group["pairs"], itemgetter(0))
    forecasts["g2-01", "reference"][FOLLOW] = rows["g2-01"][1] = 0.0  # tie
    forecasts["g2-03", "reference"][FOLLOW] = rows["g2-03"][1] = 0.0  # lower
    forecasts["g2-02", "plausible_wrong"] = None
    wrong = next(g for g in groups if g["first"] == "plausible_wrong")
    index(wrong["pairs"], itemgetter(0))["g2-02"][1] = None
    group["counts"].update(higher=6, ties=1, lower=1)
    wrong["counts"].update(higher=7, unavailable=1)
    for entry in groups:
        entry["pairs"].reverse()
    check_descriptive(groups[::-1], forecasts)
