# Judgment wording and ordinary handoffs

> **For agentic workers:** Use superpowers:executing-plans. The coordinator retains combined acceptance.

**Goal:** Repair two misleading claims and determine whether realistic handoffs expose unfinished work worth investigating.

**Architecture:** Keep the existing advisory decisions and evidence. Exercise ordinary agents on separate local work samples without the adviser.

**Tech Stack:** Python, pytest, Git and fresh Codex sessions.

Joshua, 2026-12-21, after the recommendation in the continuity study

> Proceed with the recommended next step. Use INQHIORI and The Order to guide your next steps

## Roadmap and boundaries

Use [INQHIORI and The Order v8](../../methods/README.md) dated December 18.
Start at prototype `5750167` so registered replays keep their original code.
The prior audit and three studies remain on the study branches, ending at
`524c7ed7` under `experiments/judgment_continuity/{AUDIT,RESULTS}.md`.
No adoption, new comparison, paid services, external requests or changes to existing records.
Use fresh independent Codex review per Joshua. Formal cross-vendor approval stays outstanding.

### A. Accurate human guidance

**Selected outcome:** Distinguish first reports from starts and allowance exhaustion from a deadline.

**Prerequisites:** Reproduce both observations from the prior audit and inspect replay ordering.

**Ownership:** Coordinator owns judgment wording, docs and regression tests.

**Verification:**
- [x] Demonstrate the new tests fail on the old text, then run `python -m pytest -q tests/judgment`.
- [x] Replay all 40 archived openings. Compare retained facts, decisions, balances and wording.

At base `5750167`, 108 judgment tests passed. Both additions failed on the old wording
and passed on the revision. With ruling and text checks the revised suite passed 120.
`python -B -X utf8 experiments/judgment_ordinary/openings.py` compared the old checkout
with this tree. The initial comparison assumed every zero balance produced a warning.
Two direct stops took precedence. Checking actual prior warnings identified five
changes among seven zero balances, including two pending confirmations. Three stop
triggers now direct the reader to check explicit coverage. Sixteen displayed IDs
had no recorded start. All 40 actions, balances and evidence records were unchanged.

**Checkpoint:** Record the repair separately from any ordinary task.

**Return boundary:** Keep stop precedence, spending, attempt order and all prior scores intact.

### B. Ordinary work

**Selected outcome:** Look for a specific recoverable omission using actual repository materials.

**Prerequisites:** Write a dated question, response, bounded sample, source map and criteria before dispatch.

**Ownership:** Coordinator prepares the packets. Each fresh worker owns only its assigned scratch files.

**Verification:**
- [x] Freeze prompts and criteria in Git, then collect each first return and files once.
- [x] Check outcomes against primary inputs and retain failures, successes and missing evidence.

The [protocol](../../../experiments/judgment_ordinary/PROTOCOL.md) at `1daf269`
preceded the four starts. [First returns](../../../experiments/judgment_ordinary/observations.json)
at `c5827b6` matched the file sets on disk. All four tasks were assessable.

**Checkpoint:** Record observations separately from interpretation and proposed action.

**Return boundary:** End at the first binding limit. No replacements, comparison or escalation to deployment.

### C. Independent check

**Selected outcome:** Reconcile each finding and the chosen response against original evidence.

**Prerequisites:** Name the local candidate commit and evidence paths.

**Ownership:** A fresh Codex checker reads only. Coordinator addresses findings and owns the combined decision.

**Verification:**
- [x] Recheck repairs, sample integrity, judgments and limitations independently. Recheck fixes.
- [x] Run the affected suites, ruling checks and Git whitespace check on the final candidate.

See [the decision and reproduction commands](../../../experiments/judgment_ordinary/RESULTS.md).
Two fresh Codex reviewers independently checked the wording and the work sample.
Resolve any discrepancy against the source. The local security rule checker identified
B7 for the check for environment files and B8 for the local Git and Python subprocesses.
Any PR still needs the required security review, Claude review and CI.

**Checkpoint:** Report the commands, commit, results and uncovered risks.

**Return boundary:** Local evidence and decision for Joshua. No release or merge.
