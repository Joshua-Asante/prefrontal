# T3: apply the target quarantine to the merge's actual path changes

drafted by Codex; operator approval pending

When the target branch enters quarantine after a pull request branches, the merge may change only paths allowed by that target's closure policy. Refuse changes outside those paths, including deletions, changes carried across target-side renames, and changes introduced while resolving the merge. Judge what the merge changes relative to the current target. A permitted closure edit must remain acceptable when unrelated target-branch files are carried through unchanged.
