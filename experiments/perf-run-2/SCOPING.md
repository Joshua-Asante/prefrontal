# Performance run 2: scoping (goal 6, plan phase)

**Status: scoping only, nothing ruled.** Goal 6 comes after goals 1–5 and stays in plan
phase until then (Joshua, 2026-11-19, `docs/goals.md`). This document proposes a target and a
plan for Joshua to rule on. Nothing has been run against any target, and nothing has been
posted upstream.

How it was made: four read-only research agents ran on 2026-11-19, 06:01–06:16 UTC (urllib3,
idna, a packaging follow-up, lessons from run 1). The main session then re-checked the claims
this plan rests on (marked **checked**). Claims taken from PR pages came through a
summarizing fetch, because raw github.com returns 403 here. Those are marked **unverified
quote**. The agents' full structured returns, which back every claim marked "agent-checked"
or attributed to an agent's profile, are in `scoping/agent_findings.json`.

## Recommendation

1. **Target: urllib3, `poolmanager._default_key_normalizer`.** Every request through a
   PoolManager runs it to build its pool key. The urllib3 agent's quick profile put it at about
   3.3 µs, the same order as `parse_url` (about 4.5 µs). It is the least contested
   pure-Python path found.
2. **Not idna.** It has one maintainer, who closed all three outside perf PRs in the last 12
   months. He called two of them "highly complicated for what is a trivial ... optimization"
   and said one "looks like it was AI generated" (**unverified quote**). He then
   reimplemented the idea himself in #287 within the hour.
3. **packaging follow-up: optional, as pipeline replication only.** It would test
   `_ranges.filter_by_ranges` prototype A, with A+C as a variant. It is not a route upstream:
   it continues work the maintainers are actively doing (#1536, #1542), and prototype B
   breaks pickling.

## urllib3: what the plan rests on

| Fact | Source | Status |
|---|---|---|
| main HEAD is `d9f9b0ad` (2026-11-14); nothing has landed since | `git ls-remote`, 2026-11-19 | checked |
| Duplicate-PR rule: "Duplicate pull requests for the same issue, including alternative solutions, will be rejected without review unless a maintainer has approved opening an alternative pull request in advance." | `docs/contributing.rst@d9f9b0ad`, added in #5252 | checked |
| `_default_key_normalizer` is at `src/urllib3/poolmanager.py:103`, and is used for both `http` and `https` (lines 168–169) | `git show origin/main:src/urllib3/poolmanager.py` | checked |
| No PR or issue mentions `key_normalizer` | `gh api search/issues`, `is:pr` and `is:issue`: 0 each | checked |
| 41 open PRs mention "poolmanager"; #3781 (address-resolution override) may add `PoolKey` fields | search; #3781 not read in full | partly checked |
| No benchmark suite and no perf CI; coverage under 100% fails CI; changelog fragment required | repo files (the urllib3 agent) | agent-checked |
| No written AI policy. In #5221 the maintainer asked to "remove any LLM co-author trailers from the commits and take full ownership of every line in the patch" | PR page | **unverified quote** |
| 5 outside perf PRs merged Sep–Oct 2026, all within 1–6 days, with no benchmark format required; #5314 merged with "within noise (~1%)" end to end | PR pages and search | merge dates checked by search; quotes **unverified** |
| `parse_url` and `_encode_invalid_chars` are crowded: #5221 and #5314 merged, #5369 open | search | agent-checked |

**Risks:**
- **Small absolute gain.** A few µs per request is under 1% of a loopback request, so it is
  not measurable end to end on this VM.
- **A single reviewer.** Two perf PRs have waited 10 and 24 days.
- **Duplicate rule.** A neighbouring change to `PoolKey` (#3781) could make ours an
  "alternative".
- **Attribution.** The de facto ask for no AI co-author trailers conflicts with how this
  project attributes commits. Only Joshua can decide that.

## Draft plan for run 2 (for ruling; nothing starts before goals 1–5)

Run 1's lessons are built in. The full list is in "Lessons applied" below.

1. **Phase 0, calibration.** Run a short A/A pyperf and a 3x cachegrind repeat on the VM.
   Then write **one** registration, approved once, that fixes:
   - instruction counts as the primary metric, with wall-clock reported only;
   - the thresholds;
   - the verdict wording ("instruction-count win, wall-clock unconfirmed");
   - budgets in Joshua's token measure, plus wall time;
   - valgrind concurrency of 1;
   - one candidate, with stop-on-miss;
   - no upstream posting.
2. **Corpus.** Fetch pypi.org JSON for the same top-5,000 list: `project_urls`,
   `home_page` and file URLs. Split it by project with the same seed. Every derived table is
   built within its own split, and the held-out file is written only after the candidate diff
   is frozen.
3. **Benchmarks.** Offline and deterministic: build PoolManager pool keys for corpus URLs,
   with `parse_url` and response-header normalization as reported-only neighbours.
4. **Selection.**
   - Profilers run one at a time.
   - cProfile ranks candidates on the full tune split; cachegrind runs only on a fixed slice.
   - Verification uses the three-lens check (behavior, prior work, gain), one agent at a time.
5. **Gates.**
   - Held-out instruction count with A/A at equal path length.
   - urllib3's full test suite with coverage at 100%.
   - A byte-identical whole-corpus output dump on 3.13 and 3.12.
   - A substitute for run 1's asv gate (see decisions).
6. **Write-up.** RESULTS.md records rulings verbatim as they are given, with
   `docs/rulings.md` rows in the same commit, and reports cost per accepted result.

## Decisions for Joshua

1. Target: `_default_key_normalizer`, or wait for #5369 to resolve and revisit the URL path?
2. urllib3 has no asv suite. What replaces the second gate? Options:
   - no instruction-count regression on the neighbour benchmarks, with a threshold;
   - pyperf on a quieter machine;
   - none.
3. Is an instruction-count win plus an interleaved microbenchmark, stated as "end-to-end
   within noise", enough to propose upstream?
4. Upstream authorship and AI disclosure, given the maintainer's #5221 request.
5. Should the first upstream contact be an issue asking whether pool-key optimization is
   wanted? That would clear the duplicate rule before work starts. Opening it is an outward
   act for you.
6. Run the packaging follow-up as well, as pipeline replication only (A and A+C, B dropped)?
7. Budgets per phase, and whether one-candidate and stop-on-miss carry forward by default.
8. Goal 6's "Decides", "Done when" and "If it fails", which `docs/goals.md` leaves unset.

## Lessons applied from run 1

Each lesson maps to a concrete change. All of these are proposals for the run-2
registration and harness; none is in force yet.

| Run 1 problem | Change for run 2 | Check |
|---|---|---|
| Wall-clock metric swapped mid-run | Phase 0 calibration, then one registration with instruction counts primary | Registration commit precedes the first candidate measurement |
| Profiling took 2h10m with parallel valgrind on 4 vCPUs | Profilers serial; valgrind behind a lock with a timeout; per-phase budgets | Wrapper logs show no overlapping valgrind intervals |
| Split leaked held-out dependency versions | Provenance on every record; tables built within a split; held-out written after the freeze | Test: each key's provenance is within its split, and it fails on run 1's logic |
| Runner reported failed jobs as success (fixed in run 1) | Every harness entry point exits non-zero on failure; summaries refuse fewer than the registered repeats | One failing-input test per script |
| Spread formula did not match its registration (fixed in run 1) | Registered formulas as pure functions, with a `verdict.py` applying the gate from raw files | Unit tests per formula; Codex re-derives the verdict |
| Token measure was ambiguous | Budgets stated in Joshua's measure; `wf_tokens.py` reports malformed lines instead of skipping them | Test with duplicate, missing-id and malformed lines |
| Instruction counts depend on path length (0.18%) | Runner refuses trees with unequal path lengths; every line records its commit | Runner test |
| Rulings had to be backfilled | Draft PR from the start; each ruling committed verbatim with its `docs/rulings.md` row | `tests/test_rulings_log.py` on every commit |

Kept unchanged:
- the hashed registration, written before any timing;
- three-lens verification, one agent at a time;
- A/A at equal path length;
- the byte-identical output dump;
- one candidate, with stop-on-miss;
- overlap re-checks;
- Codex re-deriving the results.

## Side finding: packaging pickling bug (reproduced, not reported)

On pypa/packaging main `f91ea79`, a `VersionRange` subclass whose range has a `>V` or `!=V`
boundary taken from a specifier cannot be pickled. A plain `VersionRange` pickles fine, and
so do subclass ranges built with `from_bounds`. Reproduction (main session, CPython 3.13.18):

    class DerivedRange(VersionRange): pass
    r = DerivedRange.full() & SpecifierSet(">1.0").to_range()
    pickle.dumps(r)  # AttributeError: Can't get local object '_make_above_after_posts.<locals>.above'

With `"!=1.5"` the failure names `_make_above_after_locals`. `">=1.0"` and `"<2"` pickle
fine. The packaging agent's search found no report of it. Whether to report it is Joshua's
call.

## Corrections to run 1's RESULTS.md

- #1551 changed `src/packaging/ranges.py`, not `_ranges.py` (checked with `git show --stat`).
  RESULTS.md's "changed `_ranges.py` twice this week (#1542, #1551)" is corrected here: #1542
  changed `_ranges.py` and #1551 changed `ranges.py`.
- The packaging agent read #1239's "slow stream" request as addressed to one contributor and
  relaxed on 2026-06-16 (**unverified quote**). Run 1's verification section already quotes
  the relaxation ("it's okay to start opening more again").

## Cost of this scoping

| Unit | Agents | Counted tokens (fresh input + cache writes + output) | Cache reads | Wall time |
|---|---|---|---|---|
| Scoping workflow | 4 | 502,213 | 15,409,252 | 06:01–06:16 UTC |

Evidence: `scoping/scoping_tokens.json`, produced by this command (the transcript directory
lives in the session store, not in this repository):

    python3 experiments/packaging-perf/harness/wf_tokens.py \
        <session>/subagents/workflows/wf_add4a3da-106 > experiments/perf-run-2/scoping/scoping_tokens.json

It holds one entry per agent: `scope:idna`, `scope:urllib3`, `scope:packaging-followup` and
`scope:pipeline-lessons`, each with its input, cache-write, cache-read and output counts and
first and last timestamps. Each API response is counted once. Its `total` gives
`excl_cache_read` 502,213 (input 269 + cache writes 401,328 + output 100,616) and
`cache_read` 15,409,252.

The main session's own tokens are not visible to the session and are not included.
