# 01 — Preflight and historical environment audit

All facts below were observed read-only on the guests before or around the experiment; nothing on the hosts was changed except the delegated cgroup subtree created for Round 15 and removed afterwards.

| Item | LEC-069 | LEC-058 | How obtained |
|---|---|---|---|
| Role in this round | primary full A | second host A | authorized idle inventory |
| ISA / kernel | x86_64 / 6.12.107+deb13-amd64 | x86_64 / 6.12.105+deb13-amd64 | uname -r; uname -m |
| Virtualization | kvm guest (from Round 14 preflight host_telemetry) | kvm guest | preflight snapshot; /proc/cpuinfo / lscpu "Virtualization type: full" |
| CPU model | AMD EPYC 7K62 48-Core Processor | Intel(R) Xeon(R) Platinum | /proc/cpuinfo model name; Round 14 preflight |
| vCPUs visible | 2 | 2 | nproc |
| Guest SMT topology (lscpu) | 2 cores, 1 thread/core, 1 socket | 1 core, 2 threads/core, 1 socket | lscpu |
| Physical host SMT / pinning | UNKNOWN | UNKNOWN | not visible in guest |
| Scheduler family | EEVDF (Linux 6.12 CFS replaced by EEVDF) | EEVDF | kernel version; Round 14 host_telemetry scheduler_family=EEVDF |
| cgroup | v2, controllers cpuset cpu io memory hugetlb pids rdma misc | same | /sys/fs/cgroup/cgroup.controllers |
| Delegated subtree | /sys/fs/cgroup/r15_delegated, +cpu, empty at start, removed at end | same | created, verified, rmdir |
| Redis | 8.0.2 (server binary used for experiments; private unix socket, --port 0) | 8.0.2 | redis-server --version; managed_redis_server args |
| Python | 3.13.5 | 3.13.5 | python3 -V |
| Compiler | gcc (Debian 14.2.0-19) 14.2.0 | same | gcc --version |
| CPU governor | UNKNOWN (not exposed; no cpufreq scaling_governor file) | UNKNOWN | read attempt failed |
| NUMA visible | 1 node | 1 node | lscpu (Round 14 preflight) |
| load1 before start | 0.08 (Round 15 check), 0.00 after run | 0.00 (before), 0.00 after | /proc/loadavg |
| steal during runs | max 0.0 % in every arm and block | max 0.0 % | /proc/stat deltas per run (runs.csv steal_pct, steal_pct_max) |
| idle (host %IDLE delta per run) | minimum 70.7 % (H5 run) to 74.4 % | minimum 69.2 % to 72.6 % | proc_stat_steal_idle per run |
| Disk free | 38.7 GB (Round 14 preflight), unchanged use | 34.2 GB | df / Round 14 preflight |
| Permissions | root; /root drwx------, /tmp drwxrwxrwt | same | stat |
| Clocks | time.monotonic_ns for all event/window/write/readback timestamps; UTC wall clock for start/finish labels | same | harness code |
| Host services | pre-existing redis-server bound to 127.0.0.1:6379 left running and untouched | same | process list; experiments never connected to it |

Host identifiers are represented only by the LEC aliases. The raw platform.node values are not included in any Round 15 file.

## Target-host kit verification

- Round 15 harness synced from the frozen commit; sha256sum -c KIT.sha256 -> 7/7 OK on both guests.
- Local: 17/17 unit tests for the new harness pass (python3 -B harness/test_r15.py); the frozen Round 14 kit remains unmodified.
- Round 14 modules imported unchanged: clients.py, cgroups.py, protocol.py (hash list in freeze.json / git tree).

## V16 offline verification (run in a temporary directory; archived v16 diagnostics untouched)

Command: bundled Python 3.12 with NumPy/pandas: python compare.py <round14 kit> <empty dir>, executed in /tmp/v16verify.
- synthetic.csv regenerated: 810 rows, byte-identical to manuscript/quota_periods/v16/diagnostics/synthetic.csv.
- Decision windows: 810 rows x 150 windows = 121,500.
- Archived shadow replay: 10,976 historical control windows, logged vs original replay mismatches = 0, logged vs Sparse differences = 50 (matches diagnostics/summary.txt).
- 350 ms failure in the offline model (40 ms pulses): original 73.97 H100-target windows per 150, 38.80 changes/min (10 and 40 ms widths) and 90.83 / 30.40 (80 ms width); Sparse 150.00 H100-target windows and 1.00 change/min. At 150/200/250 ms the original already sits at 149.9-150.0 H100 windows and 1.00 change/min.
- Low-rate Poisson offline (Sparse changes/min): uniform25 1.00, uniform50 9.50, uniform100 12.42, uniform500 0.00, uniform3000 0.00; mixed 150+250 ms 1.00. These offline weaknesses were NOT tested live in Round 15 (Experiment B not run).
