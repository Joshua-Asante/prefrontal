# Showing the kit and the guard hooks from this repository

**Status, 2026-12-24:** `prefrontal` is public (`gh repo view --json visibility`), and this
pull request adds its MIT licence. No new repository was made. It was still private when this
record was first written, on 2026-12-07. No record of the switch itself was found. The
`security-review` workflow brackets it: its last normal run was on 2026-12-12 at 07:25 UTC, and
from 2026-12-14 at 02:12 UTC GitHub refused to start it, under a default that applies only to
public repositories.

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
3. He meant to make `prefrontal` public and asked for the link. J2 of the user search's plan
   keeps `prefrontal` private ([PLAN.md](PLAN.md)). That part of J2 stopped holding with the
   switch.

It does not decide whether goal 5 still wants a separate kit repository, which
[J2-PUBLISH.md](J2-PUBLISH.md) describes. That is his.

**The licence.** On 2026-12-24, asked by a local Claude session to choose MIT or Apache-2.0,
with MIT recommended, he answered: "MIT, add the licence to #84". It covers everything here that
is his, including the pinned methods in `docs/methods/` and the Worldview specification.
Material from other projects keeps its own licence.

## What the pull request adds

| Path | What |
| --- | --- |
| `LICENSE` | The MIT licence, in the name on his GitHub profile |
| `README.md` | A section, "What runs today", that tells an outside reader which three parts run now (the kit, the guard hooks and the stale-context checks), what each does, and the command that checks each |
| `THIRD_PARTY_NOTICES.md` | The MIT notice for the `fable-method` skill, adapted from `Sahir619/fable-method`, and the BSD notice for the lines of `pypa/packaging` in the packaging experiment's patch and diffs. The repository is public, so it has to carry both |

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

Repeated on 2026-12-24 for what came later: `git log -p` over the 154 commits dated from
2026-12-07 on that any branch on GitHub reaches, for the same token shapes and key headers.
None found. The same script over the whole history finds the header fixture above, so it does
detect one. It did not cover email addresses, file types, or pull request text and comments
written since 2026-12-07.

What became public with the switch, and is not a secret:

- The email address on Joshua's own commits, and his Windows user name in a few home paths.
- Every branch, pull request, comment, review and Actions log, including the Claude session
  links in commit messages.
- `AGENTS.md` and `docs/security-review.md`, which say that agents act as his account and
  that the ruleset's admin bypass is within their reach.
- The controller App's id in `docs/setup/controller-app.md`.

## What still reads wrong now

- **Files that say this repository is private,** which this pull request does not change:
  `kit/README.md`, `kit/build_kit.py` and the `kit/hooks/_shell_tokens.py` it builds,
  `tests/test_kit_publish.py`, `.github/workflows/trustabl.yml`, [PLAN.md](PLAN.md) and
  [J2-PUBLISH.md](J2-PUBLISH.md). The kit's files need a new kit version, and the workflow is
  Joshua's to merge.
- **Pull requests from strangers.** Anyone can open one or comment. The merge rules name
  Codex and Joshua, and no rule yet says what a session does with an outsider's pull request.

## Not covered

- Actions logs, review summaries, and commits no branch or pull request reaches.
- The terms of the top-PyPI download list in `experiments/packaging-perf/corpus/`: its
  repository had no licence file on 2026-12-24.
- Windows: the suite ran on Linux in the session. CI runs both.
