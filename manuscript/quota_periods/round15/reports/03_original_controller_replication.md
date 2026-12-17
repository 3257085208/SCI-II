# 03 — Original controller: offline reproduction and live replication

## Offline (V16 diagnostics, reproduced 2026-12-17 in /tmp/v16verify)

synthetic.csv (810 schedules, 121,500 windows) identical to the archived file. shadow.csv: 10,976 logged Round 14 control windows; replay of the unchanged ApcRateLiveController reproduces every logged decision (0 mismatches); Sparse changes 50 windows. At 350 ms / 40 ms / 3000 req/s the offline mean for the original is 73.97 H100-target windows out of 150 (49.31%) and 38.80 changes per minute, while at 150, 200 and 250 ms the original targets H100 in 149.93-150.00 of 150 windows with 1.00 change/min.

## Live replication in Round 15 (Experiment A)

APC_orig was instantiated from the unchanged Round 14 class (confirm_windows=1, mode="combined", APC_RATE_CFG unchanged) and executed 12 times per host with real cgroup writes and readback.

| Quantity at B350 (live) | LEC-069 | LEC-058 | Offline (350 ms, 40 ms) |
|---|---|---|---|
| Writes during B350 stages | 846 in 3,600 windows | 848 in 3,600 windows | - |
| Writes per minute of B350 time | 35.25 | 35.33 | 38.80 changes/min |
| Rollbacks during B350 | 423 | 424 | - |
| Rollbacks per minute | 17.63 | 17.67 | - |
| H100 target share, B350 windows | 53.17% | 53.06% | 49.31% |
| Actual H100 time share, B350 | 53.16% | 53.05% | not modelled |

- Live write rate is 3.55 (LEC-069) / 3.47 (LEC-058) per minute lower than the offline mean, i.e. about 9.1% / 8.9% relative deviation. Live H100 share is 3.86 / 3.75 percentage points higher than offline.
- The live oscillation is not random chatter: in LEC-069 block 0 the first B350 stage shows a regular 7-window cycle H5,H5,H5,H5,H100,H100,H100 (2.8 s period) repeating for the whole 60 s stage (see figure figures/Page008.svg, window table results/LEC-069/tracks/A/windows.csv). The regular cycle is what the offline model attributes to alternating windows that contain one burst (closed-like occupancy 0.85+) and windows that contain two bursts or an intermediate occupancy.
- All 846-848 B350 decisions were executed and verified by readback; the controller's target share equals the time-weighted residency within 0.01 pp, so the oscillation is not an execution artefact. Under B200 stages the original is continuously at H100 (target 99.89%, residency 99.61% including the first window at H5; only 10 writes in 3,600 B200 windows, which are the initial activation in even blocks).
- The unmodified rate-only ablation behaves almost identically to the original at these two workloads: B350 writes 842 (LEC-069) / 850 (LEC-058), rollbacks 421 / 425, B350 H100 target 53.39% / 52.94%; its B350 p99 ratio vs the original is 0.973 [0.934, 1.010] and 1.051 [0.988, 1.149]. The sub-slot features therefore contributed little to the live decisions in this workload; the oscillation is driven by the rate/occupancy rule shared by both.

## Does the original controller still deliver its historical benefit?

At B200 the original is better than fixed H5 on both hosts: APC_orig/H5 whole-stage p99 0.717 [0.623, 0.819] (LEC-069) and 0.712 [0.632, 0.802] (LEC-058), 12/12 improved blocks. At B350 the same comparison is 1.032 [0.965, 1.091] and 1.039 [0.963, 1.110] (not better than fixed H5), and versus fixed H100 it is 1.157 [1.084, 1.234] (LEC-069, significantly worse) and 1.090 [0.975, 1.212] (LEC-058). The original controller's value is therefore confined to the regime it was tuned on.
