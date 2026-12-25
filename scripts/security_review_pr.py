#!/usr/bin/env python3
"""security_review_pr.py: run the security-review checker on a pull request, from the base.

This is next step 2 of docs/security-review.md: the workflow that runs
`scripts/security_review_check.py` on every pull request. The workflow
(`.github/workflows/security-review.yml`) runs on `pull_request_target`, so GitHub takes the
workflow file from the default branch, and the workflow checks out the default branch. This
script is the part of it that does the work. It must be the default branch's copy, and so
must everything it runs:

  * Rules from the trusted base. The checker and its rules file are the copies beside this
    script, in the default-branch checkout: never the PR head's (step 2's first requirement),
    and never the PR's target branch's either. Only `main` is protected; any other branch can
    be pushed to without review, so a PR aimed at such a branch must not run that branch's
    code (Gemini's reading of Codex's review of e214ae7). A PR that weakens the rules or the
    checker is judged by the default branch's rules, and A1 or A6 fires on it.
  * The diff base is the PR's target. The event's base SHA is fetched as git objects into a
    private ref and passed to the checker as --base, so a PR aimed at another branch is
    classified against that branch (Codex's review of e214ae7). It is only read by `git
    diff`, never checked out or run.
  * No head code runs. The head is fetched as git objects into a private ref and read with
    `git diff` by the checker. Nothing from the head is checked out, imported or executed.
  * The head is pinned. The fetched head must equal the head the event named, the checker's
    report must name that head, and the PR's head is read again after the check: any
    difference fails the run (step 2's third requirement). A result describes one commit.
  * Posted text has no live mentions. The job summary and annotations neutralise every `@`
    and put diff-derived text in a fenced block, so a file name or a matched line cannot
    notify anyone or start an app such as Codex (step 2's second requirement).

Usage (the workflow's one run step):

    python scripts/security_review_pr.py --pr N --expected-head SHA --base-sha SHA
        [--repo DIR] [--remote NAME] [--summary FILE]

  --base-sha       the PR's target commit (the event's pull_request.base.sha): the diff base
  --repo           the default-branch checkout (default: the repository this script is in)
  --remote         where the PR ref is fetched from (default: origin)
  --summary        markdown file to append the summary to (default: $GITHUB_STEP_SUMMARY)

Exit status:

    0   the checker ran on the PR's current head with the base's rules. Rules may have
        fired (checker exit 10): that is reported, not failed (Joshua, 2026-11-22)
    1   anything else: the checker could not run (exit 11 or any other status), the head
        moved or could not be fetched, the report did not match, or this script failed

Exit 0 is not "eligible to merge" and not "no review needed". It says the check ran and
where its report is. The merge conditions are in docs/security-review.md.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

TRUSTED_ROOT = Path(__file__).resolve().parents[1]
CHECKER = TRUSTED_ROOT / "scripts" / "security_review_check.py"
CONFIG = TRUSTED_ROOT / ".github" / "security-review.toml"

PR_REF = "refs/prefrontal/security-review/pr-head"
BASE_REF = "refs/prefrontal/security-review/pr-base"
CHECKER_TIMEOUT = 300  # seconds; the job has its own limit above this
GIT_TIMEOUT = 120

EXIT_PASS = 0
EXIT_FAIL = 1

# What each checker exit means for this check's conclusion. Any status not listed (a crash,
# a signal, a timeout) is a failure, as the checker's own contract requires.
#
# Joshua's ruling of 2026-11-22 (docs/security-review.md): "1(b) exit 10 succeeds, check
# named security-review-classification, exit 11 or a missing/invalid/stale report fails".
# A missing, invalid or stale report fails in check_pr, whatever the exit status.
CONCLUSION_BY_CHECKER = {0: EXIT_PASS, 10: EXIT_PASS, 11: EXIT_FAIL}

SHA_RE = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
ZWJ = "‍"


class RunError(Exception):
    """The check cannot give a result for the PR's current head. Always EXIT_FAIL."""


# ---------------------------------------------------------------------------------------
# Neutralising text that is posted to GitHub
# ---------------------------------------------------------------------------------------

def neutralise_mentions(text: str) -> str:
    """Put a zero-width joiner after every `@`, so no `@name` can form a mention.

    Every `@`, not only those before a name character: what GitHub treats as a mention can
    change, and a character the joiner separates from the name is never part of one.
    """
    return text.replace("@", "@" + ZWJ)


def fenced(text: str) -> str:
    """A markdown fenced block that `text` cannot close, with mentions neutralised."""
    body = neutralise_mentions(text)
    longest = max((len(run) for run in re.findall(r"`+", body)), default=0)
    fence = "`" * max(3, longest + 1)
    return f"{fence}text\n{body.rstrip(chr(10))}\n{fence}\n"


def escape_command_data(text: str) -> str:
    """Escape a workflow-command message (GitHub's rules for `::warning::<data>`)."""
    text = neutralise_mentions(text)
    return text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def escape_command_property(text: str) -> str:
    return escape_command_data(text).replace(":", "%3A").replace(",", "%2C")


def annotation(level: str, title: str, message: str) -> str:
    return f"::{level} title={escape_command_property(title)}::{escape_command_data(message)}"


# ---------------------------------------------------------------------------------------
# git
# ---------------------------------------------------------------------------------------

def _git(repo: Path, *args: str) -> str:
    env = {k: v for k, v in os.environ.items()
           if k not in ("GIT_EXTERNAL_DIFF", "GIT_DIFF_OPTS")}
    env["LC_ALL"] = "C"
    env["GIT_TERMINAL_PROMPT"] = "0"
    try:
        done = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, env=env,
                              timeout=GIT_TIMEOUT, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RunError(f"git {args[0]} could not run: {type(exc).__name__}") from exc
    if done.returncode != 0:
        # The exit status only: stderr can echo a URL, and the URL is ours, but a remote's
        # message is not, and nothing here needs it.
        raise RunError(f"git {args[0]} failed with exit {done.returncode}")
    return done.stdout.decode("utf-8", "replace")


def _sha(text: str, what: str) -> str:
    text = text.strip()
    if not SHA_RE.fullmatch(text):
        raise RunError(f"{what} is not one full commit id")
    return text


def fetch_head(repo: Path, remote: str, pr: int) -> str:
    """Fetch the PR's head into a private ref, as objects only, and return its commit id."""
    _git(repo, "fetch", "--quiet", "--no-tags", "--no-recurse-submodules",
         "--no-write-fetch-head", remote, f"+refs/pull/{pr}/head:{PR_REF}")
    return _sha(_git(repo, "rev-parse", "--verify", "--quiet", f"{PR_REF}^{{commit}}"),
                "the fetched PR head")


def fetch_base(repo: Path, remote: str, base_sha: str) -> str:
    """Fetch the PR's target commit into a private ref, as objects only. It is a diff base,
    never checked out: the target branch may be unprotected, so its code is not trusted."""
    _git(repo, "fetch", "--quiet", "--no-tags", "--no-recurse-submodules",
         "--no-write-fetch-head", remote, f"+{base_sha}:{BASE_REF}")
    fetched = _sha(_git(repo, "rev-parse", "--verify", "--quiet", f"{BASE_REF}^{{commit}}"),
                   "the fetched PR base")
    if fetched != base_sha:
        raise RunError("the fetched PR base is not the commit the event named")
    return fetched


def current_head(repo: Path, remote: str, pr: int) -> str:
    """Ask the remote for the PR's head now, without fetching anything."""
    out = _git(repo, "ls-remote", "--refs", remote, f"refs/pull/{pr}/head").splitlines()
    if len(out) != 1:
        raise RunError("the remote did not report exactly one head for the PR")
    return _sha(out[0].split("\t", 1)[0], "the PR's current head")


# ---------------------------------------------------------------------------------------
# The run
# ---------------------------------------------------------------------------------------

def run_checker(repo: Path, base: str, head: str, json_out: Path) -> tuple:
    """Run the base's checker with the base's rules. Returns (exit code, text summary)."""
    command = [sys.executable, "-I", str(CHECKER), "--repo", str(repo), "--base", base,
               "--head", head, "--config", str(CONFIG), "--format", "text",
               "--json-out", str(json_out)]
    # The fetch credential (GIT_CONFIG_*) is for the fetch only; the checker reads local
    # objects and gets none of it.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_CONFIG_")}
    try:
        done = subprocess.run(command, capture_output=True, timeout=CHECKER_TIMEOUT,
                              env=env, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RunError(f"the checker could not run: {type(exc).__name__}") from exc
    return done.returncode, done.stdout.decode("ascii", "replace")


RESULT_BY_EXIT = {0: "no_rule_fired", 10: "rules_fired", 11: "could_not_run"}
# Path rules that keep a PR with Joshua (docs/security-review.md, condition 8).
JOSHUA_MERGES = ("A1", "A2", "A3", "A4", "A6")


def validate_report(report: object, code: int, base: str, head: str) -> None:
    """Raise RunError unless `report` is a valid schema-1 report for this exit, base and head.

    An invalid report fails the check (Joshua, 2026-11-22), so this checks every field the
    conclusion and the summary rely on, not just that the JSON parsed.
    """
    if not isinstance(report, dict):
        raise RunError("the checker's report is not a JSON object")
    if report.get("schema") != 1:
        raise RunError("the checker's report has an unknown schema")
    if report.get("exit_code") != code:
        raise RunError(f"the checker exited {code} but its report says "
                       f"{report.get('exit_code')!r}")
    if code in RESULT_BY_EXIT and report.get("result") != RESULT_BY_EXIT[code]:
        raise RunError(f"the checker exited {code} but its report's result disagrees")
    fired = report.get("rules_fired")
    if not isinstance(fired, list) or not all(isinstance(r, str) and r for r in fired):
        raise RunError("the checker's report has no valid rules_fired list")
    if code == 0 and fired or code == 10 and not fired:
        raise RunError(f"the checker exited {code} but its report's rules_fired disagrees")
    for key in ("path_hits", "content_hits", "errors"):
        if not isinstance(report.get(key), list):
            raise RunError(f"the checker's report has no valid {key} list")
    source = report.get("source")
    if code in (0, 10) and (not isinstance(source, dict) or source.get("head") != head
                            or source.get("base") != base):
        raise RunError("the checker's report names a different base or head than was asked")


def check_pr(repo: Path, remote: str, pr: int, expected_head: str, base_sha: str) -> dict:
    """Do the whole check. Returns a result dict; raises RunError when there is none.

    The checker and rules are the ones beside this script (the trusted checkout, whose HEAD
    is recorded as `trusted`); `base_sha` is only the diff base."""
    trusted = _sha(_git(repo, "rev-parse", "--verify", "--quiet", "HEAD^{commit}"),
                   "the trusted checkout")
    base = fetch_base(repo, remote, base_sha)
    fetched = fetch_head(repo, remote, pr)
    if fetched != expected_head:
        raise RunError(f"the PR head moved: the event named {expected_head}, the remote has "
                       f"{fetched}. A newer run checks the new head")
    with tempfile.TemporaryDirectory() as tmp:
        json_out = Path(tmp) / "report.json"
        code, text = run_checker(repo, base, expected_head, json_out)
        try:
            report = json.loads(json_out.read_text(encoding="ascii"))
        except (OSError, ValueError) as exc:
            raise RunError(f"the checker exited {code} without a readable report") from exc
    validate_report(report, code, base, expected_head)
    now = current_head(repo, remote, pr)
    if now != expected_head:
        raise RunError(f"the PR head moved during the check: checked {expected_head}, the PR "
                       f"is now at {now}. A newer run checks the new head")
    return {"code": code, "text": text, "report": report, "base": base, "trusted": trusted,
            "head": expected_head, "conclusion": CONCLUSION_BY_CHECKER.get(code, EXIT_FAIL)}


def render_summary(result: dict | None, error: str | None) -> str:
    """The job summary, in markdown. Every piece of text from the diff is fenced and
    neutralised; the checker's summary already redacts what section B requires."""
    lines = ["## security-review-classification", ""]
    if error is not None:
        lines += ["**Failed: no result for the PR's current head.** The PR needs a security "
                  "review (section D, fail closed).", "", fenced(error)]
        return "\n".join(lines) + "\n"
    report = result["report"]
    fired = report.get("rules_fired") or []
    head = result["head"]
    if result["code"] == 0:
        state = f"**No mechanical rule fired** on head `{head}`."
    elif result["code"] == 10:
        state = (f"**Security review required.** Rules fired on head `{head}`: "
                 + ", ".join(fired) + ".")
        held = [rule for rule in fired if rule in JOSHUA_MERGES]
        if held:
            state += (" " + ", ".join(held) + " fired, so Joshua merges this PR, however "
                      "clean its reviews (condition 8).")
    else:
        state = (f"**The checker could not run (exit {result['code']}).** The PR needs a "
                 "security review (section D, fail closed).")
    lines += [
        neutralise_mentions(state),
        "",
        f"- head checked: `{result['head']}` (the PR's current head, read again after the "
        "check)",
        f"- diff base: `{result['base']}` (the PR's target, read as git objects only)",
        f"- rules and checker: the default branch's copies at `{result['trusted']}`",
        "- this is not a merge decision; docs/security-review.md lists the conditions",
        "",
        "Checker output:",
        "",
        fenced(result["text"]),
    ]
    return "\n".join(lines) + "\n"


def annotations_for(result: dict | None, error: str | None) -> list:
    if error is not None:
        return [annotation("error", "Security-review check failed", error)]
    if result["code"] == 10:
        rules = ", ".join(result["report"].get("rules_fired") or [])
        return [annotation("warning", "Security review needed",
                           f"Rules fired on {result['head'][:12]}: {rules}. "
                           "See the job summary.")]
    if result["code"] != 0:
        return [annotation("error", "Security-review checker could not run",
                           "; ".join(result["report"].get("errors") or [])
                           or f"exit {result['code']}")]
    return []


def _print_untrusted(text: str) -> None:
    """Print text derived from the diff so no line of it can act as a workflow command."""
    token = secrets.token_hex(16)
    print(f"::stop-commands::{token}")
    print(neutralise_mentions(text), end="" if text.endswith("\n") else "\n")
    print(f"::{token}::")


def _arguments(argv: list) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="security_review_pr.py")
    parser.add_argument("--pr", required=True)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--base-sha", required=True)
    parser.add_argument("--repo", default=str(TRUSTED_ROOT))
    parser.add_argument("--remote", default="origin")
    parser.add_argument("--summary", default=os.environ.get("GITHUB_STEP_SUMMARY"))
    return parser.parse_args(argv)


def main(argv: list | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    result, error = None, None
    # Read before parsing, so a bad call still writes its failure to the summary.
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    for i, arg in enumerate(argv):
        if arg == "--summary" and i + 1 < len(argv):
            summary = argv[i + 1]
        elif arg.startswith("--summary="):
            summary = arg.split("=", 1)[1]
    try:
        args = _arguments(argv)
        summary = args.summary
        if not re.fullmatch(r"[1-9][0-9]{0,9}", args.pr):
            raise RunError("--pr is not a pull request number")
        if not SHA_RE.fullmatch(args.expected_head):
            raise RunError("--expected-head is not one full commit id")
        if not SHA_RE.fullmatch(args.base_sha):
            raise RunError("--base-sha is not one full commit id")
        if args.remote.startswith("-"):
            raise RunError("--remote is not a remote name")
        result = check_pr(Path(args.repo), args.remote, int(args.pr), args.expected_head,
                          args.base_sha)
    except SystemExit:
        error = "bad arguments"
    except RunError as exc:
        error = str(exc)
    except Exception as exc:  # fail closed; name the place, not the message
        frame = traceback.extract_tb(exc.__traceback__)[-1]
        error = (f"internal error: {type(exc).__name__} at "
                 f"{Path(frame.filename).name}:{frame.lineno}")
    text = render_summary(result, error)
    try:
        if summary:
            with open(summary, "a", encoding="utf-8") as out:
                out.write(text)
        if result is not None:
            _print_untrusted(result["text"])
        for line in annotations_for(result, error):
            print(line)
        if error is not None:
            print(f"security-review check failed: {neutralise_mentions(error)}")
    except Exception:
        return EXIT_FAIL
    return EXIT_FAIL if error is not None else result["conclusion"]


if __name__ == "__main__":
    # Output carries a zero-width joiner after every `@` (neutralise_mentions). Without UTF-8
    # mode, Python on Windows writes a pipe in the locale code page (cp1252), which cannot
    # encode it, so the driver crashed with exit 1 on Windows (pytest-windows on PR #52).
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
