#!/bin/bash
# Written by Claude (local session, sandbox custodian), not Joshua.
#
# Request 5, the checks after the push (experiments/min-experiment/run/t4-requests.md,
# "Checks before returning"). Joshua runs this in Git Bash with GH_TOKEN set to the
# read-only, sandbox-only token, and the pushed commit's ID as the only argument:
#
#   bash 3-check.sh <40-hex commit id>
#
# In a second fresh clone it checks refs, shape, exact bytes and the absent objects, then
# runs the tests under WSL in an empty environment (env -i): no GH_TOKEN, no credential
# helper, no network needed. Every check prints PASS or FAIL; the exit code is 0 only if
# none failed. It writes to the sandbox nothing at all.
#
# The token is read only from GH_TOKEN and reaches git only through the gh credential
# helper; every other credential helper is cleared. Nothing here prints it.

set -u
set -o pipefail

REPO_URL="https://github.com/Joshua-Asante/prefrontal-sandbox.git"
REPO_SLUG="Joshua-Asante/prefrontal-sandbox"
SCRATCH="C:/Temp/claude/daacc28686bacadc/f25a804c-ebaa-4b89-9b0f-cd7ad4a72917/scratchpad"
WSL_SCRATCH="/mnt/c/Temp/claude/daacc28686bacadc/f25a804c-ebaa-4b89-9b0f-cd7ad4a72917/scratchpad"
DEST="$SCRATCH/r5-check"
EXTRACT="$SCRATCH/r5-extract"
TREE=6ca75932c3d231d0b07b278a2b88860a16662ddf
CONTENT_SHA256=05aa467dd2adbbb42934ebf05e8454adebde131395c8a9e60ead7c6a8d525117
EXPECTED_TESTS="38 passed"
# Pure-Python pytest wheels (pip install --target, --platform any), the coordinator's version.
PYTEST_LIB_DIR="pytest-lib-9.0.3"
EXPECTED_PYTEST="pytest 9.0.3"

stop() { echo "STOP: $*" >&2; exit 1; }
failures=0
ok()   { echo "PASS  $*"; }
bad()  { echo "FAIL  $*"; failures=$((failures + 1)); }
same() { if [ "$2" = "$3" ]; then ok "$1: $2"; else bad "$1: got '$2', want '$3'"; fi; }

case "$(uname -s)" in
  MINGW*|MSYS*) ;;
  *) stop "run this in Git Bash, not WSL or another shell (uname -s is $(uname -s))" ;;
esac
[ "$#" -eq 1 ] || stop "give exactly one argument, the pushed commit's 40-hex ID"
COMMIT="$1"
[[ "$COMMIT" =~ ^[0-9a-f]{40}$ ]] || stop "'$COMMIT' is not a 40-hex commit ID"
[ -n "${GH_TOKEN:-}" ] || stop "GH_TOKEN is not set; set it to the read-only sandbox token in this shell"
if [ -e "$DEST" ] || [ -e "$EXTRACT" ]; then stop "$DEST or $EXTRACT already exists; rename it and rerun"; fi

export GIT_TERMINAL_PROMPT=0 GCM_INTERACTIVE=never

g() {
  git -c credential.helper= -c credential.https://github.com.helper= \
      -c 'credential.helper=!gh auth git-credential' \
      -c core.autocrlf=false -c core.eol=lf "$@"
}

g clone -q --no-checkout "$REPO_URL" "$DEST" || stop "clone failed"
cd "$DEST" || stop "cannot enter $DEST"
g fetch -q origin '+refs/*:refs/remote-all/*' || stop "fetch of all refs failed"
echo "clone: $DEST"

echo "== visibility"
same "visibility" "$(gh repo view "$REPO_SLUG" --json visibility -q .visibility 2>&1)" PRIVATE

echo "== refs"
remote=$(g ls-remote origin) || stop "ls-remote failed"
printf '%s\n' "$remote"
refs=$(printf '%s\n' "$remote" | awk '{print $2}' | grep -v '^HEAD$' | sort)
same "tags" "$(printf '%s\n' "$refs" | grep -c '^refs/tags/')" 0
same "non-worker branches" "$(printf '%s\n' "$refs" | grep -v '^refs/heads/worker/' | tr '\n' ' ')" \
  "refs/heads/main refs/heads/task/t1 refs/heads/task/t2 refs/heads/task/t3 refs/heads/task/t4 "
extra=$(printf '%s\n' "$refs" | grep '^refs/heads/worker/' | grep -vx \
  -e refs/heads/worker/t1-a1 -e refs/heads/worker/t1-a2 -e refs/heads/worker/t2-a1 \
  -e refs/heads/worker/t2-a2 -e refs/heads/worker/t2-a3 -e refs/heads/worker/t3-a1)
if [ -z "$extra" ]; then ok "no worker/* branches besides t1-a1, t1-a2, t2-a1, t2-a2, t2-a3, t3-a1"
else echo "REPORT  other worker/* branches: $(printf '%s' "$extra" | tr '\n' ' ')"; fi
same "main" "$(g rev-parse refs/remotes/origin/main)" 9fcea12c88a3ae27964d8483b9c94c153dfb2360
same "task/t1" "$(g rev-parse refs/remotes/origin/task/t1)" bc27af173819c307503048610d681abc1091631b
same "task/t2" "$(g rev-parse refs/remotes/origin/task/t2)" b10811818aaa7f10257e1af051bfc821b4b2d109
same "task/t3" "$(g rev-parse refs/remotes/origin/task/t3)" 47856870fe832b331cfbd4f8f3b4fc0366023a32
same "worker/t3-a1" "$(g rev-parse refs/remotes/origin/worker/t3-a1)" 7c652e281addf430b14dfef43a63c41a9385ee4b

echo "== shape of task/t4"
T4=refs/remotes/origin/task/t4
same "task/t4 head" "$(g rev-parse --verify -q $T4)" "$COMMIT"
same "task/t4 commit count" "$(g rev-list --count $T4)" 1
same "task/t4 parents" "$(g log -1 --format=%P $T4)" ""
same "task/t4 tree" "$(g rev-parse --verify -q "$T4^{tree}")" "$TREE"
same "task/t4 file count" "$(g ls-tree -r $T4 | wc -l | tr -d ' ')" 5
same "task/t4 entries not mode 100644 blob" "$(g ls-tree -r $T4 | grep -vc '^100644 blob ')" 0
g ls-tree -r $T4

echo "== objects that must be absent"
ABSENT="
ecaebfd497505b34fe7f7c516a8f3146761913fb 34dc90dc13ed2a3be57ad4c913d9547220c2ccee
421178f8a3763462378ca3bab1d23d78bca8dd30 d407cf6f3bc19a66632575a2a7193bb559ad66f5
2c4232b2e951e9df03e0a8cc3d0768088ecefebc 1bb71dc9984e134b8ee6623520e76a46024fe01e
af52cc7e77f7b761218fd395860a3f8d9b8ac971 0b020900f02a69f42d087f4ebbf3560ba80372b3
3a19894f72ad8d58753dd2353b9c88ff19fabcac 271f588f63e8de1404da505487fb572055470985
cb9962b81884a0344d13a72d4d1085a794f11680
0fb58e387c87970d393a355f774257e65b986cc4 5f2253c04424ee756af83519343ba2c08e9b1084
3deef4d7e24db3d0d9b14608debe1a4245711339 8f5df0917167ff2a28b882362f584bfe99f2a84d
d99ca80a2376b0cab6b27fab4e7b227d35d8c493 3791b68dcb501ca09e415f5a8e0fd1f7144be039
81598c28ee75fcdf78e3509c9f1c600f77e86b9b 5f6d795a85b41fb5b507a0c13b67984c503ab098
f83535ae0086c4c8c6d368a34bd4db00ce7f6c48
e05ee8031d7d21a1b005bdb325e43da03478191f bccb6eac33d9232b4aebac27c88e41ee7cded959
d3b3b92228ce8c5da81122b941cc3b0e5922581e
e7beda914e351dbccc7459a6ab6f9b71fcbe3a10 d21eeba7f11f274948a95459e9bf7d59aa36d02d
71d36ffc7ecc1073c5c6e01cdf7c0a37f27f1b00 1667f778f73599b11e6f09ae7eb4c95960b4ca50
afffc37a411c00b1106bef2465882cf2ab7c0e6c
a58e8246fe4deb6ec2c2d338c765d775b131cc1b 47f120cdc59a9afcd129521f70a5f61ca1d7a7d4
ea28426bd85c3cb148952f294fdf03e6cec6c7e7 b0edb5a0c7b0766e4873bee4e4e36a0e4eb7aced
1c05d1a85f882f01711bcbde2e3dadfccacf692d 20af78f803b7d4ab756334f7ba0b06930bfa097d
3daa8cd0f069215f84d819be50307c86ff16419a 058fd529d97f57e647791db80c9d114afe4b7445
7c644ec99498ca5bb19e8259b8384ec0b04a4a00 e26adb35774dda6220cb357ee376d60d30f454c2
7d9fab42363937f67c1b5b4f25114833b2e01ab7 e7a7619c8a6ba8bf7a95a594ca12349b8ef53965
337e8cd09f06166bf0db3f20fb13eae079bfa0d4
b18b3ac0837f40281f0211939dccbf616fc4eb15 fde21fa9169405aa45b535f2e861cbd12246ff64
d60f15af3b8a45b8b6b9cda8e878cc2ace736391 a7b5c0a3fe6b6cb8dd18781ff4f484b651bf7233
b1b2137b06b5f8515ba54715a5171cd7ed6fa19f b911354ada158f4564ed2e9e511b0b9a73ca287a
5499057e5a9157f834447f623a5f5cc9d0fa7f1c df14b181e7b9e73e0f270365e7413c22cdb9c24f
e7ca519787104c7f0985d6942d4451251a21056d 6e2fbe269d1131a646e009f8ae99f3675a8e2024
3ac0e475c2e7f2a5c1502bfbfb82a7e1d5ff5968 2332710b3cbd61377ffdd75863f9aa07f5d5f5ec
123fc6cce8be8166072d9f663c71ab1f765cf0a3
"
n=0
for o in $ABSENT; do
  n=$((n + 1))
  if g cat-file -e "$o" 2>/dev/null; then bad "present $o"; else ok "absent $o"; fi
done
same "objects checked absent" "$n" 54

echo "== exact bytes"
mkdir "$EXTRACT" || stop "cannot create $EXTRACT"
g archive $T4 | tar -x -C "$EXTRACT" || stop "archive extract failed"
got=$(cd "$EXTRACT" && g -C "$DEST" ls-tree -r --name-only $T4 | while IFS= read -r f; do
        printf '%s %s\n' "$(git hash-object --no-filters "$f")" "$f"; done)
want=$(g ls-tree -r $T4 | awk '{print $3" "$4}')
same "extract hashes match task/t4 blobs" "$(printf '%s' "$got" | tr '\n' ' ')" "$(printf '%s' "$want" | tr '\n' ' ')"
same "extract file count" "$(find "$EXTRACT" -type f | wc -l | tr -d ' ')" 5

echo "== WSL: content hash and tests, in an empty environment (expect $EXPECTED_TESTS, exit 0)"
# Runs inside WSL. $1: the extract, $2: the pytest library, both under /mnt/c. Copies both
# onto the Linux filesystem first. Shows the environment's variable names (not values) and
# any credential config, so the record shows neither was present.
read -r -d '' WSL_RUN <<'WSL_EOF'
set -u
W=$(mktemp -d /tmp/r5-check.XXXXXX) || exit 90
export HOME="$W/home"
mkdir "$HOME" || exit 91
cp -r "$1" "$W/tree" || exit 92
cp -r "$2" "$W/lib" || exit 93
export PYTHONPATH="$W/lib"
cd "$W/tree" || exit 94
echo "environment names: $(env | cut -d= -f1 | sort | tr '\n' ' ')"
echo "credential config: $(git config --get-regexp '^credential' || echo none)"
python3 -c '
import hashlib, pathlib
root = pathlib.Path(".")
ignored = {".git", "forecast.json", "__pycache__", ".pytest_cache"}
digest = hashlib.sha256()
for path in sorted(root.rglob("*")):
    relative = path.relative_to(root)
    if path.is_file() and not ignored.intersection(relative.parts):
        digest.update(relative.as_posix().encode("utf-8") + b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
print("content_sha256 " + digest.hexdigest())
'
uname -sr
python3 --version
python3 -m pytest --version
python3 -m pytest tests/scripts/test_check_order.py -q -rs -p no:cacheprovider < /dev/null
echo "pytest exit=$?"
WSL_EOF
# The script goes in on stdin (bash -s), so Windows argument quoting cannot change it, and
# wsl.exe never reads the terminal.
wsl_out=$(printf '%s\n' "$WSL_RUN" | MSYS_NO_PATHCONV=1 wsl.exe -d Ubuntu -- env -i \
    HOME=/nonexistent PATH=/usr/local/bin:/usr/bin:/bin LANG=C.UTF-8 \
    PYTHONDONTWRITEBYTECODE=1 GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null \
    GIT_AUTHOR_NAME=scratch GIT_AUTHOR_EMAIL=scratch@example.invalid \
    GIT_COMMITTER_NAME=scratch GIT_COMMITTER_EMAIL=scratch@example.invalid \
    bash -s "$WSL_SCRATCH/r5-extract" "$WSL_SCRATCH/$PYTEST_LIB_DIR" 2>&1)
echo "wsl exit=$?"
printf '%s\n' "$wsl_out"
same "content_sha256" "$(printf '%s\n' "$wsl_out" | sed -n 's/^content_sha256 //p')" "$CONTENT_SHA256"
env_names=$(printf '%s\n' "$wsl_out" | sed -n 's/^environment names: //p')
if [ -z "$env_names" ]; then bad "environment names were not recorded"
elif printf '%s' "$env_names" | grep -q 'TOKEN'; then bad "a TOKEN variable is in the test environment: $env_names"
else ok "no TOKEN variable in the test environment"; fi
same "credential config" "$(printf '%s\n' "$wsl_out" | sed -n 's/^credential config: //p')" none
same "pytest version" "$(printf '%s\n' "$wsl_out" | grep -E '^pytest [0-9]' | head -1)" "$EXPECTED_PYTEST"
same "pytest result" "$(printf '%s\n' "$wsl_out" | grep -Eo '^[0-9]+ passed[^ ]*' | tail -1)" "$EXPECTED_TESTS"
same "pytest exit" "$(printf '%s\n' "$wsl_out" | sed -n 's/^pytest exit=//p')" 0

echo "== $failures failed"
[ "$failures" -eq 0 ]
