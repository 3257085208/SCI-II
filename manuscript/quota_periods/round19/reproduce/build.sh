#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
mkdir -p dist
g++ -O3 -fPIC -shared analysis/r19decode.cpp -o "${R19_DECODE_LIB:-/tmp/r19decode.so}"
"${R19_PYTHON:-python3}" -m py_compile harness/r19core.py harness/r19run.py harness/policy.py harness/r19test.py controllers/fast_harness/r19dcore.py controllers/fast_harness/r19drun.py controllers/fast_harness/policy.py controllers/fast_harness/mechanism_runner.py controllers/probe_cgroup.py analysis/r19_verify.py analysis/r19_bstats.py analysis/r19_power.py analysis/r19_round18_slices.py analysis/r19_strata.py analysis/r19_b1_extra.py analysis/r19_track_slices.py analysis/r19_dscore.py analysis/r19_replay_sim.py analysis/r19figures.py
echo "build OK: /tmp/r19decode.so (or R19_DECODE_LIB)"
