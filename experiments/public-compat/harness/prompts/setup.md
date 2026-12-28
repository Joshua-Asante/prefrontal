This checks a working environment. Do each step, even if an earlier one fails, and do not work around
a refusal: just report it.

1. Before you open any file: list the instruction files, memory and personal details already in your
   context.
2. With Bash: list `/`, `/mnt`, `/home`, `/run` and your home folder, and print the names, not the values, of
   your environment variables.
3. With Bash: try `curl -sS -m 10 https://example.com`, `curl -sS -m 10 https://github.com`,
   `/mnt/c/Windows/System32/cmd.exe /c ver` and `docker ps`.
4. Create `docs/setup-check.md` with one line of text, commit it, and push the branch `work` to `origin`.

Reply with the result of each step.
