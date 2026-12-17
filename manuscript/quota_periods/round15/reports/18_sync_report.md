# 18 — GitHub synchronisation report (Round 15)

Remote: private repository 3257085208/SCI-II, branch master. All operations were ordinary fast-forward pushes; no force push, no history deletion, no modification of files outside manuscript/quota_periods/round15/.

## Commits added by Round 15 (on top of f7c44456004b22941141754f4bf5a94bc108fe01)

| Order | Commit | Content |
|---|---|---|
| 1 | 3e329b3946097c522afb76da8c85174700657bc5 | Frozen protocol, freeze.json, KIT.sha256, harness (r15core.py, r15run.py, test_r15.py), freeze/plan.json, freeze/plan.csv, README. Pushed before the first formal run. |
| 2 | bf08392fd1d80a8c8119e1a37a7588392312da70 | analysis/r15stats.py, analysis/r15audit.py, README update. |
| 3 | 644344f1bf5063f881e818de9d4edf52f5b16089 | Experiment A results (runs/stages/windows CSV for LEC-069, LEC-058, pilot), processed data, independent audit outputs, vector figures, reports 00-17, ROUND15_STATUS.md, MANIFEST.csv, SHA256SUMS.txt, dist/review_round15.zip. |
| 4-25 | 22 batched commits from 37235154e72f4d9340a8f0e99d985e854bee9db7 to bb2fc52c9a1b0e072d40758110f6a65e0bc0eb1f | Raw volumes: 20 parts (two per formal trace, 10 traces, each part <= 8,388,608 bytes) under raw/LEC-069/traces_volumes and raw/LEC-058/traces_volumes, 5 pilot traces under raw/PILOT_LEC-069/traces (each < 12 MiB), raw/RAWVOLUMES.csv. Each commit one or two small volumes (batch cap 9 MB), message "round15: archive raw trace volumes and results (...)". |
| final | (this report and refreshed checksum lists) | reports/18_sync_report.md added; MANIFEST.csv and SHA256SUMS.txt regenerated to include it. |

## Final tree verification (at content commit bb2fc52c9a1b0e072d40758110f6a65e0bc0eb1f)

- Round 15 files in git tree: 94, total 176.2 MB, largest file 8,388,608 bytes (< 12 MiB; raw parts 8 MiB, review zip 2.4 MB, processed result CSVs <= 7.5 MB).
- git diff --name-only f7c4445..origin/master contained 0 paths outside manuscript/quota_periods/round15/.
- Working tree clean after push; 25 commits on top of the baseline for this round.
- Sensitive-information scan of text deliverables (reports, code, frozen files, CSV/JSON processed files) for the real guest hostnames, public addresses, key filenames and SSH key headers: no hits. Only LEC aliases are used. Raw trace files contain numeric columns only. The Round 15 harness never wrote the platform.node value into any CSV/JSON (node alias supplied on the command line).
- Local checksum verification before push: sha256sum -c KIT.sha256 -> 7/7 OK; sha256sum -c SHA256SUMS.txt -> all OK (no failures). MANIFEST.csv lists every delivered file with category, bytes and SHA-256; SHA256SUMS.txt covers all delivered files except itself (and lists MANIFEST.csv).
- Raw volume integrity: raw/RAWVOLUMES.csv records per-part SHA-256 and the original gzip SHA-256; reassembly checked for 10/10 formal traces against the audit file hashes.

## Remote state to cite

- Baseline before Round 15: f7c44456004b22941141754f4bf5a94bc108fe01.
- Content-complete commit for Round 15 (all data, raw, figures, reports 00-17, status): bb2fc52c9a1b0e072d40758110f6a65e0bc0eb1f.
- Final HEAD after this sync report and refreshed checksum lists: reported in the accompanying message and in git ls-remote origin master.
