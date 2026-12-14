# NORA-001 第一轮：理论可行性 + 最小模拟

> 预算 30 分钟。本轮完成：问题定义、可观测性分析（含反例）、文献核实（部分）、最小模拟首版。
> **未完成**：完整文献综述、算法收敛性证明、与 Kerveros 的对比（无法核实该工作）。

## 1. 数学问题定义

L1 在第 t 个 epoch 拥有真实容量 $C_t$（vCPU·秒/epoch），由 L0 决定，L1 **不可直接观测**。
候选 L2 集合 $S$，每个 VM $i$ 有潜在需求 $D_i$（随机、重尾、不可观测）。L1 分配配额 $q_i$。

L1 可观测：
- 每 VM 用量 $U_i = \min(D_i, q_i)\cdot(1+\varepsilon_i)$ —— **右删失（censoring）**
- steal 比例 $s_t$
- runqueue 长度 $R_t$
- 主动探测结果（可选的额外负载）

准入决策 $A\subseteq S$。风险
$$\mathcal{R}(A)=\Pr\Big[\sum_{i\in A} q_i > C_t\Big] \quad\text{或 SLO 违约概率}$$
目标：$\max |A|$ s.t. $\mathcal{R}(A)\le \alpha$。

## 2. 可观测性分析（可证明部分）

**命题 1（删失导致需求不可识别）.** 若 $U_i=\min(D_i,q_i)$，则 $U_i=q_i$ 对 $D_i$ 不提供任何上界。故 $\mathbb E[D]$ 在删失率为正的任何样本上不可识别；基于 $\mathbb E[U]$ 的准入规则**系统性低估需求**。这是偏置，不是方差，增加样本量不能消除。

**命题 2（容量-需求混淆）.** 观测映射 $(C,\{D_i\})\mapsto(\{U_i\},s)$ 不是单射。
**反例**：环境 1：$C=8$，所有 $D_i\approx2$，$q=2$，全部 $U_i=2$（删失）；
环境 2：$C=4$，所有 $D_i\ge2$，$q=2$，全部 $U_i=2$。
两者观测完全相同，但环境 1 可再准入 2 个 VM 而不超载，环境 2 一个都不能。**任何仅基于 $(U,s)$ 的确定性规则在此二例上必错其一。**

**命题 3（steal 增加一个方程）.** 记额定容量 $C_{\text{nom}}$，则 $s_t \approx 1-C_t/C_{\text{nom}}$，因此 $C_t$ 在已知 $C_{\text{nom}}$ 时可识别（达测量噪声）。这解释了为何"只用 usage"的方法必然偏乐观，而 usage+steal 可恢复容量。

**命题 4（探测的净收益条件）.** 长度 $\ell$、负载 $\lambda$ 的探测给出容量估计方差 $O(\sigma^2/\ell)$，代价为 $\lambda\ell$ 容量。
存在阈值 $\tau$：当删失率 $\rho_{\text{cens}}$ 造成的需求低估偏置超过探测代价时探测净收益为正。
**可检验不等式**：$\text{bias}(\rho_{\text{cens}}) > \lambda\ell/C_t$ 时才应探测。这是本课题最可能站得住的**可证伪预测**。

**命题 5（时间相关性）.** 若 $C_t$ 的自相关时间 $\tau_c$ 大于决策周期，积压 $B_t$ 满足
$B_{t+1}=\max(0,B_t+\sum_{i\in A}q_i-C_t)$，其尾概率随 $\tau_c$ 增大而变重；admission 的风险约束必须用 $\tau_c$ 加权的分位数，而不是 i.i.d. 分位数。

## 3. 最相关研究与局限（已核实）

| 工作 | 模型/输入 | 算法 | 局限（对本问题） |
|---|---|---|---|
| **Coach**: *Exploiting Temporal Patterns for All-Resource Oversubscription in Cloud Platforms* — Reidys, Zardoshti, Goiri, Irvene 等, ASPLOS 2025, DOI 10.1145/3669940.3707226 | 历史资源使用时间序列；假设需求可观测 | 利用跨资源时间模式做超售 | 假设用量≈需求，**未处理配额删失**；不建模 L0 窃取 |
| **VSched**: *Mixing Batch And Interactive Virtual Machines Using Periodic Real-time Scheduling* — Bin Lin, Peter A. Dinda, SC 2005, DOI 10.1109/sc.2005.80 | 周期性资源模型 | 周期调度保证交互 VM 时延 | 是**调度**而非准入；容量视为已知 |
| **Periodic Resource Model**: Shin & Lee, RTSS 2003, DOI 10.1109/real.2003.1253249 | 组件化实时保证 | 周期资源供给界 | 容量参数需**先验已知**，恰是本问题缺失的 |
| Network Calculus (Le Boudec & Thiran, LNCS 2050, DOI 10.1007/3-540-45318-0) | 到达/服务曲线 | 确定性上界 | 需要已知服务曲线；不含观测与估计 |

**未核实**：任务列出的 **Kerveros** 与 **vSched** 中的 "Kerveros"—— Crossref 无记录、USENIX OSDI 2021 页面无此条目、Semantic Scholar/DDG 被限流，**无法确认其存在与内容，故不列入对比，也不引用**。vSched 已按上方 VSched 核实为 SC 2005。

## 4. 候选创新机制（尚未证明具原创性）

**Censoring-Aware, Steal-Corrected Admission (CASCA)**：
1. 用 steal 反解 $C_t$（命题 3），得到容量估计；
2. 用删失率 $\rho_{\text{cens}}$ 对需求估计做下界修正（生存分析中的 Kaplan–Meier 式修正）；
3. **仅在**命题 4 的不等式成立时触发主动探测，否则不探测。
与 A–E 基准的差别在于：把"何时探测"变成由可测统计量决定的内生决策，而不是固定频率探测。

**诚实判断**：第 1、2 点单独看分别是 steal-aware 与 censoring-aware 的常规组合，很难说不被已有工作覆盖；**真正可能新的只有第 3 点的内生探测触发条件（命题 4 的不等式）**，它可被证伪，但目前只有推导、没有证明其优于固定探测。

## 5. 最小模拟（已运行，真实输出）

代码：`nora001/sim.py`（真实容量 AR(1)+偶发跌落；需求重尾；用量在配额处删失；阈值在 TRAIN 上校准，在独立 TEST 上评估；60+60 episode）。

```
target ALPHA=0.05, TRAIN_EPS=60, TEST_EPS=60, M=40 arrivals/episode

A fixed-ratio            thr=1.00  admitted= 3.00  realized_risk=0.000  util_vs_oracle= 75.5%
B mean-usage             thr=1.15  admitted= 2.37  realized_risk=0.017  util_vs_oracle= 59.6%
C p95-usage              thr=0.40  admitted= 5.00  realized_risk=1.000  util_vs_oracle=125.9%
D usage+steal            thr=1.00  admitted= 2.95  realized_risk=0.000  util_vs_oracle= 74.3%
F active-probe(eps=0.05) thr=1.05  admitted= 2.95  realized_risk=0.000  util_vs_oracle= 74.3%

E oracle (true capacity, no info loss): admitted= 3.97
```

**如何读这组数（不粉饰）**：
- 本版模拟**没有**区分出 D/F 相对 A 的优势（A 达 75.5%，D 74.3%）。即：**首版模拟未能证实候选机制有效**。
- 唯一清晰的信号是 **C（p95 分位数）在独立测试集上风险 100%**：训练阈值 0.40、测试却全面超售。说明在容量强时变 + 硬风险约束下，**分位数类启发式的校准极不稳定**，这正是命题 5 预警的情形。
- 相对 oracle 的 3.97，所有方法只用到 60–76%，说明**不确定性代价很大**，问题值得研究；但这不等于我们的方法有价值。

## 6. 结论：是否值得继续

**值得继续，但当前不具备已证实的原创性。**

- 可证明且有价值的产物是**命题 1–4**：删失导致需求不可识别、容量-需求混淆反例、steal 的可识别性贡献、探测净收益不等式。这些是可写进论文的 negative/identifiability 结果，且不依赖新算法。
- **算法层面尚无证据**：首版模拟没能让 CASCA 胜过基准，且其两个组件很可能已被 steal-aware / censoring-aware 文献覆盖（需补检索确认）。
- 下一轮应做的事（按优先级）：
  1. 补齐 Kerveros 等缺失文献（需可用的检索通道）；
  2. 把命题 4 的不等式做成可测量实验：扫描删失率，测"探测 vs 不探测"的净收益交叉点；
  3. 重写模拟使删失真正驱动决策偏差（首版 policy 未按 VM 级删失率行动，这是设计缺陷）。
