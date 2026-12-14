# 13 复现说明（Reproduction）

## 13.1 环境

- VPS：2 vCPU KVM，Debian 12.14，内核 6.18.37-x64v3-xanmod1（PREEMPT_DYNAMIC）；
- cgroup v2（`cpu` controller 已启用）；`kernel.sched_cfs_bandwidth_slice_us = 5000`；
- Python 3（服务器专用解释器 `/root/cpu-quota-study/tools/python/bin/python3`，仅用标准库）。

## 13.2 目录

```
round5b/
  preregistration.md            # 冻结方案
  frozen_config.json            # 双侧哈希 + 冻结时间（v1/v2）
  plans/                        # B1 分层、B4 区组、B5 模板
  scripts/runner5b.py           # 实验执行器（分层/中止/affinity 记录）
  scripts/freeze5b.py           # 冻结哈希
  models/                       # M0/M1/M2（5A 冻结版本）
  analysis/                     # metrics5b, analyze_b1/b2/b4/b5, select_candidate, draw_figures
  data/raw/                     # b1, b4, b5（原始 load.bin/warm.bin/statmon.tsv/run.json）
  data/processed/               # 处理后 CSV / JSON
  reports/                      # 00–13
  figures/                      # Page001–008.svg（+ .pdf）
```

## 13.3 重放实验

```bash
# B1 分层（需要 root）
python3 scripts/runner5b.py --plan plans/b1_plan.json --out data/raw/b1 \
  --stratify plans/b1_stratify.json --max-candidates 400 --time-budget-s 1800

# B4 区组
python3 scripts/runner5b.py --plan plans/b4_plan.json --out data/raw/b4

# B5（先用 analyze_b4.py + select_candidate.py 生成 plans/b5_plan.json）
python3 scripts/runner5b.py --plan plans/b5_plan.json --out data/raw/b5
```

## 13.4 重放分析

```bash
python3 analysis/analyze_b1.py     # -> b1_bins.csv, b1_runs.csv, b1_summary.json
python3 analysis/analyze_b2.py     # -> b2_phase_drift.csv
python3 analysis/analyze_b4.py     # -> b4_by_case.csv, b4_paired.csv
python3 analysis/select_candidate.py -> selected_config.json, selection_evidence.csv
python3 analysis/analyze_b5.py     # -> b5_summary.json
python3 analysis/draw_figures.py   # -> figures/Page00*.svg
```

## 13.5 校验

```bash
sha256sum -c SHA256SUMS_PRE.txt      # 冻结文件
sha256sum -c SHA256SUMS.txt          # 交付包
```

## 13.6 已知不可复现项

- 随机相位：每次新建 cgroup 的相位由内核随机生成，不能复现同一相位序列；
- 服务器时钟偏移（-543 s）是环境属性；
- pilot 数据只用于程序验证，不参与统计。
