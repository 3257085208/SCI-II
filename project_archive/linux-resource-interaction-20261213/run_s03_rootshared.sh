#!/bin/bash
set -Eeuo pipefail
D=/root/exp/ri_20261213
CG=/sys/fs/cgroup/ri_s03_rootshared_$$
mkdir "$CG"; echo +cpu +memory +io +pids > "$CG/cgroup.subtree_control"
exec > >(tee -a "$D/s03_rootshared.log") 2>&1
cleanup(){ for c in "$CG"/*; do [ -d "$c" ] && rmdir "$c" 2>/dev/null || true; done; rmdir "$CG" 2>/dev/null || true; rm -f "$D/s03-root-shared.bin" "$D/s03-root-go"; }
trap cleanup EXIT
mkcg(){ local c="$CG/$1"; mkdir "$c"; echo 268435456 > "$c/memory.max"; echo 201326592 > "$c/memory.high"; echo 0 > "$c/memory.swap.max"; echo '100000 100000' > "$c/cpu.max"; echo '8:0 rbps=max wbps=4194304 riops=max wiops=max' > "$c/io.max"; echo "$c"; }
run_bg(){ local c=$1 log=$2; shift 2; timeout --signal=TERM 30 bash -c 'cg=$1; shift; echo $BASHPID > "$cg/cgroup.procs"; exec "$@"' _ "$c" "$@" > "$log" 2>&1 & LAST_PID=$!; }
wb(){ awk '$1=="8:0"{for(i=1;i<=NF;i++)if($i~/^wbytes=/){split($i,a,"=");print a[2]}}' "$1"; }
a=$(mkcg A); b=$(mkcg B); f="$D/s03-root-shared.bin"; gate="$D/s03-root-go"
truncate -s 33554432 "$f"; rm -f "$gate" "$D/s03-root-A.log" "$D/s03-root-B.log"
root0=$(wb /sys/fs/cgroup/io.stat); ca0=$(wb "$a/io.stat"); cb0=$(wb "$b/io.stat")
run_bg "$a" "$D/s03-root-A.log" python3 "$D/worker.py" io "$f" 16777216 0 "$gate" keep; pa=$LAST_PID
run_bg "$b" "$D/s03-root-B.log" python3 "$D/worker.py" io "$f" 16777216 16777216 "$gate" keep; pb=$LAST_PID
sleep .2; touch "$gate"; wait "$pa"; wait "$pb"
root1=$(wb /sys/fs/cgroup/io.stat); ca1=$(wb "$a/io.stat"); cb1=$(wb "$b/io.stat")
cat "$D/s03-root-A.log" "$D/s03-root-B.log"
echo "S03 root-created shared deltas: root_wbytes=$((root1-root0)) A_wbytes=$((ca1-ca0)) B_wbytes=$((cb1-cb0))"
rmdir "$a" "$b"
