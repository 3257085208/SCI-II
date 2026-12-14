# SCI-II Literature Review：分层 CPU 配额长停顿的前瞻性研究查新

本目录是对已完成四轮实验的研究进行的学术查新与创新性评估（截至 2026-12-13）。

## 文件

| 文件 | 内容 |
|------|------|
| 01_search_protocol.md | 检索协议、工具可用性、纳入/排除标准、偏差声明 |
| 02_search_log.csv | 逐条检索记录（来源、检索式、命中数、相关数） |
| 03_verified_references.csv | 30 条已核验文献（13 个字段，含全文取得状态与证据位置） |
| 04_related_work.md | 四类相关工作总结：Linux 实现、实时理论、云原生实践、本研究定位 |
| 05_closest_prior_work.md | 最接近的 10 项工作逐条分析（含威胁等级） |
| 06_novelty_matrix.csv | 31 行 × 10 维创新性矩阵（含本研究） |
| 07_kernel_history.md | 内核文档、提交、LKML 的社区认知证据 |
| 08_theoretical_analysis.md | RQ4：理论能否推出这些现象（含推导与差距） |
| 09_research_gap.md | RQ7：仍然开放的研究空间与优先级 |
| 10_reviewer_simulation.md | 五类审稿人的最严厉拒稿理由 |
| 11_final_recommendation.md | 结论 B + 七个问题的直接回答 |
| references.bib | BibTeX（仅含已核验条目） |

## 核心结论

**B. 已有相关理论，但 Linux 实现中的实证发现、诊断方法或干预方法仍具有研究价值。**

- 理论先验：周期资源模型/层级 CBS/相位分析已覆盖“相位影响时序”的一般结论；
- 实现层空白：父子补充相位的联合条件、配额放宽的非单调停顿、nr_periods 相位估计与前瞻预测；
- 最大风险：相对简单基线（预热父级主导 92%、预热长停顿 90%）的优势未达统计显著（p=0.065/0.23）。

## 使用限制

- 未使用 Google Scholar/Semantic Scholar（不可用）；IEEE/ACM 论文仅取得摘要或元数据，**未读全文**；
- “未检索到”不等于“不存在”；
- 所有判断均标注证据位置（摘要/全文/提交信息）。