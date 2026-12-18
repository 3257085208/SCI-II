# Round 18 — Pilot preflight report (pilot excluded from formal statistics)

Pilot protocol/env/code/random table were frozen and pushed before launch (commit 2d7ee6518c38e5145b0d91c8ce3001020d73f263; KIT_PILOT.sha256 16/16 OK on both nodes before launch). Pilot was run on the two authorized guests LEC-069 and LEC-058 in parallel, with the pre-frozen seed-17018 pilot plan: 2 blocks per host (block 0 forward B350|Closed16|B200|Closed16, block 1 reverse Closed16|B200|Closed16|B350), 5 arms once each (H5, H100, Original, Sparse, busy_only), 5 s warm-up + 4 x 56 s per arm-run. Pilot arm-runs are NOT included in any formal endpoint, bootstrap, or report conclusion.

## Execution summary

| Host | Start UTC | Finish UTC | Planned arm-runs | Completed rc=0 | Raw records | Windows | Runner failures.csv |
|---|---:|---:|---:|---:|---:|---:|---|
| LEC-069 | 2026-12-18T09:24:48Z | 10:03:35Z | 10 | 10 | 9,430,084 | 5,600 | absent (0 planned failures) |
| LEC-058 | 2026-12-18T09:25:45Z | 10:04:44Z | 10 | 10 | 8,946,885 | 5,600 | 0 planned failures (operator duplicate-launch row moved separately; see deviations) |

Totals: 20 planned pilot arm-runs, 20 completed, 80 stages, 11,200 formal 400 ms windows, 18,376,969 raw request records. Every run archived R18RAW1 raw file + raw_index; warm_replies=warm_expected=15,000 in all 20; driver_cpus=1; steal_pct=0.0 in all; measured_wall_s mean 224.05 s (expected 224 s); original echo output/log archived under logs/.

## Independent offline audit (analysis/r18_audit.py, own C++ R18RAW1 decoder, independently replayed Policy/Guard)

| Check | LEC-069 | LEC-058 |
|---|---:|---:|
| Pilot runs checked / raw files / windows | 10 / 10 / 5,600 | 10 / 10 / 5,600 |
| Raw rows recomputed | 9,430,084 | 8,946,885 |
| Raw SHA / bytes / raw_index / header mismatches | 0 | 0 |
| Plan/schedule multiset mismatches (B350 & B200 planned counts + exact arrival multiset) | 0 | 0 |
| Record ordering / negative timestamp / closed-stage placement mismatches | 0 | 0 |
| Stage count/n/steady_n/first1s_n mismatches | 0 | 0 |
| Stage p99 max abs error raw vs stages.csv (tolerance 0.003 ms) | 0.00080 ms | 0.00088 ms |
| Per-window offline busy fraction max abs error vs windows.csv (tolerance 2e-9) | 0.0 | 0.0 |
| Per-window pending_end mismatches (max abs error) | 0 (0) | 0 (0) |
| Window offered / completed / late mismatches (>1 allowed for late only at 1 us boundary) | 0 / 0 / 0 | 0 / 0 / 0 |
| Window q99 max abs error (tolerance 0.004 ms) | 0.00097 ms | 0.00103 ms |
| Window count/contiguity (win_global 0..559) mismatches | 0 | 0 |
| Live policy replay mismatches (previous/target/switched/rollback/action) | 0 | 0 |
| Guard shadow replay mismatches | 0 | 0 |
| busy_only vs Guard shadow target mismatches / switch mismatches | 0 / 0 | 0 / 0 |
| Readback text / parent setting / actual_setting mismatches | 0 | 0 |
| Write/readback/decision/wake/deadline clock ordering mismatches | 0 | 0 |
| Effective-proxy timeline/field mismatches | 0 | 0 |
| Cache count/returned/consumed, warm reply count, final pending!=0 mismatches | 0 | 0 |
| Total audit mismatch count | **0** | **0** |

Monitor wake lateness (driver_late_ns) was nonzero at some windows (max 14.7 ms LEC-069, 19.3 ms LEC-058) but windows were never missed/duplicated/reordered; all 560 windows per run were consumed exactly once and offline audit is exact. Maximum measured write duration was 102.9 us (LEC-069) / 276.7 us (LEC-058); max readback duration 70.1 / 182.4 us.

## Pilot-only measurements (descriptive, EXCLUDED from formal inference; 2 blocks only)

| Host | Arm | Pilot G4 p99 geo mean ms (2 blocks) | Writes (2 blocks) | H100->H5 rollbacks | Guard shadow switches (virtual) | Thread CPU s per 224 s run | Redis CPU s per 224 s run |
|---|---|---:|---:|---:|---:|---:|---:|
| LEC-069 | H5 | 40.72 | 0 | 0 | 7 | 32.60 | 88.53 |
| LEC-069 | H100 | 79.56 | 0 | 0 | 7 | 32.52 | 91.23 |
| LEC-069 | Original | 37.99 | 84 | 42 | 7 | 32.49 | 90.50 |
| LEC-069 | Sparse | 41.41 | 5 | 2 | 7 | 32.35 | 91.13 |
| LEC-069 | busy_only | 36.49 | 7 | 3 | 7 | 32.89 | 91.21 |
| LEC-058 | H5 | 37.23 | 0 | 0 | 7 | 38.14 | 89.11 |
| LEC-058 | H100 | 78.83 | 0 | 0 | 7 | 37.32 | 92.91 |
| LEC-058 | Original | 37.82 | 84 | 42 | 7 | 37.85 | 91.99 |
| LEC-058 | Sparse | 34.64 | 7 | 3 | 7 | 38.01 | 92.72 |
| LEC-058 | busy_only | 38.64 | 7 | 3 | 7 | 37.82 | 92.67 |

Pilot busy_only/Original G4 ratios: LEC-069 block0 0.990, block1 0.932; LEC-058 block0 1.009, block1 1.035. With only 2 blocks per host these are not formal evidence and were not used for power/stopping/arm selection; they show no clear pilot win on LEC-058, reinforcing that the predeclared 20 paired blocks per host are required. Guard shadow virtual switches equal live busy_only switches (and audit mismatch counts 0). Pilot late replies (latency >250 ms): LEC-069 H100 0, H5 0, Original 10, Sparse 0, busy_only 0; LEC-058 H100 0, H5 0, Original 22, Sparse 0, busy_only 0. Original's many writes (42/run including oscillation at B350/rollbacks) are visible already; no inference from pilot.

## Monitoring CPU cost (direct host microbenchmark, not a service measurement)

harness/meter_bench.py run on each node after kit verification (2,000,000 synthetic Meter.event calls + 200,000 Meter.advance calls + 200,000 Policy.step synthetic calls, pure local CPU calibration):

| Host | Meter.event ns/event | Meter.advance ns/call | Policy.step ns/call |
|---|---:|---:|---:|
| LEC-069 | 324.9 | 370.1 | 588.7 |
| LEC-058 | 330.4 | 347.6 | 578.0 |

Scaling to a pilot arm-run (~0.94 M requests = ~1.88 M Meter.event calls): measured passive Meter event cost ~0.62 s thread CPU per 224 s measured run (~0.28% of one core wall; ~1.8-1.9% of the 32-38 s observed driver thread CPU excluding Redis); 560 advance calls ~0.2 ms; one live Policy.step per formal window (+Guard shadow) ~0.6-0.7 ms per run. Redis CPU ~89-93 s per 224 s run (~40% one core) is a separate process; driver thread CPU 32.3-38.1 s (~14.5-17% one core) includes Meter/policies, supervisor, asyncio driver and client serialization; raw archive compression and cgroup/Redis startup happen after measured CPU clocks stop (runs.wall_s≈230-232 s vs measured_wall_s 224.05 s). This is the monitoring CPU cost report required by the pilot; full formal per-arm timing/cpu summaries will be produced separately.

## Operator deviation during launch (LEC-058, not a planned arm-run)

A duplicate LEC-058 launch attempt was accidentally issued after the legitimate runner had already created study18_pilot. It failed immediately at 2026-12-18T09:26:29Z in cgroup_context emptiness validation ("DELEGATED_SUBTREE must be empty before run; found: ['study18_pilot']") before executing any arm-run, creating no result row/raw file/measurement; the legitimate runner (pid 200109, started 17:25:45 local / 09:25:45Z) continued unaffected and completed all 10 planned pilot arm-runs. The duplicate process wrote one failure row into the shared results failures.csv; after pilot completion that single row was moved intact to logs/operator_duplicate_launch_failure.csv (kept in archive) so the main pilot results directory contains only the 10 planned arm-runs. The duplicate's stderr also truncated/overwrote the start line of logs/pilot_LEC-058.log; the results CSVs/raw/audit are authoritative and complete. This operator error is disclosed as a deviation; it did not execute any measurement and does not affect pilot audit or formal protocol.

## Preflight decision

All preflight acceptance criteria in PROTOCOL_PILOT.md section 3 are met on both hosts: 20/20 planned pilot arm-runs completed rc=0; independent audit zero mismatches across raw rows/records, schedule/counts, offline busy/pending, window counts/q99, live target/switch replay, Guard shadow replay, readback/actual/effective-proxy timeline, clock order, cache/warm/residual checks; monitoring CPU cost measured. Formal protocol, budget and KIT_FORMAL.sha256 are therefore frozen independently now, before any formal arm-run. Pilot data remain excluded from formal statistics.
