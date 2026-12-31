# INQHIORI Step 1 implementation plan

**Goal** — Repair the exposed-case evaluation and produce one recountable local run for Joshua.
**Architecture** — Reuse the isolated channel, clerk and private synthetic grader. Keep raw outputs, mechanical checks and keyed grades distinct.
**Tech stack** — Python, pytest, Linux Docker, llama.cpp and a single offline GGUF.
**Spec** — [Step 1 registration](../../methods/inqhiori-step1.md) from Joshua's second handoff.

## Roadmap and global constraints

Keep the four Maker–Checker boundaries, independent plan check and one return. Preserve the twelve and fourteen scenario registrations. Only the coordinator can combine the checkpoints. No live inquiry, fresh cases, real data, paid model, additional model or repeat run. Step 2 and Step 3 stay with Joshua.

### A. Model-free repairs

- **Selected outcome:** A repeatable, model-free test of the prompts, judge, safeguards and runner.
- **Prerequisites:** Check the merged helpers and original registration against the handoff.
- **Ownership:** Synthetic qualification code and tests, plus the worker's bounded profile and evidence capture.
- **Verification:** Reproduce the faulty clearance and blind dispatch failures first. Run positive and false-evidence controls, expiry, isolation, missing decision, tally and pairing tests with `python -m pytest tests/inqhiori`. Re-label copies and compare all sixty entries.
- **Checkpoint:** Inspect original grants, evidence, event order and replay. A mismatch blocks comparison, a broken record stops the round.
- **Return boundary:** No model inference.

### B. Saved Checker and review

- **Selected outcome:** One immutable runtime and evaluation package.
- **Prerequisites:** A passes. Check Docker and both storage locations before copying.
- **Ownership:** Coordinator owns image construction, two independent copies, identity, context and time accounting.
- **Verification:** Compare hashes, load the export, match image ID and an invented reply, measure invented prompts, and check the longest tokenized inputs plus reply reserve. Show every verdict and wrong-evidence control.
- **Checkpoint:** Register the pinned files and image, review the exact PR head with Claude and Codex, address findings and check both CI jobs. A new head requires a new review.
- **Return boundary:** No exposure to model inference on the seen cases before both copies, clean reviews, CI and the requested pinned merge.

### C. One round and return

- **Selected outcome:** One audit ZIP, a hash and the separate measures.
- **Prerequisites:** B passes, the frozen tree matches and sufficient time remains.
- **Ownership:** Coordinator owns a single-use run directory, lifecycle witness, clock and recount.
- **Verification:** Reconcile all 60 IDs or document a stop. Check all decisions and both sides of contrasting pairs. Hash both ZIP copies before reporting scores and record the digest on the PR.
- **Checkpoint:** Report missing decisions, raw and surviving wrong approvals, sound and pair totals, and consumed time.
- **Return boundary:** Any started round counts. Stop after this round regardless of outcome. No qualification claim.
