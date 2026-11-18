# Registration 2: instruction count as primary metric

**Status: APPROVED by Joshua, 2026-11-18, as proposed** (instruction-count
gate and asv gate), in the session chat. This line is the agent's record of
that approval, not the approval itself. It was committed before any candidate
was measured under this registration. Joshua attached one condition, on
wording only:

> This machine can't confirm a wall-clock gain, so if the candidate passes,
> report it as "instruction-count win, wall-clock unconfirmed," not as a
> speedup.

Nothing below this line has changed since the proposal.

Written 2026-11-18 after the
wall-clock tune baseline (see RESULTS.md) and before any candidate is
measured under this registration. Once approved, the metric, command and
thresholds below are frozen; any later deviation is recorded in RESULTS.md as
a deviation. PREREGISTRATION.md (wall-clock) stays as written and its verdict
is recorded separately.

## Metric

For benchmark B and source tree T, on a workload split:

    PYTHONHASHSEED=0 valgrind --tool=cachegrind --cache-sim=no \
        --cachegrind-out-file=/dev/null \
        <venv313>/bin/python harness/icount.py \
        --src T --workload <split>.json --bench B --mode {setup,full}

`icount(B, T) = I refs(--mode full) - I refs(--mode setup)`: the instructions
executed by exactly one pass of bench.py's timed region for B. Valgrind 3.22.0,
CPython 3.13.18 (venv313), same working directory and environment for all runs.
Baseline tree: `scratchpad/baseline/src` (commit 6a69a83). Candidate tree: a
worktree of the candidate commit, same path length.

**Gain** = (icount(B, baseline) - icount(B, candidate)) / icount(B, baseline),
on the held-out split, for the candidate's target benchmark B.

## Determinism checks (all must pass before the gain is read)

1. **Repeatability:** each of the four held-out measurements (setup and full,
   baseline and candidate) is run 3 times. Spread = (max - min) / median of
   the 3 icount values. Must be <= 0.1%. Evidence it is achievable: baseline
   version_parse on tune, 3 runs, gave identical I refs (1,106,169,099 setup,
   3,859,986,493 full, icount 2,753,817,394) every time.
2. **A/A calibration:** an unmodified copy of the baseline at the candidate's
   path must give |icount difference| <= 0.1% from the baseline on the target
   benchmark (checks that path or layout differences do not move the count).

## Win rule (instruction-count gate)

On the held-out split, target benchmark, Python 3.13:

- gain >= **5%**, AND
- gain > 3 x the larger of the two repeatability spreads (from check 1), AND
- both determinism checks pass, AND
- the full test suite passes unmodified and the old-vs-new corpus diff
  (`harness/dump_outputs.py`, whole corpus, `cmp`) is byte-identical.

If a determinism check fails, the result is "not determinable" (the
instruction-count analogue of "too noisy to call"), not a win or a miss.

## Second gate: repo asv suite, unchanged (Joshua, 2026-11-18)

Mirrors upstream CI (`.github/workflows/perf.yml`) except for refs and
interpreter selection:

    asv continuous <baseline-sha> <candidate-sha> --interleave-rounds \
        --sort default --no-only-changed --python=<3.13 | 3.12>

run in a clone of pypa/packaging holding both commits, with the repo's
`asv.conf.json` and `benchmarks/` unmodified, once for 3.13 and once for 3.12.

- **Regression** = a benchmark asv lists as significantly worse at its default
  factor (1.1) and significance test.
- Because this VM's wall-clock noise is 17-49% run to run, a flagged benchmark
  is re-run once: `asv continuous <same refs> --interleave-rounds --python=<same>
  -b '^<benchmark name>$'`. It counts as a regression only if flagged in both
  runs. Every first-run flag is reported either way.
- Gate passes if no benchmark is a regression on either interpreter.

**Overall win** = instruction-count gate AND asv gate. Anything else is a miss
or not determinable, reported as such.

## Reported but not gating

- icount of the other four benchmarks (held-out, 3.13): any increase is
  reported.
- icount of the target benchmark on Python 3.12.
- The pre-registered wall-clock held-out run (PREREGISTRATION.md), done as
  registered.

## Why 5%

- It is your original threshold and matches the repo's own asv
  `regressions_thresholds` (0.05), so it carries no new judgement.
- Instruction counts remove noise, not proxy error. For pure-Python interpreter
  work, instructions track time closely, but not exactly: removed work can be
  cheaper or dearer per instruction than the average (allocation and cache
  effects). A 5% instruction cut is large enough that a real wall-clock effect
  in the same direction is very likely. A 1–2% cut could vanish or reverse
  on another CPU.
- I considered raising it to 7–10% to cover the proxy gap, and decided against
  it. The asv gate already guards the direction upstream judges by. Raising the
  bar now, after seeing tuning-set estimates from the profiling workflow, would
  look like fitting the threshold to the candidates. The "3 x spread" clause is
  kept for form, but with deterministic counts it is near-trivially met, so 5%
  is the binding condition.

## Disclosure

Before this registration, the profiling workflow's agents used cachegrind
instruction counts on **tune-split slices only** to estimate candidate gains,
as the brief's step 4 asks ("how much you expect to gain"). Those estimates
are for selection and do not count as the measurement. The held-out split has
not been touched.
