# 14 — Claim matrix (what V17 may say after Round 15)

Status legend: SUPPORTED (by Round 15 live data), QUALIFIED (only under stated conditions), NOT_SUPPORTED / OPEN.

| # | Claim | Round 15 evidence | Status for V17 |
|---|---|---|---|
| C1 | At 350 ms burst period / 40 ms width / 3000 req/s the original 400 ms controller oscillates live | Both hosts: 846 / 848 writes and 423 / 424 rollbacks in 3,600 B350 windows (35.3 writes/min); regular 7-window cycle; H100 target and time share only 53.2% / 53.1%; replay identical | SUPPORTED; replaces the offline-only status of the 350 ms failure |
| C2 | The live oscillation rate agrees with the offline model quantitatively | Offline 38.80 changes/min and 49.31% H100; live 35.25 / 35.33 writes/min (-9.1% / -8.9%) and 53.17% / 53.06% H100 (+3.9 / +3.8 pp) | QUALIFIED: same order and failure shape, about 9% lower rate and slightly higher H100 share live |
| C3 | The oscillation costs real tail latency | Original at B350: p99 ratio vs H5 1.032 [0.965, 1.091] / 1.039 [0.963, 1.110]; vs H100 1.157 [1.084, 1.234] / 1.090 [0.975, 1.212]; H100/H5 0.892 / 0.952 | QUALIFIED: clear vs H100 on LEC-069 (significant), not significant on LEC-058; original loses the fixed H100's advantage |
| C4 | Sparse-priority removes the oscillation | 12 writes and 0 rollbacks in 48 measured minutes per host vs 856 / 858 and 423 / 424; H100 target 100%, actual time share 99.83%; no further switch during measured stages | SUPPORTED (same workload points) |
| C5 | Sparse-priority lowers real p99 at 350 ms versus the original | Whole-stage p99 0.831 [0.783, 0.887] LEC-069, 0.861 [0.805, 0.927] LEC-058; 11/12 and 10/12 blocks; p 0.0010 / 0.0059; Holm 0.029 / 0.170; p99.9 0.848 / 0.852 | SUPPORTED on both hosts (raw); family-wise significance on LEC-069 only |
| C6 | Sparse-priority is a safe drop-in replacement for the original in all regimes | B200 on LEC-069: p99 +16.5% [1.034, 1.332], steady p99 +20.9%, p99.9 +11.3%; neutral on LEC-058; JOINT not significant on either | NOT_SUPPORTED; claim must be limited to long-period burst regimes, and 200 ms behaviour is a named cost |
| C7 | Sparse-priority beats the best fixed period at 350 ms | vs H100: 0.962 [0.908, 1.018] / 0.939 [0.830, 1.041] | OPEN: point estimates favour Sparse, CIs include 1 |
| C8 | Sparse-priority loses throughput | achieved window rate ratio 1.00002 / 1.0001 at B350; late replies 0 vs 0 on LEC-069, +77 replies (721 vs 644) on LEC-058 | NOT_SUPPORTED on throughput (non-inferior, far inside 2% margin); residual late-reply tail on LEC-058 noted |
| C9 | Original controller improves 200 ms burst tails | orig/H5 B200 0.717 / 0.712, 12/12 blocks on both hosts | SUPPORTED and replicated on both hosts |
| C10 | Shorter fixed period H5 is better for these open-loop bursts | H100/H5 B350 0.892 [0.825, 0.947] / 0.952 [0.885, 1.045]; B200 0.755 [0.660, 0.857] / 0.817 [0.683, 0.996] | NOT_SUPPORTED for pure open-loop bursts at either period: fixed H100 is lower than fixed H5 on both hosts (significant on LEC-069 at both periods, borderline LEC-058). Round 14's H5 benefit came from mixed burst/closed bursts, not contradicted but not applicable here. |
| C11 | Rate-only explains the live oscillation | rate_only B350 target 53.39% / 52.94%, writes 842 / 850; rate_only/orig p99 0.973 / 1.051 | SUPPORTED as observation for these workloads: slot features changed few live decisions |
| C12 | Controller overhead is negligible | measured decision 7.6-9.5 us/window, write 70-116 us, readback 43-58 us; measured sum <= 0.0072% of one core; D0-D5 not run | QUALIFIED: only per-window instrumentation inside a shared driver thread; no isolated CPU accounting |
| C13 | Low-rate Poisson misclassification is harmless in practice | no live test | OPEN; must remain a stated limitation |
| C14 | Valid on multicore / multi-worker / bare metal / other workloads | no Round 15 data | NOT_SUPPORTED; restrict to pinned 2-vCPU guests, Redis Lua |
| C15 | Production-ready or fault-tolerant | only local unit tests and hard-fail guards | NOT_SUPPORTED |
