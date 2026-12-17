# 02 — Protocol, freeze and analysis definitions

- Freeze time (UTC): 2026-12-17T13:46:42Z (freeze.json); first formal run started 13:46:59Z; last ended 17:54:16Z. No formal data existed at freeze time.
- Baseline repository commit: f7c44456004b22941141754f4bf5a94bc108fe01. Frozen kit pushed before measurement as commit 3e329b3946097c522afb76da8c85174700657bc5.
- KIT.sha256 (7 files): PROTOCOL.md, harness/r15core.py, harness/r15run.py, harness/test_r15.py, freeze/plan.json, freeze/plan.csv, freeze.json. Values are in KIT.sha256; freeze.json repeats file hashes and constants.
- Full protocol text: ../PROTOCOL.md. Every planned run: freeze/plan.json (machine readable) and freeze/plan.csv (summary).

## Frozen design of Experiment A

- Hosts: LEC-069, LEC-058; both in parallel; one experiment per host at a time.
- Workload: Redis Lua EVALSHA (10000-iteration loop), 16 persistent Unix-socket clients, server pinned to CPU0 in the child cgroup, driver and supervisor on CPU1.
- Arms: H5 (child cpu.max 2550 5000), H100 (51000 100000), APC_orig (Round 14 ApcRateLiveController confirm=1 mode=combined), APC_sparse (v16 Sparse subclass: active_slot_frac >= 0.85 -> closed; <= 0.72 -> burst; else original combined), APC_rate_only (Round 14 mode=rate_only). Parent always 50000 100000. All adaptive arms start at H5.
- Blocks: 12 per host (fixed a priori from the time budget), each running the five arms in a randomized order drawn from seed 202615:A:<alias>:<block>, sharing offset_us. offsets per block (ms): 0,40,80,120,160,200,240,280,320,17,137,257.
- Arm-run: 5 s warm-up (200 ms schedule, not measured) + four consecutive 60 s stages without restarting Redis or the controller. Even blocks: B200, B350, B350, B200. Odd blocks: B350, B200, B200, B350.
- Schedules: burst of W=40 ms every P ms with R = 3000*P/1000 requests spread uniformly inside the burst (600 at 200 ms, 1050 at 350 ms), phase offset from the block offset. Mean offered rate 3000 req/s.
- Raw per-request traces: archived for block 0 of each host only (5 arms x 4 stages x 719,100 requests = 3,595,500 requests per host). This restriction was frozen before measurement for repository volume reasons; all other blocks have complete per-window and per-stage aggregates.

## Endpoints and statistics (frozen in PROTOCOL.md before data)

- Unit of inference: complete paired block (n=12 per host). Per block and arm, the mode statistic is the geometric mean of the two stage values of that mode; the block effect is a ratio candidate/baseline.
- Primary: whole-stage p99 ratio APC_sparse/APC_orig at B350.
- Reported for every contrast x mode x metric: n_blocks, geometric mean ratio, median, IQR of raw ratios, 95% percentile block-bootstrap CI (50,000 resamples, RNG seeded from 202615 xor crc32(contrast|mode|metric)), improved/worsened block counts, worst/best block and ratio, exact sign-flip two-sided p and one-sided improvement p (2^12 sign patterns), and Holm-Bonferroni adjusted two-sided p within the 33 mode x metric rows of each contrast.
- Metrics: whole-stage p99, steady p99 (first 1.0 s of each stage excluded), p99.9, steady p99.9, p50, p95, max, dispatch p99, response p99, completed RPS (stage), achieved window RPS, late replies per 1,000 (latency > 250 ms frozen deadline), plus controller telemetry.
- Joint metric: per block and arm geometric mean over the four stages (equal weight to B200 and B350); NOT a pooled request quantile.
- Throughput non-inferiority margin 2%: one-sided 95% lower bootstrap bound of candidate/baseline >= 0.98.

## What changed in the analysis code after launch (transparent record)

The analysis scripts were written while Experiment A was running (analysis code was not part of the frozen hash list; endpoints and formulas above are the frozen ones). Two corrections were made to analysis code during processing, before any result was reported as final:
1. Per-run H100 residency: the first implementation pooled readback timestamps across blocks (which share a relative time origin), producing inflated residency values. Fixed to compute residency separately inside each run/block and sum intersections with each window. The faulty intermediate numbers were never used in a report or push; final values are internally consistent (e.g. original target H100 share 53.17% vs residency 53.16% at B350).
2. Window-based achieved throughput (ach_rps) and late-reply counts were added to the reported metrics; stage comp_rps is degenerate for an open-loop fixed plan (ratio identically 1.0000) and is reported as such, not as evidence of equal capacity.

The raw data, harness and frozen plan were not changed. The independent audit script does not import r15stats.py.
