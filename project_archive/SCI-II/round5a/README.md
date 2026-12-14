# Round 5A：理想双层预算模型 vs Linux CFS bandwidth control

结论：**D**（稳定偏差，原因未确认）；Qc>25 的组有候选机制（本地 runtime 携带），但在 A 组失效。

## 目录

| 路径 | 内容 |
|------|------|
| `preregistration.md` | 冻结的实验与分析计划 |
| `frozen_config.json` | 模型/脚本/控制器/ELF/plan 的 SHA256 |
| `SHA256SUMS_PRE.txt` | 冻结前本地文件的哈希 |
| `models/ideal_budget.py` | M0：理想双层周期预算（事件驱动、整数 ns） |
| `models/linux_budget.py` | M1/M2：本地 runtime + slice + 归还 |
| `models/model_tests.py` | 初始条件、收敛性、跨配额扫描 |
| `analysis/reanalyze_round4.py` | 第四轮 raw 独立重算（load.bin/statmon） |
| `analysis/compare_m0_round4.py` | M0 vs 第四轮 240 run |
| `analysis/compare_m1_m2.py` | M1/M2 vs 第四轮 |
| `analysis/phase_uncertainty.py` | 相位估计误差与 bootstrap |
| `analysis/reanalyze_round5a.py` | A5 raw 重算 |
| `analysis/compare_models.py` | M0/M2 vs A5 |
| `analysis/draw_figures.py` | 生成 Page001–005 SVG |
| `reports/01..09` | 审计、模型、推导、误差、源码、边界、负结果、总结、后续 |
| `figures/Page001..005.svg` | 五张图 |
| `data/historical/` | 第四轮复核 CSV、fair.c v6.18、A5 预测 |
| `data/processed/` | r5a_reanalysis.csv |
| `data/raw/r5a/` | 48 个 A5 run 的原始数据 |

## 复现

```bash
python3 models/model_tests.py          # M0 的收敛/扫描
python3 analysis/reanalyze_round4.py   # 需要 data/historical/raw4
python3 analysis/compare_m0_round4.py
python3 analysis/reanalyze_round5a.py  # 需要 data/raw/r5a
python3 analysis/compare_models.py
python3 analysis/draw_figures.py
```

## 关键限制

- 单机单内核（XanMod 6.18.37），未做跨内核验证；
- 无 cfs bandwidth tracepoint，相位是估计值（bootstrap SD ≈ 0.12 ms）；
- IEEE/ACM 论文只读了摘要（见查新报告）；
- A5 只有 48 个 run，边界附近的样本很少（26.5–29 ms 只有 6 个）。