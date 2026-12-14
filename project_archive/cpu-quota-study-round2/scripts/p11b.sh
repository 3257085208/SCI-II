#!/bin/bash
# p11b.sh -- saturated application runs with a heavier per-request CPU cost.
set -u
cd /root/cpu-quota-study-round2
PY=/root/cpu-quota-study/tools/python/bin/python3
while pgrep -f 'phase11.sh' > /dev/null 2>&1; do sleep 3; done
echo '[p11b] starting'
for cond in normal shifted; do
  for rate in 60 100 140; do
    for rep in 1 2; do
      out=data/raw/p11b_app/${cond}_${rate}_${rep}
      if [ -d "$out" ]; then continue; fi
      if [ "$cond" = shifted ]; then LATE=10; else LATE=-1; fi
      $PY scripts/app_experiment.py --rate $rate --duration 20 --iters 1800000 --out $out --id appb_${cond}_${rate}_${rep} --late-ms $LATE >> logs/p11b.log 2>&1
      echo "[p11b] $cond $rate rep$rep done" >> logs/p11b.log
    done
  done
done
echo '[p11b] all done'
