# Round 16 — execution status (2026-12-18)

Repository baseline: 169359c62167550b0d3a1b46dbdeb2ab752e1124. All additions are under manuscript/quota_periods/round16/ only. Protocol, plan, harness and analysis/audit scripts were committed and hash-verified before the first formal run (freeze.json created 2026-12-17T23:51:37Z; formal runs 23:52:00Z-05:07:52Z). Formal sample: 256 arm-runs (128 per host: transition 56, control200 24, overhead 48), all rc=0, zero failures, zero exclusions. Archived raw: 142,314,799 requests (LEC-069 72,918,874; LEC-058 69,395,925), 527.8 MB gzip in 266 volumes <=12 MiB with per-volume SHA-256 and reassembly_ok. Independent audit: 128 runs/host, 0 schedule/timestamp/count/window/q99/controller mismatches, max stage error 0.0010 ms, max window q99 error 0.00104 ms, raw-rebuilt primary matches stats within 1.8e-6 relative.

## Key results

| Endpoint | LEC-069 | LEC-058 |
|---|---|---|
| Transition composite whole-stage p99 Sparse/H100 (primary) | 0.6698 [0.6109,0.7413], 13/14, p=0.000244, Holm m=2 0.000244 | 0.5914 [0.5239,0.6633], 14/14, p=0.000122, Holm 0.000244 |
| Composite p99 Sparse/H5 | 0.9721 [0.8374,1.1336] | 1.0212 [0.9092,1.1565] |
| Composite p99 Sparse/Original | 1.0528 [0.9463,1.1761] | 0.9086 [0.7435,1.0978] |
| Closed16 p99 Sparse/Original | 1.6243 [1.1870,2.2548], p=0.0150 | 1.2733 [0.9902,1.7031], p=0.1089 |
| Closed-loop window throughput Sparse/H100 (one-sided lower bound) | 1.0027, lower 0.9949 PASS | 0.9904, lower 0.9855 PASS |
| control200 cold B200 p99 Sparse/Original | 0.9421 [0.8436,1.0808] | 0.7757 [0.4877,1.0410] |
| Overhead slot sampling increment (thread CPU per 84 s) | +88.6 ms = +0.105% core | +132.1 ms = +0.157% core |
| Overhead decision sum per 84 s (Original / Sparse) | 1.826 / 1.680 ms | 2.559 / 2.049 ms |
| Overhead write+readback per switch (Original / Sparse) | 122.2 / 151.7 us | 172.5 / 201.5 us |

Answers to the seven required questions are in reports/00_executive_summary.md (English), reports/00_executive_summary_zh.md (Chinese), reports/11_final_report.md and reports/09_claim_matrix_and_v18_recommendations.md. Headline: Sparse beats fixed H100 in the dynamic mixture on both hosts (Holm 0.000244), is not better than fixed H5 and not better overall than Original, is significantly worse than Original in Closed16 on LEC-069 due to a state-dependent H100 trap, satisfies closed-loop throughput non-inferiority, and does NOT reproduce the Round 15 200 ms regression (control200 cold and transition B200 point estimates favour Sparse; targets identical in 3,080/3,080 windows on LEC-069). V18 must downgrade the 200 ms-regression claim, add the Closed16 trap and the measured overhead/service-feedback distinction, and restrict sparse-priority conclusions.

## Files

- reports/00-11 + 12_sync_report.md; PROTOCOL.md, README.md, freeze.json, KIT.sha256, freeze/plan.json, freeze/plan.csv, freeze/pilot_plan.json.
- harness/ (r16core.py, r16run.py, test_r16.py, make_plan.py); analysis/ (rawfmt.py, r16stats.py, r16audit.py, r16combine.py, r16insights.py, split_raw.py, figlib.py, r16figures.py).
- results/<host>/tracks/{transition,control200,overhead}/{runs,stages,windows}.csv; results/PILOT_LEC-069; formal.log per host.
- raw/<host>/<track>/volumes/*.partNNN (max 3.58 MB per part, all <12 MiB), raw/RAWVOLUMES.csv, raw/<host>/raw_index.csv; pilot raw under raw/PILOT_LEC-069.
- data/<host>/*.csv + summary.json (incl. insights: composite_arm_values.csv, closed_trap_summary.csv, closed_h100_occupancy_bands.csv, closed_residency_by_block.csv); data/combined/primary_twohost.csv.
- audit/<host>/{audit_report.json, recomputed_stages.csv, recomputed_primary.csv}; figures/R16_Fig1..6.{svg,pdf}; dist/review_round16.zip.
- MANIFEST.csv, SHA256SUMS.txt.

## Cleanup and limits

Nodes cleaned and verified: /tmp/r16_work and /root/r16 removed, /sys/fs/cgroup/r16_delegated rmdir'd, no r16 processes, pre-existing host services untouched, LEC-069 pre-existing empty r10/r11 untouched. Only two 2-vCPU kvm guests, one CPU-bound Redis-Lua service, 16 connections, tested stage sequences; no multicore/other-workload/Poisson/crash-recovery/capacity-frontier claims. Warm-up requests archived only as counts (all measured-stage requests archived individually).
