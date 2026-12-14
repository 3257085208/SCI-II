#!/bin/bash
set -Eeuo pipefail
D=/root/exp/ri_20261213
CG=/sys/fs/cgroup/ri_network_$$
NSC=ri_c_$$; NSS=ri_s_$$; IFC=r$$_c; IFS=r$$_s
LOG=$D/network.log
mkdir "$CG"
echo +cpu +memory +io +pids > "$CG/cgroup.subtree_control"
exec > >(tee -a "$LOG") 2>&1
SERVER_PID=
cleanup(){
  [ -n "$SERVER_PID" ] && kill "$SERVER_PID" 2>/dev/null || true
  [ -n "$SERVER_PID" ] && wait "$SERVER_PID" 2>/dev/null || true
  ip netns del "$NSC" 2>/dev/null || true
  ip netns del "$NSS" 2>/dev/null || true
  for c in "$CG"/*; do [ -d "$c" ] && rmdir "$c" 2>/dev/null || true; done
  rmdir "$CG" 2>/dev/null || true
}
trap cleanup EXIT
mkcg(){ local c="$CG/$1" mem=${2:-268435456} high=${3:-201326592} quota=${4:-100000}; mkdir "$c"; echo "$mem" > "$c/memory.max"; echo "$high" > "$c/memory.high"; echo 0 > "$c/memory.swap.max"; echo "$quota 100000" > "$c/cpu.max"; echo 64 > "$c/pids.max"; echo "$c"; }
run_bg(){ local c=$1 log=$2; shift 2; timeout --signal=TERM 45 bash -c 'cg=$1; shift; echo $BASHPID > "$cg/cgroup.procs"; exec "$@"' _ "$c" "$@" > "$log" 2>&1 & LAST_PID=$!; }
start_pair(){
  ip netns add "$NSC"; ip netns add "$NSS"
  ip link add "$IFC" type veth peer name "$IFS"
  ip link set "$IFC" netns "$NSC"; ip link set "$IFS" netns "$NSS"
  ip -n "$NSC" addr add 10.231.13.1/30 dev "$IFC"
  ip -n "$NSS" addr add 10.231.13.2/30 dev "$IFS"
  ip -n "$NSC" link set lo up; ip -n "$NSS" link set lo up
  ip -n "$NSC" link set "$IFC" up; ip -n "$NSS" link set "$IFS" up
}
wait_ready(){ local f=$1 i=0; while ! grep -q READY "$f" 2>/dev/null; do i=$((i+1)); [ "$i" -lt 50 ] || return 1; sleep .1; done; }
summarize_rx(){ python3 - "$1" "$2" <<'PY'
import json,sys,statistics
p,mode=sys.argv[1:]
rows=[json.loads(x) for x in open(p) if x.startswith('{')]
if mode=='s01':
 for label,a,b in [('baseline',0,5),('pressure',5,13),('recovery',13,20)]:
  v=[r.get('bytes_1s',r.get('bytes_last',0)) for r in rows if 'bytes_total' not in r and a<=r.get('elapsed_s',0)<b]
  print(f'S01 receiver {label}: n={len(v)} mean_MiB_s={statistics.mean(v)/1048576 if v else 0:.3f}')
else:
 for conn,label,a,b in [(1,'existing-limited',0,5),(1,'existing-after-release',5,10),(2,'new-after-release',0,5)]:
  v=[r.get('bytes_1s',r.get('bytes_last',0)) for r in rows if r.get('conn')==conn and 'bytes_total' not in r and a<=r.get('elapsed_s',0)<b]
  print(f'S05 receiver {label}: n={len(v)} mean_MiB_s={statistics.mean(v)/1048576 if v else 0:.3f}')
PY
}
start_pair
printf '\n=== S01 isolated TCP and bounded memory pressure ===\n'
port=29681; srv=$(mkcg s01_server 268435456 201326592 100000); cli=$(mkcg s01_client 134217728 100663296 100000); press=$(mkcg s01_pressure 201326592 67108864 100000)
run_bg "$srv" "$D/s01-a2-server.log" ip netns exec "$NSS" python3 "$D/worker.py" server 10.231.13.2 "$port"; SERVER_PID=$LAST_PID; wait_ready "$D/s01-a2-server.log"
echo "S01 before_events=$(cat "$press/memory.events" | tr '\n' ';') high_limit=$(cat "$press/memory.high") max=$(cat "$press/memory.max")"
run_bg "$cli" "$D/s01-a2-client-send.jsonl" ip netns exec "$NSC" python3 "$D/worker.py" client 10.231.13.2 "$port" 20 S01; client_pid=$LAST_PID
sleep 5
run_bg "$press" "$D/s01-a2-pressure.log" python3 "$D/worker.py" pressure 100663296 8; pressure_pid=$LAST_PID
wait "$pressure_pid"; wait "$client_pid"
echo "S01 after_events=$(cat "$press/memory.events" | tr '\n' ';') current=$(cat "$press/memory.current") pressure=$(cat "$press/memory.pressure" | tr '\n' ';')"
summarize_rx "$D/s01-a2-server.log" s01
kill "$SERVER_PID" 2>/dev/null || true; wait "$SERVER_PID" 2>/dev/null || true; SERVER_PID=
for c in "$srv" "$cli" "$press"; do echo "S01 $(basename "$c") cpu=$(cat "$c/cpu.stat" | tr '\n' ';')"; rmdir "$c"; done

printf '\n=== S05 existing TCP vs new TCP after isolated tc removal ===\n'
port=29682; srv=$(mkcg s05_server 268435456 201326592 150000); old=$(mkcg s05_existing 134217728 100663296 100000); new=$(mkcg s05_new 134217728 100663296 100000)
run_bg "$srv" "$D/s05-a1-server.log" ip netns exec "$NSS" python3 "$D/worker.py" server 10.231.13.2 "$port"; SERVER_PID=$LAST_PID; wait_ready "$D/s05-a1-server.log"
ip netns exec "$NSC" tc qdisc add dev "$IFC" root tbf rate 4mbit burst 32k latency 200ms
ip netns exec "$NSC" tc -s qdisc show dev "$IFC" > "$D/s05-tc-limited.txt"
run_bg "$old" "$D/s05-existing-send.jsonl" ip netns exec "$NSC" python3 "$D/worker.py" client 10.231.13.2 "$port" 10 S05-existing; oldpid=$LAST_PID
sleep 5
ip netns exec "$NSC" tc qdisc del dev "$IFC" root
ip netns exec "$NSC" tc -s qdisc show dev "$IFC" > "$D/s05-tc-released.txt" 2>&1 || true
run_bg "$new" "$D/s05-new-send.jsonl" ip netns exec "$NSC" python3 "$D/worker.py" client 10.231.13.2 "$port" 5 S05-new; newpid=$LAST_PID
wait "$oldpid"; wait "$newpid"
summarize_rx "$D/s05-a1-server.log" s05
kill "$SERVER_PID" 2>/dev/null || true; wait "$SERVER_PID" 2>/dev/null || true; SERVER_PID=
for c in "$srv" "$old" "$new"; do echo "S05 $(basename "$c") cpu=$(cat "$c/cpu.stat" | tr '\n' ';')"; rmdir "$c"; done
printf '\nNETWORK_EXPERIMENTS_DONE\n'
