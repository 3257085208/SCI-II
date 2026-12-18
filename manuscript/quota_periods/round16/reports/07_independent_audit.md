# 07 — Independent audit of raw request records

Tool: analysis/r16audit.py (frozen before formal launch, not modified after launch; does not import r16stats.py). It reads the archived R16RAW1 gzip request records directly through its own decoder (rawfmt.py is only the format reader), verifies file SHA-256 against runs.csv/raw_index.csv, checks headers against the frozen plan, reconstructs expected schedules independently, rebuilds every stage metric and every window count/q99 from raw timestamps, replays the unchanged controllers from logged window inputs AND from raw-derived observations, and recomputes the primary block ratios and geometric mean from raw stage p99 values.

Command: for each host H in LEC-069, LEC-058:
  $PY -B analysis/r16audit.py --node H --results results/H --raw raw/H --data data/H --plan freeze/plan.json --out audit/H --r14 round14
(On the analysis machine the raw directories are the reassembled R16RAW1 files before splitting; split parts reconstruct them byte-identically as verified by RAWVOLUMES.csv and in reports/08.)

## Result: all checks clean on both hosts (no inconsistency requiring erratum)

| Check | LEC-069 | LEC-058 |
|---|---|---|
| Formal plan arm-runs checked (56 transition + 24 control200 + 48 overhead) | 128/128 | 128/128 |
| Raw R16RAW1 files checked; SHA-256 mismatches | 128; 0 | 128; 0 |
| Raw request records recomputed | **72,918,874** | **69,395,925** |
| Header/content mismatches vs frozen plan | 0 | 0 |
| Planned count mismatches (B350/B200 168,000 per 56 s and 84,000 per 28 s; stage rows) | 0 | 0 |
| Burst schedule multiset mismatches: rebuilt independently as full-period k*P + offset_ms + within-burst positions modulo stage duration sorted; compared with raw sched_us - stage_origin (us floor) | 0 | 0 |
| Timestamp order violations (sched <= sent <= done; closed sent == sched; closed send inside stage; open scheduled inside stage) | 0 | 0 |
| Stage record count mismatches (n, steady_n, first-1s n) | 0 | 0 |
| Stage metric maximum absolute error (raw-rebuilt vs stages.csv; p50/p90/p95/p99/p99.9/max/mean/steady/first-1s/dispatch/response; tolerance 0.01 ms) | 0.001000 ms | 0.001000 ms |
| Stage quantile mismatches > 0.01 ms | 0 | 0 |
| Late-reply count mismatches (tolerance 2 at 250 ms boundary; actual differences) | 0 | 0 |
| Windows recomputed and checked (n_offered, n_completed, q99_ms) | 44,800 | 44,800 |
| Window offered-count mismatches / completed-count mismatches | 0 / 0 | 0 / 0 |
| Window q99 max absolute error / windows differing by >0.01 ms | 0.00103 ms / 0 | 0.00104 ms / 0 |
| Controller replay runs (all adaptive, shadow and live arms; 76 per host = 2x14 transition + 2x8 control200 + 4x8 overhead) | 76 | 76 |
| Controller replay windows; mismatches in previous/target/switched/rollback/inferred_mode using logged window observations | 24,640; **0** | 24,640; **0** |
| Controller replay mismatches using raw-derived observations (n_offered/n_completed, active_slot_frac, slot_cv, q99 recomputed from raw records) | **0** | **0** |
| Primary raw recomputation: composite p99 Sparse/H100 geometric mean from raw-rebuilt stage p99 per block | **0.6698182** | **0.5913764** |
| Frozen-stats output for the same primary | 0.6698194 | 0.5913757 |
| Absolute / relative difference | 1.18e-6 / 1.76e-6 (ok) | 7.33e-7 / 1.24e-6 (ok) |
| Maximum per-block relative difference raw vs stats | 1.82e-5 | 1.57e-5 |

Outputs per host: audit/<host>/audit_report.json (full counters), audit/<host>/recomputed_stages.csv (raw-rebuilt vs table p99/steady/first-1s per stage), audit/<host>/recomputed_primary.csv (per-block raw primary ratios). The audit was also run early on completed phases (pilot, block 0, all 56 transition runs) with the same zero-mismatch outcome before the remaining phases completed; final full audit is the one summarized above.

## Raw volume integrity

raw/RAWVOLUMES.csv records every R16RAW1 archive (128 formal per host + 10 pilot files), original bytes/sha256, part names/sizes and per-part sha256, and a reassembly_ok flag computed by concatenating parts and re-hashing. All archives are split into volumes <= 11 MiB target (max part < 12 MiB); reassembly matched original sha256 for all entries; delta from runs.csv raw_bytes/raw_records is zero. Raw indexes per host list 128 formal files with block/order/arm/file/bytes/sha256/records. No formal raw file is omitted: transition 56/host, control200 24/host, overhead 48/host, plus 10 pilot files under raw/PILOT_LEC-069 (non-formal).

## Analysis-code errata (disclosed; no effect on measurement)

During a pre-analysis smoke test of r16stats.py on pilot-shaped data, two code-path defects in the post-launch analysis script were found and fixed before any formal statistics were produced: (a) an empty control200 context group (only possible in the reduced smoke dataset) raised inside numpy percentile -> skipped empty groups; (b) a tuple-unpacking error in the control200 decision-aggregation loop (would have crashed on formal data) -> corrected 'for block, gb in rows'. No estimator, contrast, resampling seed, sign-flip rule, endpoint definition or threshold was changed. The frozen audit script and harness were not edited. The final r16stats.py hash differs from the pre-formal KIT listing for these two robustness fixes; both are recorded in reports/08, and all formal numbers come from the fixed script, with independent audit agreement above.
