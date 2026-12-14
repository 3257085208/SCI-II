# NORA-002 第一轮：理论纠偏与可行性验证（30 分钟）

> 本轮不改写上一轮结论：命题 1–5 **一律降级为待检验假设**，其中已被本轮推翻或修正的部分在下方标注。

## 一、文献纠错（三篇均已核实原文）

| 文献 | 真实元数据 | 与本题关系 |
|---|---|---|
| **Kerveros: Efficient and Scalable Cloud Admission Control** | Sajal, Marshall, Li, Zhou, Pan, Mellou, Narayanan, Zhu, Dion, Moscibroda, Menache. **OSDI 2023**. PDF: `usenix.org/system/files/osdi23-sajal.pdf` | 云厂商侧准入控制；用 bookkeeping 快速估计**可用容量**；应对供给与需求双向动态；Azure 生产部署，>4 个 9 可用性。**视角是 provider 侧全量库存，不是 L2 内部的有限可观测** |
| **Optimizing Task Scheduling in Cloud VMs with Accurate vCPU Abstraction (vSched)** | Edward Guo, Weiwei Jia, Xiaoning Ding, Jianchen Shan. **EuroSys 2025**. DOI `10.1145/3689031.3696092` | **用一组轻量 microbenchmark（vProbers）在不改 hypervisor 的前提下主动探测 vCPU 真实容量/活动度/拓扑**，再据此改进调度 |
| **Coach: Exploiting Temporal Patterns for All-Resource Oversubscription** | Reidys, Zardoshti, Goiri, Irvene, Berger, Ma 等. **ASPLOS 2025**, arXiv:2501.11179, DOI `10.1145/3669940.3707226` | 利用 VM 资源使用的时间互补性做全资源超售；把分配切成 guaranteed + oversubscribed 两段并监控争用 |

**上一轮错误更正**：上一轮我把 vSched 误认作 SC 2005 的 "VSched: Mixing Batch And Interactive VMs"（那篇真实存在，DOI 10.1109/sc.2005.80，但**不是**任务所指）。任务指的是 EuroSys'25 的 vSched，二者同名不同物。Kerveros 上一轮判为"无法核实"是我检索通道失效所致，本轮已核实，是我的错。

## 二、核心问题已被现有工作解决——直接报告

本轮指定研究问题：*两个系统在低负载下被动观测完全相同、实际可用容量不同，能否用有限代价的主动探测可靠区分？*

**结论：能，且已有成熟做法。vSched (EuroSys'25) 正是用 vProbers 微基准从 VM 内部探测 vCPU 真实容量与活动度，无需修改 hypervisor。** 这构成对本题的直接解答，因此**该问题不构成原创空间**。

本轮仍做了最小数学验证以确认边界条件（见第四节），因为它给出了 vSched 类方法的适用边界。

## 三、修正后的数学模型

**符号**（严格区分四个量，上一轮混用为单一 $C$）：

- $A_t$：**已获得**的 CPU 执行时间（唯一直接可观测量）
- $P_t$：**潜在可用容量**（若需求增加，实际能拿到多少）
- $E_t$：**有效计算能力**（$E_t\le A_t$，折算 SMT/缓存争用后的有效算力）
- $F_t$：**未来可用容量**（预测量，含 L0 调度不确定性）

**修正 1：禁止 $C=C_{\rm nom}(1-s)$。**
steal 只在**有可运行需求时**才累积。空载 VM 的 $s=0$，但 $P_t$ 可以是 2 核也可以是 8 核。故该式仅在"全程 runqueue>0"时退化为等式，否则 $s$ 与 $P_t$ 无关。**上一轮命题 3 作为普遍结论不成立**，降级为条件性结论：若观测窗口内 runqueue 持续为正，则 $\hat P_t \approx C_{\rm nom}(1-s_t)$ 是 $P_t$ 的一个**上界估计**。

**修正 2：需求双侧删失。**
$$U_i=\min\big(D_i,\; q_i,\; \text{share}_i(P_t)\big)$$
配额删失与上游供给不足删失**同时**存在。上一轮只建模了配额一侧，是模型缺陷。

**修正 3：风险函数必须依赖需求。**
上一轮 $\mathcal R=\Pr[\sum q_i>C_t]$ 只由配额决定，与需求估计无关——这使"需求估计"在数学上不进入目标函数，是上一轮模拟失效的根因。改为 SLO 型：
$$\mathcal R(A)=\Pr\Big[\,\exists i\in A:\; A_i < (1-\delta)D_i\;\Big]$$
或等价地用排队时延 $\Pr[W_i>W_{\max}]$。**只有这种形式，需求估计才可能影响风险。**

**修正 4：主动探测的收益与成本（量纲统一，全部换算为 core·epoch）**
- 探测：负载 $\lambda$、时长 $\ell$，测得服务率 $\hat\mu$，$\mathrm{Var}(\hat\mu)=\sigma^2/\ell$
- 成本：$\lambda\ell$ core·epoch **+ 干扰外溢** $I(\lambda,\ell)$（对共置任务的时延损害，本身就是风险）
- 收益：避免一次错误准入所挽回的期望违约损失 $B\cdot\Delta\hat\pi$
- 净收益条件：$B\cdot\Delta\hat\pi > \lambda\ell + I(\lambda,\ell)$

**修正 5：不得把"时间相关⇒尾部更重"当定理。**
可证的只有：给定边际分布，正自相关会增大**积压过程** $B_{t+1}=\max(0,B_t+\sum q_i-P_t)$ 的方差（AR(1) 下可解析）。尾部**概率**的大小依赖具体分布族假设，不可无条件推广。

**修正 6：$E_t$ 与 $A_t$ 不可混用。**
频率缩放、SMT 兄弟线程争用、LLC 污染会使 $E_t<A_t$。上一轮所有"用量"都当成了算力，是错的。

**修正 7：$F_t$ 的预测误差必须显式进入准入决策**，否则把"当前容量"当"未来容量"会在容量跌落时系统性超售。

## 四、反例与最小验证（真实运行结果）

**反例（被动观测不可识别）**：两世界，每 VM 配额 $q=2$，需求各 2，共 2 台。
- 世界 A：$C=8$；世界 B：$C=4$
- 被动观测（用量/steal/runqueue）：A $=(2,2;\,0;\,0)$，B $=(2,2;\,0;\,0)$ → **完全相同**

脚本 `nora002_identify.py` 实测（噪声 $\sigma=0.08$，600 次试验）：

```
world A passive: {'usage': (2.0, 2.0), 'steal': 0.0, 'runqueue': 0.0}
world B passive: {'usage': (2.0, 2.0), 'steal': 0.0, 'runqueue': 0.0}
IDENTICAL PASSIVE OBSERVATIONS: True

lam  l    P(separate)   service_gap   probe_cost(core-epochs)
 2.0   1      0.540       0.00         0.250     -> gap=0: UNIDENTIFIABLE at any duration
 2.0  16      0.487       0.00         4.000
 4.0   1      0.512       0.00         0.500     -> gap=0: UNIDENTIFIABLE at any duration
 4.0  16      0.495       0.00         8.000
 5.0   1      1.000       1.00         0.625     -> analytic l95=0.05 epochs, cost=0.031
 6.0   1      1.000       2.00         0.750     -> analytic l95=0.01 epochs, cost=0.009
 8.0   1      1.000       4.00         1.000     -> analytic l95=0.00 epochs, cost=0.003
```

**三条可复现结论**：
1. **$\lambda \le \min(C_A,C_B)$ 时，服务率差为 0，探测再久也无法区分**（P≈0.5 与试验数无关）。这是**不可识别的边界条件**：探测强度必须越过弱系统的容量。
2. 一旦 $\lambda$ 越过该阈值，识别代价极小（$\ell_{95}\le0.05$ epoch，成本 $<0.04$ core·epoch）。
3. **循环依赖**：要选对 $\lambda$ 就必须先知道 $C_B$ —— 这正是必须**逐步加大负载直到服务率不再线性增长**（escalating probe）的原因。**而 vSched 的 vProbers 就是这么做的**，所以这一点同样没有原创性。

## 五、上一轮 sim.py 代码缺陷清单（审核结论）

上一轮"模拟未能区分方法"不是结论，是 bug。逐条：

1. **风险函数错误**：`if used_quota > C.mean()` —— 风险只由配额总和决定，需求估计根本不进入目标函数（违反本轮修正 3）。**这是致命缺陷。**
2. **oracle 定义错误**：`oracle_adm = mean(C)` 与 `admitted = used_quota/Q` 量纲不一致；且两处都用 `default_rng(4242)`，序列互相污染，并非同一场景对比。
3. **删失未进入决策**：`observe()` 产出删失值，但各 policy 只取 `mean(obs)`/`percentile(obs)`，**删失率从未被使用**；`cap_hat = mean(obs)*4` 是硬编码乘 4，等于把配额当容量。
4. **steal 未正确传播**：`P_D_steal` 签名与调用不符（残留 `rng_c/c` 参数），且用历史均值代替当前值。
5. **"主动探测"是假的**：`P_F_probe` 仅把估计乘 `(1-eps)`，**没有任何测量行为**。
6. **校准与评估分布不一致**：TRAIN 用 seed 777、TEST 用 4242，且 `run_policy` 内部重建 rng，所谓"独立测试集"其实是**不同分布**。
7. **C 的校准失败被当成结果**：thr=0.40 却 risk=1.0，说明风险对 thr 非单调、搜索逻辑有 bug。
8. **`admitted` 语义混乱**：是配额槽数不是 VM 数；M=40 次到达最多约 4 槽，util_vs_oracle 分子分母量纲不一致。
9. **时间相关性完全未进入风险计算**：C 是 AR(1)，但风险用 `C.mean()`，命题 5 无法被检验。

→ **上一轮所有数值结论（A 75.5%、C 125.9% 等）一律作废，不得引用。**

## 六、是否值得继续

**按当前方向：不值得继续。** 依据：

1. 本轮指定的核心问题（低负载下被动观测相同、容量不同的可区分性）**已被 vSched (EuroSys'25) 用微基准探测直接解决**，且它做的正是"escalating probe + 容量/活动度/拓扑恢复"。
2. 上一轮我以为是原创的"steal 反解容量"，在本轮修正 1 下已被证明**只在 runqueue 持续为正时成立**，是条件性结论而非新机制。
3. 上一轮我以为是原创的"探测收益不等式"，本质是 **Value of Information / Costly Information Acquisition** 的标准决策论结果，任务明确禁止把它当原创贡献。

**唯一可能残留的空间（未被本轮证实，仅作假设）**：
在 **L0 不可观测 + 配额删失 + 双向删失** 三者叠加时，vSched 的 vProbers 假设"探测期间容量稳定"，而 Kerveros 假设"provider 侧库存可见"。若 $P_t$ 在探测窗口内本身剧烈波动（L0 抢占），探测估计会有偏，此时**探测反而给出错误置信**。这是一个可检验的负向命题，但**尚未做任何实验**，不能算贡献。

**下一轮若要继续，唯一值得做的实验**：在容量快速时变（$\tau_c$ 接近探测时长）时，测 vProbers 式探测的估计偏差与误判率，与"不探测、只用保守下界"比较。若探测在强时变下确实劣于保守策略，这是一个有意义的负向结果。

## 附：本轮产出文件

- `nora001/NORA-002-第一轮.md`（本文件）
- `nora001/nora002_identify.py`（可复现的可识别性实验）
- `nora001/sim.py`（上一轮代码，**保留但已判定不可用**，缺陷见第五节）
