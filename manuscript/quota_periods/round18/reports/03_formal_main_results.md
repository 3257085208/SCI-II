# Round 18 — Formal main experiment: results (frozen 20 paired blocks per host)

Execution: LEC-069 formal start 2026-12-18T10:14:41Z, finish 2026-12-18T16:42:31Z; LEC-058 start 10:15:30Z, finish 16:45:26Z (hosts parallel; each 100/100 arm-runs rc=0, 0 failures, 0 retries, 0 exclusions). Stages 400/host; formal 400 ms windows 56,000/host; raw request records verified by independent audit in report 06. Formal plan/protocol/budget frozen and pushed at commit f696a8fbe7db4564bee48a3390d623cf68113407 before first formal run (KIT_FORMAL.sha256; random table seed 17018 frozen earlier commit 2d7ee651). Pilot excluded. Analysis bug fix selecting Closed16 stages by label (reverse blocks) documented in reports/07-08; it changes no endpoint definition.

## 1. Protocol verdicts (predeclared criteria; both hosts must pass all)

| Host | Complete 20 blocks | Primary busy_only/Original G4 p99: ratio [95% CI], upper<1? | Closed p99 busy_only/H5: ratio [95% CI], one-sided 95% upper<1.05? | Closed completion-rate busy_only/H5: ratio [95% CI], one-sided 95% lower>0.98? | Host pass |
|---|---|---|---:|---:|---|
| LEC-069 | yes | **0.9598 [0.9002, 1.0264]**, upper=1.0264 -> **FAIL** (14/20 improved) | **1.0459 [0.9380, 1.1634]**, upper=**1.1452** -> **FAIL** | 1.0015 [0.9960, 1.0068], lower=**0.9969** -> PASS | **FAIL** |
| LEC-058 | yes | **0.9457 [0.9060, 0.9914]**, upper=0.9914 (<1) -> **PASS** (15/20 improved) | **1.0537 [0.9613, 1.1598]**, upper=**1.1412** -> **FAIL** | 0.9950 [0.9862, 1.0002], lower=**0.9869** -> PASS | **FAIL** |

**OVERALL PROTOCOL VERDICT: NOT SATISFIED.** Both hosts completed all 20 paired blocks (no gap), completion-rate non-inferiority against H5 passed on both hosts, and LEC-058 primary passed; however LEC-069 primary did not meet upper<1 (CI crosses 1) and the required closed-loop p99 non-inferiority versus H5 failed on BOTH hosts (one-sided 95% upper 1.1452 / 1.1412 > 1.05; point estimates also >1.05: 1.0459 / 1.0537). Because protocol requires all listed criteria on both hosts, Round 18 is explicitly NOT passed. The controller does beat fixed H100 on G4 p99 (0.4629/0.4684, both 20/20 improved) and point-estimates beat Sparse (0.8988 CI upper0.9952 LEC-069; 0.9421 upper1.0442 LEC-058), but beating H100/Sparse is NOT protocol success; it also loses/slightly worsens the required closed-loop comparison vs fixed H5 and is host-mixed vs Original.

## 2. Primary endpoint details (G4 = equal-weight geometric mean of four 56 s stage p99s per arm-run/block)

Arm G4 geometric means across 20 blocks (ms): LEC-069 H5 37.96, H100 77.52, Original 37.39, Sparse 39.93, busy_only 35.88; LEC-058 H5 39.13, H100 77.55, Original 38.40, Sparse 38.55, busy_only 36.32.

Bootstrap: 20,000 paired complete-block resamples, numpy.random.default_rng(17018) reset per host/endpoint, percentile 95% CI; estimate = exp(mean paired log ratio). Exact primary per-block busy_only/Original ratios:
- LEC-069: 0:1.0457, 1:1.1145, 2:0.6972, 3:0.8561, 4:0.9926, 5:0.8012, 6:0.9242, 7:1.0931, 8:0.9217, 9:0.9500, 10:1.4420, 11:0.9190, 12:0.9834, 13:1.0490, 14:0.9463, 15:0.8799, 16:1.1202, 17:0.7726, 18:0.9294, 19:0.9825. Estimate 0.9598, median 0.9482, mean log -0.04103, sd log 0.15477, min0.6972 max1.4420, 14 improved / 6 worsened.
- LEC-058: 0:1.0294, 1:0.9520, 2:0.9690, 3:1.0203, 4:0.9457, 5:1.2854, 6:0.8766, 7:0.8541, 8:0.8549, 9:0.8747, 10:1.0170, 11:1.0427, 12:0.8702, 13:0.9267, 14:0.8533, 15:0.9415, 16:0.7869, 17:0.9308, 18:0.9919, 19:0.9951. Estimate 0.9457, median 0.9436, mean log -0.05581, sd log0.10559, min0.7869 max1.2854, 15 improved /5 worsened.
Large block heterogeneity is retained; no exclusion of outliers. Whole-run G4 ratios vs all baselines (20 blocks):

| Contrast | LEC-069 ratio [95% CI], improved | LEC-058 ratio [95% CI], improved |
|---|---|---|
| busy_only/Original (primary) | 0.9598 [0.9002, 1.0264], 14/20 | 0.9457 [0.9060, 0.9914], 15/20 |
| busy_only/H5 | 0.9453 [0.8911, 1.0016], 13/20 | 0.9282 [0.8855, 0.9734], 14/20 |
| busy_only/H100 | 0.4629 [0.4428, 0.4866], 20/20 | 0.4684 [0.4475, 0.4913], 20/20 |
| busy_only/Sparse | 0.8988 [0.8103, 0.9952], 11/20 | 0.9421 [0.8401, 1.0442], 11/20 |
| Original/H5 | 0.9849 [0.9180, 1.0526], 12/20 | 0.9815 [0.9346, 1.0321], 10/20 |
| Original/H100 | 0.4823 [0.4505, 0.5152], 20/20 | 0.4952 [0.4741, 0.5162], 20/20 |
| Sparse/H5 | 1.0518 [0.9469, 1.1746], 12/20 | 0.9853 [0.8935, 1.0968], 11/20 |
| Sparse/H100 | 0.5151 [0.4629, 0.5753], 20/20 | 0.4972 [0.4497, 0.5557], 20/20 |

## 3. Per-mode stage p99 (geometric mean across 20 blocks; busy_only ratios to all baselines)

Arm means per mode (ms):

| Host | Mode | H5 | H100 | Original | Sparse | busy_only |
|---|---|---:|---:|---:|---:|---:|
| LEC-069 | B350 | 180.72 | 165.31 | 212.98 | 172.76 | 173.20 |
| LEC-069 | B200 | 108.89 | 81.10 | 76.33 | 77.63 | 82.94 |
| LEC-069 | Closed16 | 10.27 | 51.90 | 10.96 | 13.77 | 10.74 |
| LEC-058 | B350 | 178.27 | 159.89 | 209.66 | 166.85 | 163.03 |
| LEC-058 | B200 | 106.43 | 83.17 | 89.51 | 73.91 | 77.82 |
| LEC-058 | Closed16 | 11.12 | 52.15 | 10.77 | 13.39 | 11.71 |

busy_only/baseline per-mode p99 ratios (20 paired block values, bootstrap 95% CI, improved blocks):

| Host | Mode | vs H5 | vs H100 | vs Original | vs Sparse |
|---|---|---|---|---|---|
| LEC-069 | B350 | 0.9584 [0.9119, 1.0139], 14 | 1.0478 [0.9874, 1.1208], 7 | 0.8132 [0.7148, 0.9023], 19 | 1.0026 [0.9311, 1.0788], 11 |
| LEC-069 | B200 | 0.7617 [0.6878, 0.8387], 20 | 1.0226 [0.9147, 1.1543], 9 | 1.0866 [0.9460, 1.2533], 9 | 1.0684 [0.9453, 1.2036], 6 |
| LEC-069 | Closed16 | 1.0459 [0.9380, 1.1634], 8 | 0.2070 [0.1926, 0.2228], 20 | 0.9800 [0.8856, 1.0891], 11 | 0.7805 [0.6510, 0.9294], 11 |
| LEC-058 | B350 | 0.9145 [0.8855, 0.9453], 17 | 1.0196 [0.9897, 1.0494], 7 | 0.7776 [0.7439, 0.8135], 20 | 0.9771 [0.9336, 1.0238], 14 |
| LEC-058 | B200 | 0.7312 [0.6555, 0.8148], 20 | 0.9357 [0.8105, 1.0862], 12 | 0.8693 [0.8078, 1.0120], 14 | 1.0529 [0.9261, 1.1934], 6 |
| LEC-058 | Closed16 | 1.0537 [0.9613, 1.1598], 9 | 0.2246 [0.2111, 0.2385], 20 | 1.0878 [1.0170, 1.1625], 6 | 0.8750 [0.6964, 1.0826], 10 |

Mechanism: busy_only ignores the classifier for its live target (want = busy < 0.95, cooldown kept): in sparse bursts busy<0.95 -> requests H100 (so B350/B200 use H100 rather than H5; B350 lower p99 than H5, B200 lower than H5), while under saturated 16-connection closed loop busy>=0.95 -> H5 (so Closed16 avoids the H100 throttle-wave pathology and recovers in ~0.4 s). It therefore strongly beats H100 (which stays H100 in Closed16, p99~52 ms) and Sparse in Closed16 (Sparse stays H100 on some closed stages; see report 04), but its Closed16 p99 is slightly WORSE than fixed H5 (point ratios 1.0459/1.0537, upper 1.145/1.141 >1.05), failing the required closed-vs-H5 non-inferiority. Versus Original, busy_only is much better at B350 (0.81/0.78) because Original oscillates there, but mixed/worse at B200 on LEC-069 and Closed16 on LEC-058; overall primary CI crosses 1 on LEC-069 and excludes1 on LEC-058.
