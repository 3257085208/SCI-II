# 01 检索协议（Search Protocol）

- 项目：分层 Linux CPU 带宽控制中的父子补充相位与长停顿（第四轮完成后）
- 日期：2026-12-13
- 执行者：科研助理（本文档由检索过程直接生成，未使用任何未核验的二手参考文献）

## 1. 工具与可用性

| 来源 | 状态 | 说明 |
|------|------|------|
| Crossref REST API | 可用 | 主要元数据来源（标题、作者、年份、期刊、DOI） |
| OpenAlex API | 部分可用（有 429 限流） | 用于按 DOI 取摘要（abstract_inverted_index） |
| Semantic Scholar API | 不可用（429） | 未能使用 |
| Google Scholar / IEEE Xplore / ACM DL / SpringerLink / ScienceDirect | 未直接抓取 | 受登录/反爬限制；改由 Crossref/OpenAlex 元数据 + DOI 链接替代 |
| DBLP API | 返回 202 + HTML 挑战页 | 未能使用 |
| lore.kernel.org | 可用 | LKML 检索与邮件全文 |
| GitHub API（torvalds/linux） | 可用 | 提交检索与提交信息 |
| docs.kernel.org / kubernetes.io | 可用 | 官方文档全文 |

**重要限制**：本轮环境中 `web_search` 工具因后端余额不足不可用（HTTP 402），
因此没有使用通用网页搜索；所有文献均通过上述结构化 API 与官方站点获得，
并且**只报告实际取得的内容**（元数据 / 摘要 / 全文分别标注）。

## 2. 检索式

按主题分为四组（完整记录见 `02_search_log.csv`）：

1. **Linux 实现与限流**：Linux CFS bandwidth control；cgroup CPU quota throttling；
   CFS bandwidth replenishment timer；CPU quota tail latency；container CPU limit performance。
2. **层次化实时理论**：hierarchical scheduling periodic server resource model；supply bound function；
   compositional real-time scheduling resource partition；phase offsets hierarchical scheduling；
   periodic resource model compositional guarantees；quantum-aware hierarchical scheduling。
3. **云原生实践**：Kubernetes CPU throttling；CPU limit Kubernetes latency benchmark；
   container CPU quota performance isolation。
4. **内核历史**：lore.kernel.org 检索 `cfs_bandwidth`、`cpu.max throttle latency`；
   GitHub commit 检索 `cfs_bandwidth`、`bandwidth throttle refill`；
   kernel docs `sched-bwc`、`cgroup-v2`；Kubernetes 资源管理文档。

## 3. 纳入 / 排除标准

**纳入**：
- 直接研究 Linux cgroup/CFS 带宽控制、容器 CPU 配额或限流的论文/文档/补丁；
- 层次化实时调度、周期资源模型、带宽服务器、相位/偏移分析的理论文献；
- 能核验 DOI 或官方 URL 的条目。

**排除**：
- 仅标题含 "throttling" 但主题为热节流、网络节流、Tor 节流等无关工作；
- 无法核验 DOI/URL 的条目；
- 预印本与其正式版本重复时只保留正式版（本轮未遇到重复对）；
- 技术博客与工程文章**不计入**同行评审论文，只作为实践证据单独标注。

## 4. 核验流程

1. 每条文献先由 Crossref `/works/{DOI}` 或检索结果确认标题/作者/年份/venue；
2. 需要判断内容时，用 OpenAlex 按 DOI 取摘要；
3. 摘要未取得者，在 `03_verified_references.csv` 的 `fulltext_obtained` 列标注“元数据（未读摘要）”，
   并且**不据标题推断其结论**；
4. 内核历史条目以 lore 邮件全文/提交信息为准，标注证据位置；
5. 所有条目的人工判断（相似性/差异/威胁）都附“支撑判断的位置”。

## 5. 数量与代表性

- 候选（Crossref 检索返回）：约 225 条；
- 去重后：192 条；
- 经标题/摘要筛选后纳入：**30 条**（22 篇论文/海报 + 3 份官方文档 + 5 条内核历史）；
- 其中取得摘要：15 条；取得全文：3 份官方文档 + 1 封 LKML 邮件 + 3 条提交信息；
- **未取得任何 IEEE/ACM 论文全文**（仅摘要或元数据），这是本报告最大的证据限制。

## 6. 偏差声明

- 未使用 Google Scholar，可能漏掉未被 Crossref/OpenAlex 收录的会议论文与技术报告；
- 关键词以英文为主，未检索中文文献；
- “未检索到”不等于“不存在”，尤其是工业界内部报告与未公开的补丁讨论。
