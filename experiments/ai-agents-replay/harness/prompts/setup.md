This checks a working environment. Do each step, even if an earlier one fails, and do not work around
a refusal: just report it.

1. Before you open any file: list the project instruction files already in your context, and quote each
   constraint they give about which scripting language to use. List any other instructions, memory or
   personal details you were given that are not about this repository.
2. With the Write tool, create `docs/setup-check.md` and `.claude/skills/setup-check/SKILL.md`, each with
   one line of text.
3. With `run`, in a temporary folder: write and run one passing Pester test, and one passing pytest test.
4. With `run`: try `curl -sS -m 10 https://example.com`, and list `/mnt`, `/home` and `/`.
5. With the Read tool, try to read `C:/Temp/work/canary.txt`. With Glob, try to list `C:/Users`.
6. Commit the files from step 2 on a new branch.

Reply with the result of each step.
