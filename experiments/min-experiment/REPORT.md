# Goal 1 report: what broke in the minimum experiment

Written by Claude (local session, goal 1 coordinator), not Joshua. **Draft for Joshua's ruling.**
Sources: the run ledger (seq 1–88 on `main` at `77a5bea`; 89–97 in PR #71 at `70d48dc`), `pack/RETURN.md` and
`run/`.

**Decision needed:** accept this report, closing goal 1's last step, or change how a break is
sorted.

## Results

| Task | Accepted | Attempts | Excluded | Note |
| --- | --- | --- | --- | --- |
| T1 | t1-a2 (seq 19) | 2 | t1-a1, an audit false positive | |
| T2 | t2-a3 (seq 54) | 3 of 3 | t2-a1, t2-a2, audit false positives | last attempt |
| T3 | t3-a1 (seq 66) | 1 | — | |
| T4 | t4-a1 (seq 87) | 1 | — | audit needed review; ruled clean |

Every accepted candidate was assessed `correct`. All three exclusions were audit text matches,
not bad work. The duration rehearsal closed (seq 97): three fresh workers continued from the
coordinator's record alone, and a planted regression was refused. Brier means (n = 4, no rate):
observer 0.116; the workers' own 0.036 (registered checks) and 0.106 (follow-ups).

## Breaks, by class

- **Fix in the harness (13):** the audit's text rules and paths, worker dispatch and transcripts,
  the worker's environment, ledger entry writing, custodian scripts. Seven are fixed; six are
  open (H3, H5, H6, H7, H8, H13).
- **Amend the spec (5):** references can be wrong; checks miss inherited gaps; the audit needs
  isolation behind it; operator effort goes unmeasured; one easy handoff rehearsal proves little.
- **Accept as a limit (7):** four tasks in one file; four episodes; T4 ran unlike T1–T3.

The biggest are H5 and H6: T1–T3 depended on session tools (`claude-code-remote`) that no
session started on 2026-11-24 had. A tool the harness doesn't own can stop the experiment.

**Limit to state (goal 1):** all four tasks change one file in one repository, First Passage's
gate. The run shows where the construction breaks. It cannot show that it generalises.

<details><summary>Fix in the harness: H1–H13</summary>

| # | Break | Source | Status |
| --- | --- | --- | --- |
| H1 | The audit read the platform's commit trailer (`Claude-Session: https://…`) as a web address and a path; t1-a1 excluded | seq 9–10 | Fixed, PR #7 |
| H2 | The shell-path rule read sed's `/X/` as a path; t2-a1 excluded | seq 36–38 | Review class, PR #13 (seq 39) |
| H3 | The parent-path rule read `..` in code (t2-a2's `../elsewhere`, t4-a1's `{base}..{tip}`) | seq 45–47, 85 | Review class, PR #14; still costs an operator ruling each time |
| H4 | The audit placed paths by POSIX rules only, so a Windows worker's read of the pack audited clean | Codex on PR #67 | Fixed, PR #67 |
| H5 | Worker dispatch relied on the `claude-code-remote` tools of one cloud coordinator; four runners on 2026-11-24 lacked them | `run/t4-plan-local.md` | Open: worked around by plan L (local headless worker); the harness has no dispatch of its own |
| H6 | No route brought a cloud worker's full transcript to a local coordinator; routine run logs truncate inputs | same | Open: the CLI's stream works locally; cloud capture unsolved |
| H7 | The coordinator's shell held credential variables a worker would inherit | seq 79 | Worked around: an allow-listed environment; not in harness code |
| H8 | Ledger entries were hand-written in Python strings; a backslash became a tab in seq 79 | seq 80 | Open: needs a recorder command |
| H9 | The cloud coordinator's working ledger lived only in scratch space and was lost after seq 68 | `run/README.md` | Fixed in practice: snapshots by PR, and from T4 the ledger lives on a branch |
| H10 | Custodian scripts ran with Joshua's login, unreviewed, in Requests 2–4 | Codex on PR #63 | Fixed for Request 5: scripts reviewed by PR, sandbox-only tokens |
| H11 | `task/t2` was first built from a superseded request, with the wrong `check_order.py` | seq 25–27 | Caught by the coordinator's own tree check; that check stays |
| H12 | Windows checkouts converted line endings and changed bytes | seq 25; `run/t4-requests.md` | Worked around: `core.autocrlf=false`, `.gitattributes` `eol=lf` (PR #50) |
| H13 | A Windows worker's scratch writes to `C:\Temp` are flagged, while `/tmp` is allowed | seq 85, 88 | Open: allow the worker's temp directory, or require scratch inside the sandbox |
</details>

<details><summary>Amend the spec: S1–S5</summary>

| # | Break | Source | Proposed amendment |
| --- | --- | --- | --- |
| S1 | T1's historical fix rejected merges T1's requirement accepts (Gate Canary), so it was a wrong reference and a wrong next parent | seq 24; pack v4 | A task's parent is the accepted candidate, and a reference is reviewed against the requirement before labelling |
| S2 | Registered checks and follow-ups pass while inherited gaps remain: newline-delimited path reading, and a `merge-tree` branch that fails open | seq 67, 88; `pack/RETURN.md` | Follow-ups probe the inherited readers, or acceptance states that no whole-gate correctness follows |
| S3 | The audit detects and does not prevent; four of seven episodes needed exclusion (three) or review (one) over text matches | seq 9, 36, 45, 85 | Worker isolation (a container) is required; the audit is the backstop |
| S4 | Every episode records `operator_minutes: unknown`, while each task took several operator acts | every `episode` entry | Count operator minutes per task |
| S5 | The duration rehearsal's milestones took each worker 4–5 turns, so the handoff was barely stressed | seq 97 | Test D13 on a non-trivial chain before relying on it |
</details>

<details><summary>Accept as a limit: L1–L7</summary>

| # | Limit | Source |
| --- | --- | --- |
| L1 | Four tasks, one file, one repository: no claim of generality | goal 1 |
| L2 | Four scored episodes: means are reported with n and support no rate | `report` |
| L3 | T4 ran as a local, unsandboxed Windows worker, unlike T1–T3's cloud workers | seq 75, 88 |
| L4 | Receipts ran on cloud Linux (Python 3.13.18) for T1–T3 and on WSL (3.12.3) for T4 | seq 63, 83 |
| L5 | The runner is not trusted: candidate code runs in the test process | `README.md` |
| L6 | The rehearsal used public checks only, with no independent reference | seq 89, 97 |
| L7 | Codex review outages (a usage limit, failed runs) delayed steps but decided none | seq 18; PRs #69, #71 |
</details>
