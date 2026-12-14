# 01 环境（Environment）

- 实验日期：2026-12-13（本地时区 Asia/Shanghai）
- 目标机：现有 KVM VPS，2 vCPU（Intel Xeon Platinum 8168 @ 2.70GHz）
- 内核：`6.18.37-x64v3-xanmod1 #0~20260627.g6e2cd08 SMP PREEMPT_DYNAMIC`
- 发行版：Debian 12.14
- cgroup：v2，controllers = `cpuset cpu io memory hugetlb pids rdma misc dmem`；
  `cgroup.subtree_control` = `cpu memory pids`
- `kernel.sched_cfs_bandwidth_slice_us = 5000`（即 5 ms）
- QEMU/KVM 客户机；`/proc/cmdline` 见 `environment/env_check.txt`

## 拓扑与隔离

- 工作负载：单线程 CPU-bound，`cpu_load4.elf`，固定 **CPU 0**（`load.meta: cpu=0`）；
- 采样线程：1 ms 周期读取父子 `cpu.stat`，固定 **CPU 1**；
- 每次实验新建 `cqstudy5b/<run>` 的父/子 cgroup，结束后删除；
- 父级 `cpu.max = 50000 100000`（B1/B4/B5 的 T0、T1、T2–T7 均如此；T7 子级为 `max`）。

## 时钟

- 分析主机与 VPS 存在固定偏移：**2026-12-13 实测服务器慢 543 s**；
- 所有服务器时间戳（`run.json`、`runner.log`）均需 +543 s 才能与分析主机的 UTC 比较；
- 冻结时间以分析主机的 UTC 记录（见 `frozen_config.json`），并在 `02_preregistration_audit.md` 中做换算。

## 与 5A 的差异

- 5A 文档写“固定 CPU 1”是错的：工作负载在 CPU 0，采样在 CPU 1（见 `00_round5a_errata.md` E3）；
- 5B 的 runner 记录 `/proc/<pid>/status` 的 `Cpus_allowed_list`，每个 run 可在 `run.json.affinity` 核对。
