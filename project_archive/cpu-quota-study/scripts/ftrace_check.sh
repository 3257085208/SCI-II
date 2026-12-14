#!/bin/bash
# ftrace_check.sh -- independent timing cross-check with sched_switch tracepoints.
# Runs a single short workload under configuration D and records every context
# switch of that thread, so the off-CPU intervals can be compared with the
# timestamps the workload itself recorded.
set -u
ROOT=/root/cpu-quota-study
TR=/sys/kernel/tracing
STAMP=$(date +%Y%m%dT%H%M%S)
CG=/sys/fs/cgroup/cqstudy/ftrace_$STAMP
OUT=$ROOT/data/raw/ftrace
mkdir -p "$OUT"
mkdir -p "$CG/parent/child"
echo '+cpu' > "$CG/cgroup.subtree_control"
echo '+cpu' > "$CG/parent/cgroup.subtree_control"
echo '50000 100000' > "$CG/parent/cpu.max"
echo '25000 50000' > "$CG/parent/child/cpu.max"

echo 0 > $TR/tracing_on
echo > $TR/trace
echo 'prev_pid == 0 && next_pid == 0' > $TR/events/sched/sched_switch/filter
echo 0 > $TR/events/sched/sched_switch/enable

$ROOT/src/cpu_load.elf --cpu 0 --warmup-ms 1000 --idle-ms 0 --measure-ms 2000 \
    --mode direct --cgroup "$CG/parent/child" \
    --out-prefix "$OUT/load_$STAMP" --label ftrace --id "ftrace_$STAMP" > "$OUT/stdout_$STAMP.json" 2>&1 &
PID=$!

echo "prev_pid == $PID || next_pid == $PID" > $TR/events/sched/sched_switch/filter
echo 1 > $TR/events/sched/sched_switch/enable
echo 1 > $TR/tracing_on
wait $PID
echo 0 > $TR/tracing_on
echo 0 > $TR/events/sched/sched_switch/enable
echo 'prev_pid == 0 && next_pid == 0' > $TR/events/sched/sched_switch/filter
cp $TR/trace "$OUT/trace_$STAMP.txt"
cp $TR/trace_stat "$OUT/trace_stat_$STAMP.txt" 2>/dev/null || true

# cleanup
rmdir "$CG/parent/child" "$CG/parent" "$CG" 2>/dev/null || true
echo "done $STAMP pid=$PID trace=$OUT/trace_$STAMP.txt"
