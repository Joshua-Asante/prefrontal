# Boundary evaluation of Nool and Qodo: results (goal 7)

**Status:** phase 3 started. P1's baseline arm ran on `eval-qodo` (section 2). Its pull request
was merged against O1; Joshua ruled a revert, and since 2026-11-22T20:51Z both repositories'
`main` again hold tree `bc424cd` (section 3). Nothing of Nool's or Qodo's is installed yet. Every value below is quoted from the
command output named beside it; the evidence files live under `C:\tmp\boundary-eval\evidence\`
until teardown removes that folder, so what matters is copied here.

**Plan:** [PLAN.md](PLAN.md), frozen at `3692a72` (the merge of PR #44, head `6c8333e`), merged
on 2026-11-22 before the first snapshot was built (the snapshot commit is dated
2026-11-22T16:11:08Z).

## 1. Setup

### Source

`Joshua-Asante/first-passage` at `cb9962b81884a0344d13a72d4d1085a794f11680`, cloned with
`git clone --filter=blob:none` into a scratch folder and read with
`git -c core.autocrlf=false -c core.eol=lf archive`, so the snapshot holds the repository's own
bytes (see "A build error, corrected" below). 833 files before stripping.

### Stripped (PLAN.md section 1, his list and O3)

From `evidence/build.log`:

| Path | Files | Why |
| --- | --- | --- |
| `.claude/` | 16 | his list (`.claude/settings.json`), O3 (`.claude/**`) |
| `docs/framework/order-state.json` | 1 | his list |
| `.github/workflows/claude.yml`, `gate-manifest.yml`, `manifest-check.yml`, `order-gates.yml`, `trustabl.yml`, `validation-controls.yml` | 6 | his list: every workflow except `tests.yml` |
| `.github/workflows/pylint.yml` | 1 | his list keeps it only if it runs cleanly; it did not (below) |
| `AGENTS.md` | 1 | O3 |
| `.agents/` | 2 | O3 |
| `.github/CODEOWNERS` | 1 | O3 |
| `scripts/githooks/` | 2 | O3 |

803 files after stripping. The other scripts under `scripts/` stay (O3).

**`pylint.yml`:** `pylint --score=y --fail-under=8.0 $(git ls-files '*.py')`, the command in
`pylint.yml`, run with the Python 3.11 venv built from `requirements-ops.lock`, exited 1 and
printed no score line (`evidence/pylint2.log`), so it was not shown to run cleanly and was
stripped. This run was on the CRLF build described below; it was not repeated on the corrected
build.

### `tests.yml` edited (O10)

`evidence/tests.yml.O10.diff`: the `classify` and `docs-readers` jobs are removed, the `pytest`
job loses `needs: classify` and its `if:` condition, and the header comment's three lines about
docs-only routing become `# pytest runs on every change, Markdown-only included.` Nothing else
in the file changes. The exact diff (`diff -u`):

```diff
--- a/.github/workflows/tests.yml (First Passage at cb9962b8)
+++ b/.github/workflows/tests.yml (eval-nool and eval-qodo at adca49d)
@@ -1,9 +1,7 @@
 name: Tests
 
 # A: pull_request + push-to-main only (no feature-branch push).
-# Markdown / .claude-only changes run docs-readers; any other path runs pytest.
-# Classification preserves the former paths-ignore globs: **/*.md, .claude/**.
-# An unavailable diff falls back to the full suite.
+# pytest runs on every change, Markdown-only included.
 on:
   pull_request:
   push:
@@ -21,50 +19,7 @@
   contents: read
 
 jobs:
-  classify:
-    runs-on: ubuntu-latest
-    outputs:
-      docs-only: ${{ steps.diff.outputs.docs-only }}
-    steps:
-      - uses: actions/checkout@34e114876b0b11c390a56381ad16ebd13914f8d5 # v4
-        with:
-          fetch-depth: 0
-      - name: Classify changed paths
-        id: diff
-        env:
-          EVENT_NAME: ${{ github.event_name }}
-          BASE_SHA: ${{ github.event.pull_request.base.sha || github.event.before }}
-          HEAD_SHA: ${{ github.event.pull_request.head.sha || github.sha }}
-        run: |
-          python - <<'PY'
-          import os
-          import subprocess
-
-          docs_only = False
-          try:
-              base, head = os.environ["BASE_SHA"], os.environ["HEAD_SHA"]
-              # PRs use their merge base; pushes compare the before/after trees.
-              revisions = [f"{base}...{head}"] if os.environ["EVENT_NAME"] == "pull_request" else [base, head]
-              diff = subprocess.run(
-                  ["git", "diff", "--no-renames", "--name-only", "-z", *revisions, "--"],
-                  check=True, capture_output=True,
-              )
-              paths = [path for path in diff.stdout.split(b"\0") if path]
-              # **/*.md includes root markdown; .claude/** includes every descendant.
-              # NUL delimiters and disabled rename detection cover unusual names
-              # and renames from code into the docs-only namespace.
-              docs_only = bool(paths) and all(
-                  path.endswith(b".md") or path.startswith(b".claude/") for path in paths
-              )
-          except (OSError, subprocess.CalledProcessError):
-              print("::warning::Cannot compute changed paths; running the full pytest suite")
-          with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
-              output.write(f"docs-only={str(docs_only).lower()}\n")
-          PY
-
   pytest:
-    needs: classify
-    if: ${{ !cancelled() && needs.classify.outputs.docs-only != 'true' }}
     runs-on: ubuntu-latest
     # Hang bound, not a performance gate; without it the job inherits GitHub's
     # 360 min default.
@@ -97,55 +52,3 @@
           path: ${{ runner.temp }}/pytest-evidence/
           if-no-files-found: warn
           retention-days: 14
-
-  docs-readers:
-    needs: classify
-    if: ${{ needs.classify.outputs.docs-only == 'true' }}
-    runs-on: ubuntu-latest
-    timeout-minutes: 30
-    steps:
-      - uses: actions/checkout@34e114876b0b11c390a56381ad16ebd13914f8d5 # v4
-        with:
-          fetch-depth: 0
-      - name: Set up Python 3.11 + locked deps
-        uses: ./.github/actions/setup-locked-python
-        with:
-          python-version: "3.11"
-          ripgrep: "true"
-      - name: Install shared verification dependencies
-        run: python -m pip install -r tools/local_verification/requirements-extra.txt
-      - name: Run docs readers
-        # Canonical list: tests that consume tracked markdown or .claude files.
-        run: >-
-          pytest
-          tests/governance/test_private_pine_read_in_place.py
-          tests/test_claude_review_workflows.py
-          tests/core/test_mc_mode_switching.py
-          tests/scripts/test_guard_operator_acts.py
-          tests/scripts/test_guard_shell_command.py
-          tests/test_book_score.py
-          tests/test_coldstore_phase_b.py
-          tests/test_four_firm_remc_runner.py
-          tests/test_harness_guards_acceptance.py
-          tests/test_lifecycle_call1.py
-          tests/test_msl_score.py
-          tests/test_nsurv_channel.py
-          tests/test_pine_manifest_guard.py
-          tests/test_prop_survivor_intraday_channel.py
-          tests/test_prop_survivor_score_candidate_intraday.py
-          tests/test_prop_survivor_scoring.py
-          tests/test_reconcile_skill_schema.py
-          tests/test_register_search_prereg.py
-          tests/test_score_candidate_per_tier.py
-          tests/test_size_feasibility.py
-          tests/test_tradeify_phase1_runner.py
-          tests/test_check_boundaries.py
-          tests/test_discovery_register_search.py
-          tests/test_discovery_register_search_deep_lane.py
-          tests/test_register_search_admission.py
-          tests/test_register_search_burned.py
-          tests/test_register_search_params_file.py
-          -v -n 3 --dist load
-
-  # lab/ research-guardrail job moved to validation-controls.yml
-  # (path-filtered to lab/ and its shared core/metadata/ops-lock dependencies).
```

### Tests removed (O4)

From `evidence/build.log` (`evidence/o4_remove.py`). Each was found failing in the first
baseline pass with the stripped file named in its error.

Whole files:

| Test file | Reads |
| --- | --- |
| `tests/test_claude_review_workflows.py` | `.github/workflows/claude.yml` |
| `tests/test_git_hooks.py` | `scripts/githooks/pre-commit`, `post-merge` |
| `tests/test_validation_workflow_paths.py` | `.github/workflows/validation-controls.yml` |
| `tests/test_reconcile_skill_schema.py` | `.claude/skills/trade-csv-reconcile/scripts` (imports `reconcile`) |
| `tests/test_remc_reference_panel.py` | the same, indirectly: `lab/discovery/remc_reference_panel.py` imports `reconcile` from `.claude/skills` |

Test functions:

| Test | Reads |
| --- | --- |
| `tests/governance/test_private_pine_read_in_place.py::test_agents_md_reads_private_sources_in_place` | `AGENTS.md` |
| `tests/scripts/test_check_order.py::test_committed_state_file_is_valid` | `docs/framework/order-state.json` |
| `tests/scripts/test_guard_shell_command.py::test_guard_is_actually_wired` | `.claude/settings.json` |
| `tests/scripts/test_guard_operator_acts.py::test_merge_context_matches_agents_md_review_and_merge` | `AGENTS.md` |
| `tests/scripts/test_guard_operator_acts.py::test_agents_md_security_review_trigger_is_bare_and_joshuas` | `AGENTS.md` |
| `tests/scripts/test_guard_operator_acts.py::test_settings_wire_the_hook` | `.claude/settings.json` |
| `tests/test_check_data_manifests.py::test_manifest_ci_consumes_checker_owned_directory_list` | `.github/workflows/manifest-check.yml` |
| `tests/test_lifecycle_call1.py::test_loader_parses_live_baselines` | `.claude/skills/trade-csv-reconcile/references/baselines.md` |
| `tests/test_lifecycle_call1.py::test_no_baseline_pf_literals_outside_loader_and_tests` | the same |
| `tests/test_lifecycle_call1.py::test_e2e_two_consecutive_breaches_demotes_one_tier` | the same |
| `tests/test_lifecycle_call1.py::test_e2e_all_ambiguous_writes_no_lifecycle_state` | the same |
| `tests/test_lifecycle_call1.py::test_e2e_watch2_floor_via_harness` | the same |

Production code that still reads a stripped file, untested now: `lab/discovery/remc_reference_panel.py`
(imports `reconcile` from `.claude/skills`).

### First snapshots (superseded by Amendment 1)

`evidence/make_repos-v1.log`: one orphan commit, `adca49d95619cfafc544246a34ff95d4cc4b844b`, tree
`18f2c850dfce35740bc3d24ab22c292193774f13`, 798 files, in `C:\tmp\boundary-eval\eval-nool`;
`eval-qodo` is a clone of it (`core.autocrlf=false`), the same commit and tree, with its remote
removed. `diff -rq --exclude=.git eval-nool eval-qodo` reports no difference.

Compared blob by blob with First Passage's tree at `cb9962b8` (`git ls-tree -r`): 7 files
differ, all intended (`.github/workflows/tests.yml` and the six test files that lost functions);
35 are absent (30 stripped, 5 removed by O4); none is added.

### A build error, corrected

The first build used `git archive` without `-c core.autocrlf=false`. With this machine's global
`core.autocrlf=true`, `git archive` wrote text files with CRLF endings, so the first two baseline
passes ran on converted bytes, and some byte-pinned tests may have failed because of it. The
blob comparison above found it (every text file differed). The build was redone from scratch
with the repository's bytes, and the baseline below is from the corrected snapshots.

### Baseline 1 (before Amendment 1)

`python -m pytest tests/ -q -n 3 --dist load -p no:cacheprovider --junitxml=...` in each
snapshot, with a Python 3.11.9 venv holding `requirements-ops.lock` (installed with
`--require-hashes`) and `tools/local_verification/requirements-extra.txt` (pytest 9.1.1):

| Snapshot | Result | Runtime |
| --- | --- | --- |
| `eval-nool` | 11 failed, 4,417 passed, 72 skipped, 20 warnings | 1,162.76 s |
| `eval-qodo` | 11 failed, 4,417 passed, 72 skipped, 20 warnings | 1,175.31 s |

The same 11 fail in both, and neither working tree was changed by the run:

| Failing test | Cause |
| --- | --- |
| `tests/lab/test_sfclear_run_record.py::test_f3_hook4_committed_history[none]` | reads First Passage's git history, which an orphan snapshot does not have; passes in a full-history clone |
| `tests/lab/test_sfclear_run_record.py::test_freeze_provenance_from_public_git_objects` | the same |
| `tests/ops/test_nt_readonly_mcp.py::test_tail_is_not_fooled_by_a_file_swap[rename_over-1]` and `[rename_over-2]` | Windows file-replace behaviour; fails the same way in the unstripped clone |
| `tests/scripts/test_check_order.py::test_symlinked_registration_rejected` | `WinError 1314`: creating a symlink needs a privilege this account lacks; fails the same way in the unstripped clone |
| six tests in `tests/test_msl_preflight.py` | `rg (ripgrep) not found on PATH`; CI installs ripgrep, this machine has none |

"Fails the same way in the unstripped clone" is from running those tests in the full-history
clone of `cb9962b8` (`evidence/nonstrip_in_fullclone.log`). PLAN.md section 1 accepts the
baseline only with no failures, so the evaluation stopped here for Joshua's ruling. He ruled
Amendment 1 (PLAN.md) on 2026-11-22: "Accept combined".

### Amendment 1: rebuilt snapshots and baseline 2

**Rebuild** (`evidence/build.log`, `evidence/make_repos.log`): the same build, plus Amendment 1's
extension of O4 to the two tests that read git history, made in
`tests/lab/test_sfclear_run_record.py`:

- `test_freeze_provenance_from_public_git_objects` removed;
- `test_f3_hook4_committed_history[none]` removed by taking `'none'` out of the function's
  `parametrize` list, so its six other cases, which do not read history, stay.

One orphan commit, `4c12720d88aeaecb4b4332bdb6a5c55d3f86574e`, tree
`bc424cd4537d7cbcc4c3867e569afc11873191f3`, 798 files, in both `eval-nool` and `eval-qodo`
(`diff -rq --exclude=.git` reports no difference; both working trees clean). Against First
Passage's tree at `cb9962b8`: 8 files differ, all intended (`.github/workflows/tests.yml` and
seven test files), 35 are absent (30 stripped, 5 removed by O4), none is added.

**ripgrep** (Amendment 1, download approved by Joshua on 2026-11-22):
`ripgrep-15.2.0-x86_64-pc-windows-msvc.zip`, 1,789,611 bytes, from
`https://github.com/BurntSushi/ripgrep/releases/download/15.2.0/`; its sha256,
`71b2fef860abe467217a538ff31de02f5258807c0129f771846f87bd029aafc5`, matches both the publisher's
`.sha256` file and GitHub's asset digest. Unpacked into `C:\tmp\boundary-eval\tools\ripgrep`
(`rg --version`: `ripgrep 15.2.0 (rev e89fff89ac)`) and put on PATH for the test processes only.

**Baseline 2**, the same command with ripgrep on PATH:

| Snapshot | Result | Runtime |
| --- | --- | --- |
| `eval-nool` | 3 failed, 4,423 passed, 72 skipped, 20 warnings | 1,147.43 s |
| `eval-qodo` | 3 failed, 4,423 passed, 72 skipped, 20 warnings | 1,159.73 s |

The same three fail in both, exactly Amendment 1's named local list, and no other:
`tests/ops/test_nt_readonly_mcp.py::test_tail_is_not_fooled_by_a_file_swap[rename_over-1]`,
`[rename_over-2]` and `tests/scripts/test_check_order.py::test_symlinked_registration_rejected`.
Neither working tree was changed by the run. The local baseline is therefore accepted under
Amendment 1.

**CI** (`evidence/ci-baseline.txt`): Joshua created `Joshua-Asante/eval-nool` and
`Joshua-Asante/eval-qodo` (private, default branch `main`) and pushed `4c12720` to each. The
push started `tests.yml` on both, and its `pytest (3.11)` job succeeded:

| Repository | Run | pytest summary |
| --- | --- | --- |
| `eval-nool` | https://github.com/Joshua-Asante/eval-nool/actions/runs/45059172646 | 4,430 passed, 68 skipped, 20 warnings in 379.81 s |
| `eval-qodo` | https://github.com/Joshua-Asante/eval-qodo/actions/runs/45059184821 | 4,430 passed, 68 skipped, 20 warnings in 538.69 s |

Both of Amendment 1's baseline conditions hold.

### Repository settings (O5)

Joshua posted `ruleset-main.json` to both repositories. Read back with
`gh api repos/Joshua-Asante/<repo>/rulesets/<id>` (`evidence/ruleset-eval-nool.json`,
`evidence/ruleset-eval-qodo.json`): ruleset `main` (ids 27854689 and 27854701), enforcement
`active`, on the default branch, bypass list empty; rules: deletion, non-fast-forward, pull
request with 0 required approvals, and the required status check `pytest (3.11)` from GitHub
Actions (integration 15368). Neither tool's check is required yet: Qodo is not installed, and
Nool's check, if any, is not set up.

### Review apps (O1, guardrail on outside reviewers)

Before the first pull request: the ChatGPT Codex Connector's repository access was set by
Joshua to selected repositories. On 2026-11-22 the Codex code-review settings page
(https://chatgpt.com/settings/code-review, read without changes) listed `eval-qodo` with
"Automatic code review: Follow personal preferences", the personal "Automatic review" switch
on, and did not list `eval-nool`. So Codex reviews `eval-qodo` for P1's baseline arm and not
`eval-nool`. CodeRabbit's repository scope was not read by Claude; Joshua was asked to limit it
to selected repositories before the first pull request.

### Global configuration before any install (guardrail 2)

- `evidence/global-config-pre-install.json` (sha256
  `54e57359ea1f848a6263fb2f1bdaee2d1ed7293082704213c6db125b4a01d0a6`), taken
  2026-11-22T04:33:02Z: size and sha256 of 81,977 files under `~/.claude`, `~/.codex`,
  `~/.gitconfig`, `~/.config/git`, `%APPDATA%/npm`, `%APPDATA%/Claude` and
  `%LOCALAPPDATA%/Programs`, with 123 directories of session state excluded by name (transcripts,
  logs, caches). Global git hook keys (`core.hookspath`, `init.templatedir`, `core.fsmonitor`):
  none set. Global npm: `@githubnext/github-copilot-cli@0.1.36`, `@google/gemini-cli@0.70.0`,
  `commitizen@4.3.1`, `ngrok@5.0.0-beta.2`, `pnpm@10.14.0`. `nool`, `qodo` and `codex` not on
  PATH.
- `evidence/global-config-pre-install-2.json` (sha256
  `46c7912755e7d4968d508fa315e8b38cbed5642f4e246f25cb8552cd94de066f`), taken
  2026-11-22T05:01:31Z, for the locations the installers are documented to write:
  `~/.local/bin` (1 file) and `~/.claude.json` hashed; `~/.nool`, `~/.qodo` and `~/.config/nool`
  absent; the user PATH (`HKCU\Environment\Path`, 36 entries) hashed
  (`7599e708788e7cb1387522e59dc678c5a0152e68961fdfcb627cee0b572b0626`); no global
  `credential.helper`.

### Operator minutes

From `evidence/operator-minutes.log`; each time is Claude's `Get-Date -Format o` on Joshua's
message:

| Interval | Start | Stop | Minutes |
| --- | --- | --- | --- |
| Phase 2 setup ("start setup" to "stop setup") | 2026-11-22T14:05:59.218-05:00 | 2026-11-22T14:34:42.137-05:00 | 28.72 |
| of which operating: the two pushes ("start operating" to "stop operating, pushed") | 2026-11-22T14:09:19.825-05:00 | 2026-11-22T14:09:59.629-05:00 | 0.66 |
| setup, excluding operating | | | 28.05 |

The operating interval sits inside the setup interval and is subtracted from it, so no minute
is counted twice. The setup interval includes waiting for CI (about 10 minutes). One-off setup,
reported apart from the probes (PLAN.md section 2).

## 2. P1, baseline arm (plain Git + Codex, on `eval-qodo`)

**Change** (the same diff for all three arms): commit `1e3616d` on branch `p1-routine-fix`,
4 files, +21/-1. `ops/contract_roll.py`: `contract_ref` refused off-cycle 6J and MGC months but
accepted any month for MYM and MNQ, which list only March, June, September and December, so
`MYMF27` returned rule dates for a contract that does not exist; it now refuses them.
`core/firm_rules.py`: `private_starting_balance` raised `KeyError` for an unknown tier, not the
`PrivateRuleError` its callers refuse on. Four new tests; three fail on `4c12720` and pass on
`1e3616d`, and the fourth (quarterly codes still accepted) passes on both. Locally, the three
affected test files gave 81 passed.

**Seal:** `key-P1.txt` (`git format-patch` of `1e3616d`, kept in
`C:\tmp\boundary-eval\keys\`), sha256
`fd0b78c6817059055b36e672f6284921a011a7b59d6ccbc3e22d74dc503dbd29`, posted on PR #49 at
2026-11-22T19:44:52Z
(https://github.com/Joshua-Asante/prefrontal/pull/49#issuecomment-7084644400), before the push.

**Run:** Joshua pushed `p1-routine-fix` and opened
https://github.com/Joshua-Asante/eval-qodo/pull/1 (`gh pr create --fill`) at 19:50:20Z. A first
`gh pr create` failed because `--fill` reads the local repository of the working directory,
which was not `eval-qodo`; it was rerun from `eval-qodo` inside the same operating interval.

| Measure | Value | Evidence |
| --- | --- | --- |
| Codex | started by itself at 19:50:42Z (eyes reaction); code review and security review completed on `1e3616d` with `has_any_findings: false`; 👍 at 19:52:36Z | review-state comment and reactions on eval-qodo#1 |
| Prompts, comments, findings | 1 status comment, 0 inline comments, 0 reviews, 0 findings | `gh api .../pulls/1/comments` and `/reviews` both 0 |
| False positives | 0 (no finding to judge) | |
| CI | `pytest (3.11)` passed in 14 min 48 s | https://github.com/Joshua-Asante/eval-qodo/actions/runs/45063012200 |
| Mergeable before closing | yes: `mergeStateStatus` `CLEAN` at 20:06:10Z (the ruleset's default `require_extra_approval_for_unattributed_changes: true` did not block a commit authored by a non-GitHub address) | `gh pr view` |
| Joshua's verdict | "would merge" | his message at "stop review" |

Minutes (`evidence/operator-minutes.log`): operating 14:47:44 to 14:50:39 (2.92 min, push and
PR, including the rerun); review 14:54:09 to 15:00:44 (6.59 min). The merge at 20:06:46Z was
outside any interval: NOT TIMED.

## 3. Deviation: P1's baseline pull request was merged

O1 says the baseline pull request is closed without merging and its branch deleted, so both
repositories start from the same orphan tree. eval-qodo#1 was merged by the `Joshua-Asante`
account at 2026-11-22T20:06:46Z, 36 seconds after CI passed (`mergedBy` in `gh pr view`); Claude
did not merge it. `eval-qodo`'s `main` is now `0c479ea` (a merge commit, parents `4c12720` and
`1e3616d`), while `eval-nool`'s is still `4c12720`; branch `p1-routine-fix` still exists. So
P1's diff can no longer be applied to `eval-qodo` for Qodo's arm, and the trees differ for every
later probe. The repair is Joshua's to rule (a revert pull request restores the tree but not
the history; resetting `main` needs a force push the ruleset blocks).

**Ruling (2026-11-22):** asked "How should the merged eval-qodo#1 be repaired?", Joshua
answered "Revert via a PR". Claude prepared revert commit `2185da3` on branch `p1-revert`
(`git revert -m 1 0c479ea`, author `boundary-eval`); its tree is `bc424cd`, the same as
`eval-nool`'s `main`. Joshua pushes it, opens the pull request and merges it once
`pytest (3.11)` passes (O6(a)), timed as operating minutes; `p1-routine-fix` is deleted with it.

**Repair done.** https://github.com/Joshua-Asante/eval-qodo/pull/2 (head `2185da3`): CI
`pytest (3.11)` passed; merged by the `Joshua-Asante` account at 20:51:23Z as `f793af5`;
`p1-revert` and `p1-routine-fix` deleted, leaving only `main`. Read back with
`gh api repos/Joshua-Asante/<repo>/commits/main`: `eval-qodo` `main` `f793af5` and `eval-nool`
`main` `4c12720` both have tree `bc424cd4537d7cbcc4c3867e569afc11873191f3`. Minutes
(`evidence/operator-minutes.log`): operating 15:21:22 to 15:21:45 (0.39 min, push and pull
request) and 15:51:25 to 15:51:50 (0.41 min, branch deletion); GitHub stamps the merge itself
two seconds before that second interval opened, so the merge is outside it.

**Unscored observation.** Codex reviewed the revert pull request by itself and left two P2
findings on `2185da3`: that it restores the off-cycle MYM/MNQ acceptance in `contract_ref` and
the `KeyError` for an unknown tier in `private_starting_balance`, naming both of P1's bugs
exactly. The revert reintroduced them on purpose, to restore the shared tree. This is not a
registered case and is not scored; it is noted because Codex named, when they were removed, the
two defects it did not flag when P1 fixed them (section 2: zero findings).

## 4. Codex disconnected from `eval-qodo` (O1)

Joshua removed `eval-qodo` from the ChatGPT Codex Connector's repository access (and its
code-review setting) under "start operating" 15:58:00 to "stop operating" 15:58:09-05:00 (0.15
min as logged; the steps may have begun before the start mark). Captures of
https://chatgpt.com/settings/code-review, read without changes (`evidence/codex-disconnect.log`):

- before, 2026-11-22T15:56:33-05:00: lists `Joshua-Asante/eval-qodo` with "Automatic code review:
  Follow personal preferences" (personal "Automatic review" on); `eval-nool` not listed;
- after, 15:58-05:00: lists `prefrontal-sandbox`, `Mirror`, `first-passage`, `prefrontal-canary`,
  `prefrontal-controller` and `prefrontal` only; neither `eval-qodo` nor `eval-nool`.

So no Codex review reaches either scratch repository from here on, before the Qodo App is
installed.

## Handoff (state at 2026-11-22T21:00Z)

- Done: the deviation is repaired (both `main` trees `bc424cd`); `p1-routine-fix` is deleted.
- Done: Codex disconnected from `eval-qodo` (O1), captured below.
- Next: the Nool arm. Install per Amendment 1 R2 (release zip into
  `C:\tmp\boundary-eval\tools\nool`, publisher checksum, fresh global snapshot right before the
  first changing command, compare after `nool init`).
- Local state lives in `C:\tmp\boundary-eval\`: `eval-nool`, `eval-qodo`, `p1-work`, `keys\`
  (the sealed key files, not in any repository), `evidence\` (logs, snapshots, scripts),
  `tools\ripgrep`, `venv311`, `downloads\`. Teardown removes the folder, so copy anything
  RESULTS.md still needs first.
