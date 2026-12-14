# 14 复现说明

## 目录

```
round7/            # 主实验
  preregistration.md, frozen_config.json, SHA256SUMS_PRE.txt
  plans/           # d1/d2/d3_k1-k3/d4
  scripts/         # runner7, r7_redis, r7_driver, bench_burst, bench_closed
  analysis/        # analyze_d1/d2/runs/phase/d4, d5_predict, phase_cm, build_aggregates
  data/            # all_runs.csv, all_blocks.csv, d*.csv, processed/, raw/
  reports/00–17
round7plus_extension/  # 扩展（独立冻结）
  preregistration_extension.md, frozen_extension.json, SHA256SUMS_EXTENSION_PRE.txt
  plans/           # e1/e2/e3b/e4/e5
  reports/, data/
```

## 重放

```bash
# Redis（LEC-069）
python3 scripts/r7_driver.py plans/d1_plan.json data/raw/d1
python3 scripts/analyze_d1.py data/raw/d1 data/d1_runs.csv
# 微基准（任意节点）
python3 scripts/runner7.py --plan plans/d3_k1.json --out data/raw/d3k1
python3 analysis/analyze_runs.py data/raw/d3k1 data/d3k1.csv
# 汇总
python3 scripts/build_aggregates.py
```

## 校验

```bash
sha256sum -c SHA256SUMS_PRE.txt
sha256sum -c SHA256SUMS_EXTENSION_PRE.txt
shasum -a 256 -c SHA256SUMS.txt
```

## 数据完整性

- 720 行逐 run 指标（`data/all_runs.csv`）；
- 历史 518 个 run 的 manifest（`data/historical_manifest.csv`）；
- 排除与偏离记录（`exclusions.csv`、`protocol_deviations.csv`）。
