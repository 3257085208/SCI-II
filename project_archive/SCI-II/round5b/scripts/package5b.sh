#!/bin/bash
# package5b.sh -- build review.zip and raw part packages for round 5B.
set -e
cd "$(dirname "$0")/.."
DIST=../round5b_dist
mkdir -p "$DIST"
rm -f "$DIST"/*.zip
zip -q -r "$DIST/review.zip" README.md preregistration.md frozen_config.json frozen_config.v1.json SHA256SUMS_PRE.txt \
  plans models scripts analysis reports figures data/processed data/raw/index.csv data/raw/pilot data/raw/pilot2 \
  -x '*.DS_Store' -x 'data/raw/*/load.bin' -x 'data/raw/*/warm.bin'
zip -q -r "$DIST/raw_boundary_part01.zip" data/raw/b1 -x '*.DS_Store'
zip -q -r "$DIST/raw_intervention_part01.zip" data/raw/b4 -x '*.DS_Store'
zip -q -r "$DIST/raw_validation_part01.zip" data/raw/b5 -x '*.DS_Store'
shasum -a 256 "$DIST"/*.zip > "$DIST/SHA256SUMS.txt"
ls -lh "$DIST"
