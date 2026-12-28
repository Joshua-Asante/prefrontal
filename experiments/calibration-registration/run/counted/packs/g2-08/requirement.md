# Protect private evidence when archiving and reporting pins

A clone with the right name can point somewhere else, and a file at a pinned path can change. Make `scripts/evidence_archive.py` check the destination and the bytes before treating either as trustworthy.

## Archive and publication

Only a Git checkout whose origin fetch and push URLs all identify `github.com/joshua-asante/first-passage-archive` qualifies. Accept HTTPS, SSH URLs and scp-style Git addresses. Disregard user information, numeric ports, case in the identity, an optional `.git` suffix and trailing slash. Local paths and other transports do not qualify. Expose the normalized `host/owner/repo` through `remote_identity(url)` and the approved identity as `ARCHIVE_IDENTITY`. The accepted set `ARCHIVE_REMOTES` defaults to that identity alone. Tests can replace the set to admit local fixtures, with no user-facing override.

For an unverified checkout, `audit` reports `UNVERIFIED` with no pins counted and `put` returns 2 before writing evidence. A write also requires the current branch to track a branch on origin. Otherwise return 2 without writing.

Keep the existing copy, index, size and line-ending safeguards. When new files are added, print the three commands under `Not safe until pushed:` for a POSIX shell. Each uses `git -C <archive>` with literal arguments. Add `evidence` and commit with `-c core.autocrlf=false` and the message `evidence: archive N file(s)` for the number added. Push with `push origin refs/heads/<current>:refs/heads/<upstream>`. Leave execution to the operator.

## Pin handling

`pinned_sources(root)` should return each present source path with the set of digests pinned for it. For `put --pinned` and the `pinned=` argument to `put`, archive current bytes only under a matching digest. Explicit files still archive under their current hash. Account for every pin independently and finish processing eligible files even when some pins do not match.

For unmatched digests at a present path, write `<path>: path present, pinned bytes differ (have <actual>, pins <unmatched>)` to stderr using the checkout-relative path and 12-character SHA-256 prefixes, without file contents. Return 1 after processing mismatches. Missing sources are omitted. Keep successful writes and return 0 on success.

Keep `audit` report-only and preserve the existing archive states and `--verify` checks. For each non-archived pin with a local source, append `(bytes present here: run put --pinned)` if the bytes match, or `(path exists, pinned bytes differ)` otherwise. This advice should be accurate with or without `--verify`.
