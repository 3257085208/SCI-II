# Cross-kernel kit (C4) -- ready to run, BLOCKED on this host

Status: **BLOCKED_NEEDS_SECOND_HOST**. The authorised environment has a single kernel
(6.18.37-x64v3-xanmod1); containers/VMs on the same host may not stand in for another kernel.

## On a second host

    make
    sudo python3 runner.py --plan plan.json --out raw/
    python3 analyze_cross_kernel.py raw/ > result.json

plan.json uses the round-6 format (case, parent_max, child_max, warmup_ms, measure_ms).
Minimum protocol: 40 natural-phase runs (parent 50000 100000 / child 25500 50000) plus
20 blocks of T0/T3/T6/T1; record uname -a, /proc/version, CPU model, SMT, virt,
cgroup version, sched_cfs_bandwidth_slice_us and /proc/cmdline.