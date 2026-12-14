# 01 检索记录（Novelty audit search log）

日期：2026-12-14。执行者：自动化检索脚本（OpenAlex / Crossref / arXiv / GitHub API）。

## 1. 可用与不可用的来源

| 来源 | 状态 | 说明 |
|------|------|------|
| OpenAlex API | 可用 | 全部元数据与摘要的主来源（508 条唯一记录 + 精准检索） |
| Crossref API | 可用 | 用于 DOI 存在性交叉核对 |
| arXiv API | 可用 | 预印本检索（4 组查询） |
| GitHub API | 可用 | Kubernetes issue 原文元数据 |
| Google Scholar | **不可用** | 无 API，未抓取；其覆盖由 OpenAlex/Crossref 间接替代 |
| Semantic Scholar | **受限** | 返回 HTTP 429（限流），本轮未采用 |
| ACM / IEEE / USENIX 全文 | **未订阅** | 仅使用公开摘要与 DOI 元数据；未获取付费全文 |

**因此本审计中的“证据等级”严格区分**：`full-text`（可公开获取全文）、`abstract`（仅摘要）、`metadata`（仅题录）、`issue-thread`（工程讨论原文）。
凡未实际读到的内容，报告中不据以下结论。

## 2. 检索式

### 2.1 宽口径（OpenAlex `search`，2015-01-01 起，每式 50 条）

| 主题 | 检索式 | 命中 |
|------|--------|------|
| CFS 带宽控制 | `CFS bandwidth control CPU quota` | 50 |
| 配额周期 | `CPU quota period replenishment linux` | 39 |
| 尾延迟与配额 | `CPU quota tail latency container` | 50 |
| 分层限流 | `hierarchical CPU throttling cgroup` | 50 |
| Kubernetes 限流 | `Kubernetes CPU throttling latency` | 50 |
| 突发负载 | `bursty workload CPU limit container latency` | 50 |
| Redis 延迟 | `Redis latency measurement tail` | 50 |
| 开环/闭环 | `open loop closed loop load generator benchmarking` | 50 |
| 微基准 vs 应用 | `microbenchmark application performance mismatch` | 50 |
| 周期资源供给 | `periodic resource supply real-time budget` | 50 |
| 限流与 p99 | `CPU throttling p99 latency cloud` | 50 |
| cgroup v2 | `cgroup v2 CPU controller performance` | 50 |

去重后 **508** 条唯一记录（`02_literature_raw.json` 含全部元数据）。

### 2.2 精准检索（OpenAlex `title_and_abstract.search`，按被引排序）

| 主题 | 过滤式 | 命中 |
|------|--------|------|
| CPU 限流 | `"cpu throttling"` | 50 |
| CFS 带宽 | `"cfs bandwidth"` | 3 |
| CPU 配额 | `"cpu quota"` | 33 |
| 限流×尾延迟 | `"throttling" AND "tail latency"` | 32 |
| 容器 CPU 限制 | `"cpu limit" AND "container"` | 8 |
| 协调性遗漏 | `"coordinated omission"` | 9 |
| cgroup×延迟 | `"cgroup" AND "latency"` | 50 |
| 突发×CPU | `"burst" AND "cpu" AND "latency"` | 50 |
| Redis×尾延迟 | `"redis" AND "tail"` | 50 |
| K8s 性能隔离 | `"kubernetes" AND "performance isolation"` | 14 |

### 2.3 arXiv

| 检索式 | 命中 |
|--------|------|
| `all:"CPU throttling" AND all:kubernetes` | 0 |
| `all:"CPU quota" AND all:latency` | 1 |
| `all:"coordinated omission"` | 0 |
| `all:cgroup AND all:latency` | 13 |

### 2.4 工程来源

- Kubernetes issue #67577「CFS quotas can lead to unnecessary throttling」（2018-08-20，closed，146 条评论）；
- #104516「Use Linux CFS burst to get rid of unnecessary CPU throttling」（open）；
- #97007、#94362、#97445（限流相关的运行报告）；
- Linux 内核文档 `cgroup-v2` 与 `sched-bwc`（v6.18）。

## 3. 筛选流程

1. 508 条宽口径 → 关键词打分（throttl/quota/period/tail/burst/redis/k8s…）；
2. 人工核对标题与摘要，保留与本论文四个候选创新点相关的条目；
3. 对 35 个候选做**逐条元数据核验**（OpenAlex 解析 + DOI 记录），未能解析的题目一律剔除（见下）；
4. 最终 `02_literature.csv` 收录 **35 条**，其中 10 条精读（摘要），4 条可获全文。

## 4. 剔除记录（不得凑数）

以下检索中出现的题目**无法在 OpenAlex/Crossref 中解析到对应记录**，判定为不存在或极难核验，已剔除，未写入文献库：

- “An Empirical Study of CPU Throttling in Containerized Environments”
- “Kubernetes CPU Throttling: An Empirical Study”
- “Tail Latency in Microservices: A Survey”
- “Burst-aware Scheduling for Latency-Critical Workloads”
- “Isolation in Cloud Computing: A Survey”
- “vCPU Scheduling and Tail Latency in Public Clouds”
- “Open versus closed: a cautionary tale”（OpenAlex 检索未命中，仅以论文现有引用保留，未写入 CSV）

## 5. 局限

- 无 Google Scholar / 无 ACM、IEEE 全文库 → 可能遗漏未被 OpenAlex 收录的会议论文与工业报告；
- OpenAlex 摘要覆盖率不完整（部分条目无摘要）；
- 未检索中文文献；
- 工程来源（博客、厂商报告）只取可公开核验的 GitHub issue 与内核文档。