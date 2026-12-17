# Round 15 — live validation of the Sparse-priority controller and robustness experiments

Status is recorded in reports/17_final_verdict.md and reports/00_executive_summary.md. Only claims backed by
archived measurements are made. Planned experiments that were not executed are marked NOT_RUN or BLOCKED.

## Layout

- PROTOCOL.md — frozen prospective protocol (written before the first formal run).
- freeze.json, KIT.sha256 — hashes and freeze timestamp; freeze/plan.json, freeze/plan.csv — every planned run.
- harness/ — r15core.py (schedules, controller wrappers, absolute-clock driver), r15run.py (runner), test_r15.py
  (17 unit tests). Round 14 modules (clients.py, cgroups.py, protocol.py) are imported unchanged from the Round 14 kit.
- analysis/ — r15stats.py (paired-block statistics, 50,000-resample bootstrap, exact sign-flip, Holm),
  r15audit.py (independent audit that recomputes from raw traces and replays controllers), r15figures.py, r15reports.py.
- results/<alias>/ — node work output pulled from the experimental guests: tracks/A/{runs,stages,windows}.csv and raw traces.
- data/ — processed per-node tables (block effects, paired statistics, controller metrics, resources).
- audit/ — independent audit reports.
- reports/ — numbered reports 00–17 and the sync report.
- figures/ — vector figures (SVG + PDF) generated from the processed data.
- dist/ — review archive and checksum lists.

## Reproduction

    python3 -B harness/test_r15.py
    python3 -B analysis/r15stats.py --dir results/LEC-069 --node LEC-069 --track A --out data/LEC-069
    python3 -B analysis/r15audit.py --dir results/LEC-069 --node LEC-069 --track A --plan freeze/plan.json --out audit/LEC-069
    python3 analysis/r15figures.py   # needs numpy, pandas, matplotlib
    python3 analysis/r15reports.py

On the guests the runner is started with DELEGATED_SUBTREE=/sys/fs/cgroup/r15_delegated and
--plan /root/r15/freeze/plan.json --node <alias> --track A --out /root/r15/results/<alias>.
