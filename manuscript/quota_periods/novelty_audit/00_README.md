# 创新性审查（Novelty audit）— SCI-II quota period study

审查对象：`manuscript/quota_periods/v07/paper.pdf`（Draft v0.7，2026-12-14，60 个配对区组）。
审查日期：2026-12-14。目标期刊：Journal of Grid Computing（JoGC），兼顾 SCI 二区。

## 文件

| 文件 | 内容 |
|------|------|
| `01_search_log.md` | 检索式、来源、命中数、剔除记录、局限 |
| `02_literature.csv` | 34 条**已核验**文献（OpenAlex/Crossref/arXiv/GitHub） |
| `02_literature_raw.json` | 508 条宽口径原始记录（未筛选） |
| `03_competitor_matrix.md` | 竞争论文对照：10 篇精读 + 24 篇简表 |
| `04_novelty_review.md` | 四个候选创新点的逐条否证 |
| `05_mock_reviews.md` | 四位审稿人（JoGC 编辑/调度/云资源/测量）意见 |
| `06_recommendation.md` | 最终判断、标题建议、补实验优先级 |
| `references.bib` | 与 CSV 一一对应的 BibTeX（仅含可解析标识符的条目） |

## 核心结论

1. **值得继续，且已具备投稿骨架**：v0.7 的 60 个配对区组、统一窗口与批次进度指标已消除早期草稿的致命缺陷；
2. 新颖性成立的部分只有一条窄缝：**把 `cpu.max` 周期作为独立变量 + 到达形态作为边界条件 + 批次完成进度作为操作性指标**；
3. “限流伤害尾延迟”（CEDULE 2018、Autothrottle 2022、K8s #67577）与“协调性遗漏/延迟分解”（BTW 2017）**均已发表**，不能作为贡献，且 v0.7 尚未引用；
4. 当前**最严重的内部效度威胁**是相位混杂：突发周期 200 ms 是 50 ms 与 5 ms 的整数倍，缩短周期同时改变了相位关系；
5. 成本最低、判别力最强的补救是 **P1：140 ms 非整数倍突发周期对照（10 区组，约 2 小时）**。

## 方法与诚实性声明

- 所有文献条目均通过 OpenAlex 解析并以 DOI/URL 交叉核对；未解析成功的题目一律剔除（见 `01_search_log.md` 第 4 节）；
- 未使用 Google Scholar（无 API），Semantic Scholar 因限流未采用；未获取 ACM/IEEE 付费全文，证据等级逐条标注；
- 未虚构任何 DOI、页码、审稿人身份或实验结果；
- 模拟审稿为角色扮演，用于压力测试，不代表真实审稿意见。
