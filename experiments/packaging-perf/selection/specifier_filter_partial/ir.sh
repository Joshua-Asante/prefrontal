#!/bin/bash
# usage: ir.sh SRC N PASSES [python]
S=/tmp/claude-0/-home-user-prefrontal/f1378df8-e4d0-59aa-a934-16f14ea6b141/scratchpad
P=${4:-$S/venv313/bin/python}
PYTHONHASHSEED=0 valgrind --tool=cachegrind --cache-sim=no --cachegrind-out-file=/dev/null $P $S/scratch/profile-specifier_filter/drv.py $1 $2 $3 2>&1 | grep "I *refs" | awk '{gsub(",","",$4); print $4}'
