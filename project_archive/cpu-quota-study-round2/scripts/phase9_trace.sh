#!/bin/bash
# phase9_trace.sh -- tracing captures and overhead comparison.
set -u
cd /root/cpu-quota-study-round2
PY=/root/cpu-quota-study/tools/python/bin/python3
while ! grep -q '\[p11\] all done' logs/p11.log 2>/dev/null; do sleep 10; done
mkdir -p traces data/raw/trace
echo '[trace] starting'
for rep in 1 2 3; do
  $PY scripts/trace_run.py --out traces/notrace_$rep --id nt$rep --no-trace >> logs/trace.log 2>&1
done
for rep in 1 2 3 4 5 6; do
  LATE=$(( (rep-1)/2 * 10 ))
  $PY scripts/trace_run.py --out traces/trace_$rep --id tr$rep --late-ms $LATE >> logs/trace.log 2>&1
done
for d in traces/trace_*; do
  [ -f "$d/trace.txt" ] && $PY analysis/trace_analyze.py $d >> logs/trace.log 2>&1
done
echo '[trace] all done'
