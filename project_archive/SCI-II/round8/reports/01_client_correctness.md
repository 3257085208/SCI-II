# 01 客户端正确性验证（F0）

## 1.1 实现

`bench_async.py`（Python asyncio）：

- **计划生成器**：确定性（种子）生成 `scheduled_ns` 列表；burst / poisson / fixed 三种；
- **分发器**：到点即把请求交给下一条连接（轮转），**不等待该请求完成**；
- **每连接**：pipeline 发送 + 独立 FIFO 响应读取，按顺序关联 request_id；
- **在途上限**：每连接 64（可配）；达到上限时记录 blocked 事件并短暂让出，**不降低目标速率**；
- **记录**：rid, conn, dispatch_start_ns, send_ns, done_ns, status（同一 monotonic 时钟）。

## 1.2 测试结果

| 测试 | 条件 | 结果 | 判定 |
|------|------|------|------|
| A 计数一致 | 无限制，fixed 3000 rps，10 s | planned 36000 / completed 36000，drain 5.3 ms | 通过 |
| B 慢服务 | Lua 50k，fixed 3000 rps，10 s | **max in-flight 3245**，blocked 8929，p50 958 ms | 通过（确有多请求在途） |
| C 串行对照 | 同 burst 计划，20 s | async 发送 75000/75000，dispatch p99 **0.0 ms**；serial 发送 **60000/75000**，backlog p99 **63.7 ms** | 通过（异步保持计划，串行落后 20%） |
| D 客户端开销 | fixed 3000 rps，10 s | 客户端 CPU **22.2%**（user 1.46 s + sys 1.02 s / 11.2 s） | 通过（未饱和） |
| E 时序不变量 | A 的全部 36000 条 | scheduled ≤ dispatch ≤ send ≤ done，**0 违例** | 通过 |

## 1.3 与串行客户端的关键差别

同一 burst 计划（3000 rps、200/40 ms）：

| 客户端 | 实际发送 | 完成 | dispatch p99 | 响应 p50 |
|--------|----------|------|--------------|----------|
| 异步 16 连接 | 75000/75000 | 75000 | 0.0 ms | 21.6 ms |
| 串行 1 连接 | 60000/75000 | 60000 | 63.7 ms | 26.5 ms |

串行客户端在 20 s 内少发了 20% 的请求——这正是 Round 7 D1 中“1 秒异常”的来源。

## 1.4 结论

新客户端满足“发送不依赖响应”的要求，可用于 F1/F4/F5/F6；
所有正式实验的客户端参数在 `frozen_config.json` 中冻结。
