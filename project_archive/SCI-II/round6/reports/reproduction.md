# 复现说明（Round 6 + 5B 勘误）

## 目录

```
round6/
  preregistration.md / frozen_config.json / SHA256SUMS_PRE.txt
  plans/c1_plan.json          # C1-a 90 次 + C1-b 60 次（C1-b 未执行）
  scripts/runner6.py          # 实验执行器（1 s 快照记录 affinity/CPU/cgroup）
  scripts/trace_probe.py      # C2 只读 tracefs 探针（本内核不可用）
  analysis/analyze_c1.py      # C1 统计（区组 bootstrap + 单侧非劣效）
  analysis/draw_figures6.py   # Fig1/Fig2
  redis_kit/                  # C3 可运行套件（BLOCKED_NO_REDIS）
  cross_kernel_kit/           # C4 可运行套件（BLOCKED_NEEDS_CREDENTIALS）
  data/raw/c1/                # 90 个 C1-a run（+1 个 C1-b run）
  data/processed/             # c1_runs.csv, c1_by_case.csv, c1_paired.csv, c1_summary.json
  reports/01-08 + claim_evidence_matrix.csv
  figures/Fig1, Fig2 (SVG + PDF)

round5b_errata/
  reports/errata_round5b.md
  scripts/errata_stats.py, recalc_b1_b4_fixed.py, recalc_b5_fixed.py, redraw_figures.py
  data/b1_bins_cp95.csv, b4_*_fixed.csv, b5_t1_runs.csv, t0_60_phases.csv
  figures/Page001.svg, Page008.svg
  missing/ (cpu_load4.c, env_check.txt, b5_plan.json, raw_index.csv, SHA256SUMS_SELECTION.txt)
```

## 重放 C1

```bash
python3 scripts/runner6.py --plan plans/c1_plan.json --out data/raw/c1
python3 analysis/analyze_c1.py
python3 analysis/draw_figures6.py
```

## 重放勘误

```bash
python3 round5b_errata/scripts/errata_stats.py          # CP 区间对比
python3 round5b_errata/scripts/recalc_b1_b4_fixed.py    # B1/B4 修正表
python3 round5b_errata/scripts/recalc_b5_fixed.py       # 需在存放 b5 raw 的机器上运行
python3 round5b_errata/scripts/redraw_figures.py
```

## 校验

```bash
sha256sum -c SHA256SUMS_PRE.txt
sha256sum -c SHA256SUMS.txt
```
