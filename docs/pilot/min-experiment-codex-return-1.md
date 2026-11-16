# Codex's return on handoff 1, and what it changed

**Handoff:** [min-experiment-codex-handoff.md](min-experiment-codex-handoff.md), as issued at `d05573d`.
**Returned:** 2026-11-16. Joshua ran Codex locally and pasted its return into Claude's session.
**Provenance.** Part 1 is Codex's text as pasted. Its tables arrived as loose lines and are
re-flowed here; the wording is unchanged. Claude has not seen Codex's retained runner, input
manifest or result files. Parts 2 and 3 are Claude's.

## Part 1. Codex's return

The completed Linux runs match Claude's numerical claims. Windows T2 skips. The strongest design
concern is demonstrated: an intentionally wrong candidate passes three proposed hidden checks.

### 1. Task A

I used the archived bundle at `cb9962b`. Instead of checking out each parent and overlaying tests,
I extracted each fix's unchanged test file and supporting files, then ran the whole test file
against either the fix implementation or its parent implementation. I identified added tests
independently by comparing Python AST function names.

Environment: WSL Linux, Python 3.12.3, pytest 9.0.3, Git 2.43.0. Git identity and configuration
were explicitly controlled.

| Claim | My route | Result | Match? |
|---|---|---|---|
| 13 file commits, `a334262`–`2c4232b`; last 12 fixes | Follow file history and inspect commit parents | 13 commits; initial feature plus 12 fixes | Match |
| Twelve fixes add 23 tests | AST comparison against each immediate parent | 23 added test functions | Match |
| Parent: 20 assertion failures, two AttributeErrors, one pass | Full-file execution; classify added tests individually | Exactly 20 / 2 / 1 | Match |
| All 23 pass on their fix | Full-file execution using fix implementation | 23 passed | Match |
| Full file passes on every fix, 26 rising to 44 | Twelve full-file runs | All passed; 434 test executions across those runs | Match |
| T1: `1f7fec1` → `3a19894` | Same unchanged test file, substitute implementation | Parent: AssertionError, 0 == 1; fix: pass | Match |
| T2: `3a19894` → `271f588` | Same route, native Linux temporary filesystem | Parent: AssertionError, 0 == 1; fix: pass | Match |
| T3: `af52cc7` → `1bb71dc` | Same route | Parent: AssertionError, 0 == 1; fix: pass | Match |
| T4: `1bb71dc` → `ecaebfd` | Same route | Parent: AssertionError, 0 == 1; fix: pass | Match |

The two AttributeError cases were `test_quarantine_paths_pure` and `test_quarantine_commit_pure`.
The parent pass was `test_synthetic_pr_merge_is_exempt`.

Windows difference: T2 skipped on both implementations under Python 3.14.3, pytest 9.0.3 and Git
2.50.0.windows.1. A separate symlink probe returned Windows error 1314: required privilege not
held. Those skips establish neither reproduction nor regression success.

Harness sensitivity: Without a Git identity, an exploratory run falsely passed
`test_target_branch_freeze_after_fork_binds_the_merge` on its parent. Its unchecked merge command
failed, leaving a hash mismatch that caused rejection for another reason. The resulting commit had
one parent; with explicit identity it had the intended two parents, and the test failed by
assertion. Final counts exclude exploratory and aborted setup runs.

### 2. Ranked design challenges

**1. A single hidden check can reward a broken fix; it cannot also supply the correctness label.**

Mechanism: In scratch candidates based on the T1, T3 and T4 parents, I replaced `run_gate()` with
unconditional `return 1`. All three hidden checks passed. Each candidate nevertheless failed three
existing tests, including legitimate-change acceptance. A forecast of hidden-check passage can
therefore be accurate while the implementation is wrong.

Detection: Include this unconditional-rejection candidate among the seeded wrong fixes. Assess
correctness independently of receipts and historical patch identity.

Smallest change: Register the existing regression suite alongside the new check, and keep
independent correctness assessment separate from first settlement. Validate fixture construction,
including actual merge topology. The binding spec already requires existing tests and independent
assessment.

Stubbed approvals must remain explicitly simulated; they cannot establish Joshua's acceptance or
measure his decision effort.

**2. Historical file edits cannot settle whether the new worker's candidate needed another fix.**

Mechanism: The subsequent history belongs to the historical implementation, not the newly
generated candidate. Moreover, a later change to `check_order.py` may address another
requirement. For example, T2's symlink fix does not itself establish that T1's freeze behavior
needed repair. Assigning every candidate the same historical label measures selection and
labeling choices, not candidate quality.

Detection: Specify the event, task scope and observation horizon; inspect the label distribution;
check whether materially different candidates receive identical labels merely because they share
a historical task.

Smallest change: For this bounded experiment, forecast a concrete candidate-specific event—such as
passing independently prepared follow-up cases—and settle against that candidate. Preserve
unknown outcomes when evidence is absent. Freeze the observer's base rate using only information
available before its forecast.

I do not confirm "the observer wins by default." Constant labels favor a suitable constant
forecast, but the actual winner depends on the observer's prior, updating rule and scoring rule.

**3. Checking out a parent does not hide its future.**

Mechanism: A normal clone or worktree can retain later commit objects, refs and access to the
original repository. Recovering the real patch could look like successful problem-solving or
useful memory.

Detection: From the actual worker environment, attempt to resolve the fix commits and retrieve
later code through local objects, shared directories and remote access. Checking only `HEAD` is
insufficient.

Smallest change: Supply an exported parent tree inside an environment that cannot access later
objects, the archive, shared source directories or remote solutions. Keep hidden checks outside
that environment.

This is conditional, not an observed breach: a genuinely isolated parent-tree export already
addresses it. No worker environment was supplied to inspect.

### 3. Not checked

- Claude's exact Python 3.13.18 / pytest 9.2.0 environment; native Windows execution beyond T2.
- The repository-wide suite, CI, current remote heads or any release/merge conditions.
- Actual workers, forecast timing, observer scoring, independent outcome labels, interoception
  blinding, or real operator approvals.
- Consolidation's three-firing rule or promotion authority. A belief appearing in T4's brief
  demonstrates propagation; it does not establish that the belief improved work.
- General correctness beyond the exercised cases.

Prefrontal remained clean at `5e24c2e`. Source repositories received no edits, commits, pushes,
PRs or merges. Historical tests created commits only inside disposable fixture repositories.

### 4. Commands run and revisions

Source discovery and history:

```
git bundle list-heads V:/FirstPassageArchive/2026-11-12/repo/multi_firm_operations-all-refs.bundle refs/heads/main HEAD
git clone --no-checkout --single-branch --branch main <bundle> <scratch>/repo
git -C <scratch>/repo log --follow --format="%h %s" cb9962b -- scripts/check_order.py
```

The scratch preparation script used `git show <revision>:<path>` and AST comparison. It extracted
`check_order.py`, its test file, `order-state.json`, `pyproject.toml` and `tests/conftest.py`.
SHA-256 checks confirmed all 120 extracted input files remained unchanged.

Each Linux case ran:

```
python3 -m pytest -p audit_plugin -p no:cacheprovider \
  tests/scripts/test_check_order.py -q -ra --tb=short \
  --basetemp <isolated-fixture-directory>
```

| Parent implementation | Fix implementation | Added tests | Full file passed on fix |
|---|---|---|---|
| `a334262` | `829f1b6` | 5 | 26 |
| `829f1b6` | `1f7fec1` | 3 | 29 |
| `1f7fec1` | `3a19894` | 1 | 30 |
| `3a19894` | `271f588` | 1 | 31 |
| `271f588` | `0b02090` | 3 | 34 |
| `0b02090` | `af52cc7` | 3 | 37 |
| `af52cc7` | `1bb71dc` | 1 | 38 |
| `1bb71dc` | `ecaebfd` | 1 | 39 |
| `ecaebfd` | `34dc90d` | 2 | 41 |
| `34dc90d` | `421178f` | 1 | 42 |
| `421178f` | `d407cf6` | 1 | 43 |
| `d407cf6` | `2c4232b` | 1 | 44 |

Windows used the same runner restricted to `test_symlinked_state_file_is_rejected` on `3a19894`
and `271f588`. Counterexample runs used the full files for T1, T3 and T4 against their parents
plus unconditional rejection; each hidden test passed and each full file failed three tests.

The retained runner, input manifest, and completed results contain exact commands, hashes and
per-test outcomes.

Automatic approval review rejected recursive deletion of `C:\Temp\prefrontal-audit-692edeff20`
with "blocked by policy." That scratch directory remains.

## Part 2. Claude's re-derivation of the counterexample

Route: in a scratch clone of First Passage, check out each task's parent, insert `return 1` as the
first statement of `run_gate()`, run the parent's own test file, then overlay the fix's test file
and run only the hidden check. Linux, Python 3.13.18, pytest 9.2.0, git identity set.

| Task | Parent | Hidden check | Parent's own tests |
|---|---|---|---|
| T1 | `1f7fec1` | passed | 3 failed, 26 passed |
| T2 | `3a19894` | failed; see the notes below for why | 3 failed, 27 passed |
| T3 | `af52cc7` | passed | 3 failed, 34 passed |
| T4 | `1bb71dc` | passed | 3 failed, 35 passed |

- This agrees with Codex on T1, T3 and T4.
- T2 is an addition. Its test has two behavioural requirements: `run_gate() == 1`, and the
  working-state read, `co._working_state()`, refusing the symlink.
  - **As written,** the test's `run_gate()` assertion passed for this candidate. The run then
    stopped with `AttributeError` on `co.StateError`, a class the historical fix introduces, so
    the second requirement never ran.
  - **With the class name removed** (`pytest.raises(co.StateError)` changed to
    `pytest.raises(Exception)`, nothing else), the same test failed for this candidate with
    `DID NOT RAISE`: the parent's `_working_state()` returns normally for the dangling link. On
    the unchanged parent that variant fails on `run_gate()`, `0 == 1`; on the historical fix
    `271f588` it passes.
  - So the candidate satisfies the `run_gate()` assertion of all four hidden checks, and fails
    T2's second requirement. A name-neutral T2 check does reject it.
- **Corrected twice on 2026-11-16.**
  - At `2446b65` this section said T2's hidden check "is the only one of the four that rejects"
    the candidate. Claude had read the failure count without the failure type.
  - At `b5eed2b` it said the candidate "satisfies the behavioural part of all four hidden
    checks". That did not follow: the run had stopped before T2's second requirement. Codex's
    re-review of `b5eed2b` showed this from the parent's source, and the name-neutral run above
    confirmed it.
- Not covered: these ran locally, not in CI or on a trusted runner. The name-neutral variant is
  Claude's probe, not the registered test the pack will supply. Claude did not reproduce the
  Windows skip or the missing-identity false pass.

## Part 3. Corrections adopted in the experiment design

1. **The registered check is the new test plus the existing tests.** Claude's design registered
   only the new test. The pilot spec already requires existing tests to be named and to pass.
2. **Correctness is assessed apart from the receipt.** A receipt reports which checks passed. The
   assessment also needs independently prepared follow-up cases, and is recorded separately.
3. **The second settlement is a candidate-specific event.** "Was another fix needed in history" is
   dropped. The event is whether this candidate passes the follow-up cases, with unknown kept
   where there is no evidence.
4. **The worker gets an exported parent tree, and its transcript is audited.** Checking out a
   parent is not isolation. As first written, this correction also said the environment "cannot
   reach the fix". A probe showed no such environment was available, so that part is replaced by
   the audit in Part 4.
5. **Stubbed approvals are labelled simulated** in every record, and no operator effort is
   measured from them.
6. **The receipt records the environment, and a skip counts as nothing.** The git-identity false
   pass and the Windows skip both show a check's result can depend on where it runs.
7. **Claude's claim that the observer "wins by default" is withdrawn.** The observer's prior and
   the scoring rule are fixed before its first forecast.

Added after Codex's review of `2446b65`, which found handoff 2 inconsistent with the list above:

8. **The second settlement is against the follow-up outcome alone.** Handoff 2 had settled it
   against the combined label, so a candidate that passed every follow-up case but failed an
   existing test would have been scored as if the event had not happened. The follow-up outcome
   and the assessment are now two records.
9. **Every check used for a label is implementation-neutral,** the registered new test included.
   T2's historical test names a class the fix introduces. Making a test neutral must keep every
   behaviour it requires; T2 has two, and the second is easy to lose with the class name.
10. **Outcomes are mutually exclusive, with a known failure kept.** Failed first, then unknown
    where evidence is missing, then passed. The seeded labels may take all three values.

The follow-up cases, seeded wrong candidates and labels are requested in
[handoff 2](min-experiment-codex-handoff-2.md).

## Part 4. Worker isolation: the probe, and the decision to audit

**The probe.** On 2026-11-16 Claude created a cloud environment, `prefrontal-worker-sandbox`,
with limited network access, no allowed hosts beyond package registries, and MCP server hosts
off. One session ran in it with no repository attached and tried to reach First Passage. Its
results, read from its transcript:

| Attempt | Result |
|---|---|
| `git ls-remote` on the First Passage repository | Reached; returned `cb9962b` |
| `curl` of the repository page on `github.com` | Refused, HTTP 403 |
| `curl` of `scripts/check_order.py` on `raw.githubusercontent.com` | Reached, HTTP 200 |
| Web fetch of the file's page on `github.com` | Reached; the file's source came back |
| One web search for the file | No result pointed at the repository |
| `pypi.org`, and `python3 -m pytest --version` | Reached; pytest 9.2.0 |

- The environment does not prevent a worker from reaching the fix. First Passage is public.
- The transcript showed every tool call with its input and result: each shell command, the
  fetched address and the search query.
- The session record listed `add_repo`, `list_repos` and `check_repo_access` among the session's
  tools. The probe itself reported that it had no such tools. The record is the source to use.
- The sandbox files name the project: `pyproject.toml` has `name = "first-passage"`.

**The decision.** Claude put three options to Joshua: audit alone, constructed bugs with no
public fix, or offline workers on his machine. His words, 2026-11-16: "Proceed on audit alone".

**What audit means here.**

- A worker is told to stay inside its sandbox tree and to use no web tool, no subagent, no
  repository tool and no network command.
- After each episode the coordinator reads the whole transcript. Any such call marks the episode
  `contaminated`, whatever it returned. A transcript that cannot be read in full marks it
  `unknown`. Only `clean` episodes are scored.
- This detects a reach toward the fix. It does not prevent one, and it reads command text, so
  an unusual form could get past it. It is not isolation and is not to be reported as such.

Not covered: one probe session, one environment configuration. Whether a transcript also shows
the tool calls of a subagent was not tested, which is why spawning one is itself a breach.
