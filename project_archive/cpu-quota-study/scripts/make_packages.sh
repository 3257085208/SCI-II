#!/bin/bash
# make_packages.sh -- build dist/review.zip and the split raw_data archives.
# Does not touch or re-run any experiment data; read-only on data/raw.
set -eu
cd "$(dirname "$0")/.."
ROOT=$(pwd)
DIST="$(dirname "$ROOT")/dist"
mkdir -p "$DIST"
rm -rf "$DIST/review_stage"
rm -f "$DIST"/review.zip "$DIST"/raw_*.zip "$DIST"/SHA256SUMS.txt

# ---------- manifest of every raw file (path, size, sha256)
mkdir -p "$DIST/review_stage/data"
{
  echo "path,bytes,sha256"
  find data/raw -type f | sort | while read -r f; do
    printf '%s,%s,%s\n' "$f" "$(stat -f%z "$f")" "$(shasum -a 256 "$f" | cut -d' ' -f1)"
  done
} > data/MANIFEST.csv
echo "manifest rows: $(($(wc -l < data/MANIFEST.csv) - 1))"

# ---------- review package (no raw sample payloads)
S="$DIST/review_stage"
mkdir -p "$S/data/processed"
cp README.md "$S/"
for d in reports environment src scripts configs analysis figures logs; do
  cp -R "$d" "$S/"
done
cp data/processed/*.csv data/processed/*.json "$S/data/processed/"
cp data/MANIFEST.csv "$S/data/"
find "$S" -name __pycache__ -type d -prune -exec rm -rf {} + 2>/dev/null || true
find "$S" -name '.DS_Store' -delete 2>/dev/null || true

cat > "$S/PACKAGE_NOTES.md" <<'NOTE'
# 交付包说明

本目录（review.zip）包含：

- `README.md`：项目说明与复现步骤
- `reports/`：中文研究报告 `research_report_zh.md`（570 行）与统计汇总 `statistical_results.md`
- `environment/`：第一阶段环境检查（原始输出 + 中文报告）
- `src/`：C 工作负载源码与静态二进制
- `scripts/`：控制器、批次脚本、环境检查、ftrace 交叉验证、打包脚本
- `configs/`：各阶段实验计划（JSON，含随机种子）
- `analysis/`：数据加载、指标、统计、理论模型、图表生成（纯标准库）
- `figures/`：11 张 SVG 图（Page001–Page011）
- `logs/`：各批次控制器日志
- `data/processed/`：每轮指标 CSV、每秒序列 CSV、模型结果与统计汇总 JSON
- `data/MANIFEST.csv`：全部原始文件的路径、大小与 SHA-256（原始采样数据本身在 raw_data 分包中）

原始采样数据按 ≤28 MB 拆分为多个 `raw_*.zip`，解压到项目根目录即可还原 `data/raw/` 结构；
可用 `MANIFEST.csv` 校验每个文件。

## 原始数据分包

| 压缩包 | 内容 |
|---|---|
| raw_base_b1_part1/2/3.zip | 基础对照 45 轮（r0000–r0044） |
| raw_phase4_h1.zip | 历史状态 23 轮 |
| raw_phase5_c1_part1/2.zip | 周期组合 63 轮 |
| raw_phase6_probe.zip | 相位探针 20 轮 |
| raw_phase6_verify_part1/2.zip | 复核 80 轮 |
| raw_pilot.zip | 早期 pilot 批次（未进入正式分析） |
| raw_ftrace.zip | sched_switch 交叉验证原始 trace |
NOTE

( cd "$S" && zip -r -q "$DIST/review.zip" . -x '*.DS_Store' )
echo "review.zip: $(du -h "$DIST/review.zip" | cut -f1)"

# ---------- raw data split
zip_group() {
  local name="$1"; shift
  ( cd "$ROOT" && zip -r -q "$DIST/$name" "$@" )
  local sz=$(stat -f%z "$DIST/$name")
  echo "$name  $((sz/1024/1024)) MiB  $*"
}

B=data/raw/base_b1
zip_group raw_base_b1_part1.zip "$B/plan_executed.json" "$B/summary.json" "$B/controller.log" \
  "$B"/r000[0-9] "$B"/r001[0-4]
zip_group raw_base_b1_part2.zip "$B"/r001[5-9] "$B"/r002[0-9]
zip_group raw_base_b1_part3.zip "$B"/r003[0-9] "$B"/r004[0-4]

zip_group raw_phase4_h1.zip data/raw/phase4_h1

P=data/raw/phase5_c1
zip_group raw_phase5_c1_part1.zip "$P/plan_executed.json" "$P/summary.json" "$P/controller.log" "$P"/r00[0-2][0-9] "$P"/r003[0-1]
zip_group raw_phase5_c1_part2.zip "$P"/r003[2-9] "$P"/r00[4-6][0-9]

zip_group raw_phase6_probe.zip data/raw/phase6_probe

V=data/raw/phase6_verify
zip_group raw_phase6_verify_part1.zip "$V/plan_executed.json" "$V/summary.json" "$V/controller.log" "$V"/r00[0-3][0-9]
zip_group raw_phase6_verify_part2.zip "$V"/r00[4-7][0-9]

zip_group raw_pilot.zip data/raw/pilot_p2 data/raw/pilot_p3
zip_group raw_ftrace.zip data/raw/ftrace

( cd "$DIST" && shasum -a 256 review.zip raw_*.zip > SHA256SUMS.txt )
ls -lh "$DIST"
