# 12 — 创新性更新检索与已有工作对照（Task G）

检索与核验边界：本轮内部 web_search 工具因服务余额 HTTP 402 不可用（仅记录，不改用非授权方式）；改用公开 OpenAlex REST API 直接检索，查询词覆盖 cfs bandwidth control、adaptive CPU quota、cgroup v2 period throttling、outstanding request feedback、burst-aware CPU。2026-12-19 抓取5组词、每组最多15条、2018年起，共51条记录，保存于 literature/openalex_*.json 与 literature/openalex_search_results.csv（含query、title、authors、year、venue、doi、openalex_id、cited_by_count）。同时沿用 novelty_audit/02_literature.csv 中此前已用 OpenAlex/Crossref 核验的34条文献及其 abstract/evidence 字段；未接触的全文不声称逐段精读，付费墙全文不由本轮阅读。未编造任何DOI、页码、作者或引文；无法确认的条目不做断言。以下 DOI 均来自上述已保存元数据。

## 1. 已核验关键相关工作的真实区别

- L01 Odin Ugedal, Rakesh Kumar. "Mitigating Unnecessary Throttling in Linux CFS Bandwidth Control." SBAC-PAD 2022. DOI 10.1109/sbac-pad55451.2022.00044（OpenAlex摘要）：研究Linux CFS带宽控制中的不必要限流及改进；与本项目都谈throttling/tail，但未发现其做两节点配对区组A/A、固定H5复本噪声分解或按请求负载形态切换cpu.max周期/配额的端到端对照。不能说我们首次发现限流伤尾延迟。
- L02 Hang Huang et al. "Adapt Burstable Containers to Variable CPU Resources." IEEE Transactions on Computers 2022. DOI 10.1109/tc.2022.3174480：burstable容器CPU资源弹性/管理，关注可突发容器和工作负载变化；与本项目“控制器用实时在途时间占比在H5/H100间快速回退并做非劣效fail判定”的机制和证据类型不同，但同属自适应CPU资源管理，不能将自适应配额概念本身列为创新。
- L03 Ali, Pinciroli, Yan, Smirni. "CEDULE: A Scheduling Framework for Burstable Performance in Cloud Computing." ICAC 2018. DOI 10.1109/icac.2018.00024：基于工作负载特征动态调节burst/节流额度；证明工作负载驱动CPU弹性管理非新意；区别在于其burst额度框架，不提供本研究的周期扫描+4阶段混合序列+阻塞响应Meter/切换时间线审计，也不研究H100->H5在Closed16下的残留/非劣效界。
- L04 Wang et al. "Autothrottle: A Practical Bi-Level Approach to Resource Management for SLO-Targeted Microservices." arXiv 2022. DOI 10.48550/arxiv.2212.12180：服务级SLO约束下双层资源管理；SLO反馈控制/尾延迟目标已有先例。本研究不是通用自动调参框架，只做可归因机制解耦与严格预先冻结的负/正结果。
- L05 Friedrich, Wingerath, Ritter. "Coordinated Omission in NoSQL Database Benchmarking." BTW Workshops 2017：指出按响应结束计时的coordinated omission会低估尾延迟，属于方法与测量偏差的既有认识；本研究的“客户端在途时间占比Meter”受此启发，但不把coordinated omission本身或闭环测量本身宣称新发现。
- L06 Arpaci-Dusseau. "Benchmarking Linux CGroup and Schedule Idle." arXiv 2026. DOI 10.48550/arxiv.2611.23655（预印本，未同行评审，仅摘要核验）：cgroup/SCHED_IDLE与高尾延迟来源基准；说明cgroup限流→尾延迟部分已有基准研究，增加我们把限流切换**时刻**（0/50/100/400ms固定时钟）与持续残留分离的增量，不能声称首次研究cgroup尾延迟。
- L07 Li et al. "SchedBlame..." arXiv 2026 DOI 10.48550/arxiv.2609.02052：容器CPU争用归因；机制/归因方向不同于本研究的配额切换时间线；无直接重叠。
- L08 Jeffery et al. "Reducing Tail Latencies Through Environment- and Neighbour-aware Thread Scheduling" arXiv 2024 DOI 10.48550/arxiv.2407.11582；L09 Kim et al. ICoIN 2021 DOI 10.1109/icoin50884.2021.9333977；L10 Volpert et al. ICPE 2024 DOI 10.1145/3629526.3645044：分别属于线程调度、Kubernetes资源管理、OCI隔离实测；均作为背景，不据其摘要断言具体未读细节。
- L11 Shin & Lee 2003 "Periodic resource model..." DOI 10.1109/real.2003.1253249：把周期作为资源模型参数早有理论研究；因此“调节周期”本身不是新概念，新意只能在具体请求级机制、边界条件与可复现负结果。
- 本轮OpenAlex新命中（2024–2026）多为云自动扩缩容/Kubernetes/负载均衡/单点工具（见 literature/openalex_search_results.csv），例如 Tail Latency Paradox（Zenodo 2026，10.5281/zenodo.21896254，预印本）、LA-IMR（arXiv 2025，10.48550/arxiv.2505.07417）等；未检索到与“在途请求时间占比+非对称快速回退+两节点配对A/A/B3固定切换时刻+严格预注册非劣效”完全相同的公开论文。检索覆盖有限、OpenAlex非穷尽、不能表述为“全球首次”。

## 2. 对八个问题的直接回答

1. **已有研究是否调整CPU配额周期且保持比例固定？** 有相关先例：本团队Round16–18及本项目的周期扫描以保持比例（相同名义CPU份额）检查周期效应；公开检索首轮未核到同款请求级受控周期扫描论文，但L01/L02/L03证明自适应/带宽控制并非空白。不能宣称首创周期独立变量。
2. **是否根据请求负载形态调整周期？** 未发现已核验论文与本文“到达稀疏度/闭环等待形态→周期/配额决策”完全一致；L03/L02按工作负载调burst/CPU额度，属于相近动机不同动作。
3. **是否存在基于在途请求时间占比的调度方法？** 已核验文献中未发现将“至少一个在途请求的时间占比(busy)”作为唯一反馈量直接控制cpu.max的论文；但队列占用的反馈控制/负载自适应资源管理属已知大类（L04等），本研究的busy_only不是普遍新控制范式。
4. **是否存在相同快速回退策略？** 未发现公开同款非对称快速回退+非劣效判据；L04/L03有反馈式切换但目标/状态机不同。这是窄工程组合差异，不能夸大。
5. **是否已有工作识别发送稀疏度与闭环等待混淆？** 未发现已核验工作明确以“发送稀疏开放突发 vs 等待回复闭环”解释H100/H5切换表观收益差异；Round18 r18check与本轮Task A/B/C是本文自身的新实验发现。L05的coordinated omission是相关测量偏差背景，不是同一因果识别。
6. **哪些属于已知机制？** 限流导致尾部延迟/节流波（L01,L02,L03,L06等）；自适应CPU/burst管理（L02,L03,L04）；SLO/反馈控制与周期性资源模型（L04,L11）；coordinated omission（L05）；容器/内核隔离测量方法（L10,L07等）。A/A噪声、功效、配对bootstrap本身是标准统计，不构成创新。
7. **哪些可能是新的实验发现？** 需等B1/B2/B3结果确定：如果B1显示同配置H5复本在20 blocks下不能可靠满足5%非劣效（或能否），这是**H5-A/H5-B自身噪声+20 block功效不足**的直接定量证据；如果B3显示单纯写cpu.max、立即切换、延迟50/100/400ms与持续残留的定量区别，则是关于切换时刻/测量偏差的新实验解耦（不是内核内部机制新发现）；如果Round19候选在历史/实机筛选中失败，则是明确负面证据。先不在B结果前写结论。
8. **哪些是独立工程贡献？** 实时客户端Meter+Guard影子、严格一次窗口消费/独立raw审计、按实际时刻的切换/读回/生效代理时间线、跨主机全流程冻结/随机表/可复现工具包、预注册统计与负面披露，属于可复现实验工程与测量方法组合，不是新的调度理论；论文应定位为实证测量/机制解耦/边界条件研究，而非宣称新调度算法。

## 3. 检索缺口与禁止性表述

- 未获得全文的条目仅依据OpenAlex元数据/已保存abstract；未核对页码/卷期/作者次序细节者不在正文当直接引语；预印本明确标注(year/venue/DOI为预印本)。
- 检索受限：内部web_search HTTP402；OpenAlex限流共享额度；未使用付费数据库/Scholar全文。后续应补读L01/L02/L03/L04/L10原文相关页并做系统综述。
- 禁止使用“全球首次”“首次发现”“无人研究”等绝对表述；正确限定：“在我们的检索范围内未发现相同组合；区别于已有工作之处是……；外部效度受两节点Redis-Lua工作负载限制”。
## 最终结果更新（2026-12-20；替代上文待定表述）
- B1实际结果：同配置H5-A/H5-B的20区组并未在两机都通过5%非劣效（LEC-069单侧95%上界1.0236通过，LEC-058 1.0517边缘失败），两机TOST 90%CI均未完全落在等效界内；A/A配对log SD为0.178/0.149，20块功效严重不足。故可以诚实声称的贡献是：**提供了相同配置复本在5%边界附近即会误判的直接定量证据，以及20块设计功效分析/所需样本量**；不能声称H5-A与H5-B有显著差异或证明二者等效。
- B3实际结果：固定H100完整Closed16 p99为H5的4.53倍(AMD clean)/2.69倍(Intel全量；clean子期4.36)，而预定H100→H5切换S1–S5完整56s p99与H5相近（0.88–0.95，CI多含1）；但raw早期切片显示0–400ms延迟切换瞬态（S3约5.4×、S4约2.0×S0，S2/S5约1.0×），且立即0ms切换0–50ms小窗有约4.5×过渡尖峰。这支持“切换时刻/早期瞬态可与完整56s效果分离”的窄实证贡献；不证明0/50ms更优、不证明内核内部恢复路径，也不声称首次研究throttling或自适应配额（L01–L06背景明确）。
- B2/D实际结果：Meter路径每run事件计时约1.18s、线程CPU约+8%，但M2 p99点估计不能唯一归因；Intel B2/B3遇到未定位的host性能漂移，完整保留并单独标注（不是监控/控制器差异）。D 8个候选无一通过预注册探索门槛（selected=null），Task E/F未执行，新控制器无一成功。因此本文的新颖性仅为**负面实证+预注册筛选/可复现数据**，不是新控制器成果，也不声称填补全部文献空白。
