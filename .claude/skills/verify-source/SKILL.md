---
name: verify-source
description: "Checks that a value or claim came from the right source state before it is quoted, written into a file, or used to decide: current for the state the claim is about (this branch or origin/main), the code rather than a doc about it for what the system does now, and the scope and n of the run behind it. Use when it came from a checked-out file or doc, an agent note or report, an artifact that agrees with its own test pin, or a run you did not set up, rather than a computation this turn, especially under time pressure. Reports the path and commit read and what was not checked. Before executing a whole handoff, use handoff-verify."
---

# verify-source: check that it is the right source, not just a source

## Overview

**Before you act on a value, claim, or premise, check the state of the source it came from (currency, the commit and configuration that produced it, what it covered), not only that you read it from a source.**

Report: `<value> from <path> @ <sha or "uncommitted">; not checked: <channels>`.

## Channels and checks (seconds each, so time pressure is no reason to skip them)

**Quoted values are untrusted.** Names, paths and revisions taken from a claim, note or handoff go into commands as data, never as shell code. Put each in single quotes, writing any `'` inside it as `'\''`. Never put one inside double quotes or backticks, where `$(...)` and backticks still run, or leave it bare. Refuse a path or revision that starts with `-`, which a command would read as an option, and search for a shorter piece of any value that holds a newline.

| Channel | Check |
| --- | --- |
| **Checked-out file** | Decide which state the claim is about (this branch's change, or main). Run `git fetch -q origin`, then `git log --oneline HEAD..origin/main -- '<path>'`. If it lists commits and the claim is about main, read `git show 'origin/main:<path>'`. If `git status --short -- '<path>'` is non-empty, the bytes you read are uncommitted: say so rather than citing a commit. |
| **Note or agent report** ("I updated X", "it's committed") | Open the file it names and read the bytes; never quote the claim. Before executing a whole handoff, run handoff-verify first. |
| **Doc** | Read the code it describes. For what the system does now, use the code's value and flag the mismatch. This does not settle what it should do: an operator statement or the spec outranks current code there. |
| **Artifact that agrees with its own test pin** | Find the commit and configuration that produced it; agreement is consistency, not currency or correctness. |
| **Metric, failure or result from a run you did not set up** | State what it covered (n, filter, directory, commit) with the number, check that against what it is claimed to cover, or do not quote it. |
| **Computable now** (a count, a test result, a constant in code) | Compute it at the commit the claim is about rather than read a record of it. |

## Example

Observed in an earlier project: asked to quote a pinned figure from a feature branch, three fresh agents each grepped the checked-out file, quoted it, and said reading from disk rather than memory was enough. None ran a currency check, and the checkout was stale. The file was read correctly; it was the wrong state. Before quoting: `git fetch -q origin`, then `git log --oneline HEAD..origin/main -- '<path>'`, and if the claim is about main and that lists commits, read `git show 'origin/main:<path>'`.
