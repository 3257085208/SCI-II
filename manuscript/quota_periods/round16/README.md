# Round 16 — Dynamic transitions, 200 ms control and controller overhead (live)

Frozen prospective protocol: PROTOCOL.md. Status: see ROUND16_STATUS.md and reports/.
Only files under manuscript/quota_periods/round16/ are added; baseline commit 169359c.

## Layout
- harness/: r16core.py (schedule builder, continuous multi-stage driver, unchanged Round 14 controllers + Sparse subclass, R16RAW1 archive writer/reader), r16run.py (runner), test_r16.py (unit tests), make_plan.py (plan builder from round16_design CSVs).
- freeze/: plan.json, plan.csv (256 formal arm-runs), pilot_plan.json (10 non-formal pilot arm-runs), freeze.json, KIT.sha256.
- analysis/: rawfmt.py, r16stats.py, r16audit.py, figlib.py, r16figures.py.
- results/<alias>/tracks/{transition,control200,overhead}/: runs.csv, stages.csv, windows.csv; pilot under results/PILOT_LEC-069.
- raw/<alias>/<track>/: R16RAW1 gzip volumes split into parts <= 12 MiB, raw_index.csv, volumes manifest with sha256.
- data/<alias>/, audit/<alias>/, figures/, reports/, dist/.

## Reproduction
Local unit tests: python3 -B harness/test_r16.py (from round16/).
On each node: python3 -B /root/r16/harness/r16run.py --plan /root/r16/freeze/plan.json --node LEC-069 --track transition --out /root/r16/results/LEC-069 --raw-dir /root/r16/raw/LEC-069 ...
Then analysis/r16stats.py, analysis/r16audit.py, analysis/r16figures.py; commands in reports/10_reproduction_instructions.md.
