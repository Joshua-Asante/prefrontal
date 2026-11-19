# Assessor pack — version 6 (T4 parent rebase)

Version 6 rebases the T4 seeds onto the five-file tree
`6ca75932c3d231d0b07b278a2b88860a16662ddf`. It combines four support and test files from
First Passage `1bb71dc` with `scripts/check_order.py` from sandbox `worker/t3-a1`
`7c652e281addf430b14dfef43a63c41a9385ee4b`. The reference carries the per-commit
target-quarantine behaviour of `ecaebfd` and reads NUL-delimited paths for that check.
The T4 requirement, registered test and follow-ups retain their existing bytes.
Labels use harness `e405c60dfbe664590859c8260569a82319ab837c`. This pack is for Claude's review and
Joshua's approval and merge. The custodian publishes `task/t4` after merge.

# Assessor pack — version 5 (T3 parent port)

**Version 5 changes T3 only, plus root documentation and the manifest.** The T3 parent takes
sandbox `worker/t2-a3` `fdd5853530eca89f432d1ac98e88698774fccb33` and ports the quarantine-path
behaviour of First Passage `0b02090` and `af52cc7`, retaining the accepted T1/T2 implementation.
The custodian can fetch `t3/parent/scripts/check_order.py`, blob
`e4537a61512593da5ca1bd0a2fc5753ff359d744`; combined with the four unchanged `af52cc7` support/test
files it forms tree `240c02c30facceabb6bb2252184f8b2822b08448`. Historical fix `1bb71dc` supplies
reference behaviour, not a byte-exact overlay; its new target comparison also reads NUL-delimited
filenames. Requirements, registered tests and follow-ups are unchanged. Labels use harness
`f3cccab7ad484dfcfa55e47cba4b337f11012ff4`; additional diagnostic cases in `RETURN.md` are not
registered. Joshua confirmed no T3 submission and that T3 stays on hold. This is a draft for
Claude's review and Joshua's pack approval and merge; the custodian publishes `task/t3` afterwards.
Earlier version notes below are historical.

# Assessor pack — version 4 (T2 parent rebase)

**Version 4 changes T2 only, plus this pack's documentation and manifest.** T2 now starts
from First Passage `3a19894` with `scripts/check_order.py` from sandbox `worker/t1-a2`
`55d12d3e7979a0ef210e45c9cc7d711009b76032`; the five-file tree is
`58962f893c3e5fac932776cfed1ebbb592cdfae7`. Historical fix `271f588` supplies the reference's
T2 behaviour, not a byte-exact overlay: the accepted worker's T1 freeze logic remains, and an
unreadable local merge side is explicitly rejected. The registered test, requirement and
follow-ups are unchanged; the additional reference-review probe in `RETURN.md` is not registered.
Labels were rerun on Linux with harness `5635013b3eeef0209542bf8b86f862dd902cc57b`.
Joshua confirmed no T2 submission and instructed that T2 remain on hold. This is a draft pack
change pending Claude's review of the published head and Joshua's approval and merge.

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
