# 10 — Reproduction instructions

All commands below were used for Round 16 (archive under manuscript/quota_periods/round16/). Analysis requires Python with NumPy and pandas (bundled runtime: numpy 2.3.5 / pandas 3.0.1); the runner and figure/archive helpers use only the Python standard library on the guests (Python 3.13.5).

## 1. Local unit tests (no services)

    cd manuscript/quota_periods/round16
    python3 -B harness/test_r16.py        # 7 test groups, ALL 7 TESTS PASSED
    python3 -B harness/make_plan.py       # regenerates freeze/plan.json + freeze/plan.csv from ../round16_design CSVs; output identical to frozen files
    sha256sum -c KIT.sha256               # 13/13 OK at freeze

## 2. Node execution (per alias; LEC-069 and LEC-058 in parallel)

Kit at /root/r16/{harness,analysis,freeze,PROTOCOL.md,README.md,KIT.sha256,freeze.json}; unchanged Round 14 kit at /root/r14. Delegate only:

    mkdir -p /sys/fs/cgroup/r16_delegated && echo +cpu > /sys/fs/cgroup/r16_delegated/cgroup.subtree_control
    cd /root/r16
    for T in transition control200 overhead; do
      python3 -B harness/r16run.py --plan /root/r16/freeze/plan.json --node LEC-069 --track "$T" \
        --out /root/r16/results/LEC-069 --raw-dir /root/r16/raw/LEC-069 \
        --work /tmp/r16_work --r14 /root/r14 --subtree /sys/fs/cgroup/r16_delegated >> /root/r16/logs/formal.log 2>&1 || break
    done

The runner executes items sorted by (block, order), starts a fresh Redis/cgroup/connections per arm-run, writes raw R16RAW1 files after each arm-run with SHA-256 in raw_index.csv, appends runs.csv/stages.csv/windows.csv, and aborts the track on any runtime/monitoring error (failure row kept in failures.csv).

## 3. Pull results and raw archives

    mkdir -p local/results/LEC-069 local/raw/LEC-069 ...
    # for each node alias:
    ssh <alias> 'cd /root/r16 && tar -cf - results/<alias> raw/<alias>' | tar -C local -xf -
    # verify per-run SHA256 recorded in raw_index.csv against raw files:
    #   sha256(raw/<alias>/<track>/b<block>_<arm>.r16.gz) == raw_index.csv sha256

## 4. Split raw volumes for GitHub (<= 12 MiB per file) and verify reassembly

    python3 analysis/split_raw.py --src local/raw --out repo/raw --max-bytes 11534336
    # writes raw/<alias>/<track>/volumes/b<block>_<arm>.r16.gz.partNNN and raw/RAWVOLUMES.csv (original & part sha256, reassembly_ok=true)
    # Reassembly check for one archive:
    #   cat raw/LEC-069/transition/volumes/b00_H100.r16.gz.part* > /tmp/b00_H100.r16.gz
    #   sha256sum /tmp/b00_H100.r16.gz   # equals original_sha256 in RAWVOLUMES.csv

## 5. Statistics

    PY=/path/to/python-with-numpy-pandas
    $PY -B analysis/r16stats.py --node LEC-069 --results local/results/LEC-069 --raw local/raw/LEC-069 --out data/LEC-069
    $PY -B analysis/r16stats.py --node LEC-058 --results local/results/LEC-058 --raw local/raw/LEC-058 --out data/LEC-058
Outputs per host: paired_transition.csv, block_effects_transition.csv, throughput_transition.csv, stage_throughput.csv, switches.csv, switch_summary.csv, first_second_cost.csv, control200_context.csv, control200_ratios.csv, control200_decision_blocks.csv, control200_decisions.csv, overhead_runs.csv, overhead_timings.csv, overhead_increments.csv, overhead_arm_means.csv, summary.json. The primary two-host Holm table is produced by analysis/combine_primary.py or directly in reports (two p-values from paired_transition.csv, Holm m=2).

## 6. Independent audit (rebuilds from raw request records; does not import r16stats)

    $PY -B analysis/r16audit.py --node LEC-069 --results local/results/LEC-069 --raw local/raw/LEC-069 \
        --data data/LEC-069 --plan freeze/plan.json --out audit/LEC-069 --r14 /path/to/round14
    $PY -B analysis/r16audit.py --node LEC-058 ... --out audit/LEC-058 ...
The audit reads every R16RAW1 archive (all 128 formal arm-runs per host), verifies SHA/header/plan counts/reconstructed burst schedules, rebuilds stage quantiles and window counts/q99 from raw records, replays controllers from logged window inputs and raw-derived observations, and recomputes the primary block ratios and geometric mean from raw stages. Summary is in audit_report.json.

## 7. Figures

    python3 analysis/r16figures.py --data data --results local/results --out figures
Writes editable-text SVG + vector PDF pairs R16_Fig1..R16_Fig6.

## 8. Raw archive format (R16RAW1)

gzip stream containing: magic "R16RAW1\n"; one ASCII JSON header line (node alias, track, block, order, arm, shadow, counting, offset_ms, seed, stage list with label/kind/dur_s/planned_n); then for each stage in order: varint n; n records sorted by (sched_us, conn, sent_us, done_us) as: u8 conn, varint sched_delta (first record absolute sched_us, then difference from previous sched), varint disp_us = sent_us - sched_us, varint resp_us = done_us - sent_us. All times are integer microseconds relative to the run monotonic ref_ns (floor(ns/1000)). For burst stages sched is the planned arrival; for Closed16 sched = sent. Decoder reference: analysis/rawfmt.py.
