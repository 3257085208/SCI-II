# 07 负面结果与威胁

## 7.1 无法执行的实验（如实标记）

| 实验 | 状态 | 原因 | 已尝试 | 交付 |
|------|------|------|--------|------|
| C3 Redis | **BLOCKED_NO_REDIS** | 无 redis-server/redis-cli；apt 解析成功但无外网，无法下载 | `apt-get -s install`、`/dev/tcp/deb.debian.org/80` | `redis_kit/`（client、trial、statmon、分析、协议） |
| C4 跨内核 | **BLOCKED_NEEDS_SECOND_HOST** | 授权环境只有一台主机/一个内核；禁止容器冒充 | 环境清单检查 | `cross_kernel_kit/`（源码、Makefile、协议、分析入口） |
| C2 hrtimer 事件 | 部分 | 本内核无 hrtimer tracepoint、无 bpftrace/perf | tracefs 检查 | 改用 sched_switch（见 04） |
| C1-b 多核 2 线程 | 未执行 | `cpu_load4.elf` 只支持单线程；无 2 线程负载二进制 | — | 报告中注明 |

## 7.2 已知偏差

- C1 的 runner6 在启动后 1 s 读取 `/proc/<pid>/status`，若进程在该时刻被限流（state D/R），
  `observed_cpu` 可能瞬时不准；affinity 不受影响；
- C1-b 的 15 个区组若时间不足会提前停止（以实际完成数为准）；
- 所有统计区间为 95%（2.5/97.5），未做多重比较之外的选择性报告。

## 7.3 对 5B 结论的威胁（延续）

- 代理相位无直接内核证据（H3 未排除）；
- 单机单内核；
- 合成负载；
- 边界为概率性，样本量有限。
