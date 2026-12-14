#!/bin/bash
# run_trial.sh -- one Redis trial under a fresh two-level cgroup (CPU0: redis, CPU1: client).
# Usage: run_trial.sh CASE PMAX CMAX RATE DUR OUTDIR [MODE]
set -e
CASE=$1; PMAX=$2; CMAX=$3; RATE=$4; DUR=$5; OUTDIR=$6; MODE=${7:-get}
CGROOT=/sys/fs/cgroup/cqstudy6r
mkdir -p $CGROOT; echo +cpu > $CGROOT/cgroup.subtree_control 2>/dev/null || true
BASE=$CGROOT/$CASE; P=$BASE/parent; C=$P/child
mkdir -p $C; echo +cpu > $BASE/cgroup.subtree_control; echo +cpu > $P/cgroup.subtree_control
echo "$PMAX" > $P/cpu.max; echo "$CMAX" > $C/cpu.max
mkdir -p $OUTDIR
taskset -c 0 redis-server --port 6399 --save '' --appendonly no --daemonize yes --pidfile $OUTDIR/redis.pid
RPID=$(cat $OUTDIR/redis.pid); echo $RPID > $C/cgroup.procs
sleep 5
python3 "$(dirname "$0")/bench_client.py" --port 6399 --rate $RATE --duration $DUR --mode $MODE --out $OUTDIR/requests.csv &
CPID=$!
python3 "$(dirname "$0")/statmon.py" $P $C $OUTDIR/statmon.tsv $DUR &
SPID=$!
wait $CPID; wait $SPID
kill $(cat $OUTDIR/redis.pid) 2>/dev/null || true
cp $C/cpu.stat $OUTDIR/child_cpu.stat; cp $P/cpu.stat $OUTDIR/parent_cpu.stat
rmdir $C $P $BASE 2>/dev/null || true
echo "trial $CASE done"