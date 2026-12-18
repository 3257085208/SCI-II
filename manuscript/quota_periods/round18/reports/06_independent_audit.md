# Round 18 — Independent offline audit (raw request records, windows, policies, proxy timeline)

Tool: analysis/r18_audit.py + independent C++ decoder analysis/r18decode.cpp. It does NOT import r18core or Policy from harness; it parses R18RAW1 varints itself, recomputes per-window busy/pending intervals from raw microsecond send/reply events using its own ReplayPolicy implementation of the Round17 rules, and checks every logged field/readback/clock against raw/result CSVs. Inputs: results/<host>/tracks/main, raw/<host>/main/*.r18.gz + raw/<host>/raw_index.csv, freeze/formal_plan.json; outputs audit/<host>/<host>_main_audit.json (and pilot audits earlier).

## Formal main audit results: zero mismatches on both hosts

| Check | LEC-069 | LEC-058 |
|---|---:|---:|
| Runs checked (100 planned/arm-runs each) | 100 | 100 |
| Raw files checked / raw_index rows | 100 / 100 | 100 / 100 |
| Raw request records decoded and recomputed | **94,076,123** | **89,545,734** |
| Raw gzip bytes | 344,275,094 | 334,791,310 |
| SHA-256 / bytes / header / raw_index mismatches | 0 | 0 |
| Plan key mismatch / failures.csv rows / missing list | 0 / 0 / empty | 0 / 0 / empty |
| Schedule multiset mismatches (B350/B200 planned count 168000 each and exact arrival multiset) | 0 | 0 |
| Closed-stage a!=s or send-outside-stage / ordering / negative timestamps mismatches | 0 | 0 |
| Stage row count/n/steady_n/first1s_n / p99 / steady/first1s mismatches | 0 | 0 |
| Stage p99 max abs error raw vs stages.csv (tolerance 0.003 ms) | 0.000980 ms | 0.000970 ms |
| Window rows recomputed / contiguity 0..559 mismatches | 56,000 / 0 | 56,000 / 0 |
| Window busy max abs error vs windows.csv (tolerance 2e-9) | 0.0 | 0.0 |
| Window pending_end mismatches (max abs error) | 0 (0) | 0 (0) |
| Window offered / completed / late mismatches | 0 / 0 / 0 | 0 / 0 / 0 |
| Window q99 max abs error (tolerance 0.004 ms) | 0.00104 ms | 0.00104 ms |
| Live policy replay mismatches (previous/target/switched/rollback/action/classifier_mode) | 0 | 0 |
| Guard shadow replay mismatches | 0 | 0 |
| busy_only vs Guard shadow target / switch mismatch windows | 0 / 0 | 0 / 0 |
| Readback text/parent setting/write+readback durations mismatches | 0 | 0 |
| Actual-setting timeline / effective_proxy_ns / delay mismatches | 0 | 0 |
| Deadline/wake/delay/driver_late/decision/write/readback clock ordering mismatches | 0 | 0 |
| Warm-up reply count mismatch (all expected 15000) | 0 | 0 |
| Meter cache returned/consumed mismatch / final pending !=0 / missed window | 0 | 0 |
| Total mismatch_sum | **0** | **0** |

Per-run raw records/rates for formal: LEC-069 94,076,123 records over100 runs (~940,761/run; 150,000 warm replies total across100 runs); LEC-058 89,545,734 (~895,457/run; 150,000 warm replies). Every raw file SHA matched raw_index and runs.csv; raw indices contain 100 rows each. Raw transfer from nodes to local analysis directory was verified by recomputing every SHA-256 against the index (LEC-058 100/100 bad0; LEC-069 audit verified). All raw_rows_checked are per-request records, not replays of synthetic data; no request or window was fabricated or inferred from summaries.

## Pilot audit (excluded from formal statistics)

audit/LEC-069/LEC-069_pilot_audit.json and audit/LEC-058/LEC-058_pilot_audit.json: 10 runs each, raw records 9,430,084 / 8,946,885, windows5,600 each, mismatch_sum0 on both; max busy err0, pending0, q99 error<=0.00103 ms, stage p99 error<=0.00088 ms, live/Guard replay, readback, clock, cache, warm and residual mismatches all0; busy_only vs Guard target/switch mismatch windows0. The pilot operator duplicate launch failure is preserved separately in logs/operator_duplicate_launch_failure.csv (no measurement rows); see reports/07.

## What the audit establishes and limitations

It verifies the integrity of every archived formal request, every window's busy/pending/offered/completed/late/q99 reconstruction from raw events, every live/Guard control decision replay from raw-derived features, every switch readback/actual-setting timeline/effective-proxy timestamp and clock order, and exact equality between the logged CSV universe and raw records. It does not turn exploratory/observational data into causal proof, and does not test policies other than the frozen Original/Sparse/busy_only/Guard rules; non-inferiority/superiority claims remain restricted to the tested workload and blocks. Audits of formal LEC-069/LEC-058 ran against final frozen harness/audit code; r18stats.py post-data reporting fixes do not alter raw audit or primary formulas (reports/05/07).
