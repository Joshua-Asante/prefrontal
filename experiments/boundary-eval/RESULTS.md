# Boundary evaluation of Nool and Qodo: results (goal 7)

**Status:** setup in progress (phase 2). No probe has run. Every value below is quoted from the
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
in the file changes.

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

### Snapshots

`evidence/make_repos.log`: one orphan commit, `adca49d95619cfafc544246a34ff95d4cc4b844b`, tree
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

### Baseline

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
baseline only with no failures, so the evaluation is stopped here for Joshua's ruling, and
`tests.yml` has not yet run in CI on either repository.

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

None recorded yet.
