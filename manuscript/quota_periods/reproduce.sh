#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
base=$PWD
(cd evidence && sha256sum --quiet -c RAW_SHA256SUMS.txt && cd tables && sha256sum --quiet -c ../TABLE_SHA256SUMS.txt)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp -r v04/. "$work/"
cd "$work"
export MPLCONFIGDIR="$work/cache"
sample="$base/evidence/raw/audit_sample.zip"
python window.py "$sample" > data/formal.csv
python trace.py "$sample"
for script in bounds sensitivity order figures; do python "$script.py"; done
python - "$base" <<'PY'
import sys,pathlib,pandas as pd
for file in pathlib.Path('data').glob('*.csv'):
 if file.name in ('cpu.csv','redis.csv'): continue
 pd.testing.assert_frame_equal(pd.read_csv(file),pd.read_csv(pathlib.Path(sys.argv[1])/'v04'/file),rtol=1e-9,atol=1e-9)
 print('PASS',file)
PY
for i in 1 2; do pdflatex -halt-on-error -interaction=nonstopmode paper.tex >/dev/null; done
if grep -E 'Overfull|LaTeX Warning' paper.log; then exit 1; fi
grep 'Output written' paper.log
