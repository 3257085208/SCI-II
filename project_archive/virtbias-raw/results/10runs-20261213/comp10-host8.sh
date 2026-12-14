#!/bin/bash
set +e
set -u
OUT=/root/results/virtbias10-20261213/host-8m.log
SZ=/root/http/7zstatic/7zzs
DS=/root/bench/vm/run10_media/dataset.bin
exec > >(tee "$OUT") 2>&1
echo "START_HOST $(date -Is) nproc=$(nproc) dataset_bytes=$(stat -c%s "$DS")"
for t in 1 4; do
  echo "WARMUP_COMPRESS_MMT$t"
  rm -f /tmp/vbcomp-warm.7z
  "$SZ" a -t7z -mx=5 "-mmt=$t" -bso0 -bsp0 -y /tmp/vbcomp-warm.7z "$DS" >/tmp/vbcomp-warm.log 2>&1
  for i in $(seq 1 10); do
    out=/tmp/vbcomp-host8-${t}-${i}.7z
    raw=/tmp/vbcomp-host8-${t}-${i}.log
    rm -f "$out"
    start=$(date +%s%N)
    "$SZ" a -t7z -mx=5 "-mmt=$t" -bso0 -bsp0 -y "$out" "$DS" >"$raw" 2>&1
    rc=$?
    end=$(date +%s%N)
    ms=$(( (end-start)/1000000 ))
    bytes=$(stat -c%s "$out" 2>/dev/null)
    echo "RESULT 7Z_COMPRESS_MMT$t REP=$i RC=$rc WALL_MS=$ms ARCHIVE_BYTES=$bytes"
    rm -f "$out" "$raw"
  done
done
echo WARMUP_FIXED_COMPUTE
taskset -c 0 python3 /root/bench/files/fixed_compute.py 4000000 >/dev/null
for i in $(seq 1 10); do
  result=$(taskset -c 0 python3 /root/bench/files/fixed_compute.py 4000000)
  echo "RESULT FIXED_COMPUTE REP=$i $result"
done
echo "DONE_HOST $(date -Is)"
