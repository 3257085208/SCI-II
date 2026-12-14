# 07 内核历史与社区认知（Kernel History）

> 只记录可核验的条目：官方文档、lore 邮件、GitHub 提交。
> 未做全量 git log 遍历；检索范围见 `02_search_log.csv`（2 次 lore 检索 + 2 次提交检索）。

## 7.1 机制层面的公开描述（官方文档，全文）

**`Documentation/scheduler/sched-bwc.rst`（D1）** 写明：

- “Within each given period (microseconds), a task group is allocated up to quota microseconds of CPU time.”
- “That quota is assigned to per-cpu run queues in slices as threads in the cgroup become runnable.”
- “Once all quota has been assigned any additional requests for quota will result in those threads being throttled.”
- “Throttled threads will not be able to run again until the next period when the quota is replenished.”
- “A group's unassigned quota is globally tracked, being refreshed back to cfs_quota units at each period boundary.”
- burst：“borrows time now against our future underrun”。

这确认了三件事：
1. 刷新发生在**周期边界**，且是“刷新回 quota”（不是无限累积）；
2. 本地预算是**按需**从全局池取 slice；
3. 限流会持续到**下一个周期**。

文档**没有**描述：父子两级刷新时刻的相对关系、同一配置下不同的限流层、以及任何相位效应。

## 7.2 提交记录（GitHub API 核验）

| 提交 | 日期 | 标题 | 与本文的关系 |
|------|------|------|--------------|
| `5e2d2cc258` | 2019-08-26 | `sched/fair: Don't assign runtime for throttled cfs_rq` | 修复 `distribute_cfs_runtime()` 在限流 cfs_rq 上错分配 runtime、使同 cfs_b 的其他 cfs_rq 被限流。**证明 runtime 分配存在非预期限流副作用** |
| `171569f8ee` | 2026-06-29 | `cgroup/cpu: document cpu.stat.local and clarify cpu.stat behavior` | 澄清 cpu.stat 的层级统计语义（说明计数语义本身仍在演进） |
| `1abbecd1d2` | 2026-06-02 | `sched/fair: Convert cfs bandwidth throttling to use guards` | 限流路径重构（无行为研究） |

2019 提交信息的关键句（提交信息原文）：

> “do_sched_cfs_period_timer() will refill cfs_b runtime and call distribute_cfs_runtime to unthrottle cfs_rq,
> sometimes cfs_b->runtime will allocate all quota to one cfs_rq incorrectly, then other cfs_rqs attached to
> this cfs_b can't get runtime and will be throttled.”

这说明“**谁先拿到 runtime、谁被限流**”在实现上是有历史包袱的，且与本文的“主导层切换”现象同源。

## 7.3 邮件列表（lore.kernel.org 核验）

**K1：`[RFC PATCH 1/2] sched/fair: Let a throttled group draw on its next refill`（Tianyi Chen，2026-12-12）**

- 动机：无上限的读者等待被限流的写者返回用户态，写者“可能没有未用 runtime 可与 cpu.max.burst 累积”；
- 方案：让锁冲突把该组的**下一次 refill 提前**；要求每一层配额 opt-in、取路径上最小限制、最多半个 quota；
  在 refill 时扣除、必要时保持计时器激活；暴露 `cpu.max.lock_advance_us` 与 cpu.stat 计数；
- 实验：4 vCPU KVM、libgdbm、p99 36.27–46.44 ms（stock）等。

**这篇 RFC 是目前检索到的最接近“社区已注意到 refill 时序影响尾延迟”的证据**，
但它讨论的是“提前支取下一次 refill”，不是“父子两级刷新时刻的相对相位”，
也没有给出相位窗口、没有用 nr_periods 估计相位、没有前瞻预测。

**K2：`[PATCH v3 1/2] sched/fair: expose cpu.max.runtime to set bandwidth runtime directly`（2026-11）**
仅取得标题与邮件头，正文未逐段阅读；主题是配置接口，与相位无关。

## 7.4 社区是否已经描述“父子相位”？

在我的检索范围内（2 次 lore 查询、2 次提交查询、官方文档）：

- **没有**找到描述“父级与子级补充定时器相对相位”的邮件、提交或文档；
- **没有**找到“同一 cpu.max 配置在不同实例上进入不同限流主导层”的描述；
- **没有**找到“用 nr_periods 事件时刻估计相位”的做法。

**必须强调**：这只是**未检索到**，不能证明不存在。内核邮件列表体量巨大，
我的检索只覆盖了少量关键词组合；更可靠的结论需要看 `git log -- kernel/sched/fair.c` 全量历史与
cgroups 邮件列表的完整归档。

## 7.5 对本文的含义

1. 机制公开、社区活跃：**“发现限流有问题”本身没有新颖性**；
2. 2019 提交与 2026 RFC 都指向“runtime 分配/refill 时刻”这一族问题，本文的相位观察落在这个族里，
   但**具体的父子相位与可预测性**尚未被社区文档化；
3. 审稿人（内核方向）最可能说：“这是已知的 refill 时序问题的一个特例，而且下一个补丁可能就改变了行为。”
   本文的防御只能是：把结论限定在**当前实现**，并给出可复现的测量与预测方法。
