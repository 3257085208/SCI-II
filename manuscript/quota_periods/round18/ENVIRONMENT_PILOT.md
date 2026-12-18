# Round 18 pilot environment snapshot (read-only, before pilot freeze)

Collected 2026-12-18T09:21:11Z on the two authorized guests; only aliases LEC-069 and LEC-058 appear. No production system was contacted; no credential/key/global setting was modified; no network service was exposed.

- Baseline latest master: 73f81571cbf2e0e3129591abb6c28e48890194fd.
- Round 17 verification performed in a fresh detached worktree before any Round 18 work: sha256sum -c CHECKS.sha256 -> 27/27 OK; bash run.sh against the trusted Round 16 checkout -> EXIT=0 (266 raw parts/266 streams verified; 15 discrete-clock comparisons and policy transition checks passed; Original and Sparse replay mismatches 0; all assertions enabled). Round 17 tracked files were then restored untouched in the Round 18 worktree.

| Field | LEC-069 | LEC-058 |
|---|---|---|
| Kernel | 6.12.107+deb13-amd64 | 6.12.105+deb13-amd64 |
| Architecture / CPUs | x86_64 / 2 | x86_64 / 2 |
| CPU model | AMD EPYC 7K62 (reported) | Intel Xeon Platinum (reported) |
| Load average at snapshot | 0.01 0.08 0.05 | 0.06 0.02 0.00 |
| Mem total / available (MB) | 1973 / 1515 | 1746 / 1435 |
| Root filesystem free (MB) | 38,445 | 34,076 |
| redis-server version | 8.0.2 | 8.0.2 |
| Python / g++ | 3.13.5 / Debian 14.2.0-19 | 3.13.5 / Debian 14.2.0-19 |
| cgroup controllers | cpuset,cpu,io,memory,hugetlb,pids,rdma,misc | same |
| cgroup root subtree_control | cpu,memory,pids | cpu,memory,pids |
| Existing /sys/fs/cgroup/r18_delegated | absent | absent |
| Existing /root/r18 | absent | absent |
| Pre-existing host redis-server processes | 1 (untouched) | 1 (untouched) |

Round 18 will create only the fresh delegated subtree /sys/fs/cgroup/r18_delegated and /root/r18; per arm-run the runner creates study18_<track>/service below r18_delegated (parent cpu.max "50000 100000"; child H5 "2550 5000" or H100 "51000 100000"), pins the Python driver/supervisor to CPU1 and the fresh private-socket redis-server to CPU0, then removes the arm-run cgroups and terminates its own redis-server. No pre-existing host service or configuration is modified.

Pilot protocol, code hashes, environment snapshot and seed-17018 random table are frozen in KIT_PILOT.sha256 / FREEZE_PILOT.json before deploying/running the pilot. Formal protocol and budget will be frozen independently only after pilot preflight passes.
