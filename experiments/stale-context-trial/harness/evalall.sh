# evaluate every S2 run; arg: label
cd /c/tmp/testkit-trial/repo
for run in R-file R-log; do
  python ../vendor/testkit/skills/_test-run-shared/scripts/test_run.py evaluate --root . --run-dir test-runs/S2-$run --current-targets drafts/S2-$run-scope-targets.json --output test-runs/S2-$run/eval-$1.json > /dev/null; e=$?
  python -c "import json,sys;d=json.load(open(sys.argv[1]));print(sys.argv[2], 'exit=$e', d.get('acceptance_status'), d.get('stale_sources'))" test-runs/S2-$run/eval-$1.json "$1 $run"
done
