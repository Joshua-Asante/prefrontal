#!/bin/bash
# Written by Claude (local session, sandbox custodian), not Joshua.
#
# Request 5, step 1 (experiments/min-experiment/run/t4-requests.md): a read-only fresh
# clone of the sandbox, so the custodian can copy one blob from it. Joshua runs this in Git
# Bash with GH_TOKEN set to the read-only, sandbox-only token. It writes to the sandbox
# nothing at all: it runs only clone, rev-parse and ls-remote.
#
# Checks, and stops on the first that fails:
#   - refs/remotes/origin/worker/t3-a1 is at 7c652e281addf430b14dfef43a63c41a9385ee4b
#   - its scripts/check_order.py is blob d4118c0b3702c93f69630b12dc83e6d8c08cc958
#   - task/t4 does not exist on the sandbox
#
# The token is read only from GH_TOKEN and reaches git only through the gh credential
# helper; every other credential helper is cleared. Nothing here prints it.

set -u
set -o pipefail

REPO_URL="https://github.com/Joshua-Asante/prefrontal-sandbox.git"
SCRATCH="C:/Temp/claude/daacc28686bacadc/f25a804c-ebaa-4b89-9b0f-cd7ad4a72917/scratchpad"
DEST="$SCRATCH/r5-clone"
WORKER_T3_A1=7c652e281addf430b14dfef43a63c41a9385ee4b
WORKER_BLOB=d4118c0b3702c93f69630b12dc83e6d8c08cc958

stop() { echo "STOP: $*" >&2; exit 1; }
pass() { echo "PASS  $*"; }

case "$(uname -s)" in
  MINGW*|MSYS*) ;;
  *) stop "run this in Git Bash, not WSL or another shell (uname -s is $(uname -s))" ;;
esac
[ -n "${GH_TOKEN:-}" ] || stop "GH_TOKEN is not set; set it to the read-only sandbox token in this shell"
[ -e "$DEST" ] && stop "$DEST already exists; rename it and rerun"

export GIT_TERMINAL_PROMPT=0 GCM_INTERACTIVE=never

# Every git call goes through g: stored helpers cleared, then gh's helper, which reads
# GH_TOKEN; exact bytes, no line-ending conversion.
g() {
  git -c credential.helper= -c credential.https://github.com.helper= \
      -c 'credential.helper=!gh auth git-credential' \
      -c core.autocrlf=false -c core.eol=lf "$@"
}

g clone -q --no-checkout "$REPO_URL" "$DEST" || stop "clone failed"
cd "$DEST" || stop "cannot enter $DEST"
echo "clone: $DEST"

got=$(g rev-parse --verify -q refs/remotes/origin/worker/t3-a1)
[ "$got" = "$WORKER_T3_A1" ] || stop "refs/remotes/origin/worker/t3-a1 is '$got', want $WORKER_T3_A1"
pass "refs/remotes/origin/worker/t3-a1 at $got"

got=$(g rev-parse --verify -q refs/remotes/origin/worker/t3-a1:scripts/check_order.py)
[ "$got" = "$WORKER_BLOB" ] || stop "worker/t3-a1:scripts/check_order.py is '$got', want $WORKER_BLOB"
pass "worker/t3-a1:scripts/check_order.py is blob $got"

listing=$(g ls-remote origin refs/heads/task/t4) || stop "ls-remote failed"
[ -z "$listing" ] || stop "task/t4 already exists: $listing"
pass "task/t4 does not exist"

echo "DONE  step 1 checks passed; the custodian copies blob $WORKER_BLOB from $DEST"
