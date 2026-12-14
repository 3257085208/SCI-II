#!/bin/bash
set -Eeuo pipefail
D=/root/exp/ri_20261213
CG=/sys/fs/cgroup/ri_20261213_$$
LOG=$D/raw.log
mkdir "$CG"
echo +cpu +memory +io +pids > "$CG/cgroup.subtree_control"
exec > >(tee -a "$LOG") 2>&1
cleanup() {
  for c in "$CG"/*; do [ -d "$c" ] && rmdir "$c" 2>/dev/null || true; done
  rmdir "$CG" 2>/dev/null || true
  rm -f "$D"/s02-*.bin "$D"/s03-*.bin "$D"/s03-shared.bin "$D"/s03-go
}
trap cleanup EXIT
mkcg() {
  local name=$1 mem=$2 high=$3 quota=$4 io_limit=${5:-}
  local c="$CG/$name"
  mkdir "$c"
  echo "$mem" > "$c/memory.max"
  echo "$high" > "$c/memory.high"
  echo 0 > "$c/memory.swap.max"
  echo "$quota 100000" > "$c/cpu.max"
  echo 64 > "$c/pids.max"
  if [ -n "$io_limit" ]; then echo "$io_limit" > "$c/io.max"; fi
  echo "$c"
}
run_cg() {
  local c=$1; shift
  timeout --signal=TERM 90 bash -c 'cg=$1; shift; echo $BASHPID > "$cg/cgroup.procs"; exec "$@"' _ "$c" "$@"
}
run_bg() {
  local c=$1 log=$2; shift 2
  timeout --signal=TERM 90 bash -c 'cg=$1; shift; echo $BASHPID > "$cg/cgroup.procs"; exec "$@"' _ "$c" "$@" > "$log" 2>&1 &
  echo $!
}
memval() { awk -v k="$2" '$1==k {print $2}' "$1/memory.stat"; }

printf '\n=== S04 CPU quota fixed parallel work ===\n'
for quota in 50000 100000 150000; do
  name="s04_$quota"; c=$(mkcg "$name" 536870912 402653184 "$quota")
  rep=1
  while [ "$rep" -le 3 ]; do
    printf 'S04 quota=%s%% rep=%s ' "$((quota/1000))" "$rep"
    run_cg "$c" python3 "$D/worker.py" parallel 2000000 4
    awk '/usage_usec|nr_throttled|throttled_usec/{printf "%s=%s ",$1,$2} END{print ""}' "$c/cpu.stat"
    rep=$((rep+1))
  done
  rmdir "$c"
done

printf '\n=== S02 shared file cache / reader order ===\n'
A=$(mkcg s02_A 268435456 201326592 100000)
B=$(mkcg s02_B 268435456 201326592 100000)
run_cg "$CG/s02_A" python3 "$D/worker.py" make "$D/s02-first.bin" 33554432
run_cg "$CG/s02_A" python3 "$D/worker.py" make "$D/s02-reverse.bin" 33554432
read_one() {
  local label=$1 cg=$2 file=$3
  local bef cur
  bef=$(memval "$cg" file)
  printf 'S02 %s group=%s file_before=%s ' "$label" "$(basename "$cg")" "$bef"
  run_cg "$cg" python3 "$D/worker.py" read "$file"
  cur=$(memval "$cg" file)
  printf 'S02 %s group=%s file_after=%s delta=%s memory_current=' "$label" "$(basename "$cg")" "$cur" "$((cur-bef))"
  cat "$cg/memory.current"
}
read_one first_reader_A "$A" "$D/s02-first.bin"
read_one second_reader_B "$B" "$D/s02-first.bin"
read_one first_reader_B "$B" "$D/s02-reverse.bin"
read_one second_reader_A "$A" "$D/s02-reverse.bin"
rmdir "$A" "$B"

printf '\n=== S03 io.max attribution independent vs shared file ===\n'
hex=$(stat -c '%t:%T' /dev/sda); maj=$((16#${hex%:*})); min=$((16#${hex#*:})); dev="$maj:$min"
limit="${dev} rbps=max wbps=4194304 riops=max wiops=max"
echo "S03 device=$dev io.max=$limit"
io_run() {
  local mode=$1
  local a b patha pathb offa offb
  a=$(mkcg "s03_${mode}_A" 268435456 201326592 100000 "$limit")
  b=$(mkcg "s03_${mode}_B" 268435456 201326592 100000 "$limit")
  if [ "$mode" = independent ]; then patha="$D/s03-A.bin"; pathb="$D/s03-B.bin"; offa=0; offb=0; else patha="$D/s03-shared.bin"; pathb="$D/s03-shared.bin"; offa=0; offb=16777216; truncate -s 33554432 "$patha"; fi
  rm -f "$D/s03-go" "$D/s03-A.log" "$D/s03-B.log"
  echo "S03 $mode before_A=$(cat "$a/io.stat" | tr '\n' ';') before_B=$(cat "$b/io.stat" | tr '\n' ';')"
  pa=$(run_bg "$a" "$D/s03-A.log" python3 "$D/worker.py" io "$patha" 16777216 "$offa" "$D/s03-go" "$([ "$mode" = independent ] && echo truncate || echo keep)")
  pb=$(run_bg "$b" "$D/s03-B.log" python3 "$D/worker.py" io "$pathb" 16777216 "$offb" "$D/s03-go" "$([ "$mode" = independent ] && echo truncate || echo keep)")
  sleep .2; touch "$D/s03-go"
  wait "$pa"; wait "$pb"
  cat "$D/s03-A.log" "$D/s03-B.log"
  echo "S03 $mode after_A=$(cat "$a/io.stat" | tr '\n' ';') after_B=$(cat "$b/io.stat" | tr '\n' ';')"
  rmdir "$a" "$b"
}
io_run independent
io_run shared
printf '\nCORE_EXPERIMENTS_DONE\n'
