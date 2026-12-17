# Round 15 — execution status (2026-12-17/18)

Repository baseline f7c44456004b22941141754f4bf5a94bc108fe01; Round 15 additions only under manuscript/quota_periods/round15/. Frozen kit pushed at 3e329b3946097c522afb76da8c85174700657bc5 (2026-12-17T13:46:42Z freeze, first formal run 13:46:59Z).

## Experiments

| Experiment | Priority | Status | Where |
|---|---|---|---|
| Stage 0 environment audit and V16 offline verification | P0 | DONE | reports/01_preflight.md, reports/03 |
| A — 350 ms live validation (12 paired blocks per host, 5 arms, 4 x 60 s stages per run) | P0 | DONE on LEC-069 and LEC-058 (120 runs, 86,292,000 formal requests, 0 failures, 0 exclusions) | reports/04, data/, results/, raw/, figures/Page008, Page010, Page011 |
| B — classifier robustness matrix and extra loads | P1 | NOT_RUN | reports/05 |
| C — dynamic transitions | P0 in task | NOT_RUN | reports/06 |
| D — D0-D5 controller overhead decomposition | P0 in task | NOT_RUN (only in-thread per-window timing measured in A) | reports/07 |
| E — multicore / multi-worker | P1 | BLOCKED_NO_MULTICORE_NODE | reports/08 |
| F — safety / failure handling | P1 | local unit tests only (17 pass); no system fault injection | reports/09, harness/test_r15.py |
| Independent statistics, audit, figures, archive | P0 | DONE | reports/10, 11, 12, 13, 14, 15, 16, 17 |

## Primary result (details and all secondary endpoints in reports/04)

| Host | APC_sparse / APC_orig whole-stage p99 at 350 ms (geo mean ratio [95% block-bootstrap CI], n=12) | Exact sign-flip p | Holm p | Blocks improved | Oscillation: original writes/rollbacks vs Sparse writes/rollbacks (48 min per host) |
|---|---|---|---:|---:|---|---|
| LEC-069 | 0.8312 [0.7832, 0.8872] | 0.000977 | 0.0293 | 11/12 | 856/423 vs 12/0 |
| LEC-058 | 0.8608 [0.8054, 0.9268] | 0.005859 | 0.1699 | 10/12 | 858/424 vs 12/0 |

At 200 ms: LEC-069 Sparse/Orig p99 1.1653 [1.0341, 1.3315] (regression, raw p 0.043); LEC-058 0.9965 [0.8446, 1.1760]. Throughput non-inferior (window achieved-rate ratio lower 95% bound >= 0.9996 against a 0.98 margin). Verdict: C (regime-specific effect with a clear boundary). Twenty answers: reports/17_final_verdict.md.

## Verification

- Node-side: each host 60 runs, 240 stages, 36,000 windows, no failures.csv; targets on both nodes cleaned (/tmp/r15_* removed, rmdir /sys/fs/cgroup/r15_delegated, no experiment processes left).
- Local audit: 11/11 checks OK on each host; 3,595,500 raw trace rows per host recomputed; controller replay 43,200 windows 0 mismatch; raw volumes reassemble to audited SHA-256 (10/10 formal traces; RAWVOLUMES.csv).
- SHA256SUMS.txt at this directory covers all delivered files; MANIFEST.csv lists path, bytes, sha256, category. Raw traces are split into <= 8 MiB parts (largest file in this directory tree < 12 MiB).

## What this round does NOT establish

See reports/13_negative_results.md and 17: no live robustness matrix, no transition recovery, no isolated controller CPU/thread decomposition, no multicore evidence, no low-rate Poisson live data, no production-readiness.
