# Data index (v1.1)

All paths are relative to this directory unless stated otherwise.

| Path | Contents | Source |
|------|----------|--------|
| `data/bursts.csv` | one row per complete 600-request burst (Round 8/9 archives) | `batch.py` |
| `data/rep_bursts.csv` | replication bursts on the second guest | `batch.py --rep` |
| `data/deadlines.csv` | per-run batch medians at each observation time | `deadlines.py` |
| `data/profile.csv` | aggregated observation-time profile | `profile.py` |
| `results.csv` | per-block geometric mean p99 ratios with exploratory intervals | `paired.py` |
| `data/matching.csv` | pairing bounds for the schedule-order contrast | `matching.py` |
| `data/guest.csv` | descriptive two-guest comparison | `profile.py` |
| `data/r9_runs.csv` | Round 9: 120 formal runs, order, control-group deltas | `raw9.py` |
| `data/r9_ratios.csv` | Round 9: per-block ratios and double-block estimates | `timing.py` |
| `data/r9_sensitivity.csv` | Round 9: alternative interval constructions | `timing.py` |
| `data/r10_*.csv` | Round 10: per-run summaries and contrast estimates | `r10.py` |
| `data/citations.csv` | citation key → DOI → local record match | `references.py` |
| `figures/Page001..008.pdf|svg` | figures in the order cited | `figures.py` |

## Raw archives (not duplicated here)

| Path | Contents | Verified by |
|------|----------|-------------|
| `../round9/results/LEC-069/` | 120 runs, per-request CSV (gzip), freeze, preflight | `SHA256SUMS.txt` |
| `../round10/results/LEC-069/` | 400 runs, per-request CSV (gzip), preflight, pilot, freeze | `SHA256SUMS.txt` |

Absolute latencies are **not** comparable across rounds (different sockets, timestamp definitions and warm-up handling). Only within-round ratios are used.
