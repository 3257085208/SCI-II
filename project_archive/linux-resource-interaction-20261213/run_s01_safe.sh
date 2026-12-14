#!/bin/bash
set -Eeuo pipefail
D=/root/exp/ri_20261213
CG=/sys/fs/cgroup/ri_s01_safe_$$
NSC=ris_c_$$; NSS=ris_s_$$; IFC=s$$_c; IFS=s$$_s
mkdir "$CG"; echo +cpu +memory +io +pids > "$CG/cgroup.subtree_control"
exec > >(tee -a "$D/s01_safe.log") 2>&1
SERVER_PID=
cleanup(){ [ -n "$SERVER_PID" ] && kill "$SERVER_PID" 2>/dev/null || true; [ -n "$SERVER_PID" ] && wait "$SERVER_PID" 2>/dev/null || true; ip netns del "$NSC" 2>/dev/null || true; ip netns del "$NSS" 2>/dev/null || true; for c in "$CG"/*; do [ -d "$c" ] && rmdir "$c" 2>/dev/null || true; done; rmdir "$CG" 2>/dev/null || true; }
trap cleanup EXIT
mkcg(){ local c="$CG/$1" mem=$2 high=$3 quota=$4; mkdir "$c"; echo "$mem" > "$c/memory.max"; echo "$high" > "$c/memory.high"; echo 0 > "$c/memory.swap.max"; echo "$quota 100000" > "$c/cpu.max"; echo 64 > "$c/pids.max"; echo "$c"; }
run_bg(){ local c=$1 log=$2; shift 2; timeout --signal=TERM 45 bash -c 'cg=$1; shift; echo $BASHPID > "$cg/cgroup.procs"; exec "$@"' _ "$c" "$@" > "$log" 2>&1 & LAST_PID=$!; }
ip netns add "$NSC"; ip netns add "$NSS"; ip link add "$IFC" type veth peer name "$IFS"; ip link set "$IFC" netns "$NSC"; ip link set "$IFS" netns "$NSS"
ip -n "$NSC" addr add 10.231.13.1/30 dev "$IFC"; ip -n "$NSS" addr add 10.231.13.2/30 dev "$IFS"; ip -n "$NSC" link set lo up; ip -n "$NSS" link set lo up; ip -n "$NSC" link set "$IFC" up; ip -n "$NSS" link set "$IFS" up
srv=$(mkcg server 268435456 201326592 100000); cli=$(mkcg client 134217728 100663296 100000); press=$(mkcg pressure 1073741824 805306368 50000)
port=29683
run_bg "$srv" "$D/s01-safe-server.log" ip netns exec "$NSS" python3 "$D/worker.py" server 10.231.13.2 "$port"; SERVER_PID=$LAST_PID
for i in $(seq 1 50); do grep -q READY "$D/s01-safe-server.log" 2>/dev/null && break; sleep .1; done
grep -q READY "$D/s01-safe-server.log"
echo "S01_SAFE limits memory.max=$(cat "$press/memory.max") memory.high=$(cat "$press/memory.high") cpu.max=$(cat "$press/cpu.max")"
run_bg "$cli" "$D/s01-safe-client-send.jsonl" ip netns exec "$NSC" python3 "$D/worker.py" client 10.231.13.2 "$port" 13 S01-safe; client_pid=$LAST_PID
sleep 3
run_bg "$press" "$D/s01-safe-pressure.log" python3 "$D/worker.py" pressure 536870912 5; pressure_pid=$LAST_PID
sleep 1
echo "S01_SAFE during_pressure memory.current=$(cat "$press/memory.current") events=$(cat "$press/memory.events" | tr '\n' ';')"
wait "$pressure_pid"; wait "$client_pid"
echo "S01_SAFE after_pressure events=$(cat "$press/memory.events" | tr '\n' ';') psi=$(cat "$press/memory.pressure" | tr '\n' ';')"
python3 - "$D/s01-safe-server.log" <<'PY'
import json,sys,statistics
rows=[json.loads(x) for x in open(sys.argv[1]) if x.startswith('{')]
for label,a,b in [('baseline',0,3),('allocation_hold',3,8),('released',8,13)]:
 v=[r.get('bytes_1s',r.get('bytes_last',0)) for r in rows if 'bytes_total' not in r and a<=r.get('elapsed_s',0)<b]
 print(f'S01_SAFE receiver {label}: n={len(v)} mean_MiB_s={statistics.mean(v)/1048576 if v else 0:.3f} samples_Bps={v}')
PY
kill "$SERVER_PID" 2>/dev/null || true; wait "$SERVER_PID" 2>/dev/null || true; SERVER_PID=
for c in "$srv" "$cli" "$press"; do echo "S01_SAFE $(basename "$c") cpu=$(cat "$c/cpu.stat" | tr '\n' ';')"; rmdir "$c"; done
echo S01_SAFE_DONE
