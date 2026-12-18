# Round 18 — prospective live evaluation of occupancy-guarded controller

Baseline latest master 73f81571cbf2e0e3129591abb6c28e48890194fd. All Round 18 additions are confined to this directory. Round 17 verification (CHECKS.sha256 27/27 OK, bash run.sh EXIT=0) was performed before this work; its files are not modified.

Pilot phase (frozen before pilot, pushed): PROTOCOL_PILOT.md, ENVIRONMENT_PILOT.md, env/environment_pilot.json, freeze/random_table.csv (seed 17018; all pilot + formal assignments pre-generated), freeze/pilot_plan.json, harness/*.py, KIT_PILOT.sha256, FREEZE_PILOT.json. Pilot = 2 blocks x 5 arms per host (20 arm-runs total), excluded from formal statistics. Formal protocol/budget will be frozen only after pilot preflight passes (PROTOCOL_FORMAL.md, BUDGET_FORMAL.md, freeze/formal_plan.json, KIT_FORMAL.sha256, FREEZE_FORMAL.json).

Reports, analysis, audit, desensitized raw volumes and figures are added after their stages complete; manifest/checksums at final archive.
