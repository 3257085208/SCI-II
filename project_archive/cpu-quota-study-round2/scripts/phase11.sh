#!/bin/bash
# phase11.sh -- application tail-latency runs (after the phase10 chain).
set -u
cd /root/cpu-quota-study-round2
PY=/root/cpu-quota-study/tools/python/bin/python3
while ! grep -q '\[batch2\] all done' logs/batch2.log 2>/dev/null; do sleep 10; done
echo '[p11] starting'
for cond in normal shifted; do
  for rate in 50 100 150; do
    for rep in 1 2 3; do
      out=data/raw/p11_app/${cond}_${rate}_${rep}
      if [ -d "$out" ]; then continue; fi
      if [ "$cond" = shifted ]; then LATE=10; else LATE=-1; fi
      $PY scripts/app_experiment.py --rate $rate --duration 15 --out $out --id app_${cond}_${rate}_${rep} --late-ms $LATE >> logs/p11.log 2>&1
      echo "[p11] $cond $rate rep$rep done" >> logs/p11.log
    done
  done
done
$PY analysis/app_analyze.py data/raw/p11_app >> logs/p11.log 2>&1
echo '[p11] all done'
