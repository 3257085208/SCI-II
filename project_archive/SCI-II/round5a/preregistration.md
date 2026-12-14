# Round 5A 预注册（preregistration）

- 冻结时间：2026-12-13（A5 批次启动后、读取任何 A5 结果之前）
- 目的：检验“理想双层周期预算模型（M0）”与 Linux CFS bandwidth control 的停顿风险边界是否存在可重复偏差。

## 1. 背景与已知数据

- 第四轮 260 个 run 的原始数据已由 `analysis/reanalyze_round4.py` 独立复核；
- 复核发现：M0 在 B 组（51%）有 8 个漏报，相位 25.91–27.95 ms，全部为 50 ms 级停顿；
- 相位估计的 bootstrap SD 约 0.12 ms，远小于 2.5–3 ms 的偏差；
- 因此 H0（“M0 已完全解释”）在第四轮数据上被否定，需要新数据独立检验边界位置。

## 2. A5 实验设计（冻结）

- 环境：现有 KVM VPS（Debian 12，6.18.37-x64v3-xanmod1，2 vCPU，cgroup v2，固定 CPU 1）。
- 父级：`50000 100000`；子级：B=`25500 50000`（32 次）、A=`25000 50000`（16 次）。
- 每个 run：新建父子 cgroup，预热 3 s，测量 10 s，单线程 CPU-bound，`cpu_load4.elf`。
- 采样：statmon 1 ms；负载采样 65536 次迭代/样本。
- 相位：自然随机（不筛选）；记录所有候选与结果。
- 上限：48 个 run（不超过 120 的预授权上限）。

## 3. 分析计划（冻结）

1. 用 `analysis/reanalyze_round5a.py` 从 raw 重算 rate35、max stall、相位（与第四轮同一实现）。
2. 对每个 run 计算 M0 预测（`models/ideal_budget.py`）、M1/M2 预测（`models/linux_budget.py`）。
3. 主指标：M0 预测误差 = predicted_rate35 − observed_rate35；分类一致性（HIGH/LOW）。
4. 次指标：分相位的最大停顿、风险窗口上下界、A 与 B 的差异。
5. 统计：描述性统计 + 精确二项置信区间；不做事后阈值搜索。
6. **不合并** A5 数据与第四轮数据做“总体发生率”估计；A5 只用于检验边界位置。

## 4. 判定规则（预先声明）

- 若 B 组在 25.5 < φ ≤ 28.5 的 run 中 ≥ 80% 为 HIGH，则“M0 上界过低”得到独立支持；
- 若 A 组在 9 < φ ≤ 29 的 run 中 ≥ 80% 为 LOW，则“A 组不被 M1/M2 解释”得到支持；
- 若两者都成立，结论为 D（稳定偏差、机制未确认）；
- 若 B 组在该区间多为 LOW，则第四轮的 8 个漏报可能是偶然，结论回到 A/B。

## 5. 反作弊声明

- 不删除任何 run；不因结果不理想而增加 run 数超过 48；
- 不对相位做筛选；不调整 HIGH 阈值（6/s）或停顿阈值（35 ms）；
- 所有脚本与冻结哈希见 `frozen_config.json` 与 `SHA256SUMS_PRE.txt`。