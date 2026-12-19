# Round 19 reproducibility guide (independent toolkit)

This directory is a standalone toolkit for Round 19. It does not hardcode any experiment host, public IP, credential, password, port or private key path. Node selection is an argument/env alias; public network services are never opened (Redis uses a private Unix socket under the per-run temp directory).

## 1. Environment requirements and one-click check
- Linux x86_64 experimental host: Python >=3.11 with numpy and pandas (matplotlib only for figures), g++, redis-server >=8 (private Unix socket), cgroup v2 with cpu controller available. The archived two-host run used Debian 13 kernels 6.12.107+deb13-amd64 (AMD EPYC 7K62, 2 vCPU) and 6.12.105+deb13-amd64 (Intel Xeon Platinum, 2 vCPU).
- Offline analysis works on macOS/Linux with Python numpy/pandas/matplotlib; no experiment host needed.
- Command: bash reproduce/check_env.sh   (optional read-only remote check: bash reproduce/check_env.sh --ssh your-node-alias)
- Fixed dependencies/seeds: R19 random table seed19019; bootstrap seed19100 with 20,000 complete-block resamples; synthetic replay seed19019; fast-controller plan seed19020. Dependency versions used for archiving: Python3.15.2 + numpy2.5.5 + pandas3.1.2 + matplotlib3.11.2 for local analysis; host Python3.13.5 for runner; redis-server8.0.2; g++ Debian14.2.0-19. Exact file hashes are in MANIFEST.csv/SHA256SUMS.txt and freeze KIT files.

## 2. One-click build and smoke
    bash reproduce/build.sh          # compile analysis/r19decode.cpp to /tmp/r19decode.so (or R19_DECODE_LIB) and py_compile
    bash reproduce/smoke.sh          # local synthetic socket tests: schedules, policy, M0-M3, scheduled switch, think loop
Real-node smoke (only on an authorized idle host, fresh isolated subtree; never production):
    mkdir -p /sys/fs/cgroup/r19_delegated; echo +cpu > /sys/fs/cgroup/r19_delegated/cgroup.subtree_control
    python3 -u harness/r19run.py --plan freeze/smoke_small_plan.json --node NODE --track smoke --out results/NODE --raw-dir raw/NODE --work /tmp/r19_work --subtree /sys/fs/cgroup/r19_delegated
(The archived engineering smoke used tiny synthetic plan; its data were not part of any analysis and deleted.)

## 3. CPU topology and binding
Two vCPUs per host. All experiment processes: supervisor/driver Python pinned CPU1 (runner asserts sched_getaffinity=={1}); private redis-server pinned CPU0 via preexec affinity; fresh study child cgroup service under parent cpu.max 50000 100000; child H5=2550 5000 (51% of one CPU per 5ms period), H100=51000 100000 (51% per 100ms period); burst=0. Host pre-existing redis and services are never touched. Only temporary subtree r19_delegated and /tmp/r19_work are created by the toolkit and removed by reproduce/cleanup.sh. Loadavg1<0.5, no other experiment process, empty subtree before launch.

## 4. One-click run of tracks (opt-in safety)
    R19_REAL_CONFIRM=YES bash reproduce/run_track.sh freeze/b1_aa_plan.json NODE b1_aa results/NODE raw/NODE
    R19_REAL_CONFIRM=YES bash reproduce/run_track.sh freeze/b2_monitor_plan.json NODE b2_monitor results/NODE raw/NODE
    R19_REAL_CONFIRM=YES bash reproduce/run_track.sh freeze/b3_switch_plan.json NODE b3_switch results/NODE raw/NODE
    R19_REAL_CONFIRM=YES bash reproduce/run_track.sh freeze/d_screen_plan.json NODE d_screen results/NODE raw/NODE   # after D freeze; uses controllers/fast_harness/r19drun.py
Full frozen mixed sequence: B350(56s)|Closed16(56s)|B200(56s)|Closed16(56s), reverse for odd blocks; Redis Lua 10000-iteration CPU script, 16 connections, B200 40ms periodic bursts (1050 reqs per350ms; 600 per200ms), Closed16 closed-loop requests; warm 5s B200 (15000 replies), fresh Meter after warm/drain; raw R19RAW1 per run. B3 uses 12s common B200 prelude +56s Closed16 (2s warm), scheduled switches at prescribed clock times; B2 M0-M3 as protocol. D fast controllers use controllers/fast_harness with exact trailing-window busy ticks 50/100/200/400ms.

## 5. One-click statistics and figures (no experiment host)
    bash reproduce/compute_stats.sh   # regenerates processed tables from archived results/raw + existing verification
    bash reproduce/make_figures.sh    # regenerates Page001..SVG/PDF
(Exact scripts are delivered; all inputs are in results/, raw/, data/ and processed/. If main windows.csv are compressed as .csv.gz in the archive, decompress to temporary copy or use delivered results as unpacked; see README.)

## 6. Raw verification, cleanup, seeds and field definitions
    bash reproduce/verify_raw.sh NODE TRACK [out.json]   # independent R19RAW1 SHA/bytes/index/record count/stage p99/planned count checks
    bash reproduce/cleanup.sh                             # refuses if runner process exists or subtree nonempty; removes only /tmp/r19_work, /root/r19, empty r19_delegated
Seeds: random tables freeze/random_table.csv (B1/B2/B3), freeze/d_screen_plan.json (D); bootstrap seed19100; simulated/permutation seed19052/19019 in reports; alpha/margin fixed in protocols. Raw R19RAW1 fields per request: stage index, conn id, sched_delta us, dispatch us, response us (absolute times derived by prefix sums; see analysis/r19decode.cpp and analysis/r19_verify.py). Result CSV field definitions: harness/r19run.py RUN_FIELDS/STAGE_FIELDS/WIN_FIELDS/SWITCH_FIELDS/CONTROL_FIELDS; data/processed CSV columns are self-describing and reports define every estimand.
Expected ranges and failure diagnosis: a 4x56s full arm-run ~230-235s wall on tested nodes, raw 2.5-3.8 MB, ~850k-950k requests; B3 70-73s and ~400k-600k requests; B1/B2/B3 raw verifier mismatch must be 0; hard errors stop track (failures.csv preserved, no retry). If node load high, subtree nonempty, missing redis/g++, or windows pending !=0, stop and do not measure; if a run fails, retain partial and report missing, never fabricate or substitute.

## 7. Workloads and scope
Round19 B tracks use the same Redis Lua CPU-bound request as Round18 formal. Task F's broader workloads (HTTP/Nginx/Poisson/other quotas) are reported separately as exploratory and only if actually run; absence is explicitly recorded in reports/10_generalization.md. No result in this toolkit should be used as production validation.
