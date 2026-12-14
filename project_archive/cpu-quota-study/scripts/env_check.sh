#!/bin/bash
# env_check.sh -- read-only environment inspection (Stage 1).
# Writes a plain-text report to stdout; nothing on the host is modified.
set -u
say(){ echo; echo "===== $* ====="; }

say identity
date -Is; hostname; uname -a; cat /etc/os-release

say kernel_cmdline
cat /proc/cmdline 2>/dev/null

say cpu_model_topology
lscpu

say cpu_flags_subset
grep -m1 '^flags' /proc/cpuinfo | tr ' ' '\n' | grep -Ex 'smt|tsc|constant_tsc|nonstop_tsc|arat|rdtscp|invtsc' || true

say virtualization
systemd-detect-virt 2>/dev/null || echo unknown
cat /sys/class/dmi/id/product_name /sys/class/dmi/id/sys_vendor 2>/dev/null

say cgroup
stat -fc %T /sys/fs/cgroup; mount | grep cgroup
echo 'root cgroup.controllers:'; cat /sys/fs/cgroup/cgroup.controllers
echo 'root cgroup.subtree_control:'; cat /sys/fs/cgroup/cgroup.subtree_control
echo "self cgroup: $(cat /proc/self/cgroup)"
for d in /sys/fs/cgroup/user.slice /sys/fs/cgroup/user.slice/user-0.slice; do
  [ -d "$d" ] && { echo "-- $d"; echo -n '  subtree: '; cat $d/cgroup.subtree_control 2>/dev/null; echo -n '  cpu.max: '; cat $d/cpu.max 2>/dev/null || echo n/a; }
done
echo 'cpu.stat (session scope):'; cat /sys/fs/cgroup$(cat /proc/self/cgroup | cut -d: -f3)/cpu.stat 2>/dev/null

say existing_quotas
for f in /sys/fs/cgroup/system.slice/*/cpu.max /sys/fs/cgroup/user.slice/*/cpu.max; do
  [ -f "$f" ] || continue; v=$(cat "$f" 2>/dev/null); [ "$v" = 'max 100000' ] || echo "$f = $v";
done

say affinity
grep Cpus_allowed_list /proc/self/status; cat /sys/fs/cgroup/cpuset.cpus.effective 2>/dev/null

say steal_and_load
head -1 /proc/stat; cat /proc/loadavg; uptime

say pressure_stall_information
if [ -d /proc/pressure ]; then cat /proc/pressure/cpu; cat /proc/pressure/io; else echo 'PSI not available (/proc/pressure missing)'; fi

say memory
free -m; grep -E 'MemTotal|MemAvailable|SwapTotal' /proc/meminfo

say clocksource
cat /sys/devices/system/clocksource/clocksource0/current_clocksource
cat /sys/devices/system/clocksource/clocksource0/available_clocksource
cat /proc/timer_list 2>/dev/null | head -5

say scheduler_parameters
for f in /proc/sys/kernel/sched_min_granularity_ns /proc/sys/kernel/sched_wakeup_granularity_ns \
         /proc/sys/kernel/sched_latency_ns /proc/sys/kernel/sched_cfs_bandwidth_slice_us \
         /proc/sys/kernel/sched_rt_runtime_us /proc/sys/kernel/sched_autogroup_enabled \
         /proc/sys/kernel/sched_child_runs_first /proc/sys/kernel/sched_nr_migrate; do
  [ -f "$f" ] && echo "$f = $(cat $f)";
done
echo 'topology:'; cat /sys/devices/system/cpu/cpu0/topology/thread_siblings_list 2>/dev/null

say processes_snapshot
ps -eo pid,ppid,pgid,comm,pcpu,psr --sort=-pcpu | head -15
echo 'busy processes (pcpu>1):'; ps -eo pid,comm,pcpu --no-headers | awk '$3>1.0' | head

say interrupts
grep -E 'CPU0|CPU1' /proc/interrupts | awk '{print $1, $2, $3}' | head -20

say disk_and_limits
df -h /; ulimit -a

say compiler_and_runtime
which gcc cc python3 python make 2>/dev/null || echo 'gcc/python3: not installed in base image'
