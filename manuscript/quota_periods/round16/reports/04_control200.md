# 04 — Control-200: cold-start B200, context comparisons and decision agreement

Design: 8 blocks x 3 arms (H100, Original, Sparse) x one 56 s B200 stage per host (24 arm-runs, rc=0), fresh Redis/cgroup/controller at H5, common 5 s warm-up, first controller step after measured window 0. Outputs: data/<host>/control200_context.csv, control200_ratios.csv, control200_decision_blocks.csv, control200_decisions.csv; Figure R16-4.

## 1. Whole-stage p99 by context (geometric mean across blocks; 95% block-bootstrap CI)

Contexts: cold = independent control200 runs (n=8 blocks); main_even = B200 stage of transition even blocks (B350-first sequence; n=7); main_odd = B200 stage of transition odd blocks (Closed16-first sequence; n=7). Contexts are separate runs with different prior histories, compared descriptively only.

| Host | Context | H100 | Original | Sparse |
|---|---|---:|---:|---:|
| LEC-069 | cold | 85.79 [74.48, 96.31] | 83.77 [71.49, 95.87] | 78.92 [66.64, 91.57] |
| LEC-069 | main_even | 77.55 [64.26, 92.47] | 83.56 [72.01, 94.29] | 74.91 [61.49, 91.62] |
| LEC-069 | main_odd | 82.40 [71.97, 93.24] | 83.20 [69.51, 97.49] | 76.34 [62.45, 91.94] |
| LEC-058 | cold | 102.63 [76.17, 152.57] | 103.07 [74.75, 165.26] | 79.94 [68.45, 92.80] |
| LEC-058 | main_even | 121.84 [98.02, 178.02] | 80.74 [69.48, 93.42] | 71.52 [60.81, 86.04] |
| LEC-058 | main_odd | 87.09 [72.54, 102.83] | 124.67 [79.12, 219.52] | 79.79 [67.53, 93.81] |

(Complete per-block values and medians are in control200_context.csv. Block-level outliers are retained: on LEC-058 H100 block 10 = 366.26 ms, Original block 2 = 470.07 ms, H100 block 5 = 349.63 ms drive the wide cold/main_even CIs; on LEC-069 block values lie in ~52-104 ms.)

## 2. Paired ratios within context (whole-stage p99; 8 blocks cold, 7 blocks main_even/main_odd)

| Host | Context | Sparse/H100 | Sparse/Original | Original/H100 |
|---|---|---|---|---|
| LEC-069 | cold | 0.9199 [0.7422, 1.1511], 5/8, p=0.5078 | 0.9421 [0.8436, 1.0808], 7/8, p=0.4062 | 0.9764 [0.8083, 1.1172], 3/8, p=0.9297 |
| LEC-069 | main_even | 0.9659 [0.7973, 1.1428], 4/7, p=0.6562 | 0.8965 [0.7047, 1.1076], 3/7, p=0.4688 | 1.0774 [0.9131, 1.2921], 4/7 |
| LEC-069 | main_odd | 0.9264 [0.7574, 1.1330], 4/7, p=0.5156 | 0.9175 [0.7569, 1.1566], 5/7, p=0.5156 | 1.0097 [0.9101, 1.1139], 3/7 |
| LEC-058 | cold | 0.7790 [0.4688, 1.1652], 5/8, p=0.4141 | 0.7757 [0.4877, 1.0410], 4/8, p=0.3125 | 1.0042 [0.5096, 2.0370], 5/8, p=1.0 |
| LEC-058 | main_even | 0.5869 [0.3626, 0.8289], 6/7, p=0.0312 | 0.8857 [0.8101, 0.9600], 6/7, p=0.0312 | 0.6627 [0.3981, 0.9168], 5/7 |
| LEC-058 | main_odd | 0.9162 [0.7479, 1.1680], 4/7, p=0.5469 | 0.6400 [0.3379, 1.0431], 5/7, p=0.2031 | 1.4316 [0.8127, 2.6904], 4/7 |

Cold-start steady p99 ratios: Sparse/Original 0.9402 [0.8342, 1.0873] (LEC-069) and 0.7404 [0.4246, 1.0430] (LEC-058); Sparse/H100 0.9109 [0.7301, 1.1467] and 0.7384 [0.4475, 1.0995]. First-1s p99 ratios cold: Sparse/Original 0.940 / 0.995; Sparse/H100 1.107 / 1.206.

## 3. Cold-start vs main transition B200: what changed relative to Round 15

- LEC-069: every context is consistent with Sparse slightly lower than Original (ratios 0.90-0.94, all CIs include 1) and with no Original/H100 difference. Round 15's observed Sparse/Original B200 ratio of 1.165 [1.033, 1.331] (a +16.5% regression attributed provisionally to the classifier) is NOT reproduced in any of the three Round 16 contexts (cold 0.942, main_even 0.897, main_odd 0.918), nor in the composite of transition B200 stages. Round 16 has the same 3000 req/s mean, 600 requests/40 ms/200 ms schedule, 16 connections, same controllers, same 5 s warm-up, different offsets/seeds/block count/stage layout; the direction reverses on point estimates.
- LEC-058: cold Sparse/Original 0.776 [0.488, 1.041] (point estimate better, CI includes 1, driven by a single block's 4 differing windows; see section 4); in main contexts Sparse point estimates are also better (0.886 / 0.640). No regression.
- Context-to-context differences for the same arm are comparable in magnitude to arm differences (e.g., LEC-058 Original 80.74 in main_even vs 124.67 in main_odd; H100 121.84 vs 87.09), and block-to-block outliers are large on LEC-058. No causal interpretation of context effects is made: cold is an independent run with a fresh H5 controller and a single stage; main_even has prior B350 + 2 Closed16 stages before B200; main_odd has one prior Closed16 stage. Order/offset/history/phase are confounded with context by design.

## 4. Window-level decision agreement between Original and Sparse (observational)

Each B200 block contributes 140 windows. Windows from the two arms are paired by block and global window index; decisions compared are target and previous controller state.

| Host | Source / context | Windows | diff target | diff previous | same both | Mean window q99 Orig | Mean window q99 Sparse |
|---|---|---:|---:|---:|---:|---:|---:|
| LEC-069 | control200 cold | 1120 | 0 | 0 | 1120 | 83.63 | 78.02 |
| LEC-069 | transition main_even | 980 | 0 | 3 | 977 | 76.71 | 70.94 |
| LEC-069 | transition main_odd | 980 | 0 | 0 | 980 | 81.66 | 76.98 |
| LEC-058 | control200 cold | 1120 | 4 | 4 | 1115 | 85.62 | 77.71 |
| LEC-058 | transition main_even | 980 | 0 | 1 | 979 | 81.32 | 72.77 |
| LEC-058 | transition main_odd | 980 | 0 | 0 | 980 | 95.24 | 80.83 |

(LEC-058 cold diff-target windows: mean window q99 Original 550.35 ms vs Sparse 52.88 ms; diff-previous subset 575.10 vs 53.91 ms; same-both windows 1115: 83.44 vs 77.82 ms.)

- On LEC-069 the two policies produced identical target decisions in all 3,080 B200 windows of control200 + transition (previous state differed in 3 main_even windows only). Any latency ratio between Sparse and Original on LEC-069 B200 is therefore run-to-run variation under effectively identical control actions, not evidence of a classifier effect.
- On LEC-058 the only target disagreement is 4 consecutive windows of block 2 in control200 cold (global windows 78-81): there Original rolled back to H5 when a window showed offered rate 4252.5 req/s and active_slot_frac 0.50 while Sparse prioritized f<=0.72 and stayed H100. Those same 4 windows show Original window q99 ~550 ms and Sparse ~53 ms (the offered count above the 3000 nominal reflects dispatch backlog from an earlier window; Original's r>=4200 override classified it as closed). This single block's 4 windows shift the cold LEC-058 point estimate; it is an observational, low-count difference and does not establish a general causal benefit. Everywhere else both controllers chose identical targets.
- Thus the Round 15 B200 difference (4 differing target windows and 8 differing previous states per 3600 windows on each guest) was already based on very few state differences; Round 16 finds zero target differences on LEC-069 B200 (3,080 windows) and only 4 on LEC-058 cold, with the average latency direction reversing. The appropriate V18 statement is that no systematic 200 ms penalty for Sparse-priority was replicated; the Round 15 single-host B200 observation should not be presented as an established general regression or as evidence that the classifier causes a 200 ms loss. The Closed16 trap (report 03 section 4) is a different, strongly replicated state-dependent failure seen only in dynamic mixtures when H100 precedes closed saturation.

**Answer to question 5: no — the 200 ms regression did not independently replicate.** In control200 cold B200, Sparse/Original p99 was 0.942 [0.844, 1.081] on LEC-069 and 0.776 [0.488, 1.041] on LEC-058 (point estimates favour Sparse; neither significant). In the transition B200 stages Sparse was also lower on point estimates in both hosts (ratios 0.897/0.918 on LEC-069 and 0.886/0.640 on LEC-058; no significant regression in any context). Policies issue identical target decisions in 3,080/3,080 windows on LEC-069 and 1,956/1,960 main windows + 1,116/1,120 cold windows on LEC-058; the observed Round 16 differences are dominated by run-to-run noise and, on LEC-058 cold, one block's 4 differing windows.