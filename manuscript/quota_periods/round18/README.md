# Round 18 — Prospective live evaluation of occupancy-guarded busy_only controller

Baseline latest origin/master: 73f81571cbf2e0e3129591abb6c28e48890194fd. All additions are under manuscript/quota_periods/round18/ only; V18/V19 manuscript and historical data were not modified.

## Headline verdict

**Formal protocol NOT satisfied.** Both hosts completed all 20 paired blocks x5 arms (100 arm-runs each; 200 total; 0 failures/retries/exclusions). Primary busy_only/Original G4 p99: LEC-069 0.9598 [0.9002,1.0264] (upper>1 FAIL); LEC-058 0.9457 [0.9060,0.9914] (PASS). Closed16 p99 busy_only/H5: LEC-069 1.0459 [0.9380,1.1634], one-sided 95% upper1.1452>1.05 FAIL; LEC-058 1.0537 [0.9613,1.1598], upper1.1412>1.05 FAIL. Closed formal-window completion rate busy_only/H5: LEC-069 1.0015 lower0.9969>0.98 PASS; LEC-058 0.9950 lower0.9869>0.98 PASS. Since all criteria on both hosts are required, protocol_satisfied=false. busy_only beats fixed H100 (G4 0.4629/0.4684; 20/20 blocks) and point-estimates beat Sparse (0.8988 upper0.9952; 0.9421 upper1.0442), but beating H100/Sparse is explicitly not a pass; its Closed16 p99 is worse than fixed H5 and vs Original is host-mixed (LEC-069 CI includes1, LEC-058 better). See reports/00, 03, 04, 06, 07, 10 (Chinese final report), exploration.

## Frozen chronology

- 3e77436 / 2d7ee65: pilot protocol, environment, harness hashes and seed-17018 random table (220 rows incl pre-assigned formal blocks) frozen and pushed before pilot.
- 20/20 planned pilot arm-runs clean; independent audit zero mismatches; excluded from formal stats. Pilot operator duplicate-launch failure preserved separately in logs/operator_duplicate_launch_failure.csv (no measurement).
- f696a8f: formal protocol, budget, formal plan (200 items) and analysis code hashes frozen and pushed before first formal run.
- 0e0a9e9 / 8829c17: independent exploratory addendum (275 ms burst + think-time, calibration first) frozen after formal completion; calibration choices R=1200 reqs/frame, think0.2 ms; discovery/analysis utility fixes disclosed in reports/07.
- Formal: 2026-12-18T10:14:41Z–16:42:31Z (LEC-069) and 10:15:30Z–16:45:26Z (LEC-058); 183,621,857 raw records (679,066,404 gzip bytes); independent audit mismatch_sum=0 both hosts. Exploration: 20/20 arms/host, raw records 8,203,988 / 7,823,921, verifier mismatch 0; strictly excluded from formal stats.

## Layout

- reports/: 00 English/00zh Chinese executive summaries; 01 preflight/environment; 02 protocol/freeze; 03 formal main results; 04 closed/recovery/switches/CPU/late; 05 statistical analysis/deviations; 06 independent audit; 07 deviations/negative results; 08 reproduction instructions; 09? (not used); 10_final_report_zh.md; exploration.md; pilot_preflight.md; 11_sync_report.md.
- PROTOCOL_PILOT.md, PROTOCOL_FORMAL.md, BUDGET_FORMAL.md, PROTOCOL_EXPLORATORY.md, ENVIRONMENT_PILOT.md, README.md, ROUND18_STATUS.md, KIT_PILOT.sha256, KIT_FORMAL.sha256, KIT_EXPLORATORY.sha256, FREEZE_*.json, freeze/{random_table.csv,pilot_plan.json,formal_plan.json,calib_plan.json,explore_plan.json}.
- harness/ (frozen formal/pilot runner/core plus unchanged Meter/Policy/round14 modules), analysis/ (independent C++ decoder, raw audit, stats, figures), explore/ (exploratory core/runner/planner/analyzer/verifier/figure).
- results/<node>/tracks/{pilot,main,calib,explore}/{runs,stages,windows}.csv (main windows.csv is stored as windows.csv.gz to keep every file <=12MiB; decompress before audit/stats); data/ (formal CSV tables, stats_summary.json, calibration/exploration summaries); audit/<node>/<node>_{pilot,main,calib,explore}_audit.json; figures/ (R18_Fig1..6 formal SVG+PDF, R18_Fig7_exploration exploratory SVG+PDF).
- raw/<node>/{pilot,main,calib,explore}/*.r18.gz (R18RAW1 request archives; 280 files, each <=3,644,109 bytes<12MiB; total815.2MB including pilot/calib/explore), raw/<node>/*_raw_index.csv, raw/RAWVOLUMES.csv (280 rows, reassembly_ok=True).
- logs/, env/, dist/review_round18.zip (reports/figures/data/audit/code/protocol/freeze/results CSV; no raw), MANIFEST.csv, SHA256SUMS.txt.

## Reproduce

See reports/08_reproduction_instructions.md. Use a Python with numpy/pandas (and matplotlib for figures), compile analysis/r18decode.cpp to /tmp/r18decode.so, decompress main windows.csv.gz, then run r18stats.py/r18figures.py/r18_audit.py/explore/analyze_explore.py. Manifest/SHA verification and node cleanup confirmation are in reports/11_sync_report.md and ROUND18_STATUS.md.
