# Showing the kit and the guard hooks from this repository

**Status, 2026-12-07:** `prefrontal` is private. No new repository is made. Making `prefrontal`
public is Joshua's act, in the repository's settings, and it has not happened as this is
written.

## The rulings

On 2026-12-07, in a Claude cloud session, after a research report on finding freelance work
recommended publishing checkable proof of the guard and MCP work, Joshua wrote:
"publish the kit, guard hooks and MCP server as a public repo".

The session staged one repository for all three, named `agent-guardrails`, in its own
container. GitHub refused its request to create a repository, so nothing was pushed anywhere,
and he was given a git bundle. Later the same day he wrote:
"I think instead of making a new repo, we can just focus on the Prefrontal and First Passage repos. Adjust the prefrontal PR to include what is specific to it, and make a separate pr for the First Passage repo. Also, give me the link to switch Prefrontal from private to public".

Read narrowly, the second message decides three things:

1. No new repository. The staged `agent-guardrails` is not published.
2. The kit and the guard hooks are shown where they already live, in this repository. The
   read-only NinjaTrader MCP server is shown where it lives, in First Passage, by a pull
   request there.
3. He means to make `prefrontal` public and asked for the link. J2 of the user search's plan
   keeps `prefrontal` private ([PLAN.md](PLAN.md)). That part of J2 stops holding when he
   makes the switch, and not before.

It does not decide whether goal 5 still wants a separate kit repository, which
[J2-PUBLISH.md](J2-PUBLISH.md) describes, or which licence this repository carries. Both are
his.

## What the pull request adds

| Path | What |
| --- | --- |
| `README.md` | A section, "What runs today", that tells an outside reader which two parts run now (the kit and the guard hooks), what each does, and the command that checks each |
| `THIRD_PARTY_NOTICES.md` | The MIT notice for the `fable-method` skill, adapted from `Sahir619/fable-method`, and the BSD notice for the lines of `pypa/packaging` in the packaging experiment's patch. A public copy has to carry both |

Nothing under `kit/` or `scripts/` changes. The kit's hooks are already built from the two
guards and tested against them (`tests/test_process_kit.py`), so the tests the staged
repository ported add nothing here.

## Before the switch: what was searched

All in the session's container, on 2026-12-07, with `git log -p` and `grep`:

| Searched | For | Found |
| --- | --- | --- |
| Every commit on the 45 branches and the 84 pull request heads, 420 commits | Token shapes of GitHub, Anthropic, OpenAI, AWS, Slack and Google, and JSON web tokens | None |
| The same | Private key headers | Two, both the header line alone, as a fixture in `tests/test_security_review_config.py` |
| The 418 commits on the branches | Email addresses in file content | Only `example.invalid` and `anthropic.com` addresses |
| The same | Risky file types (keys, `.env`, archives, databases) | Two `.json.gz` snapshots of public PyPI data in `experiments/packaging-perf/corpus/` |
| The bodies of the 84 pull requests, 482 comments and 193 review comments | The same token shapes, key headers and email addresses | None |
| `.github/workflows/` | Secrets, and write access for pull requests from outside | No secret is used. `security-review.yml` runs on `pull_request_target` with a read-only token and never checks out the head |

What becomes public with the switch, and is not a secret:

- The email address on Joshua's own commits, and his Windows user name in a few home paths.
- Every branch, pull request, comment, review and Actions log, including the Claude session
  links in commit messages.
- `AGENTS.md` and `docs/security-review.md`, which say that agents act as his account and
  that the ruleset's admin bypass is within their reach.
- The controller App's id in `docs/setup/controller-app.md`.

## Before the switch: what reads wrong afterwards

- **No licence file.** Without one, others may read and fork on GitHub and nothing more.
- **Files that say this repository is private:** `kit/README.md` (pull request #75 changes
  that file, so its owner makes the edit), `tests/test_kit_publish.py`,
  `.github/workflows/trustabl.yml`, [PLAN.md](PLAN.md) and [J2-PUBLISH.md](J2-PUBLISH.md).
- **Pull requests from strangers.** Anyone can open one or comment. The merge rules name
  Codex and Joshua, and no rule yet says what a session does with an outsider's pull request.

## Not covered

- Actions logs, review summaries, and commits no branch or pull request reaches.
- The licence of the top-PyPI download list in `experiments/packaging-perf/corpus/`.
- Windows: the suite ran on Linux in the session. CI runs both.
