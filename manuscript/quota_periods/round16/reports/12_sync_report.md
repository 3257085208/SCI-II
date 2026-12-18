# 12 — GitHub synchronisation report (Round 16)

Remote: private repository 3257085208/SCI-II, branch master. All operations were ordinary fast-forward pushes; no force push, no history rewrite, no changes outside manuscript/quota_periods/round16/.

## Commits added on top of baseline 169359c62167550b0d3a1b46dbdeb2ab752e1124

| Order | Commit | Content |
|---|---|---|
| 1 | 1e6d8b4 | round16: freeze prospective protocol, plan, harness and unit tests before measurement |
| 2 | a7d26df | round16: correct non-formal pilot stage durations to integer multiples of periods; refresh freeze |
| 3 | d96ef94 | round16: finalize non-formal pilot durations; refresh freeze hashes |
| 4 | 9b38e43 | round16: freeze analysis and independent audit scripts with final kit hashes before formal runs (formal runs started after this commit at 2026-12-17T23:52:00Z; 13 files in KIT.sha256 verified 13/13 OK on both nodes before launch) |
| 5 | 7f652941fd41cc96c7295dd06ce13cb3a60b90a7 | round16: archive experiment results, data, audit, figures, reports and review zip (formal runs 256/256 rc=0). 105 files added/changed: PROTOCOL/README/status, freeze files, harness/analysis scripts, reports 00-11 + dist/review_round16.zip, results CSVs (including pilot), data, audit, figures, raw volume manifest/indexes, MANIFEST.csv, SHA256SUMS.txt. |
| 6 | 77 batched commits from f4c6d28 to ac2684dda7f84323b7b889cdf2a5c189d134e164 | round16: archive raw request volumes R16RAW1 (2 to 11 files per batch, cumulative 530.0 MB) - all 270 raw files (266 R16RAW1 volumes for 128 formal files/host + 10 pilot files; raw/RAWVOLUMES.csv; raw/LEC-069/raw_index.csv; raw/LEC-058/raw_index.csv; raw/PILOT_LEC-069/raw_index.csv) in 77 batches of ~7 MB each. First attempt with a single 19.7 MB batch failed with transient HTTP/2 RPC errors; it was reset locally before any raw commit reached origin, recommitted in 77 smaller batches, and pushed cleanly. No force push; origin never received the failed batch. |
| final | (this report and refreshed MANIFEST/SHA256SUMS/dist zip) | reports/12_sync_report.md added; MANIFEST.csv, SHA256SUMS.txt regenerated; dist/review_round16.zip rebuilt to include this report. |

Content-complete commit before this final metadata commit: ac2684dda7f84323b7b889cdf2a5c189d134e164. Total commits for this round through content: 82 (4 freeze + 1 main + 77 raw). Final HEAD after this metadata commit is reported in the accompanying message and is confirmed by git ls-remote origin master.

## Final tree verification (content commit ac2684dd)

- Round 16 files in git tree: compute after final commit (expected 391+ files: 121 non-raw files + 270 raw files; total ~555 MB; largest file well below 12 MiB: human-readable windows.csv ~6.6 MB, raw part <= 3,579,845 bytes, review zip ~3.5 MB).
- git diff --name-only 169359c..origin/master contains 0 paths outside manuscript/quota_periods/round16/ (verified before and after raw push; final metadata commit modifies only round16).
- Working tree clean after pushes; origin/master == local HEAD at content commit ac2684dd and again after the final metadata commit.
- Round 16 raw volume integrity: raw/RAWVOLUMES.csv lists 266 archives (128 LEC-069 formal, 128 LEC-058 formal, 10 pilot); original metrics sum 529.9 MB (formal 527.8 MB + pilot 2.1 MB); every entry reassembly_ok=True; max part 3,579,845 bytes < 12 MiB; raw_index.csv per host has 128 rows with per-file bytes/sha256/records; source raw bytes match runs.csv raw_bytes/raw_records (LEC-069 267,066,361 bytes; LEC-058 260,753,746 bytes; total records 142,314,799 formal).
- Sensitive-information scan of text deliverables (reports, code, frozen files, CSV/JSON/logs, plan, raw manifest) for real guest hostnames, public IP addresses, SSH key filenames/headers and local usernames: no hits. Only aliases LEC-069, LEC-058, PILOT_LEC-069 appear; loopback 127.0.0.1:6379 appears only as the pre-existing untouched host service reference. Raw R16RAW1 files contain numeric request records and ASCII metadata with aliases only.
- SHA256SUMS.txt covers every delivered file except itself (and includes MANIFEST.csv). Local sha256sum -c SHA256SUMS.txt: all OK after final refresh. MANIFEST.csv lists path/category/bytes/sha256 for all files; categories include raw-volume 270, report, data, code, audit, figure, processed-results, metadata, freeze, dist.

## Frozen-kit hash status at final check

KIT.sha256 was written at the pre-formal freeze (2026-12-17T23:51:37Z) and 13/13 entries verified OK on both nodes before formal launch. After launch, analysis/r16stats.py was edited during smoke testing to fix two code-path defects (empty-group guard and groupby unpacking; see reports/07/08); it is therefore the only KIT entry whose final sha256 differs from the pre-formal listing: frozen 4fc905b7d9a5042f8b04044f6bd8d1c06fbfe962d63c55c20bf8fec57d11bb42 -> final 3849d3454bf2415e7170fc3f5d706e5299e36317e268e011e33e8e479eba05af. All other 12 KIT files (PROTOCOL.md, README.md, harness/r16core.py, harness/r16run.py, harness/test_r16.py, harness/make_plan.py, analysis/rawfmt.py, analysis/r16audit.py, analysis/figlib.py, freeze/plan.json, freeze/plan.csv, freeze/pilot_plan.json) still match their frozen hashes. The independent audit script was not modified. The final r16stats.py hash is recorded in MANIFEST.csv and SHA256SUMS.txt; no inference definition changed and audit agreement is documented in report 07.

## Node cleanup confirmation

Both hosts cleaned after verified local transfer and audit: /tmp/r16_work and /root/r16 removed; /sys/fs/cgroup/r16_delegated confirmed empty then removed; no r16run/redis experiment processes remain; pre-existing host redis service untouched; LEC-069 pre-existing empty r10/r11 cgroup dirs untouched. Observed cleanup state: cgroup_exists=0, root_r16_exists=0, tmp_r16=0 on both hosts.
