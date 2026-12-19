#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
mkdir -p dist
g++ -O3 -fPIC -shared analysis/r19decode.cpp -o "${R19_DECODE_LIB:-/tmp/r19decode.so}"
python3 -m py_compile harness/r19core.py harness/r19run.py harness/policy.py harness/r19test.py analysis/r19_verify.py analysis/r19_bstats.py analysis/r19_power.py analysis/r19_round18_slices.py analysis/r19_strata.py
echo "build OK: /tmp/r19decode.so (or R19_DECODE_LIB)"
