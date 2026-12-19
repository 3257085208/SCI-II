#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"
PY="${R19_PYTHON:-python3}"
"$PY" analysis/r19figures.py --root . --out figures
echo "make_figures done -> figures/Page001..Page010 .svg/.pdf"
