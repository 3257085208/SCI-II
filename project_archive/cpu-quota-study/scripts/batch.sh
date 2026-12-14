#!/bin/bash
# batch.sh -- run the planned experiment phases back to back on the server.
set -u
cd /root/cpu-quota-study
PY=./tools/python/bin/python3
wait_for() {
  local pat="$1"
  while pgrep -f "$pat" > /dev/null 2>&1; do sleep 5; done
}
echo "[batch] waiting for base batch"; wait_for 'controller.py --plan configs/base.json'
echo "[batch] base done, starting phase4"
$PY scripts/controller.py --plan configs/phase4_history.json --out data/raw/phase4_h1 --monitor --clean > logs/phase4_h1.log 2>&1
echo "[batch] phase4 done, starting phase5"
$PY scripts/controller.py --plan configs/phase5_cycles.json --out data/raw/phase5_c1 --monitor --clean > logs/phase5_c1.log 2>&1
echo "[batch] phase5 done"
$PY analysis/analyze.py data/raw/phase4_h1 data/processed/phase4_h1
$PY analysis/analyze.py data/raw/phase5_c1 data/processed/phase5_c1
echo "[batch] all done"
