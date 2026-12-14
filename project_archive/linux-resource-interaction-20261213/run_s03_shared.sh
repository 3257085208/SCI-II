#!/bin/bash
set -Eeuo pipefail
D=/root/exp/ri_20261213
CG=/sys/fs/cgroup/ri_s03_shared_$$
LOG=$D/s03_shared.log
mkdir "$CG"
echo +cpu +memory +io +pids > "$CG/cgroup.subtree_control"
exec > >(tee "$LOG") 2>&1
cleanup(){ for c in "$CG"/*; do [ -d "$c" ] && rmdir "$c" 2>/dev/null || true; done; rmdir "$CG" 2>/dev/null || true; rm -f "$D/s03-go"; }
trap cleanup EXIT
mkcg(){ local c="$CG/$1"; mkdir "$c"; echo 268435456 > "$c/memory.max"; echo 201326592 > "$c/memory.high"; echo 0 > "$c/memory.swap.max"; echo '100000 100000' > "$c/cpu.max"; echo 64 > "$c/pids.max"; echo '8:0 rbps=max wbps=4194304 riops=max wiops=max' > "$c/io.max"; echo "$c"; }
run_bg(){ local c=$1 log=$2; shift 2; timeout --signal=TERM 90 bash -c 'cg=$1; shift; echo $BASHPID > "$cg/cgroup.procs"; exec "$@"' _ "$c" "$@" > "$log" 2>&1 & LAST_PID=$!; }
a=$(mkcg A); b=$(mkcg B)
shared="$D/s03-shared.bin"
truncate -s 33554432 "$shared"
rm -f "$D/s03-go" "$D/s03-shared-A.log" "$D/s03-shared-B.log"
echo "S03 shared before_A=$(cat "$a/io.stat" | tr '\n' ';') before_B=$(cat "$b/io.stat" | tr '\n' ';')"
run_bg "$a" "$D/s03-shared-A.log" python3 "$D/worker.py" io "$shared" 16777216 0 "$D/s03-go" keep
pa=$LAST_PID
run_bg "$b" "$D/s03-shared-B.log" python3 "$D/worker.py" io "$shared" 16777216 16777216 "$D/s03-go" keep
pb=$LAST_PID
sleep .2; touch "$D/s03-go"
wait "$pa"; wait "$pb"
cat "$D/s03-shared-A.log" "$D/s03-shared-B.log"
echo "S03 shared after_A=$(cat "$a/io.stat" | tr '\n' ';') after_B=$(cat "$b/io.stat" | tr '\n' ';')"
