# 04 — Experiment A: 350 ms live validation (primary report)

Design and freeze: see 02. Data: results/LEC-069/tracks/A, results/LEC-058/tracks/A (runs.csv, stages.csv, windows.csv); raw block-0 traces in raw/; processed tables in data/. Figures: figures/Page008, Page010, Page011.

## 1. Primary endpoint — whole-stage p99 at B350, APC_sparse / APC_orig

| Host | n blocks | Geo mean ratio | 95% block-bootstrap CI | Median | IQR | Improved / worsened | Worst block (ratio) | Exact sign-flip p two-sided / one-sided improvement | Holm p (33 tests) |
|---|---:|---:|---|---:|---:|---|---:|---:|---:|
| LEC-069 | 12 | **0.8312** | [0.7832, 0.8872] | 0.8190 | 0.1304 | 11 / 1 | block 7 (1.0516) | 0.000977 / 0.000488 | 0.0293 |
| LEC-058 | 12 | **0.8608** | [0.8054, 0.9268] | 0.8296 | 0.1368 | 10 / 2 | block 7 (1.1036) | 0.005859 / 0.002930 | 0.1699 |

Per-block ratios (B350, whole-stage p99, Sparse/Orig):
- LEC-069: b0 0.8142, b1 0.8237, b2 0.8259, b3 0.7469, b4 0.7179, b5 0.9396, b6 0.8051, b7 1.0516, b8 0.7597, b9 0.7339, b10 0.8694, b11 0.9499.
- LEC-058: b0 0.7585, b1 0.8071, b2 1.0797, b3 0.7742, b4 0.8592, b5 0.9297, b6 0.9170, b7 1.1036, b8 0.8134, b9 0.8458, b10 0.7865, b11 0.7397.

Interpretation: Sparse-priority reduces whole-stage p99 at 350 ms on both hosts by 17% (LEC-069) and 14% (LEC-058), with consistent direction across blocks (11/12 and 10/12 improved) and exact sign-flip p < 0.006 on each host. After Holm correction for the 33-contrast family on LEC-069 it remains significant (0.029); on LEC-058 it does not survive that conservative correction (0.170), although the raw paired test and the CI do not include 1. The two hosts are independent replications of the same direction.

## 2. Secondary latency endpoints, Sparse / Orig

| Metric | LEC-069 B350 | LEC-058 B350 | LEC-069 B200 | LEC-058 B200 |
|---|---|---|---|---|
| steady p99 | 0.8296 [0.7808, 0.8859] 11/12 | 0.8597 [0.8040, 0.9273] 10/12 | 1.2093 [1.0545, 1.4128] 4/12 | 1.0102 [0.8488, 1.1970] 7/12 |
| p99.9 | 0.8484 [0.8043, 0.8926] 12/12 | 0.8516 [0.7981, 0.9155] 10/12 | 1.1125 [1.0368, 1.2048] 2/12 | 1.0010 [0.9080, 1.1187] 8/12 |
| steady p99.9 | 0.8469 [0.8022, 0.8916] 12/12 | 0.8483 [0.7941, 0.9128] 10/12 | 1.1468 [1.0770, 1.2296] 1/12 | 0.9999 [0.8905, 1.1355] 8/12 |
| p50 | 0.8755 [0.8138, 0.9473] 10/12 | 0.8458 [0.8137, 0.8818] 12/12 | 1.1791 [0.9801, 1.4142] 3/12 | 1.0591 [0.8318, 1.3322] 5/12 |
| p95 | 0.8147 [0.7729, 0.8689] 11/12 | 0.8372 [0.7904, 0.8945] 10/12 | 1.1168 [0.9379, 1.3062] 3/12 | 1.0130 [0.8413, 1.2121] 7/12 |
| max latency | 0.8627 [0.8265, 0.8980] 12/12 | 0.8667 [0.8166, 0.9219] 11/12 | 1.1071 [1.0298, 1.1970] 2/12 | 1.0271 [0.9310, 1.1371] 5/12 |
| dispatch p99 | 0.5831 [0.4634, 0.7360] 10/12 | 0.7864 [0.7239, 0.8557] 12/12 | 1.0745 [0.6893, 1.6188] 4/12 | 1.1704 [0.9731, 1.4252] 5/12 |
| response p99 | 0.8299 [0.7816, 0.8870] 11/12 | 0.8610 [0.8058, 0.9277] 10/12 | 1.1626 [1.0333, 1.3243] 5/12 | 0.9964 [0.8443, 1.1767] 7/12 |
| achieved window RPS | 1.000022 [0.999916, 1.000142] | 1.0001 [1.0000, 1.0003] | 1.000063 [0.999879, 1.000314] | 0.9998 [0.9996, 1.0000] |
| late replies per 1k | undefined (0 vs 0) | 0.9993 [0.0435, 22.95], valid for 4 blocks with non-zero baseline | - | - |

Joint (equal-weight geometric mean of the four stages per block):
- LEC-069: p99 0.9842 [0.9200, 1.0583], improved 7/12, p two-sided 0.672; steady p99 1.0016 [0.9293, 1.0844]; p99.9 0.9715 [0.9387, 1.0061].
- LEC-058: p99 0.9262 [0.8478, 1.0167], improved 9/12, p 0.143; steady p99 0.9319 [0.8515, 1.0248]; p99.9 0.9233 [0.8669, 0.9981] (raw p 0.058).

Late replies (>250 ms, absolute counts over all 12 blocks, 4,320,000 requests per arm/mode per host):

| Arm | LEC-069 B200 / B350 | LEC-058 B200 / B350 |
|---|---|---|
| H5 | 0 / 2,148 (max 646.4 ms) | 40 / 2,291 (max 315.3) |
| H100 | 0 / 0 (max 219.6) | 7,144 / 6,439 (max 705.7 / 742.2) |
| APC_orig | 0 / 0 (max 129.0 / 246.8) | 0 / 644 (max 285.1) |
| APC_sparse | 0 / 0 (max 230.9 / 236.6) | 0 / 721 (max 280.6) |
| APC_rate_only | 725 / 2 (max 325.0) | 0 / 8,084 (max 762.5) |

The original controller and Sparse-priority both eliminate the >250 ms tails at 350 ms on LEC-069 (0 vs H5's 2,148). On LEC-058 Sparse-priority has 721 late replies at B350 versus 644 for the original (+12% count, both about 0.16 per 1,000 requests, max 280.6 vs 285.1 ms) - a residual tail on this host not captured by p99; both are far below H100 (6,439) and rate_only (8,084). This is recorded as a negative/side observation.

## 3. Comparison with fixed arms and with the best fixed period (whole-stage p99)

| Contrast | B350 LEC-069 | B350 LEC-058 | B200 LEC-069 | B200 LEC-058 |
|---|---|---|---|---|
| H100 / H5 | 0.8919 [0.8250, 0.9474] 10/12 | 0.9524 [0.8851, 1.0445] 9/12 | 0.7554 [0.6599, 0.8565] 12/12 | 0.8166 [0.6831, 0.9955] 11/12 |
| APC_orig / H5 | 1.0319 [0.9648, 1.0911] 3/12 | 1.0385 [0.9628, 1.1097] 3/12 | 0.7166 [0.6225, 0.8191] 12/12 | 0.7124 [0.6317, 0.8024] 12/12 |
| APC_sparse / H5 | 0.8578 [0.8085, 0.9100] 10/12 | 0.8940 [0.8510, 0.9374] 12/12 | 0.8350 [0.7386, 0.9337] 11/12 | 0.7099 [0.6343, 0.7917] 12/12 |
| APC_sparse / H100 | 0.9617 [0.9080, 1.0177] 7/12 | 0.9386 [0.8300, 1.0411] 7/12 | 1.1054 [0.9191, 1.3321] 4/12 | 0.8694 [0.6894, 1.0829] 8/12 |
| APC_orig / H100 | 1.1570 [1.0835, 1.2340] 1/12 | 1.0904 [0.9749, 1.2115] 4/12 | 0.9486 [0.7766, 1.1706] 7/12 | 0.8724 [0.6831, 1.0885] 8/12 |
| APC_rate_only / H5 | 1.0045 [0.9366, 1.0681] 4/12 | 1.0910 [1.0095, 1.1864] 2/12 | 0.8055 [0.7230, 0.8947] 11/12 | 0.8152 [0.7209, 0.9033] 12/12 |
| APC_rate_only / APC_orig | 0.9735 [0.9339, 1.0104] 6/12 | 1.0505 [0.9881, 1.1490] 6/12 | 1.1240 [0.9857, 1.2626] 3/12 | 1.1443 [1.0128, 1.3053] 3/12 |

- At B350 the best fixed arm is H100 (significantly below H5 on LEC-069; CI includes 1 on LEC-058). The original is not better than fixed H5 and is significantly worse than H100 on LEC-069; its oscillation is costly.
- Sparse-priority is lower than the original at B350 (primary), and its point estimates versus H100 are 0.962 / 0.939, but neither CI excludes 1 (raw two-sided p 0.222 / 0.348). Claim: Sparse-priority removes the self-inflicted loss of the original and lands at or slightly below fixed H100; "better than the best fixed period" is not established statistically.
- At B200 the original is excellent (0.717 / 0.712 vs H5, 12/12 blocks). Sparse-priority is still better than H5 but worse than the original on LEC-069 (1.165, CI [1.034, 1.332], 5/12 improved, worst block 1.909) and not distinguishable on LEC-058 (0.997 [0.845, 1.176]). In these burst-only stages H100 is also better than H5 (0.755 / 0.817), so the 200 ms picture is not the mixed burst+closed alternation of Round 14 C_live_10.

## 4. Block-level distributions (whole-stage p99, ms, B350; from data/<host>/block_effects.csv)

| Host | Arm | min | Q1 | median | Q3 | max |
|---|---|---:|---:|---:|---:|---:|
| LEC-069 | H5 | 177.5 | 178.5 | 180.8 | 182.3 | 232.9 |
| LEC-069 | H100 | 145.2 | 150.4 | 166.4 | 172.0 | 187.4 |
| LEC-069 | APC_orig | 145.5 | 180.2 | 195.3 | 201.0 | 208.5 |
| LEC-069 | APC_sparse | 140.7 | 148.4 | 155.6 | 160.5 | 179.9 |
| LEC-069 | APC_rate_only | 147.5 | 181.9 | 187.1 | 201.3 | 206.5 |
| LEC-058 | H5 | 178.6 | 179.2 | 179.6 | 180.0 | 184.3 |
| LEC-058 | H100 | 143.1 | 153.6 | 167.4 | 173.7 | 258.7 |
| LEC-058 | APC_orig | 144.9 | 178.8 | 189.1 | 207.2 | 215.1 |
| LEC-058 | APC_sparse | 143.6 | 144.6 | 163.2 | 172.4 | 180.4 |
| LEC-058 | APC_rate_only | 147.9 | 180.2 | 198.1 | 208.1 | 285.5 |

Block-to-block variation is large (e.g. LEC-058 H100 143-259 ms, rate_only 148-286 ms; LEC-069 H5 up to 232.9 ms), which is why the block is the unit of inference and all 12 blocks are kept. The block ratio width IQR is 0.130 (LEC-069) and 0.137 (LEC-058).

## 5. Controller telemetry during Experiment A (all 12 blocks per host)

| Arm | Host | Writes | Rollbacks | H100 target share | H100 actual time share | Writes/min (all stages) |
|---|---|---:|---:|---:|---:|---:|
| APC_orig | LEC-069 | 856 | 423 | 76.53% | 76.39% | 17.83 |
| APC_orig | LEC-058 | 858 | 424 | 76.47% | 76.33% | 17.88 |
| APC_rate_only | LEC-069 | 852 | 421 | 76.64% | 76.50% | 17.75 |
| APC_rate_only | LEC-058 | 860 | 425 | 76.42% | 76.28% | 17.92 |
| APC_sparse | LEC-069 | 12 | 0 | 100.00% | 99.83% | 0.25 |
| APC_sparse | LEC-058 | 12 | 0 | 100.00% | 99.83% | 0.25 |

- 7,200 windows per adaptive arm and host (48 measured minutes). APC_sparse's 12 writes are the initial H5->H100 transitions, one per arm-run at its first window (6 in B200-first even blocks, 6 in B350-first odd blocks); no further transitions and no rollbacks occur during the measured stages. Its 99.83% residency reflects the first 400 ms of each run being at H5 until the first readback completes.
- APC_orig at B350 (3,600 windows = 24 min): 846 / 848 writes = 35.25 / 35.33 per minute; 423 / 424 rollbacks = 17.63 / 17.67 per minute; target share 53.17% / 53.06%; residency 53.16% / 53.05%. At B200: 10 writes, 0 rollbacks, target 99.89%, residency 99.61%.
- Target share is therefore NOT a substitute for residency in general, but here logged readbacks and time-weighted residency agree to 0.01-0.06 pp for the adaptive arms because every target change was written and verified within ~0.1 ms of the window boundary; both differ strongly from 100% for the oscillating controllers.
