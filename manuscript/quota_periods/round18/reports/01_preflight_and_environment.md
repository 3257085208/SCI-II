# Round 18 — Preflight, Round 17 verification and environment

## 1. Round 17 checksum and run.sh verification (before any Round 18 work)

In a fresh detached worktree of latest origin/master 73f81571cbf2e0e3129591abb6c28e48890194fd (created 2026-12-18 before Round18 code), ran in the round17 directory:
- sha256sum -c CHECKS.sha256: all 27 entries OK (code, CSVs, Page010 SVG/PDF, gzipped decisions/features, tests.txt, PLAN.sha256).
- bash run.sh with trusted Round 16 checkout as argument: EXIT=0. Output/assertions passed: g++ build decode.so; test_features.py (15 discrete-clock comparisons and policy transition checks passed); counterexamples.py (event meter matches batch method on 24 synthetic traces); test_stream.py (LEC-069 Sparse block3 953,889 requests/560 windows match); reconstruct.py (verified 266 parts/266 streams; 256 formal runs, 784 stages, 89,600 windows, 142,314,799 requests; quantiles max diff <= tolerance; features.frame count); evaluate.py (replay mismatches Original 0, Sparse 0; 11 traps; sensitivities); findings.py (figure SVG/PDF generated; assertions passed). Log archived at logs/round17_run.log.
- No production/paid/network service was used. The local analysis venv/apt not modified globally; only a temporary Homebrew python venv was used for round17 verification scripts and later local stats/figures.

## 2. Authorized guests environment read-only snapshot (before pilot freeze)

Aliases only. Full JSON env/environment_pilot.json; summary:

| Field | LEC-069 | LEC-058 |
|---|---|---|
| Kernel / arch | 6.12.107+deb13-amd64 / x86_64 | 6.12.105+deb13-amd64 / x86_64 |
| CPUs / model | 2 / AMD EPYC 7K62 48-Core (as reported) | 2 / Intel Xeon Platinum (as reported) |
| Loadavg at snapshot | 0.01 0.08 0.05 | 0.06 0.02 0.00 |
| MemTotal / available MB | 1973 / 1515 | 1746 / 1435 |
| Root free MB | 38445 | 34076 |
| redis-server | 8.0.2 | 8.0.2 |
| Python / g++ | 3.13.5 / Debian 14.2.0-19 | 3.13.5 / Debian 14.2.0-19 |
| cgroup controllers / subtree_control | cpuset,cpu,io,memory,hugetlb,pids,rdma,misc / cpu,memory,pids | same |
| Existing r18 cgroup/root | none | none |
| Pre-existing host redis processes | 1 (untouched) | 1 (untouched) |

Both hosts 2-vCPU; driver/supervisor Python process pinned CPU1 (driver_cpus=1 in every run); fresh private-socket Redis pinned CPU0; parent cpu.max "50000 100000", child H5 "2550 5000"/H100 "51000 100000"; fresh /sys/fs/cgroup/r18_delegated; only aliases in outputs. One pre-existing host redis service left untouched; no external service exposed; only Unix socket temp dirs under /tmp/r18_work (removed after each). Before pilot/each track, read-only gate checked load, memory, disk, no experiment processes, empty delegated subtree; during all formal runs steal_pct=0.0.

## 3. Pilot preflight summary (excluded from formal statistics)

Pilot freeze commit 2d7ee651; KIT_PILOT.sha256 16/16 OK on both nodes before launch; pilot protocol PROTOCOL_PILOT.md. 20/20 planned pilot arm-runs (10/host: 2 blocks x 5 arms x 4x56s) completed rc=0, 18,376,969 raw records, 11,200 windows; independent audit zero mismatches (max busy err0, pending0, q99 err<=0.00103 ms, stage err<=0.00088 ms, controller/Guard replay mismatches0, busy_only-vs-Guard target/switch mismatches0, readback/clock/cache/warm/residual checks0). Monitoring bench run on both hosts. Pilot operator duplicate launch failure recorded separately in logs/operator_duplicate_launch_failure.csv (no arm-run executed); details in reports/pilot_preflight.md and reports/07. Pilot results excluded from all formal stats. Formal protocol/budget/KIT_FORMAL frozen and pushed as commit f696a8f before first formal arm-run.