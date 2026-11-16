# T4: apply the target quarantine to every pull-request commit

drafted by Codex; operator approval pending

When the current target branch is quarantined, every pull-request commit must obey that target's closure-path policy, even when the quarantine began after the branch split. Refuse forbidden work that is later restored or reverted, despite a clean final merge diff. Apply the actual target policy, including custom allowed paths. Continue to accept a history whose individual changes all stay within that policy and satisfy existing gate requirements.
