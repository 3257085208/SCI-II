# 05 Linux 实现分析（A4）

## 5.1 源码版本与局限

- 实验内核：`6.18.37-x64v3-xanmod1`（XanMod）。
- 分析源码：**上游 Linux v6.18** `kernel/sched/fair.c`（GitHub torvalds/linux tag v6.18），
  行号对应 `data/historical/fair_v6.18_full.c`（13727 行）。
- **局限**：没有 XanMod 的逐行 diff。XanMod 的调度改动主要在 EEVDF/延迟相关路径，
  本文引用的 bandwidth 函数与上游同名同结构；但若 XanMod 改了这些函数，行号会不同。
  任何结论都以“上游 v6.18 源码 + 实验行为一致”为前提。
- 本机内核无 cfs bandwidth tracepoint，因此无法直接观测定时器回调时刻（证据等级受限）。

证据等级：**A** = 源码可直接读出且与实验一致；**B** = 源码读出、未实验验证；**C** = 推断。

## 5.2 八个问题

### Q1. 周期补充定时器的初始相位如何确定？

`init_cfs_bandwidth()`，行 6533–6552：

```c
/* Add a random offset so that timers interleave */
hrtimer_set_expires(&cfs_b->period_timer,
                    get_random_u32_below(cfs_b->period));
```

- 每个 `cfs_bandwidth` 实例在初始化时获得一个 **[0, period) 的随机到期偏移**；
- 这是“同一配置、不同实例相位不同”的**直接源码解释**；
- 父级和子级各自独立随机 → delta 在 0–50 ms 上近似均匀（与第四轮相位分布一致）。

**证据等级 A**。**可检验预测**：新建 cgroup 的相位随机；保留 cgroup 重建进程相位不变（第四轮稳定性实验已证实）。

### Q2. 父级与子级预算如何被同时记账？

- 每一级有自己的 `cfs_bandwidth`（`cfs_b->runtime` 全局池）与每个 cfs_rq 的 `runtime_remaining`（本地）；
- 记账入口：`update_curr()` 调用 `account_cfs_rq_runtime(cfs_rq, delta_exec)`（行 1246 → 5716）；
- 只有当 `cfs_rq->runtime_enabled` 为真（该级 quota 有限）时才记账（行 5718）；
- 两个层级的预算在**同一个执行片段**上分别扣减：任务运行时，叶子 cfs_rq 与祖先 cfs_rq 各自扣自己的 runtime；
- 任一级的本地耗尽且其全局池为空 → 该级 cfs_rq 被 `throttle_cfs_rq()`（行 5979），整棵子树停止。

**证据等级 B**（层级扣减的传播路径通过 sched_entity 层级完成，本文未逐行展开）。
**可检验预测**：父级 `nr_throttled` 增加时，子级 `nr_throttled` 不一定增加；反之亦然（第四轮 statmon 可验证）。

### Q3. 局部 runtime 是否可能跨补充周期保留？

**可以，但有上限。**

- `__refill_cfs_bandwidth_runtime()`（行 5633–5649）只重置**全局池**：`runtime += quota`，上限 `quota + burst`；
- `cfs_rq->runtime_remaining`（本地）**不在周期边界重置**；
- 本地只在 cfs_rq 变空（`nr_queued == 0`）时通过 `return_cfs_rq_runtime()`（行 6358）→ `__return_cfs_rq_runtime()`（行 6335）
  把 `runtime_remaining − 1 ms` 归还全局池（`min_cfs_rq_runtime = 1 ms`，行 6286）；
- 因此：任务持续可运行时，本地最多可携带约一个 slice（5 ms）跨周期；一旦被限流/出队，本地被压到 ≤1 ms。

**证据等级 A**。**可检验预测**：连续运行（不限流）时段的跨周期携带量 ≤ 5 ms；出现限流后携带量 ≤ 1 ms。
这是 M2 模型（`models/linux_budget.py`）的依据。

### Q4. 默认 bandwidth slice 在当前环境是多少？

`assign_cfs_rq_runtime()`（行 5685–5695）使用 `sched_cfs_bandwidth_slice()`，
其默认值为 `sysctl_sched_cfs_bandwidth_slice = 5000`（µs），即 **5 ms**。

**证据等级 A**（函数调用点明确；默认值来自同文件/内核文档，未在实验机上读 sysctl）。
**可检验预测**：把 slice 调大（如 50 ms）会改变本地携带上限，从而移动风险窗口上沿。

### Q5. 预算耗尽时是否可能存在额外执行量？

**可能，约为记账粒度。**

- `__account_cfs_rq_runtime()`（行 5697–5713）先 `runtime_remaining -= delta_exec`，**允许为负**；
- 负值时 `assign_cfs_rq_runtime()` 会补齐到 slice（`min_amount = target − runtime_remaining`，行 5665），
  即把超支部分从全局池扣回；
- 因此单次超支 ≤ 一次记账的 `delta_exec`（在上下文切换/出队时结算，通常几十 µs 量级）。

**证据等级 B**。**可检验预测**：单次超额执行不超过一个调度 tick；不会累积。

### Q6. nr_periods 增量与定时器回调是什么关系？

- `do_sched_cfs_period_timer()`（行 6231）中 `cfs_b->nr_periods += overrun;`（行 6240）；
- `overrun` 由 `hrtimer_forward_now()` 计算（`sched_cfs_period_timer()`，行 6489），
  即“自上次回调以来经过了多少个 period”；
- 正常情况下 overrun=1，nr_periods 每个 period +1；若回调被延迟多个 period，会一次 +overrun。

**证据等级 A**。**可检验预测**：第四轮 statmon 中相邻样本的 nr_periods 增量几乎全为 1（已观察到）；
相位估计的事件区间因此对应“某一次回调”，而不是“精确的到期时刻”。

### Q7. 定时器停止后重新启动是否真正重置相位？

**不重置，保持原来的相位（mod period）。**

- `sched_cfs_period_timer()` 在 idle 时返回 `HRTIMER_NORESTART` 并置 `period_active = 0`（行 6526–6527）；
- 再次需要时 `start_cfs_bandwidth()`（行 6562–6572）调用 `hrtimer_forward_now(&period_timer, period)`，
  即把**原到期时刻**向前推进整数个 period 到未来，再启动；
- 原到期时刻是初始化时的随机偏移，因此重启**保留**该相位。

**证据等级 A**。**可检验预测**：保留 cgroup、进程重启后相位不变（第四轮 keep_all：40.3–40.7 ms ✓）。

### Q8. 哪些实现细节可能造成理论风险窗口偏移？

| 细节 | 源码位置 | 方向 | 预期影响 |
|------|----------|------|----------|
| 本地 runtime 跨周期携带（≤1 slice） | 5633–5713、6335 | 增大 | 子级有效预算 +≤5 ms → 窗口上沿右移 |
| 限流时本地归还（保留 1 ms） | 6335–6341、6286 | 减小 | 携带量被压到 ≤1 ms |
| 按 slice 取用（5 ms 粒度） | 5685–5691 | 双向 | 边界呈阶梯状，非连续 |
| 负 runtime 补齐（超支） | 5657–5681 | 增大 | 少量额外执行 |
| 定时器 overrun / 停表重锚 | 6489、6570 | 保持 | 相位稳定，但回调可能延迟 |
| 限流/解限的异步 CSD | 6020、6132 | 延迟 | 解限延迟几十 µs–ms |

**证据等级 B/C**。最可能造成“窗口上沿右移 1–3 ms”的是**本地携带 + slice 粒度**，
这与 M1/M2 的模拟方向一致；但 M1/M2 同时过预测了 A 组（见 07），所以不能宣称已确认。

## 5.3 不能声称的部分

- 不能声称“5 ms slice 导致窗口扩展”——slice 只是携带上限，真正决定边界的是携带与限流的交互；
- 不能声称 XanMod 与上游在这些函数上完全一致（未做 diff）；
- 没有 tracepoint 观测，所有机制解释都是**源码 + 行为一致性**，不是因果证明。