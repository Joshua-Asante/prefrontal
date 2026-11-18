# Pre-registration (written before any timing on either split)

Written 2026-11-18, before the first baseline timing run. Not to be edited after
results are seen; any later deviation is recorded in RESULTS.md as a deviation.

- Baseline: pypa/packaging `6a69a83d8d89c6a01d554a8ad1b420cbb45fb4bc`, pinned as a
  detached worktree. Candidate: one commit on branch `perf-candidate` from that
  baseline.
- Interpreter for the verdict: CPython 3.13.18. 3.12 numbers are reported but
  do not decide the verdict.
- Corpus: top 5,000 projects of hugovk/top-pypi-packages (dump last_update
  2026-11-01 06:41:05), PyPI JSON fetched 2026-11-18. Split 70/30 by project,
  `random.Random(20261118).shuffle(sorted(names))`, first 70% = tune.
- Benchmarks: `harness/bench.py` (version_parse, version_sort, specifier_filter,
  requirement_parse, marker_evaluate). Inputs are fixed by `build_split.py`.
- A **run** = one pyperf worker process: 1 warmup + 3 values, loops=1.
  Each benchmark measurement = 10 runs (30 values).
- **Median** = median of the 30 values. **Spread** = (max - min) / median of the
  10 per-run medians.
- Held-out measurement: done once, after the candidate is final. Baseline and
  candidate runs alternate one process at a time (A, B, A, B, ...), 10 each,
  appended to separate JSON files.
- **Gain** = (baseline median - candidate median) / baseline median, on the
  held-out split, for the candidate's target benchmark.
- **Win** if gain >= 5% AND gain > 3 x baseline held-out spread AND the full
  test suite passes unmodified AND the old-vs-new corpus diff shows identical
  outputs and identical exception types and messages.
- **Too noisy to call** if baseline held-out spread > 5% (reported instead of a
  verdict). **Miss** otherwise.
- The other four benchmarks are also measured on held-out to check for
  regressions; a regression > 3 x its spread is reported, not hidden.
