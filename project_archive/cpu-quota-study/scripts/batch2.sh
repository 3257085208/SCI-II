#!/bin/bash
# batch2.sh -- phase 6 after the phase 4/5 chain finishes.
set -u
cd /root/cpu-quota-study
PY=./tools/python/bin/python3
while ! grep -q '\[batch\] all done' logs/batch.log 2>/dev/null; do sleep 10; done
echo "[batch2] phase4/5 finished, starting phase6 probe"
$PY scripts/controller.py --plan configs/phase6_probe.json --out data/raw/phase6_probe --monitor --clean > logs/phase6_probe.log 2>&1
echo "[batch2] probe done, starting verification (80 runs)"
$PY scripts/controller.py --plan configs/phase6_verify.json --out data/raw/phase6_verify --monitor --clean > logs/phase6_verify.log 2>&1
echo "[batch2] verify done, analysing"
$PY analysis/analyze.py data/raw/base_b1 data/processed/base_b1
$PY analysis/analyze.py data/raw/phase6_probe data/processed/phase6_probe
$PY analysis/analyze.py data/raw/phase6_verify data/processed/phase6_verify
echo "[batch2] all done"
