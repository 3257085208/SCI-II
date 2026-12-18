# Round 18 — Independent exploration: 275 ms periodic bursts and think-time closed loop (NOT formal main)

Status: exploratory addendum frozen before calibration (KIT_EXPLORATORY/FREEZE_EXPLORATORY_CALIB; commit 0e0a9e9) and exploration plan/choice frozen before any exploration run (commit 8829c17; FREEZE_EXPLORATION_RUN.json). Formal main data/statistics/verdicts were complete and untouched before this addendum. Both authorized nodes LEC-069 and LEC-058; aliases only; same safety/cgroup/Redis/Meter/Policy/Guard/CPU binding/prewarm 2.0 s semantics, 16 connections. All exploratory results are descriptive only (n=4 blocks/host), excluded from every formal endpoint, bootstrap, verdict and V18 claim.

## 1. Calibration first (frozen rule applied before exploration; 10 calibration runs/host)

Burst275 candidates reqs/frame R in {300,600,900,1200} -> nominal offered loads R/0.275 = 1090.9, 2181.8, 3272.7, 4363.6 req/s; one 22 s stage fixed H5. Think-time candidates think_ms in {0.2,1,2,5,10,20} ms wait after each observed reply before the next closed-loop send; one 22 s stage fixed H5. Predeclared choice: largest R with fixed-H5 stage p99<=250 ms; smallest think_ms with p99<=250 ms. Both pass all candidates on both hosts:

| Host | Stage | Candidate | Requests/planned | p99 ms | mean ms | late >250 ms | achieved RPS |
|---|---|---|---:|---:|---:|---:|---:|
| LEC-069 | B275 | R300 (1090.9/s) | 24,000/24,000 | 45.36 | 21.87 | 0 | 1090.9 |
| LEC-069 | B275 | R600 (2181.8/s) | 48,000/48,000 | 106.74 | 66.97 | 0 | 2181.8 |
| LEC-069 | B275 | R900 (3272.7/s) | 72,000/72,000 | 153.41 | 105.25 | 0 | 3272.7 |
| LEC-069 | B275 | R1200 (4363.6/s) | 96,000/96,000 | 192.29 | 138.60 | 0 | 4363.6 |
| LEC-069 | ClosedThink | 0.2 ms | 111,081 | 11.97 | 2.95 | 0 | 5049.1 |
| LEC-069 | ClosedThink | 1 ms | 122,902 | 5.89 | 1.56 | 0 | 5586.5 |
| LEC-069 | ClosedThink | 2 ms | 98,563 | 2.29 | 1.11 | 0 | 4480.1 |
| LEC-069 | ClosedThink | 5 ms | 58,344 | 1.72 | 0.76 | 0 | 2652.0 |
| LEC-069 | ClosedThink | 10 ms | 32,607 | 1.72 | 0.50 | 0 | 1482.1 |
| LEC-069 | ClosedThink | 20 ms | 17,031 | 1.42 | 0.43 | 0 | 774.1 |
| LEC-058 | B275 | R300 | 24,000/24,000 | 53.83 | 27.83 | 0 | 1090.9 |
| LEC-058 | B275 | R600 | 48,000/48,000 | 108.12 | 72.15 | 0 | 2181.8 |
| LEC-058 | B275 | R900 | 72,000/72,000 | 155.74 | 111.84 | 0 | 3272.7 |
| LEC-058 | B275 | R1200 | 96,000/96,000 | 185.50 | 140.53 | 0 | 4363.6 |
| LEC-058 | ClosedThink | 0.2 ms | 101,207 | 11.25 | 3.25 | 0 | 4600.3 |
| LEC-058 | ClosedThink | 1 ms | 109,206 | 6.19 | 1.84 | 0 | 4963.9 |
| LEC-058 | ClosedThink | 2 ms | 93,091 | 2.31 | 1.21 | 0 | 4231.4 |
| LEC-058 | ClosedThink | 5 ms | 55,889 | 1.76 | 1.00 | 0 | 2540.4 |
| LEC-058 | ClosedThink | 10 ms | 32,286 | 1.65 | 0.58 | 0 | 1467.5 |
| LEC-058 | ClosedThink | 20 ms | 16,922 | 1.32 | 0.55 | 0 | 769.2 |

Predeclared selection: both hosts choose R=1200 reqs/frame (4363.6 req/s nominal offered load; 160 frames in 44 s = 192,000 planned requests per burst stage) and think_ms=0.2 ms. Writes: data/calibration_summary.csv, data/calib_choice.json. Calibration raw rows verified independently: 680,528 records LEC-069 / 648,601 LEC-058, 550 windows/host, mismatch 0, max stage p99 raw error 0.00064/0.00057 ms (audit/<host>/<host>_calib_audit.json). A calibration candidate-unit bug in the analyzer (rps vs reqs/frame) was caught and fixed before plan/exploration, disclosed in report 07.

## 2. Exploration runs (4 paired blocks/host; 5 arms x 4 blocks=20 arm-runs/host; excluded)

Frozen plan freeze/explore_plan.json: 4 blocks per host (even forward B275|ClosedThink, odd reverse ClosedThink|B275; 2 each), five arms once per block in seed-17018 randomly permuted order with shared offset/seed per block; each arm 2.0 s warm-up B200/600 (6000 replies) + 2 x44 s stages (110 x400 ms windows each; 220 windows/run; 4400 windows/host). B275 = periodic burst period275 ms width40 ms R=1200 reqs/frame -> 192,000 planned requests per 44 s stage (nominal4363.6 req/s); ClosedThink = 16-connection closed loop with think_ms=0.2 ms after each observed reply. All runs rc=0, 0 failures, 0 retries; 40/40 planned exploratory arm-runs (20/host). Raw exploratory records 8,203,988 (LEC-069; 31,879,984 bytes) and 7,823,921 (LEC-058; 31,182,343 bytes); independent raw verifier (explore/verify_explore.py, own C++ decoder) zero mismatches: 20 raw files/host, raw_rows match, n/planned, ordering, stage p99 error max0.00089/0.00093 ms, 4400 windows/host; outputs audit/<host>/<host>_explore_audit.json.

### Per-mode stage p99 geometric mean across 4 blocks (ms; descriptive only)

| Host | Mode | H5 | H100 | Original | Sparse | busy_only |
|---|---|---:|---:|---:|---:|---:|
| LEC-069 | B275 | 188.89 | 184.71 | 207.72 | 190.18 | 193.51 |
| LEC-069 | ClosedThink | 9.85 | 51.84 | 9.69 | 9.69 | 9.66 |
| LEC-058 | B275 | 187.68 | 187.40 | 216.59 | 185.31 | 193.20 |
| LEC-058 | ClosedThink | 10.28 | 52.52 | 11.14 | 18.09 | 10.22 |

Per-block exploratory G2 (geometric mean of two stage p99s; block ratio busy_only/baseline; 4 blocks; no CI/inference declared):

| Host | Contrast | Geometric mean ratio | Min | Max | Per-block ratios |
|---|---|---:|---:|---:|---|
| LEC-069 | busy_only/H5 | 1.002 | 0.907 | 1.230 | 0:1.2299;1:0.9071;2:0.9746;3:0.9273 |
| LEC-069 | busy_only/H100 | 0.442 | 0.413 | 0.488 | 0:0.4879;1:0.4275;2:0.4424;3:0.4126 |
| LEC-069 | busy_only/Original | 0.964 | 0.918 | 1.007 | 0:1.0071;1:0.9185;2:0.9498;3:0.9816 |
| LEC-069 | busy_only/Sparse | 1.007 | 0.868 | 1.257 | 0:1.2572;1:0.8681;2:0.9567;3:0.9842 |
| LEC-058 | busy_only/H5 | 1.012 | 0.940 | 1.103 | 0:1.1026;1:1.0211;2:0.9403;3:0.9891 |
| LEC-058 | busy_only/H100 | 0.448 | 0.418 | 0.475 | 0:0.4606;1:0.4752;2:0.4400;3:0.4178 |
| LEC-058 | busy_only/Original | 0.904 | 0.845 | 1.020 | 0:0.8777;1:1.0205;2:0.8841;3:0.8451 |
| LEC-058 | busy_only/Sparse | 0.767 | 0.453 | 0.970 | 0:0.4535;1:0.9704;2:0.9262;3:0.8508 |

Switches/late/CPU:
- Over 4 blocks/host, H100/H5 0 writes. Original 160 writes /80 rollbacks each host; Sparse 6/2 (069),5/1 (058); busy_only 6/2 each. Guard shadow virtual switches 6 (H100/H5/Sparse/busy_only) or10 (Original) per host over20 runs. busy_only B275 windows all target H100 (busy mean0.698/0.710, all<0.95 -> 440/440 per arm); ClosedThink windows all target H5 (busy mean0.9988/0.9996, 440/440 >=0.95) -> B275 uses H100-like quota but remains slightly slower than H100/H5 at this 275ms/high-load calibration (p99 193.5/193.2 vs H5 188.9/187.7, H100184.7/187.4), and ClosedThink is H5-parity (9.66/10.22 vs9.85/10.28). Sparse ClosedThink worsens on LEC-058 (18.09 ms vs H5 10.28) as in formal; Original B275 slower (207.7/216.6). No protocol pass/fail is defined for exploration.
- Late >250 ms occurred only in B275: LEC-069 H5 205, Original 924, others0; LEC-058 Original356, others0; ClosedThink all arms0. Driver thread CPU mean per 88 s measured run: 16.56-16.90 s (LEC-069) and17.80-19.06 s (LEC-058); Redis CPU mean 39.1-40.8 s /39.6-40.9 s; measured wall ~88.1 s; max driver lateness 7.3-20.8 ms /4.3-18.0 ms. (Full per-run CSVs under results/<host>/tracks/explore, calibration under results/<host>/tracks/calib.)

## 3. Exploratory interpretation and limits

- Calibrated fixed-H5 tolerable load rule chose the top burst candidate R1200 (4363.6 req/s nominal, p99185-192ms<250ms) and the most aggressive think-time 0.2ms (p9911.3-12ms<250ms), so this exploration examines two quite different stress points, not a tuned optimum.
- At 275ms bursts the busy-only guard still requests H100 in bursts (busy<0.95) but its realized p99 is not better than fixed H5/H100 at this load and is far from uniformly better than Sparse; at the very short think-time closed loop busy is essentially always1 so busy_only behaves like H5 (which beats H100 and avoids Sparse's LEC-058 closed regression), but no inference is made from only4 blocks.
- All exploration is independent of formal primary/closed criteria; no formal sample, verdict, report or V18 claim changes because of it. Figure R18_Fig7_exploration.svg/pdf. Raw/CSV preserved; excluded from MANIFEST formal stats; explicit exploratory label.
