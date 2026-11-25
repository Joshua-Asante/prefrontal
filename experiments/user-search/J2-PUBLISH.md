# Goal 5, J2: publishing the kit (packet for Joshua)

**Every step here is Joshua's.** Creating the repository, choosing its licence and publishing
are outward acts (PLAN.md, section 8). Claude prepared this packet and staged the kit; it
created nothing outside this repository.

## What he decides

| Decision | Options | Recommendation |
| --- | --- | --- |
| Licence | MIT; Apache-2.0; no licence (all rights reserved, so others may read but not reuse) | **MIT.** Shortest, and the kit is a few docs and scripts. Apache-2.0 adds an explicit patent grant and a notice file; it matters more for larger code |
| Repository name | `prefrontal-kit` (the hooks already install to `~/.claude/hooks/prefrontal-kit/`); any other | `prefrontal-kit` |
| Account | His personal account, as `prefrontal` is | His personal account |

## What is published

The files under `kit/` at the merge commit of the PR that adds this packet (kit 0.1.2), except
`kit/build_kit.py`. That script copies Prefrontal's own `scripts/` into the kit and means
nothing outside this repository. `tests/test_kit_publish.py` fails if a published file links to
a path outside that tree. Files in the kit repository sit at its root (`README.md`, `hooks/`,
`skills/` and so on).

What the published files say about Prefrontal: its name, that it is an executive-function stack
still being built, that its repository is private, and the three catches in the kit README. No
person, address, path on this machine or link into this repository. The scan behind that is
below.

## His steps, in PowerShell

Set `$sha` to the merge commit of this packet's PR and `$repo` to his Prefrontal checkout, then
run from the folder that should hold the new repository (outside Prefrontal):

```powershell
gh repo create prefrontal-kit --public --license mit --description "Process kit for running several coding agents on one codebase" --clone
```

```powershell
git -C $repo -c core.autocrlf=false archive --format=tar -o "$env:TEMP\kit.tar" "${sha}:kit" -- . ':(exclude)build_kit.py'
```

```powershell
tar -xf "$env:TEMP\kit.tar" -C prefrontal-kit
```

```powershell
git -C prefrontal-kit add -A; git -C prefrontal-kit commit -m "Kit 0.1.2, copied from Prefrontal $sha"
```

```powershell
git -C prefrontal-kit push
```

The first command makes the repository public at once, with only the licence in it. To check
the copy before anyone can see it, use `--private` there and make it public after the push
(`gh repo edit prefrontal-kit --visibility public --accept-visibility-change-consequences`).
A public repository can be deleted later, but copies and caches may outlive it.

## What was rehearsed, and what was not

On 2026-11-25, Claude ran the archive, extract and commit steps in a scratch folder, with
`git init` in place of `gh repo create` and the kit at `05ac13a` (0.1.1). Result: 17 files, no
CRLF line endings, and blobs identical to Prefrontal's `kit/` minus `build_kit.py`. It also ran
the archive line above as written, in PowerShell, at `9131481`: 17 files. Not run: `gh repo
create`, the push, the licence file GitHub writes, and anything at 0.1.2's merge commit.

<details><summary>Scan for private content</summary>

Run over `kit/` on the branch that adds this packet:
- relative Markdown links: only `VERSION`, `PRACTICE.md`, `templates/*`, `settings.example.json`,
  `REPORT.md`, `references/failure-modes.md` and the templates' links to each other, all inside
  the published tree. Before this change the README also linked `../README.md` and
  `build_kit.py`;
- names, email addresses and paths (`joshua`, `asante`, `gmail`, `C:\`, `/c/Users`): none;
- `Prefrontal` and `Codex`: the README, PRACTICE.md and two hook files name Prefrontal as
  the source; the README names Codex once, as one of Prefrontal's agents.

</details>
