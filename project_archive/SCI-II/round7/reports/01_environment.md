# 01 实验环境

| 编号 | 角色 | 架构 / CPU | 内核 | vCPU | 用途 |
|------|------|-----------|------|------|------|
| LEC-005 | 主实验（历史） | x86_64 Xeon 8168 | 6.18.37-xanmod | 2 | 5A/5B/6 |
| LEC-069 | Redis + 6.12 | x86_64 AMD | 6.12.107+deb13 | 2 | D1/D2（Redis 8.0.2） |
| LEC-058 | 拓扑/配额 | x86_64 Intel | 6.12.105+deb13 | 2 | D3/D4 |
| LEC-039 | 6.1 对照 | x86_64 | 6.1.0-50-cloud | 1 | 历史（6B） |
| LEC-018 | ARM64 对照 | aarch64 Neoverse-N1 | 6.1.0-47-arm64 | 1 | 历史（6B） |

## cgroup 配置

- 独立根：`/sys/fs/cgroup/cqstudy7r`（Redis）、`cqstudy7t`（拓扑/配额）；
- 父：`cpu.max = 50000 100000`；子：T0 `25500 50000`、T1 `25000 50000`、T3 `12750 25000`、T6 `2550 5000`；
- `sched_cfs_bandwidth_slice_us = 5000`（各节点一致）；
- 未修改任何全局调度参数。

## Redis（LEC-069）

- 版本 8.0.2（发行版）；
- 仅 `127.0.0.1:6399`，`--save ''`、`--appendonly no`，独立临时目录；
- 服务端 taskset CPU 0 且置于子 cgroup；客户端 taskset CPU 1，位于 cgroup 外；
- 采样线程 1 ms（与客户端同核，CPU 1）。

## 记录

`environment/env_check.txt` 记录内核、CPU、cgroup、Redis 版本；各 run 的 `run.json`/`trial.json` 含 affinity、父子 cpu.max、cpu.stat 前后值。
