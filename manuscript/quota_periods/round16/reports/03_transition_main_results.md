# 03 — Transition main experiment: results

Data: 14 blocks x 4 arms x 4 x 56 s stages per host, 56 arm-runs and 224 measured seconds per arm-run (all completed rc=0; no exclusions, no retries). Archived raw records: LEC-069 53,447,355; LEC-058 50,517,944 (audit counts; mean 954,417 / 902,106 requests per arm-run). Per-block tables: data/<host>/paired_transition.csv, block_effects_transition.csv, composite_arm_values.csv, throughput_transition.csv, switches.csv, switch_summary.csv, first_second_cost.csv, ../insights/<host>/closed_*; figures R16_Fig1, R16_Fig2, R16_Fig3, R16_Fig6.

## 1. Primary endpoint: composite whole-stage p99, Sparse / H100

Per block each arm value is the equal-weight geometric mean of mode indices: B350 (one 56 s stage), B200 (one 56 s stage), Closed16 (geometric mean of the two 56 s stages). Block effect = log ratio Sparse/H100; 14 paired blocks; 50,000 block-bootstrap resamples; exact sign-flip over 2^14 patterns.

| Host | n | Geo mean ratio | 95% bootstrap CI | Median | IQR | Improved / worsened | Worst block ratio | Exact two-sided p | Exact one-sided improvement p | Holm across two hosts (m=2) |
|---|---:|---:|---|---:|---:|---|---:|---:|---:|---:|
| LEC-069 | 14 | **0.6698** | [0.6109, 0.7413] | 0.6081 | 0.2110 | 13 / 1 | 1.0128 (b8) | 0.000244 | 0.000122 | **0.000244** |
| LEC-058 | 14 | **0.5914** | [0.5239, 0.6633] | 0.5918 | 0.1977 | 14 / 0 | 0.8156 (b0) | 0.000122 | 0.000061 | **0.000244** |

Per-block ratios (block: ratio): LEC-069 0:0.793199, 1:0.598709, 2:0.606476, 3:0.676725, 4:0.607474, 5:0.566084, 6:0.833721, 7:0.819911, 8:1.012812, 9:0.555395, 10:0.761503, 11:0.608824, 12:0.563859, 13:0.543141. LEC-058 0:0.815648, 1:0.527639, 2:0.468050, 3:0.785232, 4:0.572145, 5:0.629551, 6:0.654725, 7:0.500681, 8:0.490611, 9:0.721976, 10:0.586247, 11:0.597299, 12:0.780400, 13:0.353965. Independent raw-request audit recomputation: 0.669818 (LEC-069), 0.591376 (LEC-058), max per-block relative difference < 0.002 (reports/07).

**Answer to question 1: yes on both hosts for this mixed dynamic workload.** Sparse-priority reduces the composite p99 by 33.0% (LEC-069) and 40.9% (LEC-058) versus fixed H100, with 13/14 and 14/14 blocks improved, exact p <= 0.000244, and it survives Holm correction across the two host primary comparisons (both adj p = 0.000244).

## 2. Decomposition by mode and against other baselines (whole-stage p99)

All values are paired block geometric mean ratios [95% CI]; improved blocks out of 14; two-sided exact sign-flip p; no multiplicity adjustment for secondary rows.

| Contrast | Mode | Host | Ratio [95% CI] | Improved | p two-sided |
|---|---|---|---:|---:|---:|
| Sparse/H100 | B350 | LEC-069 | 1.0031 [0.9533, 1.0502] | 6/14 | 0.9076 |
| Sparse/H100 | B350 | LEC-058 | 1.0803 [0.8860, 1.3330] | 4/14 | 0.5010 |
| Sparse/H100 | B200 | LEC-069 | 0.9460 [0.8241, 1.0807] | 8/14 | 0.4410 |
| Sparse/H100 | B200 | LEC-058 | 0.7333 [0.5460, 0.9316] | 10/14 | 0.0232 |
| Sparse/H100 | Closed16 | LEC-069 | 0.3167 [0.2322, 0.4438] | 12/14 | 0.000488 |
| Sparse/H100 | Closed16 | LEC-058 | 0.2611 [0.2058, 0.3461] | 14/14 | 0.000122 |
| Sparse/H5 | B350 | LEC-069 | 0.8005 [0.6613, 0.9186] | 13/14 | 0.000366 |
| Sparse/H5 | B350 | LEC-058 | 1.0087 [0.9063, 1.1898] | 10/14 | 0.9899 |
| Sparse/H5 | B200 | LEC-069 | 0.7047 [0.6027, 0.8215] | 12/14 | 0.000854 |
| Sparse/H5 | B200 | LEC-058 | 0.7042 [0.6233, 0.7992] | 14/14 | 0.000122 |
| Sparse/H5 | Closed16 | LEC-069 | 1.6287 [1.1414, 2.3890] | 5/14 | 0.0281 |
| Sparse/H5 | Closed16 | LEC-058 | 1.4993 [1.1550, 2.0133] | 3/14 | 0.0109 |
| Sparse/Original | B350 | LEC-069 | 0.7921 [0.7493, 0.8405] | 14/14 | 0.000122 |
| Sparse/Original | B350 | LEC-058 | 0.7826 [0.6469, 0.9669] | 13/14 | 0.0385 |
| Sparse/Original | B200 | LEC-069 | 0.9070 [0.7737, 1.0615] | 8/14 | 0.2661 |
| Sparse/Original | B200 | LEC-058 | 0.7529 [0.5360, 0.9654] | 11/14 | 0.0514 |
| Sparse/Original | Closed16 | LEC-069 | **1.6243 [1.1870, 2.2548]** | 4/14 | **0.0150** |
| Sparse/Original | Closed16 | LEC-058 | **1.2733 [0.9902, 1.7031]** | 4/14 | 0.1089 |
| Original/H100 | B350 | LEC-069 | **1.2664 [1.1920, 1.3403]** | 1/14 | 0.000244 |
| Original/H100 | B350 | LEC-058 | **1.3805 [1.1392, 1.6575]** | 1/14 | 0.0062 |
| Original/H100 | Closed16 | LEC-069 | **0.1950 [0.1786, 0.2132]** | 14/14 | 0.000122 |
| Original/H100 | Closed16 | LEC-058 | **0.2050 [0.1873, 0.2232]** | 14/14 | 0.000122 |

(Exact p-values for every row are in data/<host>/paired_transition.csv; values above are read from the preliminary frozen-stats output and are re-verified against the final output.)

Composite secondary endpoints (COMPOSITE over three modes):
- Sparse/H5 p99: LEC-069 0.9721 [0.8374, 1.1336], 8/14, p=0.7316; LEC-058 1.0212 [0.9092, 1.1565], 8/14, p=0.7440.
- Sparse/Original p99: LEC-069 1.0528 [0.9463, 1.1761], 7/14, p=0.3927; LEC-058 0.9086 [0.7435, 1.0978], 8/14, p=0.3779.
- Sparse/H100 p99.9: 0.7478 [0.6662, 0.8498] (069, 12/14, p=0.001709) and 0.6615 [0.5953, 0.7299] (058, 14/14, p=0.000122); steady p99 0.6659 [0.6066, 0.7377] and 0.5879 [0.5198, 0.6604]; first-1s p99 0.9311 [0.8676, 1.0036], p=0.0876 and 0.8780 [0.7952, 0.9655], p=0.0280.
- Original/H100 composite p99: 0.6362 [0.6081, 0.6677] (069, 14/14, p=0.000122) and 0.6508 [0.5613, 0.7551] (058, 12/14, p=0.000610). The original combined controller is therefore a much stronger baseline in this dynamic mixture than fixed H100, mainly because it rolls back to H5 during Closed16.
- Composite p50 (all arms): Sparse/H100 1.0174 [0.9303, 1.1064] / 0.9479 [0.8895, 1.0148]; p95 1.3795 [1.2065, 1.5511] / 1.3580 [1.2390, 1.4933] (Sparse worse than H100 at p95/p50 in part because H100's Closed16 50-52 ms wave dominates its mid quantiles while its p99 is worst; see CSV for all rows).

**Answer to question 2: not established / not consistent.** Against fixed H5 the composite p99 ratio is 0.972 [0.837, 1.134] on LEC-069 (slightly lower point estimate, CI includes 1) and 1.021 [0.909, 1.157] on LEC-058 (slightly higher; CI includes 1). Sparse-priority is better than H5 in B350 and B200 (except LEC-058 B350 parity) but significantly worse in Closed16 (1.63 / 1.50), so it does not dominate fixed H5 in the dynamic mixture.

**Answer to question 3: no overall advantage over the Original controller, and a clear Closed16 liability.** Composite Sparse/Original is 1.053 [0.946, 1.176] on LEC-069 (7/14 improved, p=0.393) and 0.909 [0.744, 1.098] on LEC-058 (8/14, p=0.378): host-heterogeneous and not significant. Sparse is better at B350 (0.792 / 0.783) and better at B200 on point estimates (0.907 / 0.753) because Original oscillates at B350, but it is significantly worse than Original at Closed16 on LEC-069 (1.624; +62% p99) and worse on point estimate on LEC-058 (1.273). Root cause: the Sparse-priority occupancy rule traps the controller at H100 during closed-loop saturation on many stages (section 4), whereas the original's rate override (r >= 4200) reliably rolls back to H5.

## 3. Closed-loop throughput and the 2% non-inferiority criterion

Metric: per block, sum of window completions in all Closed16 PURE windows divided by closed-window time (280 windows x 0.4 s per arm-run); 14 paired blocks; geometric mean ratio; one-sided 95% lower bound = 5th percentile of 50,000 bootstrap resamples; non-inferior iff lower bound >= 0.98.

| Contrast | Host | Geo mean ratio | 95% two-sided CI | One-sided 95% lower bound | Mean RPS candidate / baseline | Non-inferior? |
|---|---|---:|---|---:|---:|---|
| Sparse/H100 | LEC-069 | 1.0027 | [0.9935, 1.0128] | 0.9949 | 5546.0 / 5531.8 | **PASS** |
| Sparse/H100 | LEC-058 | 0.9904 | [0.9846, 0.9965] | 0.9855 | 5060.7 / 5109.5 | **PASS** |
| Sparse/H5 | LEC-069 | 1.0048 | [0.9976, 1.0129] | 0.9986 | 5546.0 / 5519.6 | PASS |
| Sparse/H5 | LEC-058 | 1.0077 | [0.9943, 1.0287] | 0.9958 | 5060.7 / 5024.1 | PASS |
| Sparse/Original | LEC-069 | 1.0088 | [0.9990, 1.0178] | 1.0007 | 5546.0 / 5497.6 | PASS |
| Sparse/Original | LEC-058 | 1.0051 | [0.9962, 1.0148] | 0.9975 | 5060.7 / 5035.5 | PASS |
| Original/H100 | LEC-069 | 0.9939 | [0.9839, 1.0049] | 0.9854 | 5497.6 / 5531.8 | PASS |
| Original/H100 | LEC-058 | 0.9855 | [0.9801, 0.9899] | 0.9810 | 5035.5 / 5109.5 | PASS |
| H5/H100 | LEC-069 | 0.9979 | [0.9851, 1.0130] | 0.9869 | 5519.6 / 5531.8 | PASS |
| H5/H100 | LEC-058 | 0.9829 | [0.9637, 0.9953] | 0.9659 | 5024.1 / 5109.5 | FAIL (secondary) |

**Answer to question 4: yes.** Sparse-priority satisfies the predeclared 2% non-inferiority margin against H100 (lower bounds 0.9949 and 0.9855) and also against H5 and Original on both hosts. Closed-loop mean throughput is about 5,500 req/s (LEC-069) and 5,000-5,100 req/s (LEC-058). Planned burst throughput was exactly 3000.0 req/s nominal: 168,000 requests per 56 s stage and 84,000 per 28 s stage (B350/B200), verified as exact schedule multisets by the audit; completed counts equal planned counts except boundary drain tails (included in stage summaries). Open-loop burst completion at a fixed plan is not a capacity frontier; closed-loop throughput is limited by the 16-connection closed loop and CPU quota.

## 4. Mechanism: why Sparse wins versus H100 but loses Closed16 against H5/Original

When 16 closed-loop connections are served under fixed H100 (51 ms quota per 100 ms), Linux replenishes quota in 100 ms waves. Within each 400 ms observation window the offered sends occupy only about 12 of 20 sub-slots: median active_slot_frac = 0.60 (LEC-069 H100 Closed16) and 0.6-0.65 on LEC-058, slot_cv ~0.85, while the rate is high (median sched_rps 5,260 on LEC-069; ~5,000-5,500 overall). The unchanged combined Original rule checks rate first: r >= 4200 -> closed -> rollback to H5, and it leaves Closed16 at H5 in essentially every stage. The Sparse subclass checks f <= 0.72 first and returns burst regardless of rate: while it is at H100 in Closed16 it keeps classifying the throttle-induced sparse occupancy as burst, keeps target H100, and often never rolls back. Once at H5, closed-loop traffic is smooth (active_slot_frac = 1.0), and Sparse correctly stays at H5; the failure is therefore a state-dependent trap triggered only when a promotion to H100 precedes closed saturation.

Quantification (transition track, 14 blocks, 3,920 Closed16 windows per arm and host; archived windows rows):
- LEC-069: Sparse spent 1,108/3,920 Closed16 windows (28.3%) with recorded actual_setting H100 (i.e. state remained H100 after that window's decision), 0 rollbacks there; among these windows 99.8% had active_slot_frac <= 0.72, 100% were inferred burst, 100% targeted H100, median active_frac 0.60 (range 0.55-0.80), median sched_rps 5,562.5. The 14 Sparse rollbacks in Closed16 occur only at stage-entry boundary windows where one window happened to escape. Original combined: 0 Closed16 windows at H100 after decisions; 17 rollback writes at Closed16 boundaries (first window), closed-loop p99 geometric mean 10.11 ms.
- LEC-058: Sparse spent 618/3,920 Closed16 windows (15.8%) at H100 after decisions, 0 rollbacks in those windows, 100% active_frac <= 0.72 (median 0.60, range 0.45-0.70), 99.7% sched_rps >= 4200, 100% inferred burst, target H100; 17 rollbacks occurred on escaping blocks. Original: only 9 Closed16 windows at H100 (~0.2%, initial boundary effects), closed-loop p99 geometric mean 10.80 ms. (State is recorded from verified readback; boundary windows where a rollback write happened at window end are counted under the new state, so true H100 time is slightly larger for both controllers than these state counts.)
- Consequence: Closed16 whole-stage p99 is ~52 ms for fixed H100 and ~51-53 ms when Sparse is trapped, but ~10 ms for H5 and Original. Sparse Closed16 p99 is 16.42 ms (LEC-069) / 13.75 ms (LEC-058) in geometric mean across blocks, versus 10.11 / 10.80 for Original and 10.08 / 9.17 for H5. This is why Sparse beats H100 strongly in the composite (H100 is stuck in the bad regime 100% of the time; Sparse escapes on some blocks) while losing to H5 and often to Original.

Other controller behaviour in transition: writes and rollbacks over all 224 s per arm-run: Original 593 writes / 295 rollbacks (LEC-069), 588 / 292 (LEC-058); Sparse 37 / 14 and 43 / 17. Detailed per-switch file and summary:
- Readback timestamp (time from run origin to successful readback of the switch; median across switches): Original 112,401.05 ms / 112,401.40 ms; Sparse 112,400.56 ms / 112,400.56 ms (median is dominated by the large number of switches in the first B350 stage at 112.4 s? No: run origin 0; switches spread throughout stages; median of all switch timestamps across blocks happens to lie near 112.4 s because even/odd sequences place similar counts around the middle stages; full distribution is in switches.csv).
- Readback duration (readback syscall+parse) median 40.9 us (069 Original), 50.9 us (058 Original), 40.7 / 62.6 us (Sparse); p95 58.9 / 109.8 / 51.0 / 136.7 us. Write duration median 65.9 / 105.2 us (Original), 66.8 / 125.4 us (Sparse).
- Exposure before a decision takes effect (conservative window from decision wake to readback completion; requests with sent < readback and done > wake): Original sum 215,209 requests (median 16, max 1,024 per switch) on LEC-069 and 227,146 (median 16, max 1,024) on LEC-058; Sparse sum 6,907 (median 16, max 1,024) and 8,084 (median 16, max 1,012). Requests actually sent inside [wake, readback) were 0 at floor-microsecond resolution; the exposure is dominated by already-dispatched requests in flight when the decision is taken (up to 1,024 = 16 connections x 64 in-flight cap when a burst backlog is present). Closed16 rollback windows expose 16 requests each (one in flight per connection).
- First-second cost (geometric mean first-1s p99 vs steady p99, per arm/mode, 14 blocks): adaptive Closed16 arms have a large first-second penalty because they start the stage at H100 and need one window to roll back: Original first-1s p99 22.07 vs steady 10.08 ms (ratio 2.19) on LEC-069, 22.26 vs 10.80 (2.06) on LEC-058; Sparse 29.64 vs 16.37 (1.81) and 27.05 vs 13.74 (1.97). B200 first-second means are higher than steady for controllers on LEC-069 (Original 100.32 vs 82.33, ratio 1.22; Sparse 92.05 vs 74.91, 1.23) but not on LEC-058 for Original (103.23 vs 99.55, 1.04; Sparse 101.39 vs 74.61, 1.36). Fixed arms show no first-second excess (ratios 0.87-1.04). Whole-stage endpoints include this cost; steady p99 secondary excludes first 1 s and yields nearly identical primary ratios (0.6659 / 0.5879).