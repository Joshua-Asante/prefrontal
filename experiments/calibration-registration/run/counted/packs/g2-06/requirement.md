# Make the repository hygiene report safe to act on

Operators need the same report from the primary checkout and from a linked worktree. Show the primary checkout's branch, HEAD and ahead/behind counts relative to `origin/main`. Report unregistered directories under the primary checkout's `.claude/worktrees/` by their location. Warn when Git lists no worktrees.

Show each linked worktree's state and keep the existing warnings about ignored files that cannot be regenerated. The scan interface `_scan_worktree(path)` returns the state and the sorted list of those ignored entries. Tracked changes or untracked files mean `dirty`, regardless of local display settings. Ignored entries alone leave the state `clean`. If the scan cannot run or fails, return `unknown` with an empty list and warn “Could not scan” with the worktree path. Leave the primary checkout unscanned.

List a local branch in `merged_local_branches` if its tip is an ancestor of `origin/main` or matches the head commit of a merged PR for that branch. Prefer ancestry evidence. Show the matching PR number and URL for a PR-based decision. Put branches with merged PRs but no qualifying evidence in `diverged_merged_branches` for review, with a PR reference and no deletion hint. Exclude `main`, `master` and branches checked out in any worktree from both lists. List each branch once, in name order.

Keep both JSON and human reports read-only. Show the worktree states, distinguish review items from removal candidates and include a named `safe_delete_hint` for each candidate. Use `git branch -d <name>` after confirmation for ancestors and `git branch -D <name>` only on explicit operator instruction for squash merges.

Git remains required. If GitHub CLI or the PR lookup is unavailable, warn and report Git evidence alone. Query more than 100 merged PRs using the configurable `GH_PR_LIMIT` and warn that “older merged PRs” were not checked when the result reaches the limit.
