# Round 18 — Closed-loop non-inferiority, recovery, switches, CPU, late and monitoring cost

All formal data: 20 paired blocks x 5 arms x 4 x 56 s per host, 100/100 arm-runs rc=0 each, no exclusions. Outputs under data/<host>/{ratio_bootstrap.csv, arm_block_metrics.csv, stage_p99_summary.csv, block_mode_p99.csv, stage_position_summary.csv, switches.csv, switch_summary.csv, recovery_stage_rows.csv, recovery_summary.csv, late_summary.csv, cpu_summary.csv, monitoring_timing_summary.csv}.

## 1. Closed-loop non-inferiority and completion rates

Definitions frozen before formal: per arm-run Closed16 stages are the two stages with mode label Closed16 (positions 1,3 in forward blocks; positions 0,2 in reverse blocks). Gc(arm,b) = sqrt(p99_closed_stageA * p99_closed_stageB), each stage p99 over requests attributed by send time incl start/drain. Formal-window completion rate per closed stage = sum n_completed over its 140 PURE 400 ms windows / (140 x 0.4 s); Gc_rate(arm,b) = sqrt(rate_stageA * rate_stageB). Bootstrap 20,000 paired-block resamples, seed 17018 (numpy default_rng per host/endpoint). One-sided 95% upper = 95th percentile; lower = 5th percentile.

| Host | Contrast/endpoint | Estimate | 95% two-sided CI | One-sided 95% bound | Criterion | Result |
|---|---|---:|---|---:|---|---|
| LEC-069 | busy_only/H5 Gc closed p99 | **1.0459** | [0.9380, 1.1634] | upper **1.1452** | < 1.05 | **FAIL** |
| LEC-058 | busy_only/H5 Gc closed p99 | **1.0537** | [0.9613, 1.1598] | upper **1.1412** | < 1.05 | **FAIL** |
| LEC-069 | busy_only/H5 Gc closed completion rate | 1.0015 | [0.9960, 1.0068] | lower **0.9969** | > 0.98 | PASS |
| LEC-058 | busy_only/H5 Gc closed completion rate | 0.9950 | [0.9862, 1.0002] | lower **0.9869** | > 0.98 | PASS |

Additional closed comparisons (descriptive secondary): busy_only/Original Gc p99: LEC-069 0.9800 [0.8856,1.0891], 11/20 improved; LEC-058 1.0878 [1.0170,1.1625], 6/20. busy_only/H100 Gc p99: 0.2070 [0.1926,0.2228] (20/20) and 0.2246 [0.2111,0.2385] (20/20). busy_only/Sparse Gc p99: 0.7805 [0.6510,0.9294] (11/20) and 0.8750 [0.6964,1.0826] (10/20). busy_only/H100 closed rate: 1.0024 and 0.9838; busy_only/Original closed rate: 0.9996 and 0.9947; busy_only/Sparse closed rate: 1.0117 [0.9997,1.0292] and 0.9947 [0.9855,1.0008]. Pooled closed-window completed rate busy_only/H5: 1.0015 [0.9960,1.0068] (LEC-069), 0.9950 [0.9863,1.0002] (LEC-058); completed/offered ratio busy_only/H5: 0.999815 [0.999697,0.999922] (LEC-069), 0.999872 [0.999757,0.999962] (LEC-058). Completion counts are therefore essentially conserved vs H5, but the closed-loop p99 criterion fails: busy_only is 4.6-5.4% slower in point estimate and significantly/not within 1.05 margin at 95% upper on both hosts (CI upper 1.14-1.15).

## 2. Switches, reads and recovery (all actual verified readbacks)

Actual live writes over 20 blocks: Original 847 (LEC-069) / 844 (LEC-058), of which H100->H5 rollbacks 422/420; Sparse 61/63 writes, 24/26 rollbacks; busy_only 72/70 writes, 31/30 rollbacks. H5/H100 fixed arms 0 writes. Median write duration (ns): Original 67,658/101,234; Sparse 69,561/127,390; busy_only 70,477/129,459. Median readback duration: Original 41,778/50,218; Sparse 44,233/59,346; busy_only 44,444/65,513. Max durations had scheduling outliers: write max 3,500,341 ns (Original LEC-069), 345,235 ns (Original LEC-058), 295,944 ns (Sparse LEC-058); readback max 1,838,191 ns (Original LEC-069), 132,449/225,552 ns (Sparse/Original LEC-058). Median decision-to-effective (readback-deadline) delay by arm: Original 0.763 ms/0.935 ms; Sparse 1.096/1.372; busy_only 0.950/1.406 (20 blocks).

Closed16 recovery (defined in protocol; 40 closed stages per arm per host = 20 blocks x 2 stages):

| Host | Arm | Closed stages | Entered at H100 | Recovered from entry | Unrecovered / entry proportion | Entry recovery median / max (s) | Ever H100 | Unrecovered / ever proportion |
|---|---|---:|---:|---:|---:|---|---:|---:|
| LEC-069 | H5 | 40 | 0 | 0 | NA | - | 0 | NA |
| LEC-069 | H100 | 40 | 40 | 0 | 1.000 | - | 40 | 1.000 |
| LEC-069 | Original | 40 | 23 | 23 | 0.000 | 0.4010 / 0.4041 | 26 | 0.000 |
| LEC-069 | Sparse | 40 | 30 | 24 | 0.200 (6/30) | 0.4013 / 19.2009 | 30 | 0.200 |
| LEC-069 | busy_only | 40 | 30 | 30 | 0.000 | 0.4011 / 0.4024 | 30 | 0.000 |
| LEC-058 | H5 | 40 | 0 | 0 | NA | - | 0 | NA |
| LEC-058 | H100 | 40 | 40 | 0 | 1.000 | - | 40 | 1.000 |
| LEC-058 | Original | 40 | 24 | 24 | 0.000 | 0.4012 / 0.4021 | 26 | 0.000 |
| LEC-058 | Sparse | 40 | 30 | 26 | 0.1333 (4/30) | 0.4019 / 35.6021 | 30 | 0.1333 |
| LEC-058 | busy_only | 40 | 30 | 30 | 0.000 | 0.4015 / 0.4033 | 30 | 0.000 |

busy_only recovered every H100-entered Closed16 stage on both hosts at the first completed window (~0.401 s after stage start); Original also recovered every entered stage; Sparse failed to recover on 20% (6/30) / 13.3% (4/30) of entered closed stages with extreme recovery times 19.20 s / 35.60 s; fixed H100 never recovers. This explains the Closed16 p99 ordering: busy_only 10.74/11.71 ms, H5 10.27/11.12, Original 10.96/10.77, Sparse 13.77/13.39, H100 51.90/52.15.

## 3. Late replies (>250 ms deadline) and CPU

Late replies by arm/mode across all 20 blocks (sum requests, late count, per million): on LEC-069 B350 late: H5 0, H100 0, Original 5,619 (1,672.3/million), Sparse 2,815 (837.8/million), busy_only 1,731 (515.2/million); all other arms/modes combined had 0 late. On LEC-058 B350: H5 401 (119.4/million), Original 692 (206.0/million), busy_only 0, Sparse 0, H100 0; all other modes 0. Total requests per arm-mode stage combination: B350 3,360,000; B200 3,360,000; Closed16 11.1-12.1M per arm across the 40 closed stages. No late replies occurred in Closed16 or B200 for any arm on either host.

CPU over measured 224 s per run (runs.csv; 20 runs/arm; w samples): driver thread CPU mean seconds — LEC-069: H100 32.48, H5 32.54, Original 32.41, Sparse 32.66, busy_only 32.27; LEC-058: H100 36.89, H5 37.84, Original 37.74, Sparse 37.85, busy_only 38.16. Redis CPU (usr+sys) mean seconds — LEC-069: 91.45/88.30/90.70/91.42/91.27; LEC-058: 92.94/89.27/92.01/92.66/92.70 (H100/H5/Original/Sparse/busy_only). Steal_pct max 0.0 in every run; measured_wall_s mean 224.056-224.084 s; no failed runs. Max supervisor wake lateness (driver_late_ns) by arm max over all windows: LEC-069 H100 13.94 ms, H5 19.10, Original 20.82, Sparse 24.60, busy_only 30.22; LEC-058 54.99, 59.23, 63.44, 88.10, 55.27 ms; windows with >1 ms lateness per arm per 11,200 windows: LEC-069 H100 1219, H5 606, Original 915, Sparse 889, busy_only 644; LEC-058 H100 1883, H5 861, Original 828, Sparse 827, busy_only 725 (and >10 ms counts 1/3/3/5/2 and 9/5/6/5/4 respectively; complete table in csv). These are supervisor wake delays, not missed/duplicated windows; every window was still consumed once in order and offline audit confirms zero window mismatch. max driver lateness is reported as required; no latency stop threshold was defined for driver wake delays, and late replies threshold is on request latency not supervisor.

Monitoring CPU direct timings (windows.csv; 11,200 formal windows/arm): sample_cost mean 337-353 us/window (LEC-069) and 373-406 us/window (LEC-058), common to all arms (dominated by sorting window latencies for q99 diagnostics); live decision mean Original 0.8716, Sparse 0.8700, busy_only 0.8447 us (LEC-069); LEC-058 Original 1.106, Sparse 1.107, busy_only 1.075 us; Guard shadow decision mean 2.337-2.394 us (LEC-069) and 2.989-3.144 us (LEC-058); p95 live ~1.13-1.47 us, Guard p95 ~2.86-5.15 us. Per-host meter microbenchmark (env/meter_bench_LEC-*.json): Meter.event 324.9 ns (LEC-069) / 330.4 ns (LEC-058) per call, Meter.advance 370.1/347.6 ns, Policy.step 588.7/578.0 ns. Formal arm runs execute ~35.7-37.7 million Meter.event calls per arm across 20 runs (2 per request; total request records 94,076,123 LEC-069 and 89,545,734 LEC-058; raw bytes 344,275,094 and 334,791,310; see report 06 audit totals); at ~0.33 us/event this is ~0.59-0.62 s driver thread CPU per 224 s run (about 1.6-1.9% of the 32-38 s measured driver thread CPU; ~0.26-0.28% of one core wall) plus 560 advances/run negligible; controller step timing is included above. The busy_only monitoring cost is therefore modest and not larger than other arms; CPU differences between arms are dominated by driver/Redis service feedback, not monitoring.