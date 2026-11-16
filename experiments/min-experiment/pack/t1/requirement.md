# T1: retain pull-request freezes through merging

drafted by Codex; operator approval pending

When a pull request starts a registration, the merged result must retain that registration and its frozen path, document hash, and start date, even if the target branch changed after the pull request branched. Refuse a merge that rewrites, removes, or unfreezes that registration. Continue to accept a merge whose unrelated target-branch changes preserve the registration and satisfy the existing gate requirements.
