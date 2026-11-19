# Is there a speedup left in pypa/packaging?

**Status: COMPLETE.** Last measurement: 2026-11-18 19:42 UTC. Operator
attention: about 10 minutes (Joshua's estimate; see the end of this file).

## Verdict

**Instruction-count win, wall-clock unconfirmed.** This is the registered
wording (Joshua, 2026-11-18). It is not a claim of a speedup.

| Gate (registration) | Result |
|---|---|
| Wall-clock, `PREREGISTRATION.md` (tune, then held-out) | **Too noisy to call.** Baseline held-out spread 46.2%, against a 5% limit. |
| Instruction count, `INSTRUCTION_COUNT_REGISTRATION.md` (held-out, version_parse, 3.13) | **Pass.** 7.79% fewer instructions against a 5% bar; repeatability spread 0; A/A difference 0.000%; full suite passes; whole-corpus output diff byte-identical. |
| asv, repo suite unchanged (3.13 and 3.12) | **Pass.** One 3.13 first-run flag did not repeat on the registered re-run; 3.12 had no flags. |

The candidate is `regex-groups-once` (local commit `20224af`, exported as
`candidate/0001-regex-groups-once.patch`). In `Version.__init__`'s regex
path it reads all 13 groups with one `match.groups()` instead of 10
`match.group(name)` calls, and skips the helper calls for absent segments.
That is 25 lines added and 7 removed, in `version.py` only.

What the win means:

- Parsing a non-simple version (pre-, post- or dev-release, local, or epoch)
  executes about 20% fewer instructions (verifier's measurement on tune,
  3.13).
- Those versions are 17.19% of held-out versions and 16.67% of tune
  versions, which is why the whole benchmark drops about 7.8%.
- Simple digits-and-dots versions execute about 65 more instructions each
  (+0.8%), probably from the larger frame. That cost is included in the
  7.79%.
- Whether any of this is faster in time was not shown on this machine (see
  "Limit of any win" below).

Answer to the brief's question ("is there still a speedup in pypa/packaging
worth proposing upstream?"): **there is a measurable instruction-count gain,
but this run cannot say whether it is worth proposing.** Reasons:

- The wall-clock effect is unconfirmed.
- henryiii called a similar 6-8% complex-version gain (#1538) "below noise"
  in upstream's benchmarks.
- The maintainers asked for a slow stream of PRs (#1239).

This run was framed as a pipeline test, so nothing was posted upstream.
What passed but is not fully trusted, what is unverified, and other hot
paths are listed under "Final notes" below.

Upstream overlap was re-checked before this write-up (19:42 UTC).
`origin/main` moved to `dec6213`, a docs-only change (#1553) that does not
touch `version.py`. The only PR opened today is #1554, which touches
markers and requirements only. No overlap.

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
  Counts per split: `corpus/split_meta.json`.
- **Isolation defect (found by Codex review of `d78b9b8`, 2026-11-19).** The
  split is clean for version_parse, version_sort, requirement_parse and
  marker_evaluate. It is not clean for specifier_filter: `build_split.py`
  built the dependency-version map from all projects, so the tune
  `dep_versions` holds 60,962 versions from 784 held-out projects. 5,027 of
  the 19,409 tune filter pairs reference a held-out dependency, and so do
  345 projects among the first 5,000 pairs. The held-out file likewise holds
  tune projects' versions. Earlier statements here that held-out data was
  never used while tuning were wrong for that one workload. The workloads
  were not rebuilt, because that would change benchmark inputs after results
  were seen. See "Codex review of `d78b9b8`" for what this does and does not
  affect.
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
median of the per-run medians. Until Codex's review of `d78b9b8`,
`harness/summarize.py` wrongly divided by the median of all 30 values. Every
spread in this file has since been recomputed with the registered formula,
and no verdict changed.

| Benchmark | Median | Spread | Rel. stdev |
|---|---|---|---|
| version_parse | 205.29 ms | 48.47% | 18.90% |
| version_sort | 248.52 ms | 18.49% | 16.85% |
| specifier_filter | 693.76 ms | 25.36% | 9.28% |
| requirement_parse | 371.56 ms | 17.04% | 7.24% |
| marker_evaluate | 39.98 ms | 25.37% | 10.06% |

JSON: `bench/baseline_tune_313_*.json`. Per-run medians vary across the board,
not through one or two outliers (for example, specifier_filter runs ranged from
615 to 794 ms). The load average was 0.89 with nothing else running.

### Wall-clock verdict (pre-registered rule): TOO NOISY TO CALL

The registered rule says a result is too noisy to call if the baseline spread
exceeds 5%. Every baseline spread on this machine is between 17% and 48%,
which is 3.4 to 9.7 times that limit. This is recorded as the wall-clock verdict,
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
(17-48% spread on tune) means it cannot confirm a wall-clock gain. A candidate that
passes both gates is reported as **"instruction-count win, wall-clock
unconfirmed"**, never as a speedup. Instruction counts are a proxy. Whether
a passing candidate is actually faster has to be shown on a quiet machine, or
by upstream's own asv CI.

## Step 4: target selection

### Profiling workflow: stopped by the cost rule, not finished

Workflow `packaging-perf-target-selection` (run `wf_0d3aefff-5d3`) was
planned as:

- 5 profilers, one per benchmark, tune split only;
- then a merge agent;
- then 3 verifiers per merged candidate (behavior, prior work, gain).

It started at 16:18 UTC. Joshua set a stop rule at 18:26 UTC: stop if it
isn't finished within another 30 minutes or 1M tokens. I counted the 1M as
**all** tokens, cache reads included. That count passed +1M at 18:28:07 UTC,
and I stopped the workflow at 18:28 UTC (2h10m wall time).

At that point:

- 2 profilers had finished (`version_sort`, `version_parse`);
- 2 were stopped mid-run (`specifier_filter`, `requirement_parse`);
- 1 had not started (`marker_evaluate`);
- the merge agent and all verifiers had not started.

**Why it ran slowly:** on this 4-vCPU VM the workflow ran at most 2 agents at
once, and both ran valgrind, competing for the CPU. One cachegrind command in
the `version_parse` profiler took 81 minutes.

**Cost-rule clarification (Joshua, 2026-11-18):** future cost limits count
fresh input + cache writes + output, with cache reads reported separately. By
that measure the workflow stood at 0.885M when the rule was set and 0.909M when
it was stopped, so it would not yet have tripped a +1M limit. It was stopped
under the stricter all-tokens reading I applied at the time. Totals by type
are in the cost table below. Per-agent figures are in
`selection/wf_tokens_final.json`, produced by `harness/wf_tokens.py`, which
counts each API response once.

### Candidates from the two finished profilers (tune split; profiler estimates, not yet checked)

Ranked by estimated instruction reduction on the candidate's own target
benchmark, Python 3.13. The candidates come from `selection/profile_*.json`,
and the pick is restricted to these two finished profilers (Joshua,
2026-11-18).

| Rank | Candidate | Target | 3.13 | 3.12 | Note |
|---|---|---|---|---|---|
| 1 | `regex-groups-once` | version_parse | -7.40% | -7.84% | **Picked.** One `match.groups()` instead of 10 `match.group(name)` calls, and helper calls skipped when segments are absent. Saving is on the regex path only (16.7% of tune versions). |
| 2 | `combined-no-super-plus-cmpkey-shortcut` | version_sort | -2.54% | -1.83% | Bundles two unrelated changes, against the one-small-diff rule. |
| 3 | `strip-simple-check` | version_parse | -2.43% | -0.56% | Reverses a check the maintainers deliberately chose in #1082; inconsistent across interpreters. |
| 4 | `no-super-in-version-cmp` | version_sort | -1.58% | -1.10% | Under 2% alone. |
| 5 | `cmpkey-skip-trailing-zero-loop` | version_sort | -0.96% | -0.72% | Under 2% alone; refines code tuned in #1058 and #1523. |

Only rank 1 has an estimate above the registered 5% bar. Ranks 2-5 are for
later.

**Upstream overlap re-check (about 18:30 UTC, before verification):**

- `origin/main` is still `6a69a83`, with no commits since the baseline.
- No open PR touches the group-extraction lines in `Version.__init__`. I diffed
  the heads of #1419, #1132 and #795 (the open PRs that touch `version.py`)
  and #1554 (opened today; it changes only `markers.py` and
  `requirements.py`).
- PR searches for `match.group`, `groups regex` and `_parse_letter_version`
  found no prior or in-flight change of this kind.
- An independent prior-work verifier re-checks this below.

The frozen candidate diff is `selection/regex-groups-once.diff`
(sha256 `5296c66c...b317`).

### For later (unverified)

These are partial findings from the profilers that were stopped. Nothing
here was checked for behavior or prior work.

- **specifier_filter** (stopped mid-run). It had prototyped three
  `_ranges.py` changes (`selection/specifier_filter_partial/`). Its driver
  measures the first 5,000 tune filter pairs, warm key caches,
  `I refs(1 pass) - I refs(0 passes)`, 1 run each. The profiler never measured
  its baseline; I ran it after the stop, with the same driver.

  | Prototype | Change | Instructions | vs baseline |
  |---|---|---|---|
  | baseline | (none) | 2,236,260,311 | |
  | A | inline the `isinstance(parsed, Version)` fast path of `coerce_version` in `filter_by_ranges` | 2,011,251,156 | -10.06% |
  | B | key-comparison closures instead of bound `Version.__le__`/`__lt__`/`__ge__`/`__gt__` on plain bounds | 1,954,851,600 | -12.58% |
  | A+B | both | 1,729,644,987 | -22.65% |
  | C | `_dev is None and _pre is None` instead of `is_prerelease` | 2,163,454,797 | -3.26% |

  Caveats:
  - The maintainers changed the range code repeatedly this week (#1542 in
    `_ranges.py`, #1551 in `ranges.py`), so collision risk is high.
    (Corrected 2026-11-19: the earlier text said both changed `_ranges.py`.)
  - B changes which object's comparison method runs, which matters for
    Version subclasses.
  - None of these was run through the test suite or a differential check.

- **requirement_parse** (stopped about 2 minutes after starting): no findings.
- **marker_evaluate**: never started.

### Verification of the pick: all three checks hold (tune split only)

Three agents ran one at a time (workflow `wf_c2176910-879`, 18:31-19:18 UTC),
each told to try to refute one claim about the frozen diff. Full returns:
`selection/verification.json`.

- **Behavior: holds.**
  - A differential harness written independently of the profiler's compared
    baseline and candidate in separate processes, on 3.13 and 3.12. Inputs:
    59,980 unique tune strings, 251,120 adversarial strings and 25 non-str
    objects. Compared per input: every public field, `_key`, hash, pickle
    bytes for protocols 0-5, and the exception type, message, args and cause.
  - Result: the output files are byte-identical. They stay identical at
    int-max-str-digits limits of 640 and 0, and over 80k hypothesis examples
    per interpreter.
  - Two deliberate mutants confirmed the harness can see breakage.
  - The full unmodified suite passed against the candidate: 3.13 64192
    passed / 446 deselected; 3.12 64189 passed, 3 skipped; property tests on
    3.13, 446 passed.
  - One difference, in private API only: a `Version` subclass that overrides
    the private `_regex` with a pattern holding extra capture groups now
    raises `ValueError` (too many values to unpack) for non-simple versions.
    No in-repo use of overriding `_regex` was found; third-party use was not
    searched.
- **Prior work: holds.**
  - `origin/main` was still `6a69a83` at 18:59 UTC.
  - The 10 named `match.group()` calls have come through every version perf
    rewrite unchanged (#995, #996, #987, #988, #1082, #1538). Neither
    `groups()` nor `groupdict` was ever used in `Version.__init__`.
  - Of the 53 open PRs, 4 touch `version.py` (#1419, #1132, #1091, #795).
    None touches these lines, and the patch applies to each head with an
    offset or fuzz 1.
  - Context, not refutation:
    - henryiii in #1538: complex-version speedups of "about 6-8%" don't "show
      up well in the benchmarks on GHA, below noise".
    - #1239 asks for a slow stream of PRs.
- **Gain: holds,** re-measured with the registered `icount.py` on the tune
  split.

  | Python | Baseline | Candidate | Change |
  |---|---|---|---|
  | 3.13 (equal-length paths) | 2,759,213,440 | 2,545,519,818 | **-7.745%** |
  | 3.13 (original baseline path) | 2,754,165,652 | 2,545,519,818 | -7.576% |
  | 3.12 | 3,244,092,327 | 2,985,520,163 | **-7.971%** |

  - Repeatability: on 3.13, three runs per tree gave bit-identical counts.
  - Other benchmarks on 3.13: none rises by more than 0.079%
    (marker_evaluate).
  - The verifier's own driver puts the saving on the regex path: -20.7% on
    3.13, about 5,071 instructions per version. It also found a real cost on
    the untouched all-numeric fast path: +0.82%, about 65 instructions per
    version. That cost is already netted into the -7.7%. A plausible but
    unproven cause is that `Version.__init__` grows from 4 to 15 local
    variables.
  - pyperf: 1.10x faster wall-clock, which is inconclusive on this VM.

**Found by verification and relevant to the held-out measurement:** on 3.13,
path length moves the count by 0.183%. Original 96-character baseline path
versus a 104-character copy: +5,047,788 instructions. That exceeds the
registered 0.1% A/A limit. Two copies at the same path length gave identical
counts. The registration already requires the candidate tree to have "same
path length" as the baseline, so the held-out run puts the candidate at a
96-character path and runs the A/A check at that exact path. No rule changes.

**Held-out isolation:**

- What was checked: no tool call by any of the 7 workflow agents names
  `holdout.json` or `raw_corpus.json`. A search for wildcard or glob reads
  of the data directory found only a code comment.
- What the check cannot show: the file's access time is no evidence either
  way, because `relatime` does not update it on later reads.

## Steps 5-6: implementation and checks

**Rules for the rest of this run (Joshua, 2026-11-18, set before
verification finished and before any held-out measurement):**

1. If `regex-groups-once` fails verification or misses 5% on the held-out
   split, that verdict is recorded and the run stops. No switch to the
   `_ranges.py` prototypes or any other candidate in this run; those go into
   the next run's plan.
2. The held-out report gives the share of held-out versions that take the
   regex path, next to the tune figure (16.7%). This is descriptive only and
   does not change the verdict.

### Step 5: the candidate commit

- Local commit `20224af` on branch `perf-candidate` of the scratch clone,
  parent `6a69a83`. Exported as `candidate/0001-regex-groups-once.patch`.
- Its hunks are identical to the frozen `selection/regex-groups-once.diff`.
- It lives in a worktree at `scratchpad/cand0000`, so its `src` path is 96
  characters, the same as `scratchpad/baseline/src`.
- Not pushed anywhere.

### Step 6a: full test suite, unmodified, on `20224af`

Command: `PYTHONPATH=<cand>/src python -m pytest -q -p no:cacheprovider`, run
from the candidate worktree, after a probe confirmed that `packaging.version`
imports from `<cand>/src` and contains `match.groups()`. Results are in
`candidate/pytest_*.txt`.

| Interpreter | Result | Baseline (step 1) |
|---|---|---|
| 3.13.18 | 64192 passed, 446 deselected | same |
| 3.13.18, `-m property` | 446 passed | same |
| 3.12.3 | 64189 passed, 3 skipped, 446 deselected | same |

Limit: the import probe ran in a separate process, not inside the pytest
session. The behavior verifier did probe inside the session, against its own
patched copy, and got the same counts.

### Step 6b: old-vs-new outputs over the entire corpus

`harness/dump_outputs.py` was run on both splits with 3.13, as registered.
Baseline and candidate gave 560,216 records each, including 204 exception
records, and `cmp` reports them **byte-identical**: both sha256
`bcd34325...fd78` (`candidate/outputs_dump_sha256.txt`). The baseline dump was
made before any change. The 3.12 equivalence comes from the behavior verifier
(above), not from this dump.

### Step 6c: instruction counts (registered method), 19:28-19:34 UTC

Run with `harness/run_icount_jobs.sh` (at most 2 valgrind processes at once,
no other load) and summarized by `harness/icount_summary.py`. Raw lines:
`holdout/icount_raw.txt`; summary: `holdout/icount_summary.json`. The A/A
tree was the candidate worktree checked out at `6a69a83` (`diff -r` against
the baseline: identical). `.pyc` files were precompiled for every tree before
measuring.

**Determinism checks:**

| Check | Result | Limit | Pass |
|---|---|---|---|
| Repeatability: baseline setup and full, 3 runs each | spread 0 (bit-identical) | 0.1% | yes |
| Repeatability: candidate setup and full, 3 runs each | spread 0 (bit-identical) | 0.1% | yes |
| A/A: unmodified baseline at the candidate's path, held-out (3 runs, spread 0) | 1,274,579,185 vs 1,274,579,185: 0.000% | 0.1% | yes |
| A/A on tune (1 run) | 2,753,817,541 vs 2,753,817,541: 0.000% | (extra check) | yes |

**Gate (held-out split, version_parse, Python 3.13):**

| Tree | icount (full - setup) |
|---|---|
| baseline `6a69a83` | 1,274,579,185 |
| candidate `20224af` | 1,175,257,256 |
| **gain** | **7.79%** (99,321,929 fewer instructions) |

The gain is above the 5% bar, and above 3 times the larger repeatability
spread (that spread is 0). Both determinism checks pass, the full suite
passes, and the corpus diff is byte-identical. **The instruction-count gate
passes.**

**Reported, not gating:**

| Measurement | Baseline | Candidate | Change |
|---|---|---|---|
| tune version_parse, 3.13 | 2,753,817,541 | 2,545,162,483 | -7.58% |
| held-out version_parse, **3.12** | 1,502,305,295 | 1,379,880,608 | -8.15% |
| held-out version_sort, 3.13 | 1,082,487,196 | 1,082,482,433 | -0.0004% |
| held-out specifier_filter, 3.13 | 5,202,574,028 | 5,202,718,856 | +0.0028% |
| held-out requirement_parse, 3.13 | 1,962,634,166 | 1,962,634,196 | +0.0000% |
| held-out marker_evaluate, 3.13 | 236,854,193 | 236,967,143 | **+0.048%** |

Small increases on three of the other four benchmarks are reported, as the
registration requires. The largest is marker_evaluate, +0.048%
(+112,950 instructions). The candidate does not touch the marker code.
Code-layout effects of that size were seen between identical trees in
verification (up to 0.12%), so this is reported as an observation, not
explained.

**Regex-path share (descriptive, Joshua's rule 2).** Counted with the
baseline's own fast-path predicate (`_SIMPLE_VERSION_INDICATORS.issuperset`):

| Split | Versions | Regex path | Share |
|---|---|---|---|
| tune | 266,216 | 44,381 | 16.67% |
| held-out | 121,573 | 20,903 | **17.19%** |

The held-out split has slightly more regex-path versions. That fits its
slightly larger gain (7.79% against 7.58% on tune), since the saving falls
only on that path.

### Step 6d: asv gate (repo suite, unchanged): passes

Run in a separate clone (`scratchpad/asvrepo`) holding both commits.
`git diff 6a69a83 20224af -- asv.conf.json benchmarks` is empty, so the
repo's config and all 45 benchmarks are unchanged. asv 0.6.6 ran `asv
machine --yes`, then the registered command:

    asv continuous 6a69a83d8d89c6a01d554a8ad1b420cbb45fb4bc 20224af \
        --interleave-rounds --sort default --no-only-changed --python=<3.13 | 3.12>

Nothing else ran during the asv runs (no valgrind, no agents). Logs are in
`asv/`.

| Interpreter | Time (UTC) | asv summary | Flagged worse (factor 1.1) | Flagged better |
|---|---|---|---|---|
| 3.13 | 19:35-19:37 | "PERFORMANCE DECREASED" | `ranges.TimeRangeSuite.time_constructor_warm` 1.11 ms -> 1.36 ms (1.22) | `ranges.TimeRangeSuite.time_contains` 417 -> 372 us (0.89) |
| 3.12 | 19:37-19:39 | "BENCHMARKS NOT SIGNIFICANTLY CHANGED" | none | none |

**Re-run of the flagged benchmark** (registered rule), at 19:39 UTC:

    asv continuous 6a69a83... 20224af --interleave-rounds --python=3.13 \
        -b '^ranges.TimeRangeSuite.time_constructor_warm$'

The re-run gave 1.37 ms before and 1.32 ms after: "BENCHMARKS NOT
SIGNIFICANTLY CHANGED". The flag did not repeat, so under the registered rule
it is **not a regression**. On 3.12 the same benchmark was 1.46 -> 1.39 ms
(0.96). The first run's 1.11 ms baseline is the outlier among these numbers.
`VersionRange` construction does not reach the changed regex branch unless it
parses non-simple versions; this was not traced.

**asv gate: passes** on 3.13 and 3.12.

What asv shows for the target code (not significant on either
interpreter):

| Benchmark | 3.13 | 3.12 |
|---|---|---|
| `version.TimeVersionSuite.time_constructor` | 1.13 -> 1.03 ms (0.91) | 1.32 -> 1.25 ms (0.95) |

That benchmark uses the repo's own fixed version sample, not this corpus.

Not trusted: on this VM, asv's run-to-run noise is of the same size as the
effect. A first-run flag of 1.22 on code the change barely reaches, followed
by a clean re-run, shows how much noise there is. "No significant
regression" here means asv could not show one; it does not show there is
none.

### Step 6e: pre-registered wall-clock held-out run: TOO NOISY TO CALL

Done once, as `PREREGISTRATION.md` specifies. The file's sha256 was
re-checked first and still matches the frozen `0ec4764c...`. For each
benchmark, baseline and candidate worker processes alternated A, B, A, B,
10 each:

    bench.py --processes 1 --values 3 --warmups 1 --loops 1 --append <side>.json

Held-out split, 3.13, 19:40-19:42 UTC. No valgrind or agent ran. A
"valgrind=2" count in the run log came from my own shell's command text;
`ps -eo comm` showed no valgrind process. JSON: `bench_holdout/`; summary:
`bench_holdout/summary.txt`.

| Benchmark | Baseline median | Baseline spread | Candidate median | Candidate spread | Gain |
|---|---|---|---|---|---|
| **version_parse** (target) | 94.85 ms | **46.18%** | 87.81 ms | 60.81% | +7.43% |
| version_sort | 118.69 ms | 32.27% | 120.32 ms | 23.67% | -1.38% |
| specifier_filter | 344.12 ms | 26.64% | 362.74 ms | 27.98% | -5.41% |
| requirement_parse | 207.47 ms | 29.80% | 203.35 ms | 42.47% | +1.99% |
| marker_evaluate | 20.75 ms | 62.96% | 19.72 ms | 46.36% | +4.94% |

Applying the registered rules:

- The baseline held-out spread on the target is 46.18%, above 5%, so the
  result is **"too noisy to call"**. That matches the tune-split verdict, so
  there is no contradiction to report.
- The registered win test (gain > 3 x baseline spread = 138.5%) could not
  have been met.
- No benchmark shows a "regression > 3 x its spread". specifier_filter's
  -5.41% is reported anyway. It is below its 79.9% threshold, and its
  instruction count moved +0.003%, so this is noise, not a measured effect.
- The +7.43% point estimate on version_parse lies close to the
  instruction-count figure. At this noise level that agreement is not
  evidence.

### Codex review of `d78b9b8` (2026-11-19): 3 findings, all confirmed

Codex reviewed head `d78b9b8` (review 5969820228) and left three findings. I
re-derived each one before acting.

1. **P1: `run_icount_jobs.sh` reported failed jobs as success.**
   - Confirmed: `one()` ended with `echo`, so the runner exited 0 even when
     it could not `cd` or a measurement failed. Valgrind also prints an
     "I refs" line when the measured Python program crashes, so a crashed
     run could have been recorded as a count.
   - Fixed: the runner now uses `set -uo pipefail`, exits 2 if `$S` is
     missing, and fails a job (writing a FAIL line and returning 1) if
     valgrind or the program exits non-zero or no count is found. xargs then
     makes the runner exit non-zero.
   - Tests in `tests/packaging_perf/test_harness.py`: both runner tests fail
     against the old runner and pass against the new one.
   - Checked on a real tune job: exit 0. Its setup count was 1,106,158,781,
     against 1,106,163,223 recorded on 2026-11-18, a 0.0004% difference.
     Startup counts move slightly with process environment and path; the
     registered metric subtracts setup from full within one session.
   - Effect on recorded results: the runner did not capture exit codes in
     the 2026-11-18 runs, so their success rests on other evidence. All 44
     jobs produced counts (no FAIL). Repeats were bit-identical, the A/A
     tree matched the baseline exactly, and the gate's absolute saving
     agrees with the gain verifier's independent driver.
2. **P2: held-out dependency versions in the tune specifier_filter workload.**
   - Confirmed exactly: 784 held-out projects and 60,962 versions; 345
     held-out projects among the first 5,000 tune pairs. See "Isolation
     defect" under step 2.
   - Not affected: the pick and the gate. The candidate was chosen from the
     version_parse and version_sort profilers, whose tune inputs contain only
     tune projects, and the gate measures version_parse.
   - Affected, and now marked as exposed to held-out data:
     - the stopped specifier_filter profiler's "for later" prototype numbers;
     - the gain verifier's tune specifier_filter instruction check;
     - the held-out specifier_filter measurements (non-gating), whose
       candidate versions include tune projects.
   - Not fixed in the data (that would change benchmark inputs after
     results were seen). `build_split.py` now documents the defect, and the
     next run's plan builds dependency candidates within each split.
3. **P2: wrong spread denominator in `summarize.py`.**
   - Confirmed: the code divided by the median of all values, while
     `PREREGISTRATION.md` says the median of the per-run medians.
   - Fixed with a pure `spread()` function and 2 unit tests.
   - Recomputed every spread. Tune version_parse is 48.47% (was published as
     49.12%) and held-out version_parse is 46.18% (was 46.58%). Both are far
     above the 5% limit, so no verdict changed. `bench_holdout/summary.txt`
     was regenerated.
   - The frozen `INSTRUCTION_COUNT_REGISTRATION.md` quotes "17-49%", taken
     from the old formula. It is left unedited; the corrected tune range is
     17.04-48.47%.

Checks after the fixes: `python -m pytest tests -q` gave 990 passed and 2
skipped, including the 4 new tests.

## Cost accounting

Tokens use Joshua's rule: **fresh input + cache writes + output**, with
cache reads reported separately. Counts come from the agent transcripts
(`harness/wf_tokens.py`), with each API response counted once.

| Unit | Agents | Fresh input | Cache writes | Output | **Counted total** | Cache reads (separate) | Wall time | Outcome |
|---|---|---|---|---|---|---|---|---|
| idna/urllib3 survey (side quest) | 1 | 48 | 106,274 | 14,398 | **120,720** | 1,954,754 | 203 s | 1 survey, spot-checked against the clones (HEADs, commit counts, top authors, perf commits match) |
| Target-selection workflow (stopped by the cost rule) | 4 started (2 finished, 2 stopped); 1 profiler, the merge agent and all verifiers never started | 235 | 808,437 | 100,790 | **909,462** | 12,875,249 | 2h10m (16:18-18:28 UTC) | 2 profiler reports, 5 candidates, 1 picked |
| Verification of the pick (3 agents, sequential) | 3 (all finished) | 166 | 476,541 | 63,612 | **540,319** | 8,137,569 | 47 min (18:31-19:18 UTC) | 3 verdicts, all "holds"; their key figures appear in this file |
| Main session (orchestration) | n/a | not exposed to the session | | | | | | |

The workflow's per-agent counted totals:

| Profiler | Counted total | Wall time |
|---|---|---|
| version_sort | 120,270 | 17 min |
| version_parse | 359,144 | 2h08m |
| specifier_filter (stopped) | 363,004 | 1h53m |
| requirement_parse (stopped) | 67,044 | 2 min |

The survey row previously said 110,054 tokens. That was the Agent tool's own
reported figure, a different measure, and it is replaced by the counted total
above.

Per verifier (counted total): behavior 277,272 (28 min), prior work 72,210
(3 min), gain 190,837 (15 min). Verifier token figures:
`selection/verify_tokens.json`.

Main-session measurement time (no agents), all 2026-11-18 UTC:

| Step | Time |
|---|---|
| Test suites | ~19:20-19:25 |
| Output diff | 20 s |
| Instruction counts | 19:28-19:34 |
| asv | 19:35-19:39 |
| Wall-clock held-out run | 19:40-19:42 |

The whole task ran from 05:51 to about 19:45 UTC (14 h). Most of that span
was spent waiting for operator replies and for the profiling workflow.

**Cost per accepted result:**

| Measure | Value |
|---|---|
| Accepted results (verdict) | **1**: "instruction-count win, wall-clock unconfirmed" |
| Agents used for it | **7** (4 profilers, of which 2 finished, plus 3 verifiers) |
| Counted tokens for it | **1,449,781** (909,462 selection + 540,319 verification), plus 21,012,818 cache reads |
| Agent wall time for it | about 2h57m (2h10m selection + 47 min verification) |
| Main-session tokens | not exposed to the session, so **not included**; the true total is higher |
| Side quest, not counted above | idna/urllib3 survey: 1 agent, 120,720 counted tokens |
| All agents in the session | 8 agents, 1,570,501 counted tokens, 22,967,572 cache reads |

The 2 stopped profilers (specifier_filter, requirement_parse) cost 430,048
counted tokens and produced only the unverified "for later" items. That
spend went into the accepted result's cost without contributing to it.

## Final notes

### Passed, but not fully trusted

- **The asv gate.** It passed because the 3.13 flag (`time_constructor_warm`,
  1.22x) did not repeat on the one registered re-run. On this VM asv noise
  is the size of the effect, so the pass means asv could not show a
  regression, not that none exists. The target benchmark
  (`version.time_constructor`) improved 0.91x on 3.13 and 0.95x on 3.12,
  neither significant.
- **The A/A check.** It passes, but only because the candidate path had
  exactly the baseline's length. Verification found a 0.183% count shift
  between path lengths on 3.13. Equal-length paths gave identical counts,
  and the gate result (7.79%) is about 40 times that shift.
- **Behavior equivalence** rests on:
  - byte-identical diffs over the 560,216-record corpus dump (3.13);
  - a verifier's 311k-input differential on 3.13 and 3.12;
  - hypothesis runs and the full suite.

  One private-API change: a `Version` subclass that overrides `_regex` with
  extra capture groups now raises `ValueError`.
- **Tune coverage of local versions is zero.** No tune version string has a
  local segment, so local-version handling was exercised only by the
  verifier's adversarial and hypothesis inputs, not by real corpus data.
- **The test-suite import probe** ran in a separate process, not inside the
  pytest session. The behavior verifier probed inside the session, against
  its own copy, with the same counts.
- **Small unexplained instruction increases** on untouched code:
  marker_evaluate +0.048%, specifier_filter +0.003%. Their size matches the
  code-layout effects seen between identical trees.
- **Two figures disagree.** The profiler's absolute tune baseline was 2.5%
  higher than every later measurement, for a reason not found. Its
  absolute saving agreed within 0.3%.

### Unverified, and why

- **A wall-clock speedup.** This machine's run-to-run spread (17-63%)
  cannot resolve a 7% effect. It needs a quiet machine or upstream's asv CI.
- **PyPy, free-threaded CPython, and CPython 3.10, 3.11 and 3.14.** Only
  3.13.18 and 3.12.3 were run. The 13-group numbering on other interpreters
  rests on code reading: `_adapt_possessive` changes only quantifiers.
- **Whether third-party code overrides `Version._regex`.** There was no
  network search of downstream projects.
- **Whether upstream would want it.** Not asked, per the brief. Relevant
  context: henryiii on #1538 ("about 6-8%, it doesn't really show up well in
  the benchmarks on GHA, below noise"), the slow-stream request in #1239,
  and #996, where maintainers worried about "implementation specific
  details".
- **The cause of the +65 instructions per simple version.** The suspected
  cause is the frame growing from 4 to 15 locals; that was not tested.
- **The 3.12 corpus dump.** Not run; 3.12 equivalence comes from the
  behavior verifier's differential.
- **Held-out isolation.** It is shown only from transcripts: no agent tool
  call names the held-out or raw corpus files. The file's access time
  cannot show reads (`relatime`).

### Other hot paths worth a look (next run's plan, per Joshua's rule 1)

1. **`_ranges.filter_by_ranges`** (specifier_filter; partial profiler,
   unverified). On 5,000 tune filter pairs:
   - prototype A (skip `coerce_version` for actual `Version`s): -10.1%
     instructions;
   - prototype B (compare cached keys instead of bound comparison methods):
     -12.6%;
   - A+B: -22.7%.

   This is the largest estimate seen. The maintainers changed the range code
   twice this week (#1542 in `_ranges.py`, #1551 in `ranges.py`), so collision
   risk is high. B changes
   which comparison method runs for `Version` subclasses. These numbers were
   measured on tune pairs that include held-out projects' versions (the
   isolation defect), so the next run must rebuild the split before using
   them.
2. **requirement_parse and marker_evaluate:** never profiled. The workflow
   was stopped first.
3. **Version comparisons** (version_sort): `super()` removal (-1.6%) and the
   `_cmpkey` trailing-zero shortcut (-1.0%). Each is under 2% alone.
4. **The simple-version check** (`strip` instead of `issuperset`): -2.4% on
   3.13 but -0.6% on 3.12. It reverses a deliberate choice made in #1082.
5. **The +0.8% frame cost this candidate adds to simple versions.**
   Splitting the regex branch into a helper might keep the gain without it.
   Not tried.

### Deviations from the plan

- **Isolation defect in the specifier_filter workload,** found after the
  fact by Codex review. It does not touch the pick or the gate (see "Codex
  review of `d78b9b8`").
- **Metric change.** Wall-clock was replaced as the primary metric by
  instruction counts. Joshua approved this after the tune baseline was too
  noisy, before any candidate was measured. Both registrations were
  followed as written.
- **Profiling workflow stopped** by Joshua's cost rule after 2h10m. Only 2 of
  5 profilers finished; the merge step and the workflow's own verifiers
  never ran. Verification was re-run separately, one agent at a time.
- **Token counting.** The first stop was triggered with cache reads
  counted. Joshua then set the rule (fresh input + cache writes + output,
  with cache reads separate), and all cost figures here use it.
- **The gain verifier ran `compileall` over the baseline tree.** This wrote
  29 missing `.pyc` files and no sources. Every tree was precompiled again
  before the registered measurements.

## Operator rulings for this run (verbatim)

Joshua's messages that set or changed this run's rules, copied exactly from
the session transcript, so the rows in `docs/rulings.md` can cite them. The
initial brief (an uploaded handoff file) is not reproduced; its constraints
are summarized under "Pre-work findings".

2026-11-18 16:07 UTC:

```text
Go on packaging, top 5,000, defaults otherwise
```

2026-11-18 16:25 UTC:

```text
Good work so far, especially stopping before changes and writing the verdict rules down first. Four steers before you go further:

1. Save results now. Commit RESULTS.md, the corpus seed and split, the pre-registered rules and the baseline JSON to a branch in this repo. Don't leave them only in the scratchpad.

2. Metric change. Wall-clock is too noisy here by the rules you registered, so record that verdict as-is. Then, before measuring any candidate, register instruction counts (Valgrind) as the new primary metric: state the exact command, the threshold for a win, and how you'll confirm run-to-run determinism. Propose the threshold and tell me your reasoning before proceeding. After that, no further changes to metric or threshold.

3. A win needs two things: the instruction-count gate on the held-out projects, and no regression in the repo's own asv suite, run unchanged. Instruction counts are a proxy; upstream judges by asv.

4. One candidate only. If the profiling workflow surfaces several, rank them, pick one, and list the rest for later. Tell me the pick and expected gain before writing code.

Given how actively the maintainers are landing performance PRs, treat this run as a test of the pipeline, not a route to an upstream PR. Before you write anything up, re-check upstream main for overlap with the candidate.

Separately, and without acting on it: check recent commit and PR activity on idna and urllib3 and tell me whether either is being worked on for performance the way packaging is. I want a less crowded next target.
```

2026-11-18 18:25 UTC:

```text
Approved: the instruction-count registration and the asv gate, as proposed. Mark the file approved with today's date and commit it before measuring any candidate.

Two additions:

1. Verdict wording. This machine can't confirm a wall-clock gain, so if the candidate passes, report it as "instruction-count win, wall-clock unconfirmed," not as a speedup. State that limit in RESULTS.md.

2. Workflow cost. The profiling workflow has run over two hours. Tell me now: agents used, tokens so far, and what's left. If it isn't finished within another 30 minutes or 1M tokens, whichever comes first, stop it and rank whatever candidates it has.

On the next target: noted that urllib3 looks more workable than idna. No action on that yet.
```

2026-11-18 18:29 UTC:

```text
Right call to stop. My limit was underspecified: for future cost limits, count fresh input + cache writes + output, and report cache reads separately.

Next:
1. Pick only from the two finished profilers (version_sort, version_parse). List the in-flight profilers' partial findings under "for later," unverified.
2. Before writing code, run verification on the chosen candidate only, one agent at a time, so valgrind isn't competing for the CPU.
3. Re-check upstream main for overlap, then give me the pick, its expected gain on tune, and the verification result.

In RESULTS.md, record the workflow's cost as it stands (agents, tokens split by type, wall time) and note that it was stopped by the cost rule, not finished. Add one line on why it ran slowly: parallel valgrind on 4 vCPUs.
```

2026-11-18 18:50 UTC:

```text
No changes; let verification finish. Two rules for what comes next:

1. If regex-groups-once fails verification or misses 5% on holdout, record that verdict and stop. Don't switch to the _ranges.py prototypes or any other candidate in this run; they go in the next run's plan.

2. In the holdout report, include the share of held-out versions that take the regex path, next to the tune figure (16.7%). It's descriptive only and doesn't change the verdict, but it explains the result either way.
```

## Operator attention

**About 10 minutes**, as Joshua estimated from memory when asked at the end
of the run ("I don't recall, not a lot, maybe 10 minutes", 2026-11-19).
This is a rough estimate, not a timed figure. It covers his replies across
the run (scope, steers, approval of the metric registration, the cost
rule, and the stop-on-miss rule), not the time the run spent waiting for
him.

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

## Files

- `PREREGISTRATION.md` and `.sha256`: wall-clock rules, frozen.
- `INSTRUCTION_COUNT_REGISTRATION.md`: instruction-count rules, approved 2026-11-18, frozen.
- `harness/`: fetch_corpus.py, build_split.py, bench.py (pyperf),
  icount.py (cachegrind driver mirroring bench.py's timed regions),
  dump_outputs.py (old-vs-new correctness dump), summarize.py,
  wf_tokens.py (agent token counts by type).
- `corpus/`: snapshots, split lists, meta and hashes.
- `bench/`: pyperf JSON.
- `selection/`: profiler reports, the frozen candidate diff, workflow token
  counts, and the stopped specifier_filter profiler's partial prototypes.
- `tests_baseline/`: test-run tails.
- `candidate/`: the candidate patch, test-run tails, output-dump hashes.
- `holdout/`: instruction-count job lists, raw counts, summary.
- `asv/`: asv continuous logs (3.13, 3.12) and the 3.13 re-run.
- `bench_holdout/`: pre-registered wall-clock held-out pyperf JSON and
  summary.
- `harness/run_icount_jobs.sh`, `harness/icount_summary.py`: held-out
  instruction-count runner and summary.
