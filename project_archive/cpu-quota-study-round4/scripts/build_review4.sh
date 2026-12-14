#!/bin/bash
# build_review4.sh -- assemble review.zip for round 4 (run after data collection).
set -e
cd "$(dirname "$0")/.."
ROOT=$(pwd)
DIST=/Users/marknkx/Desktop/论文/dist-round4
mkdir -p "$DIST"
S=$DIST/review_stage
rm -rf "$S"; mkdir -p "$S/data/processed" "$S/predictions"
cp README.md preregistration.md frozen_config.json SHA256SUMS_PRE.txt "$S"/
for d in environment src scripts configs analysis figures reports logs; do [ -d "$d" ] && cp -R "$d" "$S"/; done
cp predictions/*.jsonl "$S/predictions"/ 2>/dev/null || true
cp data/processed/*.csv data/processed/*.json "$S/data/processed"/ 2>/dev/null || true
cp data/MANIFEST.csv "$S/data"/ 2>/dev/null || true
cat > "$S/PACKAGE_NOTES.md" <<'NOTE'
# Round-4 review package

- preregistration.md / frozen_config.json / SHA256SUMS_PRE.txt: 预注册与冻结
- reports/final_report.md: 中文报告
- figures/Page001.svg … Page010.svg: 英文矢量图
- predictions/predictions.jsonl: 前瞻性预测（实验期间写入，未修改）
- predictions/pilot_predictions.jsonl / invalid_p1_predictions.jsonl: 预实验与作废批次（排除）
- data/processed/: runs4.csv（逐轮）、metrics4.json（冻结评估）、metrics_extra.json（补充统计）、stability.csv
- data/MANIFEST.csv: 原始文件路径/大小/SHA-256
NOTE
find "$S" -name __pycache__ -type d -prune -exec rm -rf {} + 2>/dev/null || true
find "$S" -name '.DS_Store' -delete 2>/dev/null || true
rm -f "$DIST/review.zip"
( cd "$S" && zip -r -q "$DIST/review.zip" . -x '*.DS_Store' )
rm -rf "$S"
cd "$DIST" && shasum -a 256 *.zip > SHA256SUMS.txt
ls -lh review.zip
unzip -t review.zip | tail -1
