# 07 — Controller cost: what was measured in Experiment A, and what was NOT measured

Status of Experiment D (D0-D5 decomposition, shadow decisions without writes, unmonitored baseline): NOT_RUN. Therefore the incremental costs D1-D0 (sampling), D2-D1 (original decision), D3-D1 (Sparse decision) are NOT available, and no thread-CPU isolation was performed. The measurements below come from instrumentation inside the Experiment A driver and are reported only for what they directly measure.

## Measured per-window timings (wall clock on the driver thread, monotonic ns, 7,200 windows per adaptive arm and host)

| Arm | Host | decision mean / p95 / max (us) | cpu.max write mean / p95 (us) | readback mean (us) | writes |
|---|---|---|---:|---:|---:|
| APC_orig | LEC-069 | 8.32 / 9.76 / 377.3 | 75.28 / 82.72 | 43.10 | 856 |
| APC_orig | LEC-058 | 9.49 / 14.25 / 119.1 | 111.84 / 179.21 | 57.30 | 858 |
| APC_sparse | LEC-069 | 7.63 / 9.64 / 671.0 | 70.25 / 87.17 | 45.34 | 12 |
| APC_sparse | LEC-058 | 8.77 / 14.10 / 95.1 | 116.13 / 154.91 | 58.25 | 12 |
| APC_rate_only | LEC-069 | 7.70 / 9.44 / 677.7 | 67.78 / 84.91 | 42.40 | 852 |
| APC_rate_only | LEC-058 | 8.77 / 13.35 / 83.4 | 113.24 / 173.10 | 54.92 | 860 |

decision = time around controller.step() only (classification + bookkeeping, no I/O); write = one Path.write_text of child cpu.max inside the cgroupfs; readback = immediate read_text plus parent check. A switch costs one write plus one readback.

## Derived totals over the full 12-run session per adaptive arm (43,146,000 requests, ~2,956-2,964 s wall)

| Arm | Host | decision total (ms) | write total (ms) | readback total (ms) | sum as % of one core | per 1M requests: decision ms | per 1M requests: write+readback ms |
|---|---|---:|---:|---:|---:|---:|---:|
| APC_orig | LEC-069 | 59.9 | 64.4 | 36.9 | 0.00545% | 1.388 | 2.349 |
| APC_orig | LEC-058 | 68.4 | 96.0 | 49.2 | 0.00720% | 1.584 | 3.363 |
| APC_sparse | LEC-069 | 54.9 | 0.8 | 0.5 | 0.00191% | 1.273 | 0.032 |
| APC_sparse | LEC-058 | 63.2 | 1.4 | 0.7 | 0.00220% | 1.464 | 0.048 |
| APC_rate_only | LEC-069 | 55.4 | 57.8 | 36.1 | 0.00505% | 1.285 | 2.176 |
| APC_rate_only | LEC-058 | 63.2 | 97.4 | 47.2 | 0.00701% | 1.464 | 3.352 |

- CPU time per second of the measured operations: decision about 0.019-0.023 ms per second; writes+readback of the original 0.034-0.073 ms per second; Sparse-priority below 0.0006 ms per second. Even if these wall times were charged entirely as CPU time, their sum for the original is 0.0055-0.0072% of one core and for Sparse-priority 0.0019-0.0022%.
- Per switch: write + readback = 118.4 us (LEC-069) and 169.1 us (LEC-058) for APC_orig; at 35.3 switches per minute this is 4.18 ms and 5.98 ms per minute of B350 time; Sparse-priority has ~0 switches per minute in steady state.
- These figures EXCLUDE the supervisor's own sampling work before the decision: sorting per-window latencies for q99, accumulating 20 sub-slot counters, asyncio scheduling and the wake-up itself. Maximum observed wake delay relative to the intended 400 ms boundary was 7.9-23.2 ms on LEC-069 and 54-133 ms on LEC-058 (largest for APC_sparse 132.9 ms). These outliers are logged in windows.csv (delay_ns) and are a property of sharing one Python event loop between driver and supervisor; they are not included in the controller timing above. No claim of isolated controller CPU time is made.
- The D4/D5 feedback effect of changed scheduling on Redis is visible in the resource table below and must not be read as controller overhead.

## Redis process CPU, throttling and host steal per arm (runs.csv aggregation over 12 runs)

| Arm | Host | Redis CPU ms/s (usr+sys) | child usage cores | nr_throttled | throttled_usec per s | parent nr_throttled | parent throttled_usec | steal max % | idle min % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| H5 | LEC-069 | 273.88 | 0.2738 | 265,455 | 244,441.5 | 3,118 | 7,253,762 | 0.0 | 70.74 |
| H100 | LEC-069 | 300.14 | 0.3001 | 6,805 | 66,443.8 | 6,797 | 189,582,026 | 0.0 | 74.44 |
| APC_orig | LEC-069 | 294.56 | 0.2945 | 70,796 | 106,223.9 | 5,335 | 137,573,278 | 0.0 | 73.59 |
| APC_sparse | LEC-069 | 298.29 | 0.2982 | 12,129 | 49,955.3 | 9,507 | 270,057,504 | 0.0 | 74.41 |
| APC_rate_only | LEC-069 | 295.62 | 0.2956 | 70,566 | 113,026.6 | 9,017 | 160,550,435 | 0.0 | 73.47 |
| H5 | LEC-058 | 281.08 | 0.2810 | 272,433 | 251,667.5 | 1,975 | 5,644,790 | 0.0 | 69.17 |
| H100 | LEC-058 | 313.27 | 0.3132 | 10,696 | 56,291.1 | 9,974 | 320,725,706 | 0.0 | 72.58 |
| APC_orig | LEC-058 | 306.85 | 0.3068 | 73,277 | 99,454.7 | 8,287 | 178,649,816 | 0.0 | 71.61 |
| APC_sparse | LEC-058 | 311.21 | 0.3111 | 13,955 | 72,458.2 | 8,952 | 194,338,217 | 0.0 | 72.71 |
| APC_rate_only | LEC-058 | 307.44 | 0.3073 | 75,378 | 117,258.3 | 9,043 | 226,937,178 | 0.0 | 71.61 |

- Fixed H5 throttles most often (about 4x the child nr_throttled of the original and 20x that of Sparse-priority) and has the highest throttled_usec/s; the adaptive arms behave like H100 for most of the time. These are outcomes of the scheduling policy, not controller overhead.
- The late-reply and latency consequences are in 04; throughput (achieved window rate) differs by <0.03% between Sparse and original on both hosts.
