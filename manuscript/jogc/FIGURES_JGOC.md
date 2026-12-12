# Figure manifest — Journal of Grid Computing submission

Figures are numbered in order of first citation in the text and are submitted as
separate files named `Fig<number>.png` (Springer artwork guidance). Captions live in the
manuscript, never inside the artwork.

## Files

| Fig. | File | Pixel size | Effective dpi at 174 mm | Source dpi | Caption |
|---|---|---|---|---|---|
| 1 | `Fig1.png` | 3840 x 1360 | 561 | 400.0 | Study pipeline: Identify -> Predict -> Actuate with the minimal observation set |
| 2 | `Fig2.png` | 4000 x 1520 | 584 | 400.0 | Knee curve: service latency vs pegged co-tenants (nested bed) |
| 3 | `Fig3.png` | 4000 x 1560 | 584 | 400.0 | 50-round knee repeat (v2 reconstruction); v3 rework in Fig. 4 |
| 4 | `Fig4.png` | 4000 x 1560 | 584 | 400.0 | Knee v3 rework (all neighbors online): L2 clean, L3 45/50, L4 100% collapse |
| 5 | `Fig5.png` | 3200 x 2240 | 467 | 400.0 | Synchronized burst timeline |
| 6 | `Fig6.png` | 3200 x 1600 | 467 | 400.0 | Phase-clustering experiment |
| 7 | `Fig7.png` | 3800 x 1520 | 555 | 400.0 | Censoring: usage panel vs true demand (both panels n=7 cycles) |
| 8 | `Fig8.png` | 4000 x 1560 | 584 | 400.0 | Censoring 90-cycle repeat: 2x under-report, 90/90 release violations |
| 9 | `Fig9.png` | 3800 x 1520 | 555 | 400.0 | CPU quota vs the safe knee (isolated arm tested to 5 neighbors, others 4 - a different-load-intensity comparison) |
| 10 | `Fig10.png` | 3000 x 1520 | 438 | 400.0 | Quota pulse: service P99 |
| 11 | `Fig11.png` | 3000 x 1600 | 438 | 400.0 | Memory double gate |
| 12 | `Fig12.png` | 4000 x 1440 | 584 | 400.0 | Block-IO cap (io.max) |
| 13 | `Fig13.png` | 4600 x 1560 | 671 | 400.0 | Method evaluation: policy ablation and cold start |
| 14 | `Fig14.png` | 2600 x 1440 | 380 | 400.0 | Demand-recovery validation (b2) |
| 15 | `Fig15.png` | 4200 x 1560 | 613 | 400.0 | Online admission comparison: policy stops vs measured capacity brackets (14 rounds) |
| 16 | `Fig16.png` | 2800 x 1440 | 409 | 400.0 | Combined-stress validation (4 runs) |
| 17 | `Fig17.png` | 3600 x 1440 | 526 | 400.0 | Combined-stress rework, 26 rounds: 25/26 pass, one degraded round at 25.3 ms |
| 18 | `Fig18.png` | 3800 x 1440 | 555 | 400.0 | Joint admission + shaping validation (j1) |
| 19 | `Fig19.png` | 2400 x 720 | 350 | 200.0 | Production portrait: 72% near-idle, 4268 short bursts, 5.76x oversubscription anchor |
| 20 | `Fig20.png` | 4400 x 1440 | 642 | 400.0 | Production two-state anchor: 42-h light window vs the 3-h night excerpt |
| 21 | `Fig21.png` | 4200 x 1560 | 613 | 400.0 | Physical host multi-scale knee: isolation vs shared (4 rounds) |
| 22 | `Fig22.png` | 4400 x 1440 | 642 | 400.0 | 64-tenant fleet: synchronized vs random (timeline + 3-round repeat) |
| 23 | `Fig23.png` | 4200 x 1560 | 613 | 400.0 | Sell capacity on the physical host: customer experience and service side |
| 24 | `Fig24.png` | 2880 x 1600 | 420 | 400.0 | Capacity-risk curves (workload side; empirical risk: per-round violation frequency, n = rounds per level) |
| 25 | `Fig25.png` | 4200 x 1560 | 613 | 400.0 | Safe-capacity approximation: mixed-phase validation (3 rounds) |
| 26 | `Fig26.png` | 2100 x 780 | 307 | 200.0 | Phase-Profile Convolution: iid blind vs PPC varying with phase structure |
| 27 | `Fig27.png` | 2640 x 1440 | 385 | 400.0 | Micro-period self-audit: 2 ms and 1 s deliver identically (+35% withdrawn) |
| 28 | `Fig28.png` | 2640 x 1440 | 385 | 400.0 | Tenant 4K random storm: ~66k IOPS, service untouched (P99 0.74-0.76 ms) |
| 29 | `Fig29.png` | 2640 x 1440 | 385 | 400.0 | KSM fleet dedup: 21.4 GiB shared (33.4%), ksmd ~0.16 core |
| 30 | `Fig30.png` | 2640 x 1440 | 385 | 400.0 | Free-page reporting: 300 MB allocated, 303 MB reclaimed, guest memory unchanged |
| 31 | `Fig31.png` | 4200 x 1520 | 613 | 400.0 | Swap arms: zram absorbs 176.8 GB (P99 flat) vs the disk swapfile exhausting |

## Artwork checks

- All 31 files are RGB PNG; at 174 mm print width the effective resolution is at least 300 dpi (minimum 307 dpi, Fig. 26).
- Springer prefers >= 600 dpi for line art; 23 files sit between 300 and 600 dpi (Figs. 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14, 16, 17, 18, 19, 24, 26, 27, 28, 29, 30). They were exported from vector sources, so a 600 dpi re-export is possible if the editor asks.
- No figure carries a title, caption or figure number inside the artwork. Annotations inside the plots (for example the marked degraded round in Fig. 19) are data labels, not titles.
- Colour is redundant with markers and line styles, so the figures stay readable in greyscale; this matters for the five-curve panels in Figs. 19 and 24.

## Option: moving figures to Online Resource (not applied)

The manuscript carries 31 figures and 25 tables, above the usual JoGC length, and every figure is cited in the text. If the editor asks for a shorter version, the following figures can move to Supplementary Information as `ESM_1` ... `ESM_16`, leaving every claim in the text still supported by a figure or a table: Figs. 5, 6, 9, 10, 11, 12, 16, 17, 18, 19, 20, 27, 28, 29, 30, 31. The core evidence that must stay in the main text is Figs. 1, 2, 3, 4, 7, 8, 13, 14, 15, 21, 22, 23, 24, 25, 26 (pipeline, knee, censoring, sell capacity, showdown, density law, capacity risk). Adopting the split also renumbers the remaining figures; the build script does that automatically (`build_jogc.py`, `renumber_figures`).

