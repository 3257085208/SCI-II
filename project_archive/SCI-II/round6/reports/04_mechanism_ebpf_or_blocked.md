# 04 机制观测（C2）

## 状态：**BLOCKED**（tracefs 存在但不可用）

### 已执行的只读检查

| 检查 | 结果 |
|------|------|
| `/sys/kernel/tracing/events/sched/sched_switch/id` | 存在（id=293） |
| `/sys/kernel/tracing/events/hrtimer/` | **只有 `enable`/`filter`，无事件** |
| `bpftrace` / `perf` / `trace-cmd` | **未安装** |
| `tracing_on` 置 1 + 事件 enable=1 + 忙循环 1 s | trace 仍为 **0 entries**（entries-written 0/0） |
| `perf_event_paranoid` | 2（但无 perf 二进制） |

**结论**：该内核的 tracefs 没有可用的记录路径（可能未编译 ftrace ring buffer 或事件被裁剪），
无法在不修改内核的前提下获得调度/定时器事件。按约束标记 C2 为 BLOCKED，不臆测机制。

### 已尝试的最小验证

1. 清空 trace，启用 `sched_switch`，`tracing_on=1`，运行 1 s 忙循环；
2. 关闭后 `wc -c trace` 仍为 515 字节（仅表头），`grep -c sched_switch trace` = 0；
3. 重复 3 次（含 workload PID 过滤与不过滤）结果相同。

### 对 H1+H6 vs H3 的判断

- **没有新增内核级证据**；
- H3（代理系统偏差）仍未被排除；
- H1+H6 的间接证据仍是：
  a) T7（取消子级限制）= 10/s 的父级主导分支（5B B4）；
  b) 边界是“+3 ms 加法偏移”（7.3–7.7 ms 出现 36–38 ms 停顿；28.3–28.5 为上沿）；
  c) C1-a 中 T3/T6 的 max stall 随周期线性缩小（22.5 / 10.3 ms）；
- 但这些都不能替代“真实 refill 时刻”的直接观测。

### 解除阻塞所需的替代方案

1. 在带 `CONFIG_FTRACE` + hrtimer tracepoint 的内核上重复（跨内核实验的一部分）；
2. 或安装 bpftrace/perf 并允许加载 kprobe（本轮无网络、无工具链）；
3. 或有 `CONFIG_SCHED_TRACER` 的 6.1/6.12 节点（同样需要跨内核访问）。
