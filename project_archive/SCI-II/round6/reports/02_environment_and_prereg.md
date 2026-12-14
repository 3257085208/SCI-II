# 02 环境与预注册

## 环境

- VPS：2 vCPU（Xeon 8168），Debian 12.14，KVM；
- 内核：6.18.37-x64v3-xanmod1（PREEMPT_DYNAMIC）；
- cgroup v2；`sched_cfs_bandwidth_slice_us = 5000`；
- 负载 CPU 0，采样线程 CPU 1；`cqstudy6` 独立 cgroup 根。

**能力检查（2026-12-13）**：

| 能力 | 状态 |
|------|------|
| tracefs `sched_switch` | **可用**（id 293） |
| `hrtimer` tracepoint | **不可用**（events/hrtimer 为空） |
| bpftrace / perf / trace-cmd | **未安装** |
| redis-server | **未安装**，且无外网（`/dev/tcp/deb.debian.org/80` 失败） |
| 第二台主机/内核 | **不存在** |

## 预注册

- 冻结时间：2026-12-13T15:20:45Z（分析主机），服务器慢 543 s；
- `SHA256SUMS_PRE.txt` 双侧哈希；`round6_preflight.zip` 已生成；
- pilot 2 次（data/raw/pilot）排除；
- C1 计划：C1-a 30 区组×3 配置（90 次）+ C1-b 15 区组×4 配置（60 次），种子 60601。
