# Remind me to babysit a pull request when it becomes ready for review

The PostToolUse reminder sometimes misses a PR opened from PowerShell and sometimes fires for a draft. After a Bash or PowerShell call, remind me to invoke the `babysit` skill when `gh pr create` or `gh pr new` opens a ready PR, or when `gh pr ready` marks one ready. Stay silent for drafts and for `gh pr ready --undo`.

PowerShell invocations count with Windows paths to `gh.exe`, including quoted paths with spaces invoked with `&`, backtick escapes in the command name and backtick line continuations. Keep Bash escaping rules in Bash.

For creation, use the effective draft setting. It defaults to false. A bare `--draft` or `-d` means true, and the last setting wins. Short switches can be grouped. An explicit `=value` belongs to the option immediately before it. Accept `true`, `t`, `1` and `false`, `f`, `0` without regard to case.

Option values are data even when they look like switches. For example, a title (`-t` or `--title`) or body (`-b` or `--body`) can be supplied separately or with `=`. A short option that takes a value can also carry it in the rest of the same word. A standalone `--` ends option processing unless it is itself an option value.

Preserve the existing reminder format, GitHub MCP behavior and handling of unrelated calls and unreadable input. The hook must never block a call.
