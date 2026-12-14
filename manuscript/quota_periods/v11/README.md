# SCI-II v1.1

英文主文 16 页（含 Round 10），补充材料 6 页。本版在 v1.0 基础上加入 Round 10 的三项结果：层级对照（H/E/S）、负载范围（burst/closed/GET/Nginx）与五档周期选型筛选。

## 本版新增（Round 10）

| 量 | 估计 | 95% 探索区间 |
|----|------|--------------|
| H5/H50（burst） | 1.691 | 1.535–1.889 |
| E5/E50（等比分层级） | 1.877 | 1.673–2.169 |
| S5/S50（单层） | 1.977 | 1.796–2.184 |
| 父级交互 E/S | 0.950 | 0.827–1.096 |
| 余量交互 H/E | 0.901 | 0.750–1.075 |
| closed（H5/H50） | 0.269 | 0.244–0.295 |
| GET | 1.006 | 0.991–1.021 |
| Nginx | 0.967 | 0.745–1.232 |
| 留出：按模式选择/固定 | 0.597 | 0.569–0.623 |
| 留出：burst | 0.356 | 0.323–0.388 |
| 留出：closed | 1.000 | — |
| 选型 | burst→H100，closed→H5；固定→H5 | advance = true |

选型通过预注册门槛（两模式不同、合并比 ≤0.95 且上端 <1、各模式 ≤1.05、吞吐下界 ≥0.98），但**不是在线控制器验证**：标签已知、无切换成本、留出仅 5 个双区组。

## 复现

    python r10.py                 # 从 round10 结果包重生成 data/r10_*.csv
    pdflatex paper.tex && pdflatex paper.tex
    pdflatex supplement.tex && pdflatex supplement.tex

主文编译两遍；图表编号 Page001 起，Round 10 图为 Page008。原始数据见 `../round10/results/LEC-069/`（SHA256SUMS.txt）。

## 与 v1.0 的差异

- 摘要增加 Round 10 的三段结论；
- 新增第 7 节 *Quota hierarchy, workload scope and period selection*；
- 新增图 6（Page008）；
- 结论与局限补充“父级不是必要条件”“GET/Nginx 在给定到达率下无效应”“选型不是控制器验证”。
