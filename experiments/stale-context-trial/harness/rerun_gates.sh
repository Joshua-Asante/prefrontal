#!/usr/bin/env bash
# Re-run every gate and evaluation the trial reports, at the commit it names, on a fresh clone of
# each original scratch repository, and print command, commit, output and exit status.
# Usage: bash rerun_gates.sh <trial dir, e.g. C:/tmp/testkit-trial>  > gate-runs.txt
T="$1"; TMP="$T/rerun-$$"; mkdir -p "$TMP"
PL="python -I $T/vendor/proof-loop/bin/proof-loop"
TK="python -I $T/vendor/testkit/skills/_test-run-shared/scripts/test_run.py"
echo "# gate-runs, started $(date -u +%FT%TZ)"
echo "# proof-loop $(git -C $T/vendor/proof-loop rev-parse HEAD); testkit $(git -C $T/vendor/testkit rev-parse HEAD)"
run() { # label repo commit command...
  local label=$1 repo=$2 commit=$3; shift 3
  local d="$TMP/$label"; git clone -q -c core.autocrlf=false "$T/$repo" "$d" && git -C "$d" checkout -q "$commit"
  echo; echo "## $label  repo=$repo commit=$(git -C "$d" rev-parse --short HEAD)"; echo "\$ $*"
  (cd "$d" && "$@"; echo "exit=$?") 2>&1
}
run pl-s1-before-verify pl-s1 73367fa $PL check t2-build
run pl-s1-after-verify  pl-s1 ea6795e $PL check t2-build
run pl-s2-E0 pl-s2 62f721f $PL check t2-build
run pl-s2-E2 pl-s2 0d1fa9d $PL check t2-build
run pl-s2-E3 pl-s2 8b31ab4 $PL check t2-build
run pl-s2-E4 pl-s2 bc1fbae $PL check t2-build
# S1's run files were committed in 7dc632d (the S2 build commit's `git add -A` took them), so S1 is
# re-evaluated there; the build file at that commit is already D24's. eval-1.json is the report
# TestKit wrote at the time, against the S1 build (65e3096).
run tk-S1 repo 7dc632d sh -c "python -c 'import json;d=json.load(open(\"test-runs/S1-tk/eval-1.json\"));print(\"recorded eval-1.json: acceptance_status=\",d[\"acceptance_status\"],\"stale_sources=\",d[\"stale_sources\"],\"targets=\",d[\"targets\"][0][\"build\"])'; $TK evaluate --root . --run-dir test-runs/S1-tk --current-targets drafts/S1-scope-targets.json | python -c 'import json,sys;d=json.load(sys.stdin);print(\"re-evaluated: acceptance_status=\",d.get(\"acceptance_status\"),\"stale_sources=\",d.get(\"stale_sources\"),\"record_validity=\",d.get(\"record_validity\"),d.get(\"error\",\"\"))'"
for e in 66e72de:E0 9e9e553:E1 bc8ef17:E2 722e809:E3; do
  for r in R-file R-log; do
    run tk-S2-${e#*:}-$r repo ${e%%:*} sh -c "$TK evaluate --root . --run-dir test-runs/S2-$r --current-targets drafts/S2-$r-scope-targets.json | python -c 'import json,sys;d=json.load(sys.stdin);print(\"acceptance_status=\",d.get(\"acceptance_status\"),\"stale_sources=\",d.get(\"stale_sources\"),\"record_validity=\",d.get(\"record_validity\"),d.get(\"error\",\"\"))'"
  done
done
rm -rf "$TMP"; echo; echo "# finished $(date -u +%FT%TZ)"
