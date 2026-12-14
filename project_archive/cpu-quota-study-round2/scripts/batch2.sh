#!/bin/bash
# batch2.sh -- run Phase 9 sweep and Phase 10 batches after the Phase 8 screening.
set -u
cd /root/cpu-quota-study-round2
PY=/root/cpu-quota-study/tools/python/bin/python3
wait_for() { while pgrep -f "$1" > /dev/null 2>&1; do sleep 5; done; }
wait_for 'controller2.py --plan configs/phase8_screen.json'
echo '[batch2] phase8 done'
$PY scripts/controller2.py --plan configs/phase9_sweep.json   --out data/raw/p9_sweep   --monitor > logs/p9_sweep.log 2>&1
echo '[batch2] p9 done'
$PY scripts/controller2.py --plan configs/phase10_periods.json --out data/raw/p10_periods --monitor > logs/p10_periods.log 2>&1
echo '[batch2] p10 periods done'
$PY scripts/controller2.py --plan configs/phase10_quotas.json  --out data/raw/p10_quotas  --monitor > logs/p10_quotas.log 2>&1
echo '[batch2] p10 quotas done'
$PY scripts/controller2.py --plan configs/phase10_layers.json  --out data/raw/p10_layers  --monitor > logs/p10_layers.log 2>&1
echo '[batch2] p10 layers done'
for b in p9_sweep p10_periods p10_quotas p10_layers; do
  $PY analysis/analyze_runs.py data/raw/$b data/processed/$b.csv > logs/analyze_$b.log 2>&1
done
echo '[batch2] all done'
