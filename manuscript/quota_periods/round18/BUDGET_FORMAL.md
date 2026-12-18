# Round 18 — Formal budget (frozen with PROTOCOL_FORMAL.md before any formal arm-run)

Baseline master: 73f81571cbf2e0e3129591abb6c28e48890194fd. Formal protocol and this budget are frozen together in KIT_FORMAL.sha256 / FREEZE_FORMAL.json and pushed before formal start. No paid resource, purchase or extra access is authorized or used; only the two already-authorized idle guests LEC-069 and LEC-058 are used.

## Fixed sample (no early stop, no reduction, no replacement)

| Item | Per host | Both hosts total |
|---|---:|---:|
| Paired blocks | 20 (10 forward + 10 reverse) | 40 |
| Arms per block | 5 (H5, H100, Original, Sparse, busy_only) | 5 |
| Formal arm-runs | 100 | 200 |
| Stages per arm-run | 4 x 56 s | 4 |
| Formal stages | 400 | 800 |
| Formal 400 ms windows per arm-run | 560 (140 per stage) | 560 |
| Formal windows | 56,000 | 112,000 |
| Pure measured seconds per arm-run | 224 s | 224 s |
| Pure measured seconds | 22,400 s = 6 h 13 min 20 s | 44,800 s = 12 h 26 min 40 s |
| Warm-up seconds (5.0 s/arm-run; not measured) | 500 s = 8 min 20 s | 1,000 s = 16 min 40 s |
| Expected wall (hosts in parallel; includes warm + service startup + archive) | about 6 h 23-26 min | about 6 h 23-26 min wall |

- Pipeline: both hosts run their own formal track in parallel, strictly one arm-run at a time per host, in ascending (block, order) from freeze/formal_plan.json (filtered from pre-frozen seed-17018 random_table.csv). Hosts are independent; neither waits for the other except that both must eventually pass every protocol criterion. A host may finish slightly earlier; no extra arms are added to the faster host and no block is dropped from the slower host.
- Expected raw storage: per arm-run ~0.9-1.0 M requests, R18RAW1 gzip ~3-4 MB, so ~300-400 MB per host (formal raw estimate 600-800 MB total), plus CSV results/audits/figures/reports far below 1 GB. Observed root free disk before pilot: LEC-069 38,445 MB; LEC-058 34,076 MB (both >30 GB). Memory available: >1.4 GB each. Raw archive writing happens after measured clocks stop; storage is sized with >10x headroom.
- Expected post-run analysis/packaging budget: raw/results pull (~0.7-1.0 GB over authorized SSH), full independent audit both hosts (C++ raw decoder + NumPy sweeps; minutes), block-bootstrap stats (20,000 resamples per endpoint; seconds), figures/reports/checksums, raw volume splitting (<=12 MiB) and ordinary batched push to private master; no paid compute.
- Maintenance-window rule: if both hosts are not available/authorized for the full expected window, or if a hard safety/monitoring failure aborts a track before 20 complete paired blocks per host, stop per protocol, preserve all data/failures, report the exact missing arm-runs/blocks and gap, and mark protocol_satisfied=false. Never reduce the planned 20 blocks, replace failed blocks, extend selectively, or claim pass with incomplete coverage.
- Budget does not authorize production access, global configuration changes, key changes, purchases/payment, exposing any network service, or using hosts other than the two authorized idle guests. Any such condition makes the task BLOCKED rather than a reason to substitute.
