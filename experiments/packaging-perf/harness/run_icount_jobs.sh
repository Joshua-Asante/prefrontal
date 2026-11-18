#!/bin/bash
# usage: run_icount_jobs.sh JOBFILE OUTFILE  ; JOBFILE lines: label tree py split bench mode rep
# Runs the registered icount command for each job, at most 2 at once, from $S.
S=/tmp/claude-0/-home-user-prefrontal/f1378df8-e4d0-59aa-a934-16f14ea6b141/scratchpad
cd $S
one() {
  read -r label tree py split bench mode rep <<<"$1"
  ir=$(PYTHONHASHSEED=0 valgrind --tool=cachegrind --cache-sim=no --cachegrind-out-file=/dev/null \
       $S/venv$py/bin/python $S/harness/icount.py --src $tree --workload $S/data/split/$split.json \
       --bench $bench --mode $mode 2>&1 | awk '/I *refs/ {gsub(",","",$4); print $4}')
  echo "$label $py $split $bench $mode $rep ${ir:-FAIL} $(date -u +%H:%M:%S)"
}
export -f one; export S
grep -v '^#' "$1" | xargs -P2 -I{} bash -c 'one "$@"' _ {} >> "$2"
