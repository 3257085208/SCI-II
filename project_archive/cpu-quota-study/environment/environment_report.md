# 第一阶段：环境检查报告

测量主机：107.150.7.198:2828（root）。检查方式为只读命令 + 一次 mkdir/rmdir 探针（确认 cgroupfs 可写）。
原始输出见 [env_check.txt](./env_check.txt)（`scripts/env_check.sh` 生成）。

## 1. 基本信息

| 项目 | 结果 |
|------|------|
| Linux 发行版 | Debian GNU/Linux 12 (bookworm) |
| 内核 | 6.18.37-x64v3-xanmod1（XanMod，SMP PREEMPT_DYNAMIC，构建于 2026-06-27） |
| 内核命令行 | `BOOT_IMAGE=/boot/vmlinuz-6.18.37-x64v3-xanmod1 root=UUID=... ro console=ttyS0,115200n8 console=tty0 quiet` |
| 系统运行时间 | 71 天 5 小时 |
| CPU 型号 | Intel(R) Xeon(R) Platinum 8168 CPU @ 2.70GHz |
| 逻辑 CPU 数 | 2（online 0-1），1 socket / 2 core / 1 thread per core，SMT 关闭 |
| 缓存 | L1d 64K×2、L1i 64K×2、L2 8M×2、L3 16M |
| NUMA | 1 节点（CPU 0-1） |
| 虚拟化 | KVM（QEMU i440FX，full virtualization），TSC 相关标志：tsc、rdtscp、arat；无 constant_tsc/nonstop_tsc 明确暴露 |
| 内存 | 1964 MiB total，约 1714 MiB available，swap 2946 MiB |
| 磁盘 | / 20G，已用 6.5G，可用 13G |
| 时钟源 | 当前 kvm-clock；可选 kvm-clock / tsc / hpet / acpi_pm |

## 2. cgroup 与 CPU controller

| 项目 | 结果 |
|------|------|
| cgroup 版本 | cgroup v2（unified，`cgroup2` 挂载于 /sys/fs/cgroup，rw,nosuid,nodev,noexec,relatime,nsdelegate,memory_recursiveprot） |
| 根 cgroup.controllers | cpuset cpu io memory hugetlb pids rdma misc dmem |
| 根 cgroup.subtree_control | cpu memory pids（cpu 已启用） |
| 当前进程 cgroup | /user.slice/user-0.slice/session-\*.scope |
| 祖先 cgroup 的 cpu.max | user.slice / user-0.slice 均为 `max 100000`（无限制） |
| 其他已有 cpu.max 限制 | 未发现任何非 max 的 cpu.max |
| cpuset 有效 CPU | 0-1；进程 Cpus_allowed_list 0-1 |
| 探针 | `mkdir /sys/fs/cgroup/cqprobe` 成功，随后 rmdir 成功（cgroupfs 可写） |

结论：满足“父 cgroup → 子 cgroup”两级嵌套的全部条件。新建目录时 cpu controller 需要逐级在
`cgroup.subtree_control` 中开启，且每级内部不能有进程（no-internal-process 规则），实验控制器按此实现：
`/sys/fs/cgroup/cqstudy/<run>/parent/child`，工作负载被写入 `child/cgroup.procs`。

## 3. 干扰与稳定性

| 项目 | 结果 |
|------|------|
| CPU steal | /proc/stat 累计 steal = 256,937 ticks，总 ticks ≈ 1.23e9，约 0.021%，可忽略 |
| CPU PSI | **不可用**：/proc/pressure 不存在（内核未启用 CONFIG_PSI） |
| 负载 | load average ≈ 0.72 / 0.69 / 0.37（检查时刻） |
| 活跃进程 | 仅 systemd、sshd、nie-sla-agent（约 0.5% CPU）、qemu-ga 等基础设施进程；无业务负载 |
| cpufreq | 不存在 /sys/devices/system/cpu/cpu0/cpufreq（KVM 客户机无频率调节接口） |
| 中断 | /proc/interrupts 无按 CPU 的计数（半虚拟化环境） |
| 调度参数 | sched_cfs_bandwidth_slice_us=5000，sched_rt_runtime_us=950000，sched_autogroup_enabled=0；其余 sched_* 调优文件未暴露（使用内核默认 CFS 参数） |
| tracefs | 已挂载于 /sys/kernel/tracing，sched_switch / sched_stat_runtime 等 tracepoint 可用（用于交叉验证） |

## 4. 工具链

基础镜像**没有** gcc / cc / python3 / make（`compiler_and_runtime: not installed`）。

为遵守“不更改系统配置、不升级系统”的要求，本次实验没有使用 apt 安装任何软件包，而是：

- C 工作负载：在分析工作站用 zig（`zig cc -target x86_64-linux-musl -O2 -static`）交叉编译为静态 ELF，
  仅依赖内核 ABI，不依赖客户机 glibc 版本；源码 [../src/cpu_load.c](../src/cpu_load.c)。
- Python 控制器：使用 python-build-standalone 3.12.16 静态发行版，解压到
  `/root/cpu-quota-study/tools/python`，不进入系统路径、不写 /usr。

## 5. 安全性判断

满足以下条件，可以安全开展实验：

1. cgroup v2 + cpu controller 可用，且可创建独立的两级子树；
2. 现有系统没有任何 cpu.max 配额被本实验修改（实验只写新建的临时 cgroup）；
3. 负载极低，steal 可忽略，无业务进程；
4. 工作负载限定 1 个线程、绑定 1 个逻辑 CPU（CPU 0），上限为 1 个逻辑 CPU 的算力；
5. 每轮实验都有超时（warmup+idle+measure+15s）与 finally 清理，异常时删除临时 cgroup 并杀进程；
6. 未修改内核、SSH、防火墙、网络、systemd 单元或任何已有进程的配置。

## 6. 已知限制

- **无 PSI**：无法用 /proc/pressure/cpu 作为停顿证据，改用 (a) 工作负载自身的 CLOCK_MONOTONIC_RAW 与
  CLOCK_THREAD_CPUTIME_ID 差值、(b) 父/子 cpu.stat 的 nr_throttled/throttled_usec、(c) 独立 1ms
  cpu.stat 采样线程、(d) 必要时 ftrace sched_switch 交叉验证。
- KVM 客户机看不到宿主机频率调节，实测“每次迭代耗时”会随宿主机调度在 2.2–6.2 ns 间变化（见报告），
  因此采样节奏采用固定计算量而不是按时间校准，吞吐量比较需同时报告该指标。
- 内核为 XanMod 变体，CFS bandwidth 代码与上游 6.18 的差异未逐行核对；报告中涉及机制的结论以实测为准。
