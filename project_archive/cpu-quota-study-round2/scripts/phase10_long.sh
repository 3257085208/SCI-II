#!/bin/bash
# phase10_long.sh -- long-window stability runs after the trace phase.
set -u
cd /root/cpu-quota-study-round2
PY=/root/cpu-quota-study/tools/python/bin/python3
while ! grep -q '\[trace\] all done' logs/trace.log 2>/dev/null; do sleep 10; done
echo '[long] starting'
$PY scripts/controller2.py --plan configs/phase10_long.json --out data/raw/p10_long --monitor > logs/p10_long.log 2>&1
$PY analysis/analyze_runs.py data/raw/p10_long data/processed/p10_long.csv >> logs/p10_long.log 2>&1
echo '[long] all done'
