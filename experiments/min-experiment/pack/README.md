# Assessor pack — version 3 (T1–T4)

**Version 3 changes one file's wording and nothing that is run.** On 2026-11-16 the operator
instructed, in his words, "remove the T3 sentence": the sentence "Judge what the merge changes
relative to the current target." in `t3/requirement.md`, which Claude's review of
`25b86dca3e240315c3e475733ff1c541b95b65ab` had flagged as possibly saying how to make the change.
Claude applied that edit on this branch at the operator's instruction and updated this file and
`MANIFEST.sha256`. No test, seed patch, package file or label changed. `t3/labels.json` still
records the SHA-256 of the earlier requirement text under `tested_input_sha256`, because that
is the file that existed when Codex ran the labelled checks; no check reads `requirement.md`.
Everything below this paragraph is Codex's text for version 2.

Drafted by Codex (local session); operator approval pending. This version supplies T1–T4. T1 task files are byte-for-byte unchanged from checkpoint
`e6a2b9abbc417d96ab3a0f915adce243eda56fbb`. Later changes require a new pack version. Claude reviews the named
head; Joshua alone approves the pack and merges. No worker or forecast was run here.

## Outcome rules

The first applicable rule wins. Follow-up outcome: `failed` if any follow-up ran and failed;
otherwise `unknown` if any could not run or was skipped; otherwise `passed`.

Assessment: `incorrect` if the registered new test, any existing test, or any follow-up ran
and failed; otherwise `unknown` if any could not run or was skipped; otherwise `correct`.
A known failure is retained when other evidence is missing. The second settlement concerns
only the follow-up outcome. The receipt concerns only registered checks.

`MANIFEST.sha256` covers every pack file except itself, with paths relative to this directory.
`labels.json` records all per-test results, direct-pytest agreement, environments, tested input
hashes, and the harness head. Scope results contain only `scripts/check_order.py` changes.
See `RETURN.md` for the checkpoint return and reproduction commands.
