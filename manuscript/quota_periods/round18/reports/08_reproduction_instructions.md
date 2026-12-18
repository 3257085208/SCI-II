# Round 18 — Reproduction instructions

All file paths below are relative to manuscript/quota_periods/round18/ (repository baseline 73f81571cbf2e0e3129591abb6c28e48890194fd). No production/network access is needed to reproduce offline analysis; real experiment rerun requires authorized idle hosts and fresh cgroup setup as in protocol (do not run on production).

## 1. Verify integrity and audit raw records

    sha256sum -c MANIFEST_SHA256SUMS.txt          # final archive manifest (see final sync report for names)
    sha256sum -c KIT_PILOT.sha256                  # frozen pilot kit (16 files; pilot logs env)
    sha256sum -c KIT_FORMAL.sha256                # frozen formal kit (r18stats/r18figures differ by disclosed post-data fixes; see sync)
    python3 -c 'import hashlib,glob;...'           # or use MANIFEST.csv SHA list

Decode/audit raw R18RAW1 and independently replay live/Guard policies, busy fraction, pending, windows, readback/effective-proxy fields (requires Python with numpy/pandas; local venv used in round was /tmp/r18_venv with Python3.15 + numpy2.5.5 pandas3.1.2 matplotlib3.11.2; bundled Python3.12 with numpy/pandas also works for audit/stats, matplotlib needed only for figures):

    g++ -O3 -fPIC -shared analysis/r18decode.cpp -o /tmp/r18decode.so
    PY=/tmp/r18_venv/bin/python   # or any Python with numpy+pandas
    $PY analysis/r18_audit.py --node LEC-069 --track main --results results/LEC-069 --raw raw/LEC-069 --plan freeze/formal_plan.json --out audit/LEC-069 --lib /tmp/r18decode.so
    $PY analysis/r18_audit.py --node LEC-058 --track main --results results/LEC-058 --raw raw/LEC-058 --plan freeze/formal_plan.json --out audit/LEC-058 --lib /tmp/r18decode.so
For pilot (excluded from formal stats): same with --track pilot --out audit/<node>_pilot style using raw/LEC-069/pilot etc; see reports/pilot_preflight.md and audit/<node>/<node>_pilot_audit.json.

## 2. Recompute formal statistics, figures, exploration tables

Note: results/<host>/tracks/main/windows.csv is stored compressed as windows.csv.gz to keep every delivered file <=12 MiB. Before running audit or stats from the archive, decompress into the working checkout (for example: for h in LEC-069 LEC-058; do gzip -dk results/$h/tracks/main/windows.csv.gz; done). Other result CSVs are plain text. Raw R18RAW1 archives are stored intact (each max3.64 MB<12 MiB) under raw/<host>/{main,pilot,calib,explore}/ with raw_index files.

    $PY analysis/r18stats.py --root . --track main --nodes LEC-069,LEC-058
    # writes data/stats_summary.json, data/<host>/{arm_block_metrics,ratio_bootstrap,stage_p99_summary,stage_position_summary,switches,switch_summary,recovery_*,late_summary,cpu_summary,monitoring_timing_summary,data_quality.json,...}
    $PY analysis/r18figures.py --root . --out figures     # six SVG+PDF figures
    $PY explore/analyze_explore.py --root . --mode calib   # calibration table + calib_choice.json (uses results/<host>/tracks/calib)
    $PY explore/analyze_explore.py --root . --mode explore # exploratory descriptive tables (results/<host>/tracks/explore)
For exploring from scratch, calibration plan = freeze/calib_plan.json; exploration plan = freeze/explore_plan.json; runner:
    python3 explore/r18xrun.py --plan freeze/calib_plan.json --node LEC-069 --track calib --out results/LEC-069 --raw-dir raw/LEC-069 --work /tmp/r18_work --subtree /sys/fs/cgroup/r18_delegated
(Formal used harness/r18run.py and freeze/formal_plan.json with track main; pilot harness run with freeze/pilot_plan.json track pilot under pilot freeze.)

## 3. Raw volume split and checksums

raw/ is archived in volumes <=12 MiB (target 11 MiB) with raw/RAWVOLUMES.csv (original bytes/sha256, part names/sha256, reassembly_ok=true for every archive), raw/<host>/raw_index.csv per formal track, and pilot indexes under logs/ or raw/PILOT... The delivered archive contains the reassembly-verified R18RAW1 gzip files for each arm-run under raw/<host>/main/ (100 files/host) and pilot/calib/explore as applicable; split script used during packaging is analysis/split_raw.py (Round 16-compatible splitter; inspect final sync report for exact volume manifest). For a fresh volume split/reassembly check run the delivered split helper on raw/<host>/<track>/*.r18.gz; sha256sum -c MANIFEST_SHA256SUMS.txt verifies every delivered file.

## 4. Actual node deployment outline (only for authorized fresh rerun)

Node kit /root/r18 includes frozen harness/ + harness files clients.py,cgroups.py,protocol.py,online_meter.py,policy.py; runner requires fresh /sys/fs/cgroup/r18_delegated (cpu controller in subtree_control, empty), CPU1 pinning, private Unix-socket redis-server per arm-run on CPU0 inside study18_<track>/service under parent cpu.max 50000 100000. Command example:
    python3 -u harness/r18run.py --plan freeze/formal_plan.json --node LEC-069 --track main --out results/LEC-069 --raw-dir raw/LEC-069 --work /tmp/r18_work --subtree /sys/fs/cgroup/r18_delegated
No global scheduler/network/key/service config changes are part of any command. Cleanup after runs removes /tmp/r18_work and /sys/fs/cgroup/r18_delegated after verifying empty; host pre-existing Redis and services are untouched.