#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
root=${1:-../round16}
sha256sum -c PLAN.sha256
g++ -O3 -fPIC -shared decode.cpp -o decode.so
python test_features.py
python counterexamples.py
python test_stream.py "$root"
python reconstruct.py "$root"
python evaluate.py
python findings.py
