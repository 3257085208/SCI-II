# 11 — Independent audit

Tool: analysis/r15audit.py (does not import or call r15stats.py). Inputs: per-host result directory, frozen freeze/plan.json, raw gzip traces, windows/stages/runs CSV. Outputs: audit/<host>/audit_report.json, audit/<host>/recomputed_from_raw.csv, audit/<host>/file_sha256.json. Run for both hosts after pull. Result: LEC-069 11/11 checks OK, LEC-058 11/11 checks OK; no inconsistency with reported aggregates was found and no erratum is required.

| Check | LEC-069 | LEC-058 |
|---|---|---|
| Run order and arms equal frozen plan (60 runs) | OK, first mismatch null | OK |
| Stage rows = 4 x runs (240); window rows = 4 x 150 x runs (36,000) | OK | OK |
| failures.csv absent | OK | OK |
| Stage durations 60 s, PURE coverage = duration, uncovered = 0, contiguous | OK | OK |
| Window clock arithmetic (start = ref + gw*400 ms, end-start = 400 ms), wake >= end, delay = wake - end, every window PURE inside its stage, readback >= window end, write_start <= write_end <= readback, target->actual text matches, parent text 50000 100000, previous = prior target | all violation counters 0 | all 0 |
| Window counts vs stage counts | offered sums equal sched_n for every run; completed-in-window <= stage n; difference = replies finishing after the last window end (drain tail) | same |
| Raw trace recomputation (5 arms x 719,100 = 3,595,500 rows per host) | 0 ID gaps, 0 duplicates, conn = idx mod 16 for all, planned schedule monotone, 0 missing replies, 0 done-before-sent, p99/p99.9/steady_p99/max recomputed from raw match stages.csv; max abs error 0.00094 ms; planned arrival times equal the frozen schedule (<= 1 us rounding) | same; rows 3,595,500 |
| Controller replay from logged per-window inputs (Round 14 class for APC_orig and APC_rate_only, Sparse subclass for APC_sparse) | 36 runs, 21,600 windows, 0 mismatches in previous/target/inferred_mode/rollback/switched | 36 runs, 21,600 windows, 0 mismatches |
| Child quota ratio 0.51, parent 0.50, effective long-term min = 0.50 | OK (only 2550/5000 and 51000/100000 observed) | OK |
| Independent primary ratio recomputed from stages.csv (not via r15stats) | 0.831221 (per block 0.814225 ... 0.949906) = stats output 0.8312 | 0.86082 = stats 0.8608 |

Drain-tail accounting: the number of replies completing after the last measured 400 ms window differs from the number of stage records for 14 runs (LEC-069) and 15 runs (LEC-058), maximum 544 / 578 replies. For all ten traced runs (5 per host) the difference equals exactly the raw count of records with done time >= final window end (matches 5/5 + 5/5, mismatches 0). Stage summaries attribute requests by planned arrival and include that tail; window summaries attribute replies by actual completion time inside [ref, ref+total). Both views are reported and neither was used to drop data.

Raw volume integrity: each of the 10 formal traces (14.32-14.40 MB gz) is stored as two parts (8,388,608 bytes + remainder) under raw/<host>/traces_volumes; raw/RAWVOLUMES.csv lists per-part SHA-256 and the original gzip SHA-256; concatenating parts reproduces the audited sha256 for all 10/10 traces (15 rows incl. pilot traces all ok).

Integrity of the published tables: SHA256SUMS.txt at round15/ root covers every delivered file (see MANIFEST.csv for sizes and hashes). Node-side verification before cleanup: LEC-069 60 runs/240 stages/36,000 windows, no failures.csv; LEC-058 same. The only analysis-code defect found during processing was the residency pooling bug described in 02 and 12; it was corrected before any value was published here.
