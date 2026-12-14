#!/bin/bash
set +e
set -u
GROUP=${GROUP:-UNKNOWN}
mkdir -p /mnt/res
mount -o rw -L VBRES10 /mnt/res
LOG=/mnt/res/${GROUP}.log
exec > "$LOG" 2>&1
SZ=/mnt/b/7zzs
DS=/mnt/b/dataset.bin
PY=/mnt/b/fixed_compute.py
echo "START_GUEST $(date -Is) group=$GROUP nproc=$(nproc) dataset_bytes=$(stat -c%s "$DS")"
for t in 1 4; do
  echo "WARMUP_COMPRESS_MMT$t"
  rm -f /tmp/vbcomp-warm.7z
  "$SZ" a -t7z -mx=5 "-mmt=$t" -bso0 -bsp0 -y /tmp/vbcomp-warm.7z "$DS" >/tmp/vbcomp-warm.log 2>&1
  i=1
  while [ "$i" -le 10 ]; do
    out=/tmp/vbcomp-${GROUP}-${t}-${i}.7z
    raw=/tmp/vbcomp-${GROUP}-${t}-${i}.log
    rm -f "$out"
    start=$(date +%s%N)
    "$SZ" a -t7z -mx=5 "-mmt=$t" -bso0 -bsp0 -y "$out" "$DS" >"$raw" 2>&1
    rc=$?
    end=$(date +%s%N)
    ms=$(( (end-start)/1000000 ))
    bytes=$(stat -c%s "$out" 2>/dev/null)
    echo "RESULT group=$GROUP 7Z_COMPRESS_MMT$t REP=$i RC=$rc WALL_MS=$ms ARCHIVE_BYTES=$bytes"
    rm -f "$out" "$raw"
    i=$((i+1))
  done
done
echo WARMUP_FIXED_COMPUTE
taskset -c 0 python3 "$PY" 4000000 >/dev/null 2>&1
i=1
while [ "$i" -le 10 ]; do
  result=$(taskset -c 0 python3 "$PY" 4000000)
  echo "RESULT group=$GROUP FIXED_COMPUTE REP=$i $result"
  i=$((i+1))
done
echo "DONE_GUEST $(date -Is) group=$GROUP"
sync
exec >/dev/ttyS0 2>&1
umount /mnt/res
poweroff -f
