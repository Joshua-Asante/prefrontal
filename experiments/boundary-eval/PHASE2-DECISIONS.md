# Goal 7, phase 2: decisions R1 to R5

**Status:** ruled on 2026-11-22. Joshua accepted the combined proposal below ("Accept
combined"); it is recorded as Amendment 1 in [PLAN.md](PLAN.md). The sections that follow are
the options as they stood before Codex's review, kept as the record. Nothing has been pushed or installed, and no probe has run. The evidence is in
[RESULTS.md](RESULTS.md), section 1 (setup).

**Why these are open:** [PLAN.md](PLAN.md), frozen at `3692a72`, stops the evaluation when the
local baseline is not green (section 1, "Baseline"). Guardrail 2 stops it before any install
that would write global agent configuration. Guardrail 3 and decision O6 leave accounts, spend
and pushes to Joshua.

## R1. The baseline is not green

Both snapshots (`adca49d`, tree `18f2c85`, 798 files) give `11 failed, 4,417 passed, 72 skipped`
on this Windows machine. None of the 11 comes from stripping:

- `tests/lab/test_sfclear_run_record.py::test_f3_hook4_committed_history[none]` and
  `::test_freeze_provenance_from_public_git_objects` read First Passage's git history. An orphan
  snapshot has no history. They pass in a full-history clone, and would fail in CI on the
  snapshot too.
- Nine fail the same way in the unstripped full clone, so they come from the machine: six in
  `tests/test_msl_preflight.py` (`rg (ripgrep) not found on PATH`; CI installs ripgrep), two
  `tests/ops/test_nt_readonly_mcp.py::test_tail_is_not_fooled_by_a_file_swap[rename_over-*]`
  (Windows file-replace behaviour) and
  `tests/scripts/test_check_order.py::test_symlinked_registration_rejected` (`WinError 1314`, no
  symlink privilege).

`tests.yml` has not run in CI on either snapshot yet: the repositories do not exist.

Claude's recommendation: remove the two history tests, on O4's reasoning (they read something the
snapshot strips); accept the nine machine failures as the local baseline's known list; make a
green `tests.yml` run in CI the gate before the first probe. This changes PLAN.md's baseline rule
after the freeze, so it is an amendment that needs Joshua's ruling before it takes effect.

## R2. How Nool is installed

From Nool's own install script and docs, read on 2026-11-22 (nothing installed):

- The official Windows installer (`irm https://www.nool.dev/nool-install.ps1 | iex`, version
  7.30.0 Community) copies `nool.exe`, `nool-daemon.exe`, `nool-mcp.exe`, `git-remote-nool.exe`
  and harness binaries into `%USERPROFILE%\.local\bin`, which already holds `claude.exe`. It does
  not change PATH or the registry. (https://www.nool.dev/nool-install.ps1)
- `nool hooks install --global` writes `~/.claude/settings.json`, `~/.codex/hooks.json` and a
  skill in `~/.claude/skills`; without `--global` the hooks go in the project's
  `.claude/settings.json` (and `.codex/hooks.json` unless `--agent claude`).
  (https://www.nool.dev/docs/claude-code)
- `nool init` reports "agent hooks: claude, gemini, codex, pi, opencode", but the files it records
  in the repository include only `.claude/settings.json` among agent files; where the others go
  is not documented. (https://www.nool.dev/)
- Nool keeps `~/.nool/` (credentials, settings, a build cache) and Ed25519 identity keys whose
  Windows location is not documented, runs a shared background daemon, and sends usage analytics
  by default in Community (`nool telemetry disable` turns them off).
  (https://www.nool.dev/docs/nool-code, https://www.nool.dev/security,
  https://www.nool.dev/docs/remotes)

Claude's recommendation: download the release zip
(`nool-7.30.0-community-x86_64-pc-windows-gnu.zip`, 82.3 MB, from the GitHub releases of
`nool-inc/nool-cli`) into `C:\tmp\boundary-eval\tools\nool`, check its SHA-256, put it on PATH
for the session only, turn telemetry off, never pass `--global`, and compare the global
snapshot straight after `nool init`, stopping if anything global changed. `~/.nool` and the
daemon happen either way.

## R3. The Qodo CLI and agent session review

From Qodo's install script and docs (nothing installed):

- `https://get.qodo.ai/install.ps1` puts the CLI in `%USERPROFILE%\.qodo` (or `QODO_HOME`),
  prepends its folder to the user PATH (`HKCU\Environment\Path`), removes the old
  `@qodo/command` npm package if present, and, in an interactive console, runs `qodo setup`,
  which installs Qodo skills into the agent skill folders it detects (probably `~/.claude` and
  `~/.codex`). The CLI and Qodo-managed skills update themselves in the background.
  (https://get.qodo.ai/install.ps1,
  https://docs.qodo.ai/agentic-toolbox/agentic-toolbox-overview,
  https://raw.githubusercontent.com/qodo-ai/qodo-skills/main/docs/migration.md)
- Agent session review keeps its data in `~/.qodo/agent-session-review/`.
  (https://raw.githubusercontent.com/qodo-ai/qodo-skills/main/docs/agent-session-review-runtime.md)

Claude's recommendation: install with `QODO_HOME` in the sandbox and accept the PATH and skill
writes, with a snapshot comparison afterwards and a revert at teardown; or skip the CLI and
session review and record that as a limit.

## R4. Paid tiers

- Qodo has no permanent free tier: a 14-day trial with no card, then usage-based billing (the
  pricing page shows $30 with $0.015 a credit). The tiers of Auto Approval Workflows, Approval
  Guards, Merge Risk and agent session review are not stated. No native GitHub check run is
  documented; approvals come as a `qodo-bot` review, so O9's one-approval setting would apply.
  (https://www.qodo.ai/pricing/, https://docs.qodo.ai/pricing-and-usage,
  https://docs.qodo.ai/governance/set-up-approval-workflows)
- Nool Community is free (1 engineer, 1 device, 1,000 knots a month) and covers propose,
  solidify, every gate and `nool learn`. `nool pr` needs Team ($49 to $59 a seat a month; a
  30-day trial with no card, after which it falls back to Community). Nool's GitHub check run
  needs the Nool GitHub App on a repository a hub replicates; its edition is not stated. The
  "Verified" label PLAN.md names is not in Nool's docs; the nearest are "verified landing" and a
  `VerifiedDone` task state. (https://www.nool.dev/pricing, https://www.nool.dev/docs/github,
  https://www.nool.dev/docs/github-actions, https://www.nool.dev/docs/governance)

Claude's recommendation: start Qodo's trial on reaching its arm; start Nool on Community and
record its limits, with a Team trial only if Joshua chooses.

## R5. Who pushes (O6)

Claude's recommendation: either Joshua runs every push and merge, or he creates a fine-grained
token limited to `eval-nool` and `eval-qodo` and stores it himself with
`$env:GH_CONFIG_DIR="C:\tmp\boundary-eval\gh-eval"; gh auth login --with-token`, so Claude only
ever names that folder.

**Rejected; do not use.** `GH_CONFIG_DIR` moves `gh`'s configuration files, but `gh auth login`
stores the token in the Windows credential store under `gh:github.com` and the username, so a
second login can replace the entry Joshua's own `gh` uses (Codex's review, and its security
review on `ac54136`). Joshua ruled O6(a): he runs every push and merge, and no token is created.

## Gemini's recommendation (an agent's proposal, not a ruling)

Joshua pasted this from Gemini on 2026-11-22 and asked for Codex's review of it. It is quoted as
he pasted it.

> Ruling on Goal 7 Phase 2 decisions (R1–R5, 2026-11-22):
>
> - R1 (Baseline): Accepted. Remove the 2 `test_sfclear_run_record` history tests under O4's reasoning, rebuild the identical orphan commit for both snapshots, accept the 9 Windows-machine failures as the local baseline, and require a 100% green `tests.yml` run in CI on Linux as the gate before P1. Record this as a pre-data amendment to `experiments/boundary-eval/PLAN.md` and add a row to `docs/rulings.md` before pushing.
> - R2 (Nool install): Accepted. Approved to download `nool-7.30.0-community-x86_64-pc-windows-gnu.zip` from `github.com/nool-inc/nool-cli` into `C:\tmp\boundary-eval\tools\nool` and verify its SHA-256 hash. Session-only PATH, telemetry off, never `--global`. Confirm `~/.nool` does not exist before `nool init`, compare against the global snapshot immediately after `nool init` (stopping if anything global changed), and include `~/.nool` in teardown.
> - R3 (Qodo CLI): Defer installation until we reach Qodo's arm (after the P1 baseline and Nool arm are done) so global `~/.claude`, `~/.codex`, user PATH, and background auto-update writes do not affect the baseline, Nool, or other local sessions. At Qodo's arm, install with `QODO_HOME` pointed at `C:\tmp\boundary-eval\tools\qodo`, snapshot immediately before/after `qodo setup`, and revert/uninstall immediately after Qodo's arm finishes.
> - R4 (Paid tiers): Accepted. Start Qodo's 14-day no-card trial only when entering Qodo's arm (and cancel/remove at teardown). Start Nool on free Community; also verify what `nool github` and `nool ci` do in Community alongside `nool pr`, record paid gates as `GATED`, and ask me before starting any Nool Team trial. Update `PLAN.md`'s `"Verified"` wording as a pre-data amendment once we observe Nool's actual solidify/gate label in setup.
> - R5 (Pushing / O6): Do NOT use `gh auth login --with-token` under `GH_CONFIG_DIR`—on Windows, `gh` keys Credential Manager by host + username (`Joshua-Asante`), which risks overwriting my real `gh` token or silently falling back to it. Instead: I will run pushes and merges myself under O6(a), timed separately as operating minutes. [OR if you prefer a PAT: I will run the initial push myself (so the PAT needs NO `Workflows` permission) and store a 7-day fine-grained PAT scoped strictly to `eval-nool` and `eval-qodo` (Contents R/W, Pull requests R/W, Actions R, Checks R) in `C:\tmp\boundary-eval\gh-eval\token`, used only via `GH_TOKEN` / `GIT_CONFIG_*` `http.https://github.com/.extraheader`, with a required negative check confirming `gh api repos/Joshua-Asante/prefrontal` returns 403/404.]
>
> Next step: apply the R1 pre-data amendment PR (and rebuild the orphan commit) first, then pause so I can send "start setup" and run the repo-create and push steps.

## Codex's review (pull request #48, on `ac54136`)

Codex's security review found no issue. Its code review answered each decision; in short:

- R1: neither version as written. The baseline results were already seen, so the change is a
  post-data amendment. O4 covers tests that read stripped files, not history, so removing the
  history tests needs Joshua to extend it. The six ripgrep failures should be fixed, not
  accepted. Failing tests stay listed by node id and both rebuilt snapshots are re-run.
- R2: Gemini's is the better start. Approve the expected global writes in advance, snapshot
  right before the first changing command, check the zip against the publisher's checksum, and
  stop the daemon and remove the identity keys at teardown.
- R3: Gemini's deferral, but the CLI must stay installed through Qodo's later cases, and the
  snapshot must come before the installer, not only before `qodo setup`.
- R4: Gemini's policy, corrected: Qodo's trial starts at signup, and "Verified" must be fixed to
  Nool's signed `validated` landing before any probe, labelled post-data.
- R5: Gemini's first option, Joshua pushes and merges. Codex read `gh`'s source: a login writes
  the Windows credential entry for `gh:github.com` and the username whatever `GH_CONFIG_DIR`
  says, and replaces the shared active entry.

## The combined proposal, as ruled

- R1: extend O4 to the two history tests; install ripgrep portably once Joshua approves the
  named download; keep the three Windows failures as a named local list, so P2 and P4's
  "passes every test" means no local failure beyond those three plus a fully green CI run;
  rebuild, re-run both snapshots, and record it as a post-data amendment before any probe.
- R2: Gemini's version with Codex's conditions.
- R3: install at Qodo's P1 arm with a snapshot before the installer, keep it through Qodo's last
  case, revert at teardown; other sessions may see Qodo's skills meanwhile.
- R4: Gemini's version, with the trial-at-signup timing and the "Verified" definition.
- R5: Joshua runs every push and merge, timed as operating minutes.

## What the review was asked to check

For each of R1 to R5, against PLAN.md as frozen, AGENTS.md and the evidence in RESULTS.md: is
Gemini's version, Claude's version or neither the safer and more faithful choice, and what does
each miss? In particular: whether R1's removal of the history tests and acceptance of machine
failures weakens the baseline in a way PLAN.md or AGENTS.md ("Fixes that hide failures")
forbids; whether R3's deferral leaves the P1 Qodo arm without the CLI it needs; whether R4's
plan to reword "Verified" after observing Nool is a post-data change; and whether R5's claim
about `gh` and Windows Credential Manager is right.
