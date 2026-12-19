#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"
NODE="${1:?node}"; TRACK="${2:?track}"; OUT="${3:-audit/${NODE}_${TRACK}_verify.json}"; PY="${R19_PYTHON:-python3}"; LIB="${R19_DECODE_LIB:-/tmp/r19decode.so}"
[ -f "$LIB" ] || ./reproduce/build.sh
"$PY" analysis/r19_verify.py --root "${R19_ROOT:-.}" --node "$NODE" --track "$TRACK" --out "$OUT" --lib "$LIB"