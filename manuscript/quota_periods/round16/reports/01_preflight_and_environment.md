# 01 — Preflight, environment and pilot validation

Baseline: private repo 3257085208/SCI-II master 169359c62167550b0d3a1b46dbdeb2ab752e1124. Only manuscript/quota_periods/round16/ is modified. Design files in round16_design/ were read-only; plan.py output matches the committed design CSVs byte-for-byte (verified by unit test).

## Hosts (read-only checks before Round 16 and during the first formal run)

| Item | LEC-069 | LEC-058 |
|---|---|---|
| Reachability check | 2026-12-17T23:30:07Z (07:30 local) | 2026-12-17T23:30:08Z |
| Kernel / arch | 6.12.107+deb13-amd64 / x86_64 | 6.12.105+deb13-amd64 / x86_64 |
| CPU model | AMD EPYC 7K62 48-Core Processor | Intel(R) Xeon(R) Platinum |
| vCPUs visible / nproc | 2 | 2 |
| Guest SMT topology (lscpu, Round 15 snapshot) | 2 cores x 1 thread, 1 socket | 1 core x 2 threads, 1 socket |
| Scheduler | EEVDF (Linux 6.12) | EEVDF (Linux 6.12) |
| cgroup | v2, controllers cpuset cpu io memory hugetlb pids rdma misc | same |
| Redis | 8.0.2 (pre-existing 127.0.0.1:6379 untouched; experiments use redis-server --port 0 --unixsocket private) | 8.0.2 |
| Python / gcc | 3.13.5 / gcc 14.2.0 | 3.13.5 / gcc 14.2.0 |
| Load average before formal launch | 0.00 0.00 0.00 | 0.00 0.00 0.00 |
| Free disk before / after pilot | 38,451 MB / 38,446 MB (root) | 34,077 MB (root) |
| MemAvailable before / during run | 1,509 MB / ~1.4 GB | 1,433 MB / ~1.3 GB |
| steal during pilot runs | 0.0 % in all pilot runs | (pilot ran on LEC-069 only) |
| Pre-existing cgroup dirs | /sys/fs/cgroup/r10 and r11 (empty, from earlier rounds, untouched) | none |

Only the fresh subtree /sys/fs/cgroup/r16_delegated was created on each host (cpu controller enabled) and used with per-run parent/child study16_<track>/service; it was empty before launch and was removed at cleanup. No global setting, kernel parameter, service, package, SSH setting or authorization was changed. No extra cost or resource was purchased. Only the demo workload on a private Unix socket ran.

## Binding and quota verification

Harness pins the runner process to CPU1 (os.sched_setaffinity(0,{1})); unchanged Round 14 managed_redis_server pins the redis child to CPU0 via preexec_fn. Observed during the first formal run on each host (runner pid vs redis child pid read from /proc/<pid>/status Cpus_allowed_list):

| Host | runner Cpus_allowed_list | redis child Cpus_allowed_list | parent cpu.max | child cpu.max observed |
|---|---|---|---|---|
| LEC-069 | 1 | 0 | 50000 100000 | 51000 100000 (first arm H100) |
| LEC-058 | 1 | 0 | 50000 100000 | 2550 5000 (first arm H5) |

Every actual controller write is followed by an exact readback of child cpu.max and before/after verification of the parent setting (timed_switch raises otherwise); the independent audit verifies the readback strings and timestamps across all runs.

## Pilot (non-formal, LEC-069 only; stored under results/PILOT_LEC-069 and raw/PILOT_LEC-069)

- First pilot launch used draft durations 8 s / 4 s, which are not integer multiples of 350 ms (the harness integer-period guard raised before any request was sent or any data recorded; failure rows stored in the pilot track were discarded as non-formal). The non-formal pilot plan was corrected to 5.6 s (16 x 350 ms = 14 x 400 ms) and 2.8 s (8 x 350 ms = 7 x 400 ms) stages and frozen before rerun; formal plan and sample sizes were never changed. This development history is recorded in reports/08.
- Corrected pilot: 10 arm-runs (4 transition-type arms H5/H100/Original/Sparse with [B350,Closed16,B200,Closed16] and one closed-first sequence; 6 overhead arms off/count/shadow_original/shadow_sparse/live_original/live_sparse with reversed order on one arm), 3 s warm-up, 561,515 archived measured requests, 350 windows, 10 R16RAW1 raw files (2.1 MB).
- Observed: all warm replies received (9,000 per pilot run = 15 B200 frames x 600); wall 25.6 s for 22.4 s measured transition-type runs and 11.57 s for 8.4 s overhead runs; raw files written; disk free unchanged to within 1 MB; steal 0.0%; both live controllers switched as expected (Original H5->H100 then rollback H5 in B350/closed pattern; Sparse H5->H100 at B200 start, H5 rollback at Closed16); quota readback exact; no residual processes.
- Pilot audit with analysis/r16audit.py (independent of stats): 10 runs, 561,515 raw rows, all raw SHA-256 match, 0 schedule multiset mismatches, 0 timestamp order violations, max stage metric absolute error 0.00101 ms, max window q99 error 0.00097 ms, 0 offered/completed window mismatches, controller replay 0 mismatches over 196 windows (logged inputs and raw-derived observations both matched). This validated the pipeline, clock/unit handling, raw format and audit; pilot data are excluded from every formal estimate.
- Local unit tests (harness/test_r16.py, run before launch and at freeze): 7 test groups pass, including all plan offsets for 56 s/28 s B350/B200 counts (168,000 / 84,000 exact), wrapped-pulse splitting, Sparse/Original boundary classification, raw encode/decode SHA roundtrip, plan reproducibility from design CSVs.
