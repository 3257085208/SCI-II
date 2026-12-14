# 02 实验环境

| 节点 | 角色 | 架构 | 内核 | vCPU |
|------|------|------|------|------|
| LEC-069 | F1/F2/F4/F6 主实验 | x86_64 AMD | 6.12.107+deb13 | 2 |
| LEC-058 | F1 外部复现、F3、F5 | x86_64 Intel | 6.12.105+deb13 | 2 |

## Redis

- 版本 8.0.2（发行版仓库）；
- 仅 `127.0.0.1:6399`；`--save ''`、`--appendonly no`；独立临时目录；
- 服务端 taskset CPU 0 且位于子 cgroup `/sys/fs/cgroup/cqstudy8r/<run>/parent/child`；
- 客户端 taskset CPU 1，位于 cgroup 外；
- 采样线程 1 ms（与客户端同核）。

## cgroup

- 父 `cpu.max = 50000 100000`；子 T0 `25500 50000`、T6 `2550 5000`；
- `sched_cfs_bandwidth_slice_us = 5000`；未修改任何全局参数。

## 记录

每次 trial 的 `trial.json` 含父子 cpu.stat 前后值、`client_meta.json` 含计划/完成/blocked/drain。
