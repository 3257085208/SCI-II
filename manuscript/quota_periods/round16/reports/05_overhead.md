# 05 — Controller overhead decomposition (overhead track, 8 blocks per host)

Design: 8 blocks x 6 arms x 3 x 28 s stages [B350, Closed16, B200] (even) or [B200, Closed16, B350] (odd); 5 s warm-up; 48 arm-runs per host, all rc=0, 0 failures, 4,032 measured seconds per host. Arms: off (no controller, 20-sub-slot counters disabled; all request-level timestamps and per-window q99 remain recorded identically); count (slot counters enabled, no controller); shadow_original / shadow_sparse (controller.step executed on every window with no cgroup write; actual cgroup stays H5; controller virtual state evolves as if switching; no shadow switch triggers writes); live_original / live_sparse (real writers, live controllers from H5). All arms start at H5; fixed arms remain at H5; no failure/readback/isolation violation occurred (steal 0.0% in every run; parent cpu.max unchanged; all live readbacks exact).

Outputs: data/<host>/overhead_runs.csv, overhead_timings.csv, overhead_increments.csv, overhead_arm_means.csv; Figure R16_Fig5.

## 1. Whole-run CPU over the 84 s measured stages (mean of 8 blocks per arm; ms unless noted)

| Host | Arm | Thread CPU (ms) | Process CPU (ms) | Redis CPU (ms) | Thread % one core | Redis % one core | Requests per run | Sample sum (ms) | Decision sum (ms) | Write+readback (ms) | Actual writes/run |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| LEC-069 | off | 12,278.2 | 12,278.2 | 30,936.5 | 14.61% | 36.80% | 321,519 | 47.19 | 0 | 0 | 0 |
| LEC-069 | count | 12,366.7 | 12,366.7 | 30,814.9 | 14.71% | 36.66% | 322,528 | 64.26 | 0 | 0 | 0 |
| LEC-069 | shadow_original | 12,385.3 | 12,385.3 | 30,855.7 | 14.73% | 36.71% | 322,167 | 61.72 | 1.826 | 0 | 0 |
| LEC-069 | shadow_sparse | 12,602.3 | 12,602.3 | 30,911.0 | 14.99% | 36.77% | 319,577 | 65.42 | 1.680 | 0 | 0 |
| LEC-069 | live_original | 12,301.6 | 12,301.6 | 31,980.4 | 14.64% | 38.05% | 322,110 | 66.76 | 1.820 | 2.673 | 21.88 |
| LEC-069 | live_sparse | 12,307.4 | 12,307.4 | 32,352.2 | 14.64% | 38.49% | 322,039 | 71.04 | 2.302 | 0.417 | 2.75 |
| LEC-058 | off | 13,655.2 | 13,655.2 | 31,471.8 | 16.25% | 37.43% | 310,886 | 49.17 | 0 | 0 | 0 |
| LEC-058 | count | 13,787.3 | 13,787.3 | 31,332.1 | 16.40% | 37.27% | 310,400 | 78.03 | 0 | 0 | 0 |
| LEC-058 | shadow_original | 13,823.1 | 13,823.1 | 31,730.8 | 16.44% | 37.74% | 308,095 | 82.45 | 2.559 | 0 | 0 |
| LEC-058 | shadow_sparse | 13,820.7 | 13,820.7 | 31,445.9 | 16.44% | 37.41% | 308,331 | 75.51 | 2.049 | 0 | 0 |
| LEC-058 | live_original | 13,735.8 | 13,735.8 | 32,723.3 | 16.34% | 38.94% | 310,431 | 76.38 | 2.438 | 3.817 | 22.13 |
| LEC-058 | live_sparse | 14,057.6 | 14,057.6 | 33,165.7 | 16.72% | 39.45% | 307,606 | 75.37 | 2.078 | 0.453 | 2.25 |

Process CPU equals thread CPU (single Python thread drives everything); Redis CPU is the separate redis-server process (RUSAGE_CHILDREN usr+sys delta); normalizing Redis CPU by 84 s gives the % one core column. Thread CPU excludes warm-up, Redis and archive compression. "Sample sum" is the supervisor's measured per-window sampling section (sorting window latencies + q99 + slot statistics); it is common measurement present in all arms including off. "Decision sum" is measured controller.step time summed over the 210 windows of a run. Write+readback is the sum of measured write and readback durations of actual switch rows (live arms only).

## 2. Predeclared paired block increments (candidate − baseline; 8 paired blocks; mean difference [95% block-bootstrap CI]; ms over 84 s unless noted)

| Contrast (component) | Metric | LEC-069 | LEC-058 |
|---|---|---:|---:|
| count − off (20-sub-slot sampling) | thread CPU | **+88.56 [55.04, 127.68]** | **+132.08 [105.72, 158.26]** |
| | process CPU | +88.56 [55.04, 127.68] | +132.08 [105.72, 158.26] |
| | % of one core | +0.105% | +0.157% |
| | supervisor sample sum | +17.07 [13.65, 20.70] | +28.86 [24.71, 33.28] |
| | per 400 ms window (thread) | +421.7 us | +628.9 us |
| | per million requests | +274.6 ms | +425.5 ms |
| | Redis CPU | -121.5 [-243.5, 1.1] | -139.7 [-451.9, 51.1] |
| shadow_original − count (Original decision) | decision sum (direct) | **+1.826 [1.705, 1.955]** | **+2.559 [2.296, 2.918]** |
| | thread CPU | +18.59 [-36.26, 63.38] | +35.87 [-27.71, 117.77] |
| | % of one core (decision sum) | +0.0022% | +0.0030% |
| shadow_sparse − count (Sparse decision) | decision sum (direct) | **+1.680 [1.626, 1.728]** | **+2.049 [1.972, 2.139]** |
| | thread CPU | +235.54 [-25.00, 703.13] | +33.38 [-3.68, 87.04] |
| | % of one core (decision sum) | +0.0020% | +0.0024% |
| shadow_original − off (sampling + decision) | thread CPU | +107.15 [68.96, 150.68] | +167.94 [111.46, 248.04] |
| shadow_sparse − off | thread CPU | +324.10 [47.30, 802.50] | +165.46 [115.90, 231.03] |
| live_original − shadow_original (writes/readback + service feedback) | thread CPU | -83.70 [-125.25, -40.00] | -87.38 [-154.89, -32.79] |
| | Redis CPU | **+1124.71 [1053.14, 1206.92]** | **+992.50 [642.62, 1269.11]** |
| | write+readback sum | **+2.673 [2.364, 3.133]** | **+3.817 [3.589, 4.092]** |
| | per switch | 122.2 us | 172.5 us |
| | % one core (write+readback) | +0.0032% | +0.0045% |
| live_sparse − shadow_sparse (writes/readback + service feedback) | thread CPU | -294.81 [-730.82, -22.10] | +236.97 [-197.56, 1016.84] |
| | Redis CPU | **+1441.25 [1343.54, 1536.19]** | **+1719.85 [1585.52, 1847.72]** |
| | write+readback sum | **+0.417 [0.262, 0.652]** | **+0.453 [0.292, 0.602]** |
| | per switch | 151.7 us | 201.5 us |
| | % one core (write+readback) | +0.0005% | +0.0005% |
| live_original − count | thread CPU | -65.11 [-110.05, -17.54] | -51.52 [-82.24, -16.55] |
| | Redis CPU | +1165.48 [1041.57, 1282.12] | +1391.18 [1363.53, 1417.03] |
| | write+readback sum | +2.673 [2.364, 3.133] | +3.817 [3.589, 4.092] |

(All rows including shadow−off and live−count for both hosts, plus per-window/per-million/per-switch normalized columns, are in data/<host>/overhead_increments.csv. Values above are from the final frozen-stats output.)

## 3. Direct per-window and per-switch timings (mean / median / p95 unless noted; microseconds)

| Host | Arm | Sample cost us (mean / med / p95) | Decision cost us (mean / med / p95 / max) | Write us (mean / med) | Readback us (mean / med) | Switch total mean us | Write+readback ms/min | Switches in 8 runs |
|---|---|---|---:|---|---:|---:|---:|---:|
| LEC-069 | off | 224.7 / 148.9 / 461.7 | - | - | - | - | 0 | 0 |
| LEC-069 | count | 306.0 / 242.4 / 548.6 | - | - | - | - | 0 | 0 |
| LEC-069 | shadow_original | 293.9 / 231.6 / 528.2 | 8.69 / 8.07 / 11.21 / 204.92 | - | - | - | 0 | 0 |
| LEC-069 | shadow_sparse | 311.5 / 234.9 / 550.8 | 8.00 / 7.72 / 10.45 / 66.28 | - | - | - | 0 | 0 |
| LEC-069 | live_original | 317.9 / 246.4 / 562.2 | 8.67 / 8.09 / 10.95 / 92.58 | 80.20 / 66.96 | 41.99 / 41.71 | 122.19 | 1.91 | 175 |
| LEC-069 | live_sparse | 338.3 / 248.9 / 569.3 | 10.96 / 7.73 / 10.78 / 3156.24 | 70.09 / 69.44 | 81.65 / 46.12 | 151.73 | 0.30 | 22 |
| LEC-058 | off | 234.1 / 169.9 / 527.3 | - | - | - | - | 0 | 0 |
| LEC-058 | count | 371.6 / 306.5 / 684.0 | - | - | - | - | 0 | 0 |
| LEC-058 | shadow_original | 392.6 / 326.7 / 682.7 | 12.18 / 10.28 / 20.14 / 766.73 | - | - | - | 0 | 0 |
| LEC-058 | shadow_sparse | 359.6 / 303.8 / 675.8 | 9.76 / 8.90 / 16.32 / 175.71 | - | - | - | 0 | 0 |
| LEC-058 | live_original | 363.7 / 300.0 / 674.3 | 11.61 / 10.02 / 23.45 / 85.62 | 116.24 / 102.92 | 56.27 / 49.90 | 172.52 | 2.72 | 177 |
| LEC-058 | live_sparse | 358.9 / 292.8 / 673.6 | 9.90 / 8.66 / 16.14 / 580.18 | 127.70 / 118.88 | 73.80 / 55.42 | 201.50 | 0.32 | 18 |

Notes: sample cost is dominated by sorting window latencies and computing per-window q99 in the supervisor (common measurement, ~0.15-0.24 ms median even in off). Slot statistics add ~81 us (LEC-069) and ~137 us (LEC-058) per window to the supervisor sample section (difference of sample means count-off: 306.0-224.7 and 371.6-234.1 us), plus the inline per-offer slot counter cost which completes the total thread CPU increment in section 2. The extreme decision-cost maxima (3.156 ms live_sparse LEC-069; 0.766 ms shadow_original LEC-058) are single scheduling gaps in the Python event loop; medians/p95 are 7.7-10.3 / 10.5-23.5 us. Switch total = write + readback duration; the write+readback ms/min column is the mean over blocks of the summed switch cost divided by measured minutes.

## 4. What the CPU numbers mean

- Baseline measured cost of this prototype (off arm): main Python thread 12.28 s (LEC-069) / 13.66 s (LEC-058) of CPU over 84 s measured = 14.6% / 16.3% of one core, plus redis-server 30.94 s / 31.47 s = 36.8% / 37.4% of one core. Total measured Python+Redis CPU is ~51-54% of one core; the rest is kernel/other CPU and idle/steal (steal 0.0%).
- Sub-slot counting (count − off) adds 0.105% / 0.157% of one core in full, of which only 0.020% / 0.034% is the supervisor's sample section; the rest is incrementing one of 20 integer counters for each of ~322k sent requests in the Python driver hot path. This is a real but small cost (~0.42-0.63 us per request).
- Adding a controller decision without writes (shadow − count): direct decision timer is +1.83 / +2.56 ms per 84 s run for Original and +1.68 / +2.05 ms for Sparse (= 0.0020-0.0030% of one core). At the whole-run thread-CPU level the paired differences are not distinguishable from run-to-run CPU noise (+18.6 ms [-36.3, 63.4] and +235.5 ms [-25.0, 703.1] for Original/Sparse LEC-069; +35.9 [-27.7, 117.8] and +33.4 [-3.7, 87.0] LEC-058, all CIs include 0 or nearly). The directly measured decision timer is therefore the reliable estimate of controller compute; the thread CPU increment cannot resolve a ~2 ms effect against ~10-50 ms run variance.
- Writes/readback + live feedback (live − shadow): instruction cost is +2.673 / +3.817 ms per run for live_original (21.9/22.1 switches per run) and +0.417 / +0.453 ms for live_sparse (2.75/2.25 switches per run), i.e. ~122-202 us per switch and 0.0005-0.0045% of one core. The thread-level and Redis-level paired differences are much larger and opposite-signed: live_original lowers client-thread CPU by 83.7 / 87.4 ms while raising Redis CPU by 1,125 / 992 ms; live_sparse changes client-thread CPU by -295 / +237 ms and raises Redis CPU by 1,441 / 1,720 ms. These are real service-feedback effects of changing the quota (Redis executes more/throttled differently and the asyncio client's waiting/wakeup pattern changes), not controller instruction overhead. Live arms are fixed at H5 for off/count/shadows; live arms switch (Original oscillates B350 and rolls back Closed16; Sparse stays H100 in B350 and is trapped in Closed16 as in report 03/04, so their Redis CPU differs).
- Therefore the true "controller CPU" is the small incremental part: sub-slot sampling ~0.1-0.16% of one core (~0.27-0.43 ms per million requests), decision compute ~0.002-0.003% of one core (~5-8 ms per million requests), and write/readback ~0.0005-0.0045% of one core (0.12-0.20 ms per switch); the controller is not a material CPU consumer compared with the 51-54% total measured Python+Redis baseline. What matters for end-to-end behaviour is the quota decision's service feedback (including the Closed16 trap and the original's oscillation), not controller CPU.

**Answer to question 6:** Real total measured CPU per 84 s run is 12.3-14.1 s of main Python thread CPU (14.7-16.7% of one core) plus 30.8-33.2 s of Redis CPU (36.7-39.5% of one core); the incremental controller cost is tiny: slot counting adds 88.6/132.1 ms per 84 s (0.105%/0.157% of one core) in total; a controller decision costs 8.0-12.2 us mean per 400 ms window (median 7.7-10.3 us, p95 10.5-23.5 us, direct sum 1.68-2.56 ms per 84 s = 0.0020-0.0030% of one core); a quota switch costs 122-202 us end-to-end (write mean 70-128 us + readback mean 42-82 us; medians 67-119 us + 42-55 us) and write+readback totals 0.30-2.72 ms per minute for live arms. Live-minus-shadow CPU differences are dominated by service feedback (~1.0-1.7 s more Redis CPU per run, partly offset by less client-thread CPU), not by controller instructions.