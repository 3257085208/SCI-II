# LEC Research：vSched 论文与源码技术分析

> 对象：*Optimizing Task Scheduling in Cloud VMs with Accurate vCPU Abstraction*，EuroSys 2025（Guo, Jia, Ding, Shan），DOI 10.1145/3689031.3696092
> 源码：https://github.com/vSched/vsched_main（含 3 个 submodule）
> 本轮只做技术研究，未部署、未编译内核。所有结论均标注证据来源（文件:行号）。

---

## 0. 一句话结论

vSched 是在 **guest 内核侧**用「用户态主动探测 + 内核侧记账 + BPF 钩子」重建 vCPU 的**容量 / 活动度 / 拓扑**三元抽象，再据此改写 CFS 的选核与迁移启发式。核心价值不在算法复杂度（都是启发式阈值），而在于把 hypervisor 不暴露的信息用微基准测出来并注入调度器。

公开代码可读、可理解，但**不完整**：文档指向的目录名与实际不符、README 引用了不存在的脚本、rq->clock_preempt 在我检查的 17 个 kernel/sched 文件中找不到写入点、仓库内没有任何实验脚本或基准实现。因此「按仓库复现论文数字」不可行，「复现核心探测算法」可行。

---

## 1. 论文技术解析

### 1.1 问题定义

现有 vCPU 抽象假设 vCPU ≈ 物理核：始终 active、容量恒定、缓存私有、拓扑已知。云上三者皆假：

| 失真维度 | 现实 | 调度后果 |
|---|---|---|
| Inactivity | vCPU 被 hypervisor 抢占后进入 inactive，其上任务「技术上不在推进」 | 任务被放到 inactive vCPU 上变成 straggler |
| Dynamic capacity | 容量 = 宿主核容量 × 分配时间比例，受频率、SMT 兄弟、共置争用影响 | 容量感知优化失效 |
| Opaque topology | vCPU→core 映射（stacked / SMT sibling / 同 socket）对 guest 不可见 | 无法做拓扑感知放置，出现 LHP（lock holder preemption） |

论文用 Figure 1 的 4 个 vCPU 状态图说明：即便容量相同，inactive 模式不同也决定了它们适合不同任务。

### 1.2 三个探测模块

**VCAP（capacity prober）** — vcapacity/main.cpp，875 行，用户态多线程程序。每 sleep_length（默认 1000 ms）唤醒一轮，每轮：

1. 把所有 vCPU 上的 worker 线程唤醒并 pin 到对应核，做 profile_time（默认 100 ms）的计算；
2. 期间读两次内核快照（起、止），得到 used_time、steal_time、preempts；
3. 算容量比 capacity_perc = used_time / (used_time + stolen)，位于 get_finalized_data；
4. 做 EMA（decay 2 轮衰减 50%）、历史窗口 5；
5. 写回内核（/proc/vcapacity_write、/proc/vav_capacity_write）；
6. 维护 straggler banlist 与 vtop banlist。

关键实现细节（与论文表述有偏差，见第 6 节）：

- 若 stolen_pass < 10000（ns）则直接判 capacity_perc = 1.0；
- capacity_adj 先按全体均值归一化，再**二值化**（<0.5→0，否则→1），注释写明「为 ARM big-little 而做，不一定反映频率波动」；
- 若 vCPU 在 vtop banlist 中（判定为 stacked），容量强制设为 0.5。

**VACT（activity prober）** — 内核补丁，kernel/sched/cputime.c。在 steal_account_process_time() 里埋点（line 229/271/273/275）：

- 空闲记账时写 rq->last_idle_tp = sched_clock()；
- 每次 steal>0：若 steal > 1 ms，更新 rq->last_active_time = now - max(last_preemption, last_idle_tp) - steal 并写 last_preemption = now；
- rq->preemptions += 1；
- rq->max_latency = max(max_latency, steal)。

读取接口在 kernel/sched/core.c:153-171，经 vsched_module.c 的 /proc/vcap_info 暴露为每 CPU 三元组 (preempt, steal, max_latency)。

> 注意：preemptions 统计的是 steal 事件次数，不是论文语义下的「被抢占次数」；max_latency 存的是 steal 时长，不是调度延迟。这是命名与语义的不一致，属于源码事实。

**VTOP（topology prober）** — vtopology/main.cpp，1050 行。核心是成对 cache-line 传递延迟测量：measure_latency_pair(i,j) 让 vCPU i 与 j 反复传递同一 cache line 测延迟；get_latency_class() 分档；再通过 find_numa_groups() / verify_numa_group() / verify_topology() 推断 stacked / SMT sibling / 同 socket；giveTopologyToKernel() 把结果编码为 bitmask 写入 /proc/vtopology_write。内核侧 vsched_module.c 的 set_topology() 解析 bitmask，直接改写 sched_domain_topology_level 的 mask（最多 MAX_TOPOLOGY_LEVEL = 3 层），再 set_live_topology() 生效。

### 1.3 三个调度启发式

**BVS（biased vCPU selection）** — atc.bpf.c 两个 BPF 程序：

- cfs_select_run_cpu_spin（test3）：用 bpf_loop 遍历全部 CPU，process_cpu() 打分：优先 SCHED_IDLE 的核且「有心跳」（is_cpu_preempted 返回非 0）；否则要求 cpu_capacity > average_capacity 或 > 500；返回目标 CPU。
- cfs_latency_select（test32）：只对 util < 10% 的小任务生效，在 idle CPU 中选 capacity > average 且 avg_latency 最小者。

**IVH（intra-VM harvesting）** — atc.bpf.c 的 cfs_sched_tick_end。触发条件（全部满足）：未被其他 IVH 线程锁定；该 rq 恰有 1 个非 idle 的 CFS 任务；curr != rq->idle；rq->cpu_capacity <= 900；last_preemption != 0；系统存在 idle CPU；当前任务已连续运行 > 1 ms；任务 util >= 60%。满足后在 fair.c:11861/11912 由内核侧置 preempt_migrate_locked = 1 并执行迁移。

**RWC（relaxed work conservation）** — 由 VCAP 的 banlist 驱动：disable_straggler_cpus() 把 capacity_perc_ema < 0.20 的 vCPU 拉黑；ban_vcpus() 维护 vtop 判定为 stacked 的列表。BPF 选核时跳过这些 CPU，从而故意让部分 vCPU 空闲，违反 work-conserving。

### 1.4 系统集成链路

    用户态                       内核（6.1.36-vsched）              BPF / CFS
    ─────────────────────────────────────────────────────────────────────────
    vcapacity ──/proc/vcapacity_write──► set_custom_capacity()
              ──/proc/vav_capacity_write► set_average_capacity_all()
              ◄──/proc/vcap_info──────── get_steal_and_preemptions()
                                          get_max_latency()
    vtopology ──/proc/vtopology_write──► set_topology() → set_live_topology()
                                                            │
                                                            ▼
                                              sched_domain masks / rq->cpu_capacity_custom
                                                            │
    atc (BPF) ◄─────────────────────────────────────────────┘
       ├─ cfs_select_run_cpu_spin  → 选核
       ├─ cfs_latency_select       → 小任务选核
       └─ cfs_sched_tick_end       → IVH 触发

### 1.5 实验方法（论文第 5 节，已核对）

- **平台**：HPE ProLiant DL580 Gen10，4× Intel Xeon Gold 6138（20 核/颗），256 GB，2 TB SSD，KVM；host 与 guest 均为 kernel 6.1.36；HT 与 DVFS 均开启。
- **可控性手段**：host 侧 CPU bandwidth control + sched_min_granularity_ns / sched_wakeup_granularity_ns 精确制造 vCPU 的容量与 activity 差异；拓扑用 virsh 绑核制造。
- **负载**：34 个 benchmark —— 8 Tailbench（延迟敏感小任务）、10 Parsec、11 Splash-2x、Nginx、Pbzip2、Hackbench、Fio、Sysbench；每个先 warm-up 再跑 5 次取平均。
- **两种 VM**：rcvm（12 vCPU：10 个映射到 5 对 SMT 兄弟，2 个 stacked，其中 2 个是 straggler；剩余按 hchl/hcll/lchl/lcll 四类各 2 个）；hpvm（跨 socket 的高性能 VM）。
- **基线**：CFS 以及 CFS + 各模块单独启用（论文中可见 CFS 与 CFS + VCAP 对比）。
- **开销**：在独占 16 核的 16-vCPU VM 上（此时 vSched 无从获益）测得平均 0.7% 性能下降，作为 overhead 上界。
- **Tunables（Table 1）**：vcap 采样 100 ms；light sampling 每 1 s；heavy sampling 每 5 次 light；EMA 每 2 周期衰减 50%；vtop 每 2 s；targeted cache transfer 500 次；cache transfer timeout 15000 次尝试；ivh 迁移阈值 2 ms。

---

## 2. 源码架构图

    vsched_main (主仓，仅脚本与 banlist)
    ├── README.md                      ← 与实现不符（见 6.2）
    ├── setup_vsched.sh                ← 建 cgroup、编 3 个组件、insmod、生成 vmlinux.h
    ├── activate_vsched_bpf.sh         ← 只启动 atc
    ├── activate_vsched_total.sh       ← setup + vcap + vtop + atc
    ├── banlist/                       ← vcap_strag.txt / vtop.txt / vtop_stat.txt（跨进程 IPC）
    │
    ├── vcapacity/   (submodule)  main.cpp 875 行   = VCAP 用户态
    ├── vtopology/   (submodule)  main.cpp 1050 行  = VTOP 用户态
    └── vsched_kernel/ (submodule, Linux 6.1.36)
        ├── custom_modules/
        │   ├── vsched_module.c   364 行  ← procfs 桥（vcap_info / vcapacity_write /
        │   │                              vlatency_write / vtopology_write / vav_capacity_write）
        │   └── Makefile
        ├── kernel/sched/
        │   ├── cputime.c         ← VACT 埋点（steal_account_process_time）
        │   ├── core.c            ← VACT 读取接口 + set_custom_capacity / set_live_topology
        │   ├── fair.c            ← cpu_capacity_custom 覆盖(8953)、IVH 迁移(11861/11912)、
        │   │                        max_latency 使用(6875)
        │   ├── sched.h           ← 新增 rq 字段：preemptions / last_preemption / last_idle_tp /
        │   │                        last_active_time / clock_preempt / max_latency / avg_latency /
        │   │                        cpu_capacity_custom / preempt_migrate_locked
        │   └── bpf_sched.c       ← 151 行，BPF hook 注册
        └── tools/bpf/vsched_bpf_hooks/   ← 注意：不是 README 说的 vcfs
            ├── atc.c             196 行  ← 用户态加载器（fork/exec 目标、设置 cgroup、load skel）
            ├── atc.bpf.c         371 行  ← BVS + IVH 的 BPF 程序
            ├── Makefile
            └── README

---

## 3. 核心算法伪代码（依源码逐行转写，非重新设计）

### 3.1 VCAP 容量估计（vcapacity/main.cpp: do_profile + get_finalized_data + process_raw_capacity）

    loop forever:
        if (iter-1) % heavy_interval == 0:  all_workers → low priority
        reload banlist vtop.txt
        sleep(sleep_length)                                          # 1000 ms
        broadcast wake; if heavy: wait all workers                   # 对齐唤醒
        end_time = now + profile_time                                # 100 ms
        snapshot_begin = read(/proc/vcap_info)   # per cpu: (preempts, steal, max_latency)
        if optimization_enabled: sleep(profile_time) else: small_profile()
        snapshot_end = read(/proc/vcap_info)
        actual_profile = measured elapsed

        for each cpu i:
            stolen   = steal_end[i] - steal_begin[i]
            preempts = preempt_end[i] - preempt_begin[i]
            used     = (use_end[i] - use_begin[i]) * 10_000_000      # 见 6.2(5) 单位疑点
            cap_perc = used / (used + stolen)
            if stolen < 10_000: cap_perc = 1.0                       # 几乎无 steal ⇒ 满容量
            if vtop_banlist[i]: cap_perc = 0.5                       # 判为 stacked 折半
            cap_perc = max(cap_perc, 0.001)
            cap_perc_ema[i] = EMA(cap_perc, decay = 50%/2 rounds)
            cap_adj[i]      = cap_perc normalized by cross-CPU mean
        for each cpu i:
            cap_adj[i] = (cap_adj[i] < 0.5) ? 0 : 1                  # 二值化
        write /proc/vcapacity_write  (cap_adj as "v;v;v;...")
        write /proc/vav_capacity_write (system average)
        ban_vcpus(); disable_straggler_cpus()                        # cap_perc_ema < 0.20 → 拉黑

### 3.2 VACT 活动度记账（kernel/sched/cputime.c）

    on account_idle_time():
        rq->last_idle_tp = sched_clock()

    on steal_account_process_time(maxtime):
        steal = paravirt_steal_clock(cpu) - rq->prev_steal_time
        steal = min(steal, maxtime)
        rq->prev_steal_time += steal
        if steal > 0:
            now = sched_clock()
            if steal > 1 ms:
                ref = max(rq->last_preemption, rq->last_idle_tp)
                rq->last_active_time = now - ref - steal
                rq->last_preemption  = now
            rq->preemptions += 1
            rq->max_latency = max(rq->max_latency, steal)

### 3.3 VTOP 拓扑推断（vtopology/main.cpp）

    for each pair (i,j), i<j:
        latency[i][j] = median( measure_latency_pair(i,j) )   # cache-line ping-pong 往返
        latency_class[i][j] = get_latency_class(latency[i][j])
    groups = find_numa_groups(latency_class)                  # 同类延迟聚簇
    if not verify_numa_group(groups):  retry / scale up attempts
    verify_topology()                                         # 交叉验证
    topology_bitmask = encode(groups, levels = {stacked, smt_sibling, same_socket})
    write /proc/vtopology_write  → set_topology() → set_live_topology()

### 3.4 BVS 选核（atc.bpf.c: cfs_select_run_cpu_spin）

    on cfs_select_run_cpu_spin(rq, curr, now, avg_capacity, total_cpus):
        best = -1; best_preempt = +inf; found_sched_idle = false
        for cpu in 0..total_cpus-1 (bpf_loop, 环形起点 = rq->cpu):
            if cpu not in curr->cpus_ptr: continue
            if select_rq is locked by another IVH: continue
            if select_rq has non-idle CFS tasks: continue
            if select_rq runs SCHED_IDLE only:
                found_sched_idle = true
                hb = is_cpu_preempted(select_rq, now)        # now - clock_preempt > 300 us
                if hb == 0: continue
                if select_rq->last_preemption <= rq->last_preemption: continue
                if hb < select_rq->last_preemption and select_rq->cpu_capacity > 500:
                    best = cpu; best_preempt = select_rq->last_preemption
            else if found_sched_idle: continue
            else if select_rq->cpu_capacity > avg_capacity or > 500:
                return cpu                                    # 首个可接受即返回（first-fit）
        return best

### 3.5 IVH 触发（atc.bpf.c: cfs_sched_tick_end）

    on cfs_sched_tick_end(rq, now, idle_cpus):
        if rq->preempt_migrate_locked == 1: return 0
        if rq->cfs.h_nr_running - rq->cfs.idle_h_nr_running != 1: return 0
        if rq->curr == rq->idle: return 0
        if rq->cpu_capacity > 900: return 0                    # 好核不要动
        if rq->last_preemption == 0: return 0                  # 从未被抢占过
        if idle_cpus == 0: return 0
        if get_task_runtime(now, rq) < 1 ms: return 0
        if curr->se.avg.util_avg < 60%: return 0
        return 1                                               # 内核侧随后执行迁移

---

## 4. 论文 ↔ 源码对应表

| 论文概念 | 源码位置 | 关键符号 | 说明 |
|---|---|---|---|
| vcap（容量探测） | vcapacity/main.cpp | do_profile, get_finalized_data, process_raw_capacity, give_to_kernel | 用户态探测 + EMA |
| vcap → 内核注入 | kernel/sched/core.c:189 | set_custom_capacity() | 写 rq->cpu_capacity_custom |
| vcap → CFS 生效 | kernel/sched/fair.c:8953 | if (rq->cpu_capacity_custom > 0) rq->cpu_capacity = ... | 直接覆盖 PELT 容量 |
| vact（活动度） | kernel/sched/cputime.c:229,271,273,275 | last_idle_tp, last_preemption, preemptions, max_latency | 在 steal 记账路径埋点 |
| vact → 用户态 | core.c:153 + vsched_module.c:278 | get_steal_and_preemptions, /proc/vcap_info | 每 CPU 三元组 |
| vtop（拓扑） | vtopology/main.cpp | measure_latency_pair, find_numa_groups, verify_topology, giveTopologyToKernel | cache-line 延迟 |
| vtop → 内核 | vsched_module.c:207 | set_topology(), set_live_topology() | 改写 sched_domain mask，3 层 |
| bvs | atc.bpf.c: test3 / test32 | cfs_select_run_cpu_spin, cfs_latency_select, process_cpu, search_latency | 选核启发式 |
| ivh | atc.bpf.c: test (cfs_sched_tick_end) + fair.c:11861,11912 | preempt_migrate_locked | 主动迁移 |
| rwc | vcapacity/main.cpp: ban_vcpus, disable_straggler_cpus + banlist | straggler_cutoff = 0.20 | 拉黑低容量 vCPU |
| 内核模块 | custom_modules/vsched_module.c | /proc/vcap_info, vcapacity_write, vtopology_write, vlatency_write, vav_capacity_write | procfs 桥 |
| BPF 加载器 | tools/bpf/vsched_bpf_hooks/atc.c | main, cgroup 设置, atc.skel.h | 需 bpftool 生成 skeleton |
| BPF hook 注册 | kernel/sched/bpf_sched.c（151 行） | sched/cfs_select_run_cpu_spin 等 tracepoint | 内核侧新增 |

---

## 5. 最小可独立复现的核心模块

**结论：VCAP 的容量估计链路是最小可复现单元**，其次是 VTOP 的成对延迟测量。BVS/IVH 需要完整重编内核，不适合作为最小单元。

**理由**：

- VCAP 有明确的客观真值可对照：host 侧 cgroup CPU quota / bandwidth control 设定的比例，就是 vCPU 容量的 ground truth。论文本身就是用这个手段制造容量的。
- VTOP 也有客观真值：virsh 绑核方案已知，可对比探测出的 topology。
- 两者都只需「自定义内核模块 + 用户态程序」，不需要 BPF、不需要重编整个内核。

**最小复现方案（不含本轮执行）**：

| 阶段 | 内容 | 依赖 | 验收标准 |
|---|---|---|---|
| M0 | 起 1 台 4-vCPU KVM VM（Ubuntu，内核 6.1.36），cgroup 配额设为 100% | host 侧 libvirt | 基线 |
| M1 | 编译并 insmod vsched_module.c（需先确认符号导出；或改用 stub 模块仅提供 procfs 两文件） | 自定义内核或 stub | /proc/vcap_info 可读 |
| M2 | 配额依次设 25/50/75/100%，每档跑真实 vcap 2 分钟，记录 capacity_perc | M1 | 单调递增；与配额的比例误差 |
| M3 | 4 vCPU 分别绑到 2 个 SMT 兄弟 + 2 个独立核，跑真实 vtop，对比探测结果与绑核真值 | M1 | 拓扑分类正确率 |
| M4 | 仅当 M2/M3 通过，再考虑重编内核验证 BVS/IVH | 完整内核编译 | 超出最小范围 |

**关键风险（必须先解决）**：vsched_module.c 依赖的 get_steal_and_preemptions / set_custom_capacity / set_live_topology 等符号由自定义内核导出，vanilla 6.1.36 没有。所以 M1 要么用自定义内核，要么写一个只暴露 procfs、数据来自 /proc/stat 的 stub——但后者会替换掉原算法，按本轮约束（禁止用玩具模型替代原算法）不能算复现。因此严格意义上的最小复现仍需要至少编译一次自定义内核。

---

## 6. 已知限制与待研究问题

### 6.1 作者明确承认的（论文第 6 节 Discussion，原文核对）

1. 需要改 guest OS，与商业 OS 不兼容。
2. 无法控制 hypervisor，因此无法做 guest–host 协作调度；只能与 host 侧优化叠加。
3. 采样式：能在数秒内响应典型 vCPU 变化，但亚秒级变化做不到，那需要 XPV / CPS 这类从 hypervisor 暴露实时信息的工作。
4. 安全：探测期间可能被共置恶意 VM 欺骗，从而误导容量/拓扑判断（作者论证实际很难实施）。

### 6.2 源码中实际存在的限制（本轮读码发现，均可定位）

| # | 问题 | 证据 | 影响 |
|---|---|---|---|
| 1 | README/setup 指向 tools/bpf/vcfs，实际目录是 tools/bpf/vsched_bpf_hooks | setup_vsched.sh 与 README | 按文档安装会失败 |
| 2 | README 说用 deactivate_vsched.sh 关闭，仓库中无此文件 | 仓库根目录列表 | 无法按文档卸载 |
| 3 | MODULE_AUTHOR("Liran B.H") | vsched_module.c:15 | 明显是教程模板残留，非论文作者 |
| 4 | rq->clock_preempt 在 17 个 kernel/sched 文件中找不到写入点 | grep 全量；atc.bpf.c 的 is_cpu_preempted/search_latency 读取它 | 若确无写入，is_cpu_preempted() 恒返回 0、now 恒为 0 → IVH 与小任务选核失效。需完整 clone 内核确认 |
| 5 | 单位疑点：used_time = (use_end-use_begin) * 10_000_000，而 stolen 是 ns | get_finalized_data | 容量比的绝对值依赖这个魔数，可能影响跨平台正确性 |
| 6 | capacity_adj 被二值化，注释自承「为 ARM big-little，不一定反映频率波动」 | process_raw_capacity | 与论文「细粒度动态容量」的叙述不一致；x86 上实际是粗粒度 0/1 |
| 7 | 大量硬编码阈值：cpu_capacity > 900/500/1000、straggler_cutoff=0.20、util>=60%、1 ms、300 us | atc.bpf.c、vcapacity/main.cpp | 论文称 tunables「可自动配置」，但仓库中没有自动配置代码 |
| 8 | banlistPath = "../banlist" 硬编码相对路径 | vcapacity/main.cpp:66 | 必须在特定 cwd 启动，否则读写失败 |
| 9 | setup_vsched.sh 中 sudo echo ... 管道给 sudo tee | 第 3-4 行 | sudo echo 的重定向在调用者 shell 生效，写法有误导（功能上因 tee 提权而侥幸可用） |
| 10 | if (!(profile_time) == 0) | get_finalized_data | 等价于 profile_time != 0，可读性差，易被误改 |
| 11 | BPF 依赖由自定义内核生成的 vmlinux.h | setup_vsched.sh 末段 | 版本锁定在 6.1.36-vsched，换内核即失效 |
| 12 | 仓库无任何实验脚本、benchmark 实现、基线实现、绘图脚本 | 全仓仅 37 文件 | 论文数字无法从仓库复现 |

### 6.3 尚未验证的推测（不得当作结论）

1. 公开仓库的代码是否与论文实验时使用的版本完全一致——无 tag、无 release、无 commit 说明。
2. capacity_adj 的二值化在论文实验中是否真的启用（可能只在 ARM 上启用）。
3. 乘 10_000_000 是刻意换算还是遗留 bug。
4. rq->clock_preempt 是否在未抓取的 kernel 文件中被写入。
5. 论文 Figure 4 的 43% / 30% / 6.7 倍等数字，其可复现性依赖的 host 侧 cgroup 参数未在论文中给出完整取值。

---

## 7. 引用该论文的后续研究（OpenAlex，2026-12 检索）

被引 8 次（OpenAlex W4408848258）：

| 年 | 工作 | 是否解决 6.1 中的限制 |
|---|---|---|
| 2025 | Optimizing CPU Cache Utilization in Cloud VMs with Accurate Cache Abstraction（arXiv:2511.09956） | 把抽象从 vCPU 扩到 cache，是同一路线的延伸；未解决 hypervisor 不可控、亚秒级响应 |
| 2026 | SAGE: Contention-Aware Sensitivity Adjustment for Spin Lock Exiting in VMs | 针对 LHP/LWP，是应用层缓解，未触及探测的限制 |
| 2026 | Efficient Spinlocks for Confidential Virtual Machines（arXiv:2612.14544） | 面向机密 VM 的自旋锁，与探测限制正交 |
| 2026 | BridgeScheduler: Non-Intrusive Sensing and Collaborative Scheduling for Hybrid Edge-Cloud | 最接近「跨层协作」，但场景是 edge-cloud，未解决 guest–host 信息交换限制 |
| 2026 | Not All Huge Pages Are Real（DOI 10.1145/3828161.3857854） | 内存方向，无关 |
| 2025 | Falcon: Dependency-Aware Scheduling | 依赖感知调度，非 vCPU 抽象 |
| 2025 | Review on Optimizing Cloud Computing | 综述 |
| 2026 | Efficient Task Scheduling, Synchronization, and Graph Analytics on Multicore | 学位论文/综合 |

**判断：作者自述的四条限制中，没有一条被这 8 篇引用工作解决。** 尤其是「无法修改 hypervisor → 无法跨层协作」和「采样式 → 亚秒级做不到」，仍然只有 XPV / CPS 路线能解，而那条路线要求改 hypervisor。

---

## 8. 本轮结论与后续

**已完成**：论文通读、三个 submodule 全量拉取、VCAP/VACT/VTOP 源码逐函数阅读、BVS/IVH 的 BPF 程序与内核侧协同阅读、论文↔源码对应表、实验方法与基准核对、8 篇引用工作检索。

**未完成**：未编译内核、未运行任何组件（本轮明确不部署）。因此没有任何性能数字是本轮测出来的，全部引自论文或源码常量。

**建议的下一步（按性价比排序）**：

1. 先做 6.2-#4 的确认（clock_preempt 写入点）：完整 shallow clone 内核后 git grep。这决定 IVH 是否在公开版本中可用，是「能不能复现」的分水岭。
2. 再做 M1–M3 最小复现（第 5 节）：只需一台 VM + 一次内核编译，验证 VCAP 容量估计与 VTOP 拓扑分类的绝对误差，而不是论文的相对加速比。
3. 不建议在本轮基础上提出算法改进——在拿到 M2/M3 的实测误差之前，任何改进都缺乏依据。

**关于原创性**：本轮未提出任何改进方案，也未发现可声明为原创的内容。第 6.2 节列的是实现质量问题与可复现性缺口，不是学术贡献。
