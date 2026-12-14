#!/bin/bash
# phase4.sh -- conditional quota/period extension.
set -u
cd /root/cpu-quota-study-round3
PY=/root/cpu-quota-study/tools/python/bin/python3
$PY scripts/controller3.py --plan configs/phase4_quotas.json --out data/raw/p4_quotas --monitor > logs/p4_quotas.log 2>&1
$PY analysis/analyze3.py data/raw/p4_quotas --runs-out data/processed/runs4_quotas.csv --sec-out data/processed/persecond4_quotas.csv >> logs/p4_quotas.log 2>&1
$PY scripts/controller3.py --plan configs/phase4_periods.json --out data/raw/p4_periods --monitor > logs/p4_periods.log 2>&1
$PY analysis/analyze3.py data/raw/p4_periods --runs-out data/processed/runs4_periods.csv --sec-out data/processed/persecond4_periods.csv >> logs/p4_periods.log 2>&1
echo '[phase4] all done' >> logs/p4_quotas.log