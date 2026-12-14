#!/bin/bash
set -Eeuo pipefail
D=/root/exp/ri_20261213
CG=/sys/fs/cgroup/ri_s03_owner_$$
mkdir "$CG"; echo +cpu +memory +io +pids > "$CG/cgroup.subtree_control"
exec > >(tee -a "$D/s03_owner.log") 2>&1
cleanup(){ for c in "$CG"/*; do [ -d "$c" ] && rmdir "$c" 2>/dev/null || true; done; rmdir "$CG" 2>/dev/null || true; }
trap cleanup EXIT
mkcg(){ local c="$CG/$1"; mkdir "$c"; echo 268435456 > "$c/memory.max"; echo 201326592 > "$c/memory.high"; echo 0 > "$c/memory.swap.max"; echo '100000 100000' > "$c/cpu.max"; echo '8:0 rbps=max wbps=4194304 riops=max wiops=max' > "$c/io.max"; echo "$c"; }
run(){ local c=$1; shift; timeout --signal=TERM 30 bash -c 'cg=$1; shift; echo $BASHPID > "$cg/cgroup.procs"; exec "$@"' _ "$c" "$@"; }
statline(){ cat "$1/io.stat" | tr '\n' ';'; }
run_order(){
 local first=$1 second=$2 path=$D/s03-owner-$1-first.bin gate=$D/s03-owner-go
 local a b
 a=$(mkcg "${first}_owner"); b=$(mkcg "${second}_writer")
 rm -f "$gate" "$path"
 touch "$gate"
 echo "S03 owner_order=$first then=$second root_before=$(cat /sys/fs/cgroup/io.stat | tr '\n' ';') A_before=$(statline "$a") B_before=$(statline "$b")"
 run "$a" python3 "$D/worker.py" io "$path" 16777216 0 "$gate" truncate
 echo "S03 after_first owner_group=$(basename "$a") stat=$(statline "$a") other=$(statline "$b")"
 run "$b" python3 "$D/worker.py" io "$path" 16777216 16777216 "$gate" keep
 echo "S03 after_second writer_group=$(basename "$b") A=$(statline "$a") B=$(statline "$b") root=$(cat /sys/fs/cgroup/io.stat | tr '\n' ';')"
 rmdir "$a" "$b"
}
run_order A B
run_order B A
echo S03_OWNER_DONE
