"""The trial's selection order, spending count and stop line match its registration."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

HARNESS = Path(__file__).resolve().parents[2] / "experiments/advance-checks/harness"
REPO = "owner/project"


def _load(name: str):
    spec = importlib.util.spec_from_file_location(f"advance_checks_{name}", HARNESS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


pool, cost = _load("pool"), _load("cost")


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
