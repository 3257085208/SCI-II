#!/bin/bash
# trace3_batch.sh -- Phase 5: traced runs for each configuration.
set -u
cd /root/cpu-quota-study-round3
PY=/root/cpu-quota-study/tools/python/bin/python3
mkdir -p traces3
for i in 1 2; do $PY scripts/trace3.py --id a$i --parent-max '50000 100000' --child-max '25000 50000' --out traces3/a$i >> logs/trace3.log 2>&1; done
for i in 1 2 3 4 5 6; do $PY scripts/trace3.py --id b$i --parent-max '50000 100000' --child-max '25500 50000' --out traces3/b$i >> logs/trace3.log 2>&1; done
for i in 1 2; do $PY scripts/trace3.py --id c$i --parent-max '50000 100000' --child-max 'max 100000' --out traces3/c$i >> logs/trace3.log 2>&1; done
echo '[trace3] all done' >> logs/trace3.log