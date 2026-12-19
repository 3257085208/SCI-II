#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
./reproduce/build.sh
PY="${R19_PYTHON:-python3}"
"$PY" -c 'import numpy,pandas' 2>/dev/null || { echo "Need Python with numpy,pandas"; exit 2; }
(cd harness && "$PY" r19test.py)
echo "local synthetic smoke OK (real-node smoke is intentionally opt-in; use run_track.sh only on authorized idle host)"