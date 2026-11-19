#!/bin/bash
# usage: run_icount_jobs.sh JOBFILE OUTFILE  ; JOBFILE lines: label tree py split bench mode rep
# Runs the registered icount command for each job, at most 2 at once, from $S.
# Exits non-zero if $S is missing or any job fails (valgrind or the measured
# program exits non-zero, or no "I refs" line is found); a failed job still
# writes a FAIL line to OUTFILE.
set -uo pipefail
S=${S:-/tmp/claude-0/-home-user-prefrontal/f1378df8-e4d0-59aa-a934-16f14ea6b141/scratchpad}
cd "$S" || { echo "run_icount_jobs: cannot cd to $S" >&2; exit 2; }
one() {
  read -r label tree py split bench mode rep <<<"$1"
  out=$(PYTHONHASHSEED=0 valgrind --tool=cachegrind --cache-sim=no --cachegrind-out-file=/dev/null \
       "$S/venv$py/bin/python" "$S/harness/icount.py" --src "$tree" --workload "$S/data/split/$split.json" \
       --bench "$bench" --mode "$mode" 2>&1)
  rc=$?
  ir=$(awk '/I *refs/ {gsub(",","",$4); print $4}' <<<"$out")
  if [ "$rc" -ne 0 ] || [ -z "$ir" ]; then
    echo "$label $py $split $bench $mode $rep FAIL $(date -u +%H:%M:%S)"
    echo "run_icount_jobs: job failed (rc=$rc): $1" >&2
    return 1
  fi
  echo "$label $py $split $bench $mode $rep $ir $(date -u +%H:%M:%S)"
}
export -f one; export S
grep -v '^#' "$1" | xargs -P2 -I{} bash -c 'one "$@"' _ {} >> "$2"
