#!/bin/bash
# package.sh -- build the deliverable archive (run from the project root).
set -eu
cd "$(dirname "$0")/.."
find . -name __pycache__ -type d -prune -exec rm -rf {} + 2>/dev/null || true
rm -f ../cpu-quota-study-$(date +%Y%m%d).zip
OUT=../cpu-quota-study-$(date +%Y%m%d).zip
zip -r -q "$OUT" . \
  -x '*.DS_Store' -x 'tools/*' -x 'data/raw/pilot_p1/*' \
 
ls -lh "$OUT"
echo 'zip entries:'
unzip -l "$OUT" | tail -3
