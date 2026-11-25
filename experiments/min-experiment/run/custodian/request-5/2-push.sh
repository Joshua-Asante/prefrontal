#!/bin/bash
# Written by Claude (local session, sandbox custodian), not Joshua.
#
# Request 5, the push (experiments/min-experiment/run/t4-requests.md, step 4). Joshua runs
# this in Git Bash with GH_TOKEN set to the sandbox-only token that can push, and the built
# commit's ID as the only argument:
#
#   bash 2-push.sh <40-hex commit id>
#
# In a fresh clone of the sandbox it repeats step 1's checks, fetches only the built commit
# from the custodian's First Passage scratch clone, checks the commit's ID, tree, author,
# message and lack of a parent, and then creates task/t4 with a create-only push: the empty
# lease value refuses the push if task/t4 already exists. It proves creation two ways, both
# kept in the output: the porcelain line reports a new branch, and ls-remote afterwards
# prints exactly the commit. Anything else is a failure, and the exit code is not 0.
#
# The token is read only from GH_TOKEN and reaches git only through the gh credential
# helper; every other credential helper is cleared. Nothing here prints it.

set -u
set -o pipefail

REPO_URL="https://github.com/Joshua-Asante/prefrontal-sandbox.git"
SCRATCH="C:/Temp/claude/daacc28686bacadc/f25a804c-ebaa-4b89-9b0f-cd7ad4a72917/scratchpad"
FP_SCRATCH="$SCRATCH/fp-scratch"
DEST="$SCRATCH/r5-push"
WORKER_T3_A1=7c652e281addf430b14dfef43a63c41a9385ee4b
WORKER_BLOB=d4118c0b3702c93f69630b12dc83e6d8c08cc958
TREE=6ca75932c3d231d0b07b278a2b88860a16662ddf
IDENT="sandbox <sandbox@example.invalid>"

stop() { echo "STOP: $*. Nothing pushed." >&2; exit 1; }
pass() { echo "PASS  $*"; }

case "$(uname -s)" in
  MINGW*|MSYS*) ;;
  *) stop "run this in Git Bash, not WSL or another shell (uname -s is $(uname -s))" ;;
esac
[ "$#" -eq 1 ] || stop "give exactly one argument, the built commit's 40-hex ID"
COMMIT="$1"
[[ "$COMMIT" =~ ^[0-9a-f]{40}$ ]] || stop "'$COMMIT' is not a 40-hex commit ID"
[ -n "${GH_TOKEN:-}" ] || stop "GH_TOKEN is not set; set it to the sandbox token that can push"
[ -e "$DEST" ] && stop "$DEST already exists; rename it and rerun"
[ -d "$FP_SCRATCH/.git" ] || stop "no scratch clone at $FP_SCRATCH"

export GIT_TERMINAL_PROMPT=0 GCM_INTERACTIVE=never

g() {
  git -c credential.helper= -c credential.https://github.com.helper= \
      -c 'credential.helper=!gh auth git-credential' \
      -c core.autocrlf=false -c core.eol=lf "$@"
}

g clone -q --no-checkout "$REPO_URL" "$DEST" || stop "clone failed"
cd "$DEST" || stop "cannot enter $DEST"
echo "clone: $DEST"

# Step 1's checks again, on this clone.
got=$(g rev-parse --verify -q refs/remotes/origin/worker/t3-a1)
[ "$got" = "$WORKER_T3_A1" ] || stop "refs/remotes/origin/worker/t3-a1 is '$got', want $WORKER_T3_A1"
pass "refs/remotes/origin/worker/t3-a1 at $got"
got=$(g rev-parse --verify -q refs/remotes/origin/worker/t3-a1:scripts/check_order.py)
[ "$got" = "$WORKER_BLOB" ] || stop "worker/t3-a1:scripts/check_order.py is '$got', want $WORKER_BLOB"
pass "worker/t3-a1:scripts/check_order.py is blob $got"
listing=$(g ls-remote origin refs/heads/task/t4) || stop "ls-remote failed"
[ -z "$listing" ] || stop "task/t4 already exists: $listing"
pass "task/t4 does not exist"

# Only the built commit, by ID, from the local scratch clone. No ref is fetched.
g fetch -q --no-tags "$FP_SCRATCH" "$COMMIT" || stop "could not fetch $COMMIT from $FP_SCRATCH"
got=$(g rev-parse --verify -q FETCH_HEAD)
[ "$got" = "$COMMIT" ] || stop "fetched '$got', want $COMMIT"
got=$(g rev-parse --verify -q "$COMMIT^{tree}")
[ "$got" = "$TREE" ] || stop "tree is '$got', want $TREE"
got=$(g log -1 --format=%P "$COMMIT")
[ -z "$got" ] || stop "the commit has a parent: $got"
got=$(g log -1 --format='%an <%ae>|%cn <%ce>|%s' "$COMMIT")
[ "$got" = "$IDENT|$IDENT|Task tree" ] || stop "author, committer or message is '$got'"
pass "built commit $COMMIT: tree $TREE, no parent, $IDENT, message 'Task tree'"

echo "== pushing $COMMIT as task/t4 (create-only)"
out=$(g push --no-tags --porcelain --force-with-lease=refs/heads/task/t4: origin \
        "$COMMIT:refs/heads/task/t4" 2>&1)
code=$?
printf '%s\n' "$out"
echo "push exit=$code"
[ "$code" -eq 0 ] || { echo "FAIL  push exit $code" >&2; exit 1; }

want_line=$(printf '*\t%s:refs/heads/task/t4\t[new branch]' "$COMMIT")
if printf '%s\n' "$out" | grep -qxF -- "$want_line"; then
  pass "porcelain reports a new branch"
else
  echo "FAIL  no porcelain line '$want_line'" >&2; exit 1
fi

after=$(g ls-remote origin refs/heads/task/t4) || { echo "FAIL  ls-remote after the push failed" >&2; exit 1; }
echo "ls-remote: $after"
if [ "$after" = "$(printf '%s\trefs/heads/task/t4' "$COMMIT")" ]; then
  pass "ls-remote prints exactly $COMMIT for refs/heads/task/t4"
else
  echo "FAIL  ls-remote does not show exactly $COMMIT" >&2; exit 1
fi
echo "DONE  task/t4 created at $COMMIT"
