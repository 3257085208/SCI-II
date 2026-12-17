# 00 — Executive summary (Round 15)

Status: Experiment A (P0) was executed in full on both authorized idle 2-vCPU hosts (LEC-069, LEC-058) in parallel.
Experiments B, C and D were NOT_RUN (time budget; single-experiment-per-host rule); E is BLOCKED_NO_MULTICORE_NODE; F was limited to local unit tests.
Formal data: 120 arm-runs, 240 measured 60 s stages, 86,292,000 requests (43,146,000 per host), 72,000 measured 400 ms windows, zero failed runs, zero excluded blocks.
Frozen kit committed before the first formal run (3e329b39); freezes at 2026-12-17T13:46:42Z; first formal run 13:46:59Z; last finished 17:54:16Z.

## What was asked

Does the offline 350 ms failure mode of the original Round 14 controller (oscillation at 350 ms burst spacing) occur on real Linux cgroup v2 + Redis, and does the v16 Sparse-priority candidate remove it and improve real tail latency without hurting the historical 200 ms case or throughput?

## Headline results (whole-stage p99, Geometric mean of block ratios, 95% block-bootstrap CI, n=12 paired blocks per host; <1 favours Sparse-priority)

| Endpoint | LEC-069 | LEC-058 |
|---|---|---|
| B350 p99 (PRIMARY), APC_sparse / APC_orig | 0.831 [0.783, 0.887], 11/12 blocks improved, exact sign-flip two-sided p=0.0010, Holm 0.029 | 0.861 [0.805, 0.927], 10/12 improved, p=0.0059, Holm 0.170 |
| B350 steady p99 | 0.830 [0.781, 0.886] | 0.860 [0.804, 0.927] |
| B350 p99.9 | 0.848 [0.804, 0.893], 12/12 improved | 0.852 [0.798, 0.916], 10/12 improved |
| B200 p99, APC_sparse / APC_orig | 1.165 [1.034, 1.332], 5/12 improved, p=0.0430, Holm 0.859 (REGRESSION) | 0.997 [0.845, 1.176], 7/12 improved, p=0.970 (no difference) |
| B200 steady p99 | 1.209 [1.055, 1.413] | 1.010 [0.849, 1.197] |
| Joint (equal-weight geometric mean over B200 and B350 stages) p99 | 0.984 [0.920, 1.058], p=0.672 | 0.926 [0.848, 1.017], p=0.143 |
| Window-based achieved throughput ratio | B350 1.00002 [0.99992, 1.00014]; B200 1.00006 [0.99988, 1.00031] | B350 1.0001 [1.0000, 1.0003]; B200 0.9998 [0.9996, 1.0000] |

Controller behaviour (all 12 blocks, 7,200 windows per adaptive arm and host):
- APC_orig: 856 writes (LEC-069) / 858 (LEC-058) over 48 measured minutes; 423 / 424 rollbacks; during B350 stages only 53.2% / 53.1% of windows target H100 (35.25 / 35.33 writes per minute, 17.63 / 17.67 rollbacks per minute); actual H100 residency 53.16% / 53.05% of B350 time; at B200 99.89% target H100.
- APC_sparse: 12 writes total on each host (one initial H5->H100 transition per 4-minute run), 0 rollbacks; target H100 in 100% of windows; actual H100 residency 99.83% of measured time; no write in the 350 ms stages except in the six blocks that start with a 350 ms stage.
- APC_rate_only switches almost identically to APC_orig (852 / 860 writes; B350 target 53.39% / 52.94%), its B350 p99 ratio vs orig is 0.973 / 1.051 (not significant).
- Timing per window (mean, both hosts range): decision 7.6-9.5 us, cpu.max write 70-116 us, readback 43-58 us. Write total for the original controller at 350 ms is 1.34-2.00 ms per minute of wall time; for Sparse-priority 0.018-0.029 ms per minute. Throughput and CPU accounting: see 07 and 14.

## Interpretation

1. The 350 ms failure is real: on both hosts the original controller alternates between H100 and H5 with a regular 7-window (2.8 s) period during 350 ms stages (see Page008), loses H100 for about 47% of the stage time, and its B350 p99 is statistically indistinguishable from fixed H5 (orig/H5 1.032 [0.965, 1.091] on LEC-069; 1.039 [0.963, 1.110] on LEC-058) and worse than fixed H100 on LEC-069 (orig/H100 1.157 [1.084, 1.234]).
2. Sparse-priority removes the oscillation and converts that into a real, replicated tail-latency gain at 350 ms: -17% (LEC-069) and -14% (LEC-058) whole-stage p99 versus the original, 11/12 and 10/12 blocks improved, p99.9 also lower. It is the only tested online arm that simultaneously lowers B350 p99 significantly on both hosts.
3. The gain is not free everywhere: at 200 ms on LEC-069 Sparse-priority is worse than the original (+16.5% whole-stage p99, +20.9% steady p99, CI excludes 1; raw p=0.043), because the original is very good there (orig/H5 0.717, 12/12 blocks) while Sparse-priority gives up that specialisation. On LEC-058 the 200 ms difference is undefined (point estimate 0.997, CI [0.845, 1.176]). The joint two-regime metric is not significant on either host.
4. Sparse-priority versus the best fixed arm at 350 ms (H100) is not statistically resolved: 0.962 [0.908, 1.018] on LEC-069 and 0.939 [0.830, 1.041] on LEC-058, both favouring Sparse-priority in point estimate but with CIs that include 1. At 200 ms fixed H100 itself beats fixed H5 on both hosts in these burst-only stages (H100/H5 0.755 and 0.817).
5. Throughput: the workload is open-loop with a fixed 3000 req/s plan; completed-stage counts are identical by construction (ratio 1.0000), and window-based achieved completion rates differ by <0.03% (lower 95% bound >= 0.9996), far inside the 2% non-inferiority margin. This shows the offered rate was met; it does not show equal maximum capacity.
6. Late replies (latency > 250 ms): LEC-069 original and Sparse both 0; H5 B350 2,148, APC_rate_only B200 725. LEC-058 original B350 644, Sparse B350 721, H100 B200 7,144 and B350 6,439, H5 B350 2,291. Sparse did not increase late replies on LEC-069 and changed them only slightly on LEC-058.

## Verdict

C — the improved controller is effective only in a specific regime: it fixes the measured 350 ms oscillation failure with a clear real p99/p99.9 benefit on two independent hosts, but it is not uniformly better than the original (a 200 ms regression on LEC-069, neutral on LEC-058), its advantage over fixed H100 is not statistically established, and the evidence covers one workload on two pinned 2-vCPU guests only. It should be presented as a targeted remedy for long-period bursts with an explicit operational envelope, not as a universal replacement. See 17_final_verdict.md for the 20 answers.
