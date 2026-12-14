#!/bin/bash
set -Eeuo pipefail
D=/root/exp/ri_20261213
CG=/sys/fs/cgroup/ri_s05_$$
NSC=ri5_c_$$; NSS=ri5_s_$$; IFC=r$$_c; IFS=r$$_s
mkdir "$CG"; echo +cpu +memory +io +pids > "$CG/cgroup.subtree_control"
exec > >(tee -a "$D/s05.log") 2>&1
SERVER_PID=
cleanup(){ [ -n "$SERVER_PID" ] && kill "$SERVER_PID" 2>/dev/null || true; [ -n "$SERVER_PID" ] && wait "$SERVER_PID" 2>/dev/null || true; ip netns del "$NSC" 2>/dev/null || true; ip netns del "$NSS" 2>/dev/null || true; for c in "$CG"/*; do [ -d "$c" ] && rmdir "$c" 2>/dev/null || true; done; rmdir "$CG" 2>/dev/null || true; }
trap cleanup EXIT
mkcg(){ local c="$CG/$1" mem=${2:-268435456} high=${3:-201326592} quota=${4:-100000}; mkdir "$c"; echo "$mem" > "$c/memory.max"; echo "$high" > "$c/memory.high"; echo 0 > "$c/memory.swap.max"; echo "$quota 100000" > "$c/cpu.max"; echo 64 > "$c/pids.max"; echo "$c"; }
run_bg(){ local c=$1 log=$2; shift 2; timeout --signal=TERM 30 bash -c 'cg=$1; shift; echo $BASHPID > "$cg/cgroup.procs"; exec "$@"' _ "$c" "$@" > "$log" 2>&1 & LAST_PID=$!; }
ip netns add "$NSC"; ip netns add "$NSS"; ip link add "$IFC" type veth peer name "$IFS"; ip link set "$IFC" netns "$NSC"; ip link set "$IFS" netns "$NSS"
ip -n "$NSC" addr add 10.231.13.1/30 dev "$IFC"; ip -n "$NSS" addr add 10.231.13.2/30 dev "$IFS"; ip -n "$NSC" link set lo up; ip -n "$NSS" link set lo up; ip -n "$NSC" link set "$IFC" up; ip -n "$NSS" link set "$IFS" up
srv=$(mkcg server 268435456 201326592 150000); old=$(mkcg existing 134217728 100663296 100000); new=$(mkcg new 134217728 100663296 100000)
port=29682
run_bg "$srv" "$D/s05-a2-server.log" ip netns exec "$NSS" python3 "$D/worker.py" server 10.231.13.2 "$port"; SERVER_PID=$LAST_PID
for i in $(seq 1 50); do grep -q READY "$D/s05-a2-server.log" 2>/dev/null && break; sleep .1; done
grep -q READY "$D/s05-a2-server.log"
ip netns exec "$NSC" tc qdisc add dev "$IFC" root tbf rate 4mbit burst 32k latency 200ms
ip netns exec "$NSC" tc -s qdisc show dev "$IFC" > "$D/s05-a2-tc-limited.txt"
run_bg "$old" "$D/s05-a2-old-send.jsonl" ip netns exec "$NSC" python3 "$D/worker.py" client 10.231.13.2 "$port" 10 S05-existing; oldpid=$LAST_PID
sleep 5
ip netns exec "$NSC" tc qdisc del dev "$IFC" root
ip netns exec "$NSC" tc -s qdisc show dev "$IFC" > "$D/s05-a2-tc-released.txt" 2>&1 || true
run_bg "$new" "$D/s05-a2-new-send.jsonl" ip netns exec "$NSC" python3 "$D/worker.py" client 10.231.13.2 "$port" 5 S05-new; newpid=$LAST_PID
wait "$oldpid"; wait "$newpid"
python3 - "$D/s05-a2-server.log" <<'PY'
import json,statistics,sys
rows=[json.loads(x) for x in open(sys.argv[1]) if x.startswith('{')]
for conn,label,a,b in [(1,'existing-limited',0,5),(1,'existing-after-release',5,10),(2,'new-after-release',0,5)]:
 v=[r.get('bytes_1s',r.get('bytes_last',0)) for r in rows if r.get('conn')==conn and 'bytes_total' not in r and a<=r.get('elapsed_s',0)<b]
 print(f'S05 receiver {label}: n={len(v)} mean_MiB_s={statistics.mean(v)/1048576 if v else 0:.3f} samples_Bps={v}')
PY
cat "$D/s05-a2-tc-limited.txt" "$D/s05-a2-tc-released.txt"
kill "$SERVER_PID" 2>/dev/null || true; wait "$SERVER_PID" 2>/dev/null || true; SERVER_PID=
for c in "$srv" "$old" "$new"; do echo "S05 $(basename "$c") cpu=$(cat "$c/cpu.stat" | tr '\n' ';')"; rmdir "$c"; done
echo S05_DONE
