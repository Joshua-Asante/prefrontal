# Assessor pack — version 2 (T1–T4)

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
