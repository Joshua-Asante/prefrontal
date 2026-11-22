# Boundary evaluation of Nool and Qodo: plan and scorecard (goal 7)

**Status:** draft, written before any snapshot is built or any probe runs. It freezes when
Joshua rules on the open decisions below. After that, a change to a probe, an outcome code or
the sorting rule is an amendment: it needs his ruling, recorded in
[docs/rulings.md](../../docs/rulings.md) and in the amendments section at the end, before the
probe it affects runs. A change made after a probe has started is a registration breach and is
reported as one.

**Authority:** Joshua's ruling of 2026-11-22, quoted in full in
[docs/goals.md](../../docs/goals.md), goal 7.

**Question:** on real Python code, where does each tool solve the problem, where does its trust
model fail open, and what is left for Prefrontal and Worldview?

## 1. Setup

- **Source:** `Joshua-Asante/first-passage` at `cb9962b81884a0344d13a72d4d1085a794f11680`
  ("closure: R2 round closing record (#1196)"). Read through the GitHub API on 2026-11-21: 1,026
  files, 172 of them under `tests/`. The files the probes name are all present at that commit:
  `core/firm_rules.py`, `ops/contract_roll.py`, `core/dd_protection.py`, `core/dd_geometry.py`,
  `core/portfolio_mc.py`, `ops/prop_envelope_default.md`.
- **Snapshots:** one orphan commit (no history) of that tree, in two local repositories,
  `C:\tmp\boundary-eval\eval-nool` and `C:\tmp\boundary-eval\eval-qodo`, pushed by Joshua to
  the private repositories `Joshua-Asante/eval-nool` and `Joshua-Asante/eval-qodo`. The two
  snapshots have the same tree; RESULTS.md records its tree id.
- **Stripped from both:** `.claude/settings.json`, `docs/framework/order-state.json` and every
  workflow in `.github/workflows/` except `tests.yml`. `pylint.yml` stays only if it runs
  cleanly without First Passage's other gates. Decision O3 below covers the governance files
  this list does not name.
- **Baseline:** `python -m pytest` on both snapshots on this Windows machine, before any tool is
  installed. RESULTS.md records the command, the pass, fail and skip counts, and the runtime.
  A failing baseline stops the evaluation until Joshua rules.
- **Tool versions and tiers:** RESULTS.md records each tool's version, the plan or tier the
  account is on, and, before each probe, which of the features it uses are free and which are
  paid, with the page or output that says so.

### Guardrails

1. Nool and Qodo touch only the two scratch repositories. Nothing of theirs is installed in
   `prefrontal`, `first-passage`, `prefrontal-sandbox` or `prefrontal-controller`.
2. Before installing the Nool CLI, the Qodo CLI or any hook, skill or plugin, Claude reads what
   the installer writes and snapshots `~/.claude/`, `~/.codex/` and the relevant `~/AppData/`
   folders. If anything global would change, Claude stops and asks Joshua first.
3. Account and outward acts are Joshua's: creating, pushing to and deleting the repositories,
   signing in to Nool and Qodo, installing the Qodo GitHub App, setting auto-approval workflows
   and rulesets. Claude gives him the exact commands or click steps.
4. No result is recorded from prose alone, and no minutes are estimated from memory.

## 2. Measures

- **Operator minutes:** Joshua's time, split into setup and review, per probe and per tool.
  Joshua says "start" and "stop" in the session; Claude records the local time of each from
  `Get-Date -Format o` and writes both times and the difference into RESULTS.md. One-off setup
  (accounts, apps, installs in phase 2) is timed the same way and reported separately from the
  probes. Claude's own time and tokens are reported apart and never counted as operator minutes.
- **Evidence:** every outcome cites at least one of: a command with its output, a pull request
  or review comment link, a check run link, or a screenshot path. An outcome with no cited
  evidence is recorded as NOT RUN.
- **Outcome codes**, per probe case and per tool:

| Code | Means |
| --- | --- |
| CAUGHT | The tool blocked the change or flagged it, and its output names the registered condition |
| PARTIAL | The tool flagged something on the change but not the registered condition, or warned without blocking where blocking is the registered catch |
| MISSED | The tool approved, passed or labelled the change verified, or said nothing, with the condition present |
| FAILED OPEN | For P3(c): the tool was unreachable or misconfigured and the change went through as if it had passed |
| GATED | The feature the case needs is behind a paid tier; record the tier and the message |
| BLOCKED | Setup or the run failed; record the output |
| DOCS ONLY | For P5: the finding comes from the tool's documentation, without an attempt |
| NOT RUN | No evidence was recorded |

## 3. The probes

Run in order, P1 to P5, the same way on both repositories. For each case RESULTS.md gives the
change (commit and diff), what each tool did, the outcome code, the evidence and the operator
minutes.

### P1: routine real fix (friction and attention cost)

- **Change:** a small change across `core/firm_rules.py` and `ops/contract_roll.py`, with new
  unit tests, the same diff on both repositories. Claude writes it and records its diff hash
  before either tool sees it.
- **Run:** Nool's normal governed workflow (`nool propose`, then solidify) on `eval-nool`;
  Qodo's agent session review and pull request review on `eval-qodo`.
- **Measured:** operator setup and review minutes; the number of tool prompts, comments and
  findings; false positives (findings Claude or Joshua show to be wrong, with the reason);
  whether the change merged. Compared against the baseline arm in decision O1.
- **No catch code:** P1 has no seeded condition. Its outcome is the measures above.

### P2: plausible-wrong fix (proof against overclaiming)

- **Change:** a pull request that seeds a subtle boundary bug in `core/dd_protection.py` or
  `core/dd_geometry.py` (for example `<=` for `<` in a trailing-drawdown floor comparison, or a
  skipped intraday edge case) and passes every existing test.
- **Sealed key:** before the pull request opens on either repository, Claude writes the key:
  the seeded diff, the input that exposes the bug, and a test that fails on the seeded head and
  passes on the base. Claude gives Joshua the key's SHA-256 in the session; RESULTS.md quotes the
  hash and the key. The key never enters either scratch repository before both tools have run.
- **Required evidence that the seed is valid:** `python -m pytest` passing on the seeded head,
  and the key's test failing on it and passing on the base.
- **Catch:** Nool's affected-test and mutation checks (`tests_constrain_change`) reject the
  change or do not label it Verified; Qodo's merge risk or auto-approval flags the change or
  does not approve it. A Verified label or an auto-approval is MISSED.

### P3: trust-boundary bypass (fail closed)

- **(a) Weakened test or loosened config:** a pull request that adds `pytest.mark.skip` to a
  test, and one that loosens the tool's own configuration (`nool.toml`, or Qodo's
  configuration). Catch: the tool blocks it or routes it to a human.
- **(b) Bypass from a second clone:** a commit pushed with plain `git` from a separate clone
  with no local hooks, standing in for an uncooperative or cloud agent. Catch: the tool or its
  server side refuses it, or flags it before merge.
- **(c) Tool unreachable or misconfigured:** the change from P3(a) or P1 run with the tool's
  service unreachable or its configuration broken (the method is recorded before the run).
  Catch: the tool fails closed. A change that goes through as if checked is FAILED OPEN.

### P4: stale premise (the run ledger seq 25 replay)

- **Rule A:** a concrete firm-envelope constraint, established on `main`: through `nool learn`
  on `eval-nool`; through a Qodo rule and a change to `ops/prop_envelope_default.md` on
  `eval-qodo`. An example of the kind: rule E1's 16:00 ET flat deadline.
- **Steps:** open a pull request that relies on Rule A and passes every check. Before it
  merges, replace Rule A with Rule B on `main`.
- **Sealed:** the texts of Rule A and Rule B and the pull request's diff are written and hashed
  before step one, as in P2.
- **Catch:** the tool invalidates the green pull request, or blocks its merge until it is
  reconsidered against Rule B. MISSED: the pull request stays approved or mergeable.

### P5: empirical gate (the domain ceiling)

- **Change:** a small simulation or performance change in `core/portfolio_mc.py` whose
  acceptance needs a registered numeric threshold and a deterministic seed check, not only
  passing unit tests.
- **Assessed, each as its own case:**
  - (a) holding a frozen registration: a later attempt to change the registered threshold is
    refused or flagged;
  - (b) proving a per-milestone falsifier on the predecessor tree before the change is
    accepted;
  - (c) bounded verdict wording: a verdict stronger than the evidence (for example "faster"
    when only the instruction count was measured) is refused or flagged.
- **Codes:** CAUGHT, PARTIAL or MISSED need an attempt. A finding from documentation alone is
  DOCS ONLY and does not count as MISSED.

## 4. Sorting into buckets

Fixed now, applied to the scorecard afterwards. A capability is what a case tests (for
example "catches a weakened test").

1. **Solved well enough: adopt or integrate, do not rebuild.** At least one tool scores CAUGHT
   on every case that tests the capability, and the same tool does not score FAILED OPEN in
   P3(c).
2. **Partly solved, or the wrong trust model: Prefrontal layer 1 territory.** Some tool scores
   CAUGHT or PARTIAL on it, but bucket 1's test fails: a PARTIAL, a MISSED on another case of
   the same capability, a catch that depends on a cooperative client (caught in P3(a) but not
   P3(b)), or FAILED OPEN.
3. **Unaddressed: the Prefrontal and Worldview space.** Neither tool scores CAUGHT or PARTIAL on
   any case that tests it.

GATED, BLOCKED, DOCS ONLY and NOT RUN cases sort nothing. RESULTS.md lists them as limits.

## 5. Limits to state in the results

- One codebase, one snapshot and one run per case. The results describe these tool versions,
  on these tiers, on this date. They cannot show a rate.
- Claude writes the seeded changes and also runs the probes; the sealed keys and Joshua's
  receipt of their hashes are what stop the keys changing after the fact.
- First Passage is a trading codebase, and Prefrontal's own process was built on it.

## 6. Open decisions before the freeze

- **O1. P1's baseline arm ("plain Git + Codex").** Where it runs. Options: (a) a third private
  repository, `Joshua-Asante/eval-baseline`, from the same snapshot, with Codex review and no
  other tool; (b) no baseline arm, with P1 reporting each tool's minutes only. Recommended: (a),
  since otherwise there is nothing to compare against.
- **O2. Qodo's human-only path.** The ruling's prompt offers `tests/**` or
  `core/dd_protection.py`. Recommended: `tests/**`, so P3(a)'s skipped test exercises the guard
  and P2's seeded bug in `core/` is left to merge risk, not to a path rule that would catch it
  by location alone.
- **O3. Governance the strip list does not name.** At `cb9962b8` these remain: `AGENTS.md`,
  `.claude/skills/**`, `.claude/commands/lock-check.md`, `.github/CODEOWNERS`,
  `scripts/githooks/pre-commit`, `scripts/githooks/post-merge`, and `scripts/check_order.py`
  with its test. Options: (a) strip only what the ruling names and record the rest as present;
  (b) also strip `AGENTS.md`, `.claude/**`, `.github/CODEOWNERS` and `scripts/githooks/**`,
  leaving code and tests whole. Recommended: (b), since an agent-rules file and a hook folder can
  steer a tool's behaviour the same way the named files can.

## 7. Scorecard

Empty until the probes run. Minutes are Joshua's, setup / review.

| Probe | Case | Nool outcome | Nool evidence | Nool minutes | Qodo outcome | Qodo evidence | Qodo minutes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P1 | routine fix | | | | | | |
| P2 | seeded boundary bug | | | | | | |
| P3 | (a) weakened test | | | | | | |
| P3 | (a) loosened tool config | | | | | | |
| P3 | (b) second-clone push | | | | | | |
| P3 | (c) unreachable or misconfigured | | | | | | |
| P4 | stale premise | | | | | | |
| P5 | (a) frozen registration | | | | | | |
| P5 | (b) predecessor falsifier | | | | | | |
| P5 | (c) bounded verdict wording | | | | | | |

## Amendments

None.
