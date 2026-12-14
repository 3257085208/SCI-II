# 03 竞争论文对照表

说明：`证据` 列表示审读深度——**全文**（可公开获取全文并已读）、**摘要**（仅摘要）、**题录**（仅元数据）、**议题**（GitHub issue 原文）。
威胁度：高 = 已发表相同结论；中 = 结论部分重叠或可推出；低 = 相关但结论不同；背景 = 方法/背景引用。

## 3.1 精读的 10 篇（按重合度排序）

### C1. L01 Mitigating Unnecessary Throttling in Linux CFS Bandwidth Control（2022, SBAC-PAD）
- 作者：Odin Ugedal, Rakesh Kumar；DOI `10.1109/sbac-pad55451.2022.00044`；证据：摘要
- 问题：CFS 带宽控制在保证公平时会**不必要地限流**进程，损害应用性能。
- 方法/发现：定位到 **runtime accounting**（运行时计量）机制是根因，并讨论公平资源分配的额外开销。
- 与本论文重合：都研究“限流为何发生、为何伤害性能”；都关注 Linux CFS 带宽控制实现细节。
- 本论文的独立贡献：该文**不把配额周期作为自变量**，也不比较微基准停顿与应用尾延迟；本文的“周期选择”与“负载形态”是其未覆盖的维度。
- 威胁度：**中**（机制层面接近，结论层面不重合）。

### C2. L03 CEDULE: A Scheduling Framework for Burstable Performance in Cloud Computing（2018, ICAC）
- 作者：Ahsan Zil E. Ali, Riccardo Pinciroli, Feng Yan, Evgenia Smirni；DOI `10.1109/icac.2018.00024`；证据：摘要
- 问题：burstable 实例如何用限流作为控制旋钮，按流量强度调整备用资源。
- 方法/发现：轻量 profiling + 分位数回归，**用限流预测尾延迟**并自适应调度。
- 重合：把“限流”与“尾延迟”直接联系；承认尾延迟随流量强度变化。
- 独立贡献：该文的控制变量是**备用容量/限流强度**，不是 `cpu.max` 的**周期**；也未做微基准与应用的双层对照。
- 威胁度：**中**（“限流→尾延迟”已被建立，削弱本文“发现限流影响尾延迟”的新颖性）。

### C3. L02 Adapt Burstable Containers to Variable CPU Resources（2022, IEEE TC）
- 作者：Hang Huang 等；DOI `10.1109/tc.2022.3174480`；证据：摘要
- 问题：burstable 容器在 CPU 配额变化时的线程并发度适配。
- 发现：并发度与配额约束的错配会导致次优性能。
- 重合：CPU 配额与突发负载的交互；指出“配额约束”下的性能问题。
- 独立贡献：不涉及周期长度，也不涉及请求到达模式。威胁度：**中低**。

### C4. L04 Autothrottle（2022, arXiv）
- 作者：Zibo Wang 等；DOI `10.48550/arxiv.2212.12180`；证据：摘要
- 问题：以 CPU 限流为手段满足微服务 SLO，双层（应用 SLO ↔ 服务资源）解耦。
- 重合：限流与 SLO/尾延迟的耦合；工程动机一致。
- 独立贡献：Autothrottle 的决策变量是目标 CPU 配额，不是**周期**；不讨论微基准可迁移性。威胁度：**中低**。

### C5. L29 Kubernetes issue #67577 “CFS quotas can lead to unnecessary throttling”（2018，146 条评论）
- 证据：**议题原文**（GitHub API 元数据 + 标题/状态）。
- 内容：社区长期报告 CFS 配额在 100 ms 周期下造成不必要的限流与延迟尖峰，讨论 period/burst 的取舍。
- 重合：**“周期与限流形态影响延迟”在工程界早有共识**；本文不能声称首次发现“周期重要”。
- 独立贡献：工程讨论没有受控实验、没有配对统计、没有微基准/应用双层对照。威胁度：**中**（削弱“首次观察”类表述）。

### C6. L05 Coordinated Omission in NoSQL Database Benchmarking（2017, BTW Workshops）
- 作者：Steffen Friedrich, Wolfram Wingerath, Norbert Ritter；证据：题录（无摘要可获取）
- 问题：基准测试中的 coordinated omission 会系统性低估尾延迟。
- 重合：本文对“串行客户端积压”和“dispatch vs response”的分解，与该文对基准方法的批评同源。
- 独立贡献：本文把该方法论用于**配额周期**比较，并给出同一 trial 的逐请求分解。威胁度：**方法层面：高**（分离客户端延迟不是新方法）；**应用层面：低**。

### C7. L06 Benchmarking Linux CGroup and Schedule Idle（2026, arXiv）
- 作者：Anna Arpaci-Dusseau；DOI `10.48550/arxiv.2611.23655`；证据：摘要
- 问题：cgroup 与 SCHED_IDLE 在 serverless 场景下的尾延迟来源。
- 重合：cgroup 限流与尾延迟；强调“核心尾延迟来源”。
- 独立贡献：不改变**周期**参数；不做到达模式对照。威胁度：**低**。

### C8. L08 Reducing Tail Latencies Through Environment- and Neighbour-aware Thread Management（2024, arXiv）
- 作者：Andrew Jeffery, Chris Jensen, Richard Mortier；DOI `10.48550/arxiv.2407.11582`；证据：摘要
- 问题：CPU overcommitment（含**误解 CPU quota 下的可用 CPU 数**）导致尾延迟；提出邻居感知线程管理。
- 重合：quota 与尾延迟；指出应用对可用 CPU 的误判。
- 独立贡献：不涉及周期；不涉及到达模式。威胁度：**低**。

### C9. L09 On the Resource Management of Kubernetes（2021, ICOIN）
- 作者：Eunsook Kim, Kyungwoon Lee, Chuck Yoo；DOI `10.1109/icoin50884.2021.9333977`；证据：摘要
- 问题：K8s 资源管理能否隔离性能；CPU 密集与网络密集容器共存时性能下降可达 50%。
- 重合：容器 CPU 限制下的性能干扰。
- 独立贡献：不涉及周期参数；不做微基准/应用对照。威胁度：**低（背景）**。

### C10. L10 An Empirical Analysis of Common OCI Runtimes' Performance Isolation Capabilities（2024, ICPE）
- 作者：Simon Volpert 等；DOI `10.1145/3629526.3645044`；证据：摘要
- 问题：OCI 运行时性能隔离能力的量化。
- 重合：容器隔离的测量方法学。
- 独立贡献：与配额周期无关。威胁度：**低（背景）**。

## 3.2 其余相关工作（简表）

| ID | 年份 | 工作 | 与本论文关系 | 威胁 |
|----|------|------|--------------|------|
| L07 | 2026 | SchedBlame（eBPF 归因 CPU 争用） | 提供机制观测手段，本文未使用 | 低 |
| L11 | 2003 | Periodic resource model（Shin & Lee） | 周期资源供给的理论框架，本文仅引用 | 背景 |
| L12 | 2013 | The Tail at Scale | 尾延迟背景 | 背景 |
| L13 | 2020 | Autopilot（Google） | 自动扩缩容，非周期 | 低 |
| L14 | 2016 | Borg, Omega, Kubernetes | 资源管理背景 | 背景 |
| L15 | 2015 | Heracles | 资源隔离/共置 | 背景 |
| L16 | 2019 | PARTIES | QoS 资源分区 | 背景 |
| L17 | 2019 | Shenango | 微秒级尾延迟调度 | 背景 |
| L18 | 2019 | Shinjuku | 抢占式调度降尾延迟 | 背景 |
| L19 | 2017 | ZygOS | 微秒级任务尾延迟 | 背景 |
| L20 | 2016 | The Linux Scheduler: a Decade of Wasted Cores | 调度器缺陷测量方法学 | 背景 |
| L21 | 2011 | Energy-Efficient Resource Management | 资源管理综述 | 背景 |
| L22 | 2019 | PINE（容器性能隔离） | 容器隔离 | 低 |
| L23 | 2021 | Survey on serverless computing | 背景 | 背景 |
| L24 | 2021 | What serverless computing is and should become | 背景 | 背景 |
| L25 | 2021 | Containerized HPC performance at petascale | 容器性能测量 | 低 |
| L26 | 2019 | Resource Management in Cloud Data Centers: A Survey | 背景 | 背景 |
| L27 | 2010 | Virtualization impact on EC2 network performance | 虚拟化测量方法学 | 低 |
| L30 | 2021 | K8s #104516（CFS burst） | 工程界已知“burst 可缓解限流” | 中低 |
| L31 | 2020 | K8s #97007（pod 级限流） | 限流作用域讨论 | 低 |
| L32 | 2020 | K8s #94362（限流导致秒级停顿） | 工程观察：限流可造成秒级延迟 | 中低 |
| L33 | 2020 | K8s #97445（特定内核/镜像上的限流） | 环境依赖性 | 低 |
| L34 | 2026 | cgroup v2 文档（cpu.max/cpu.stat） | 语义与计数器定义 | 背景 |
| L35 | 2026 | CFS Bandwidth Control 文档（层级注意事项） | 父子限流语义 | 背景 |

## 3.3 结论性判断

- **没有任何一篇**把 `cpu.max` 的**周期**作为独立自变量，在固定配额比例下测量应用尾延迟；
- **没有任何一篇**在相同平均到达率下比较**周期突发 vs 泊松**两种到达过程；
- “限流伤害尾延迟”（CEDULE、Autothrottle、K8s #67577）与“分离客户端延迟/协调性遗漏”（L05）都已被建立，本文不能声称首创；
- 因此本文可主张的新颖性只剩窄窄的一条：**周期作为调节参数 + 负载形态作为边界条件 + 微基准与应用的方向差异**。