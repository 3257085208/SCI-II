#!/bin/bash
# Recompute all Round19 downstream statistics from archived results + raw decoder library.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"
PY="${R19_PYTHON:-python3}"; LIB="${R19_DECODE_LIB:-/tmp/r19decode.so}"; RESROOT="${R19_RESULTS_ROOT:-.}"
[ -f "$LIB" ] || ./reproduce/build.sh
for t in b1_aa b2_monitor b3_switch d_screen; do
  "$PY" analysis/r19_bstats.py --root "$RESROOT" --track "$t" --out processed > logs/bstats_$t.repro.log 2>&1
done
"$PY" analysis/r19_b1_extra.py --root . --out processed > logs/b1_extra.repro.log 2>&1
"$PY" analysis/r19_track_slices.py --root "${R19_RAW_ROOT:-$RESROOT}" --out processed --lib "$LIB" > logs/b3_slices.repro.log 2>&1
"$PY" analysis/r19_dscore.py --root "$RESROOT" --out processed > logs/dscore.repro.log 2>&1
if [ -d "${R19_ROUND18_DIR:-../round18}" ]; then
  "$PY" analysis/r19_round18_slices.py --r18 "${R19_ROUND18_DIR:-../round18}" --out processed > logs/r18_slices.repro.log 2>&1 || true
  "$PY" analysis/r19_power.py --root "${R19_ROUND18_DIR:-../round18}" --out processed > logs/r18_power.repro.log 2>&1 || true
fi
echo "compute_stats done -> processed/"
