# Is there a speedup left in pypa/packaging?

**Status: IN PROGRESS.** Steps 1-3 are done, the wall-clock verdict is
recorded, the instruction-count metric is approved (2026-11-18), and
target selection is running. Sections marked _pending_ are not results.

Framing (Joshua, 2026-11-18): the maintainers are landing performance PRs
several times a week, so this run tests the pipeline. It is not a route to an
upstream PR. Nothing has been posted upstream.

## Baseline

- Repo: https://github.com/pypa/packaging, commit
  `6a69a83d8d89c6a01d554a8ad1b420cbb45fb4bc` (main, 2026-11-17,
  `perf(ranges): keep closures out of VersionRange._build (#1551)`), which is
  `26.3` + 114 commits.
- Machine: cloud VM, 4 vCPU Intel Xeon @ 2.10GHz, 15 GB RAM, shared (non-zero
  steal time). Linux 6.18.
- Python: CPython 3.13.18 (verdict); CPython 3.12.3 (reported only).
- Tools: uv venvs; pytest 9.2.0, hypothesis 6.170.15, pyperf 2.11.0, asv 0.6.6,
  valgrind 3.22.0.

## Pre-work findings (before any change)

- **AI policy:** neither CONTRIBUTING.rst nor docs/development/ says anything
  about AI assistance. In practice maintainers use AI tools and add an informal
  `Assisted-by:` trailer (29 since 26.0). In #1239, Henry Schreiner asked
  contributors to keep a slow stream of PRs: "I'd recommend not piling them on
  too fast." #1285, an AI experiment, was closed and locked as spam.
- **Tests:** `python -m pytest`; property tests are opt-in (`-m property`).
  The asv suite (45 `time_` benchmarks) runs on every PR in CI.
- **Prior performance work:** the 26.0 pass (write-up:
  https://iscinumpy.dev/post/packaging-faster), plus 22 performance PRs merged
  since 2026-10-01, about 10 of them on Nov 12-17. Two benchmark-CI PRs are
  open (#1540, #1552).
- **Brief corrections:** the hugovk dump holds only names and download counts,
  so versions, requirements and specifiers come from PyPI JSON. The repo's
  benchmarks use their own fixed samples, so the corpus split is measured
  with pyperf and asv serves as a check.

## Step 1: green baseline (6a69a83, unmodified)

| Interpreter | Command | Result |
|---|---|---|
| 3.13.18 | `python -m pytest -q -p no:cacheprovider` | 64192 passed, 446 deselected in 37.15s |
| 3.13.18 | `... -m property` | 446 passed, 64192 deselected in 138.05s |
| 3.12.3 | `python -m pytest -q -p no:cacheprovider` | 64189 passed, 3 skipped, 446 deselected in 38.22s |

Raw tails: `tests_baseline/`.

## Step 2: corpus

- Source: hugovk/top-pypi-packages `top-pypi-packages.min.json`,
  last_update 2026-11-01 06:41:05. The top 5,000 projects were fetched from
  `https://pypi.org/pypi/<name>/json` on 2026-11-18 (`corpus/fetched_at.txt`).
  4,999 were fetched; `aaaaaaaaa` returned none (`corpus/missing.json`).
- Per project: all release version strings, `info.requires_dist` (the latest
  release only), and every distinct `requires_python` across release files and
  `info`. Markers are the text after the first `;` of a requires_dist entry.
- Snapshots: `corpus/raw_corpus.json.gz`, `corpus/top-pypi-packages.json.gz`.
  Hashes for the uncompressed files and the derived workloads are in
  `corpus/SHA256SUMS`.
- **Split by project, seed 20261118:**
  `random.Random(20261118).shuffle(sorted(names))`, with the first 70% as tune.
  This gives 3,499 tune projects and 1,500 held-out (`corpus/*_projects.txt`).
  Counts per split: `corpus/split_meta.json`. The held-out split has not been
  used for anything except building its file.
- Rebuild: `python harness/fetch_corpus.py DATA 5000` is live and drifts with
  PyPI; for exact reproduction, use the snapshot. Then run
  `python harness/build_split.py DATA/raw_corpus.json DATA/split`, with baseline
  packaging installed; it only filters timed inputs to those valid under
  baseline.

## Step 3: baseline measurement (wall-clock, tune split, 3.13)

Harness: `harness/bench.py` (pyperf). The rules in `PREREGISTRATION.md`
(sha256 in `PREREGISTRATION.sha256`) were written before any timing.
Each measurement is 10 runs (worker processes), each with 1 warmup and 3
values at loops=1. Median is over all 30 values. Spread is (max - min) /
median of the per-run medians.

| Benchmark | Median | Spread | Rel. stdev |
|---|---|---|---|
| version_parse | 205.29 ms | 49.12% | 18.90% |
| version_sort | 248.52 ms | 18.46% | 16.85% |
| specifier_filter | 693.76 ms | 25.84% | 9.28% |
| requirement_parse | 371.56 ms | 17.01% | 7.24% |
| marker_evaluate | 39.98 ms | 25.22% | 10.06% |

JSON: `bench/baseline_tune_313_*.json`. Per-run medians vary across the board,
not through one or two outliers (for example, specifier_filter runs ranged from
615 to 794 ms). The load average was 0.89 with nothing else running.

### Wall-clock verdict (pre-registered rule): TOO NOISY TO CALL

The registered rule says a result is too noisy to call if the baseline spread
exceeds 5%. Every baseline spread on this machine is between 17% and 49%,
which is 3.4 to 9.8 times that limit. This is recorded as the wall-clock verdict,
as-is (Joshua, 2026-11-18).

Strictly, the rule names the **held-out** baseline spread, which has not been
measured yet. The registered held-out wall-clock run will still be done at
the end, as written, and reported. If its spread somehow came in at 5% or
below, that would be reported as a contradiction of this verdict and not
silently resolved.

## Metric change: instruction counts

**Approved by Joshua, 2026-11-18, as proposed** (see
`INSTRUCTION_COUNT_REGISTRATION.md`). The approval was committed before any
candidate was measured. The registration specifies:

- cachegrind instruction counts, with setup subtracted, as the primary
  metric;
- a gain of at least 5% on the held-out target benchmark;
- 3x repeatability with a spread of at most 0.1%, plus an A/A calibration;
- a second gate of no regression in the unchanged asv suite on 3.13 and 3.12.

Baseline determinism evidence: version_parse on tune gave the same count
(2,753,817,394 instructions) in 3 of 3 runs.

**Limit of any win (Joshua, 2026-11-18):** this machine's wall-clock noise
(17-49% spread) means it cannot confirm a wall-clock gain. A candidate that
passes both gates is reported as **"instruction-count win, wall-clock
unconfirmed"**, never as a speedup. Instruction counts are a proxy. Whether
a passing candidate is actually faster has to be shown on a quiet machine, or
by upstream's own asv CI.

## Step 4: target selection (_pending_)

Workflow `packaging-perf-target-selection` is running: 5 profilers (one per
benchmark, tune split only), then a merge agent, then 3 verifiers per merged
candidate (refute behavior preservation, prior-work and collision check,
independent instruction-count re-measurement).

## Steps 5-6 (_pending_)

## Cost accounting (partly _pending_)

| Unit | Agents | Tokens | Wall time | Tool calls | Accepted results |
|---|---|---|---|---|---|
| idna/urllib3 survey (side quest) | 1 | 110,054 | 203 s | 26 | 1 survey; its HEADs, commit counts, top authors and perf commits were spot-checked against the clones and match |
| Target-selection workflow | _pending_ | _pending_ | _pending_ | | _pending_ |
| Main session (orchestration, steps 1-3) | n/a | not exposed to the session | | | |

Cost per accepted result is computed once the workflow reports.

## Next-target survey (idna, urllib3), read-only

Neither project has a maintainer-led performance campaign like packaging's, and
neither has benchmark CI or an AI-contribution policy.

- **idna** has one dominant maintainer: Kim Davies wrote 109 of 127 non-merge
  commits in the last 12 months. He does performance work himself in occasional
  bursts, most recently #287 on 2026-10-29. He closed two outside perf PRs that
  looked AI-generated (#279, #286) and reimplemented the idea himself. The
  quotes came through a summarizer and are not verified verbatim. This target is
  not crowded, but it is guarded.
- **urllib3** has heavy inbound traffic: 434 PRs in 12 months. About 5 outside
  micro-optimization PRs were merged in Sep-Oct 2026 and one is open (#5369).
  A new rule rejects duplicate PRs for the same issue without review. This
  target is moderately crowded, and the crowding comes from contributors, not
  maintainers.

## Operator attention (_pending_; asked at the end)

## Files

- `PREREGISTRATION.md` and `.sha256`: wall-clock rules, frozen.
- `INSTRUCTION_COUNT_REGISTRATION.md`: instruction-count rules, approved 2026-11-18, frozen.
- `harness/`: fetch_corpus.py, build_split.py, bench.py (pyperf),
  icount.py (cachegrind driver mirroring bench.py's timed regions),
  dump_outputs.py (old-vs-new correctness dump), summarize.py.
- `corpus/`: snapshots, split lists, meta and hashes.
- `bench/`: pyperf JSON.
- `tests_baseline/`: test-run tails.
