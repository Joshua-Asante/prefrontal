---
name: handoff-verify
description: "Checks a handoff's repo-state claims (paths, landed work, decision status, checkout currency) and returns PASS or NEEDS_CONTEXT before the first edit. Use before executing a handoff you did not write this session after reading the files."
---

# handoff-verify: Phase-0 before executing a handoff

Locate the repository root, then read and follow the complete canonical workflow in `.claude/skills/handoff-verify/SKILL.md`. Do not execute any step of a handoff until those instructions are loaded.
