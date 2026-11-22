# Proposal: checks for Windows-only failures (for review, not to merge)

**Status:** a review vehicle. Joshua asked for Codex's view before he rules (2026-11-22, "get codex's view"). This file exists so Codex can review the proposal as a diff; the PR that adds it is closed unmerged after his ruling, and any part he accepts lands in its own PR. Written by Claude (local session, Opus 5.5).

**Reviewer's task.** Each decision below states claims. A claim that is wrong, unsupported or missing a consequence is a finding. For each decision, say agree, disagree or amend, and what you checked.

## Why

A review of past Prefrontal sessions on 2026-11-22 found Windows-only failures recurring, with no reviewer catching them. CI runs on `ubuntu-24.04` only (`.github/workflows/tests.yml`), and Codex reviews in its own environment. Cases:

- CRLF bytes from `git archive` under the machine's global `core.autocrlf=true` (2026-11-18, again 2026-11-22).
- Windows paths in Python strings turning `\t`, `\b`, `\r` into control bytes (2026-11-21, again 2026-11-22). One reached `main` in `experiments/boundary-eval/RESULTS.md` through PR #48 past a clean Codex review.
- Two `tests/packaging_perf` tests calling a bare `bash`, which on Windows resolves to WSL's bash (fixed in PR #34).
- A checker test fixture naming a file with `"` and a tab, which Windows refuses (fixed in PR #36), and `os.chmod` setting no executable bit.

Claude first proposed a control-character test bundled with a Stop hook. Gemini, consulted by Joshua, proposed another order. The decisions below combine both; where they disagree, both positions are given.

## D1. Ship the control-character test alone, now

PR #50 adds `tests/test_text_hygiene.py` and repairs `RESULTS.md` line 274.

Claims:
- The test is not under any A path rule in `.github/security-review.toml`: A2 covers only `tests/scripts/**` and `tests/test_agent_guards_acceptance.py`. Gemini had called it an A2 guard test.
- Rule B8 fires (`subprocess`).
- PR #50 merges cleanly with open PR #49, because both repair line 274 to the same bytes: `git merge-tree --write-tree` on PR #50's head `e7c78f1` and #49's branch exits 0. Gemini had expected a conflict.
- Codex's code and security reviews of `e7c78f1` were clean and `tests / pytest` passed.

## D2. A Windows CI job next, outside the required checks at first

Add a `pytest-windows` job on `windows-latest` to `tests.yml`, beside the Ubuntu job. Do not add it to the `main` ruleset's required checks at first. Fix the Windows-only failures on `main` in follow-up PRs. Then Joshua adds the job as a required check. This PR is under A3, so it is Joshua's to merge.

Positions:
- Gemini: mark the job `continue-on-error: true` until it is green.
- Claude: do not. Job-level `continue-on-error` lets a failing job leave the workflow run reporting success, which reads as a pass, and `AGENTS.md` blocks fixes that hide failures. A job left out of the required checks shows red without blocking merges.

Claims to check:
- The reading of job-level `continue-on-error` above.
- GitHub's `windows-latest` runner puts Git for Windows' bash on `PATH` rather than WSL's, so the bare-`bash` trap would not reproduce in CI.
- Cost (corrected after Codex's review of `9ee4148`; checked against GitHub's runner pricing and Actions billing pages on 2026-11-22): GitHub Pro includes $18 of Actions compute a month, expressed as money, not minutes. A standard 2-core runner costs $0.010 a minute on Windows and $0.006 on Linux, so equal runtime costs about 1.67 times as much on Windows. $18 covers about 1,800 Windows minutes or 3,000 Linux minutes, shared across all jobs.
- `main` has Windows-only failures today, so the job starts red. Other local sessions saw this on 2026-11-22: tests in `tests/test_security_review_workflow.py` failing on Windows with "environment variable is longer than 32767 characters", reproduced on a clean `main` at `3692a72`. This session did not rerun them.

## D3. `.gitattributes` with `* text=auto eol=lf`, in the D2 PR

Positions:
- Gemini: high leverage, no false positives.
- Claude: cheap, but it would not have prevented the incidents seen. `git ls-files --eol` shows every tracked text file stored LF (no `i/crlf` or `i/mixed`). The CRLF incidents came from a `git archive` of another repository and from scratch files written with `Path.write_text`. It would help Windows checkouts of files whose bytes are hashed: the assessor pack's `MANIFEST.sha256` (`experiments/min-experiment/pack/`) failed on a Windows export for this reason on 2026-11-16.

Claims to check:
- No tracked file needs CRLF (no `.bat`, `.cmd` or `.ps1` that would want `eol=crlf`).
- No test or harness compares working-tree bytes in a way that `eol=lf` would break.

## D4. Hold the Stop hook

The hook would read Claude's final message and flag commands given to Joshua in bash syntax.

Positions:
- Gemini: brittle regex, false positives on quoted diffs, YAML and explanations of Linux behaviour; an extra rewrite turn per false positive; covers only Claude.
- Claude: agrees to hold it, but notes that a hook matching only `bash`/`sh`-tagged fences would not fire on `diff` or `yaml` blocks. The desktop app already instructs Claude to write PowerShell commands, so the hook would duplicate an instruction. If it returns, warn-only.

Open question for Joshua, not for review: should commands given to him default to PowerShell, or to Git Bash?

## Combined proposal

1. Merge PR #50 (D1).
2. Open the Windows CI PR with `.gitattributes` (D2, D3), with the job outside the required checks and without `continue-on-error`.
3. Hold the Stop hook (D4).
