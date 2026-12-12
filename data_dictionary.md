# 数据字典：KVM CPU 准入研究

版本：0.1 · 2026-10-11（Asia/Shanghai）

这是计划中的采集字段，尚未确认当前环境逐项支持。保留原始量、单位、来源、版本和刷新周期；采集器实现前先核验口径。

## 1. 通用记录和环境信息

| 字段 | 单位/类型 | 用途与口径 |
|---|---|---|
| timestamp_utc | UTC ISO 8601 | 使用 UTC 保存；展示可转 Asia/Shanghai |
| monotonic_elapsed_s | 秒 | 用于计算本机累计计数器差值，不依赖校时跳变 |
| host_id / vm_id | 稳定匿名 ID | 保留跨时间关系；原 ID 映射独立保存 |
| source_name / source_version | 字符串 | 指标来源、PVE/内核/采集器版本 |
| source_refresh_s / interval_s | 秒 | 源刷新周期与实际采样间隔分别记录 |
| quality_flag | 枚举 | ok、missing、stale、counter_reset、clock_jump、censored、unsupported |
| environment_id | 字符串 | 区分运营观察、受控实验和公开数据 |
| cpu_model / sockets / physical_cores / logical_cpus | 配置值 | 不把逻辑核等同物理核或跨型号相同能力 |
| smt_enabled / governor / frequency_policy | 配置值 | 记录硬件及电源管理条件，不默认一致 |
| pve_version / qemu_version / kernel_version / cgroup_mode | 配置值 | 判断接口和调度机制是否可比 |
| cpu_quota / cpu_period / cpu_weight / affinity | 配置值 | 记录限额、调度权重和绑核；缺失不是无限制 |

## 2. 宿主与逐 VM 时序

| 字段 | 单位 | 含义、限制 |
|---|---|---|
| vm_vcpu_count | 个 | 配置的 vCPU 数，不代表真实需求 |
| vm_cpu_usage_usec | 微秒，累计 | VM 所属 cgroup 进程获得的 CPU 时间，可能包括 QEMU 辅助线程；先确认归属与范围 |
| vm_cpu_service_cores | 核等价值 | CPU 累计用时增量除以实际采样时长；表示取得的服务量，不能直接称需求 |
| vm_cpu_api_raw | 原始值 | 可选保存 PVE 原指标；分母与百分比口径核验后才能换算 |
| vm_cpu_nr_throttled / vm_cpu_throttled_usec | 次/微秒，累计 | 配额限流相关量；受 cgroup 层级及版本影响，不等同调度等待 |
| vm_cpu_sched_wait_ns | 纳秒，累计 | 若接口支持，记录可运行线程等待 CPU 的时间；记录线程范围与启用条件，不与服务量简单相加 |
| vm_guest_steal_raw | 来源定义 | 仅自有测试 VM 可选；guest 指标与宿主指标分开记录 |
| host_cpu_time_by_mode | 来源定义，累计 | user/system/idle/iowait 等原始计数；避免 guest 与 user 重复计算 |
| host_cpu_psi_some_total_usec | 微秒，累计 | 部分任务因 CPU 不可得而等待的墙钟时间；不是总排队时间或可相加的需求 |
| host_cpu_psi_avg10/60/300 | 百分比 | 原生平滑量，不能伪装成瞬时样本 |
| vm_cpu_psi_some_total_usec | 微秒，累计 | cgroup PSI 若可用；按作用域解释，不跨 VM 简单相加 |
| host_mem_available_bytes / swap_io | 字节/来源定义 | 排除内存压力混杂；不把 VM 配置内存当实际可回收内存 |
| host_memory_psi / host_io_psi | 原始 PSI 量 | 非 CPU 瓶颈的证据，保留 some/full 及作用域 |
| vm_disk_read/write_bytes / vm_net_rx/tx_bytes | 字节，累计 | 协助识别非 CPU 瓶颈和业务变化；非正文主优化目标 |
| storage_free_bytes / storage_latency | 字节/明确单位 | 检验容量门槛和 I/O 瓶颈；逻辑分配空间与物理占用分开 |

累计量换算：`cpu_service_cores = Δusage_usec / (Δmonotonic_elapsed_s × 1,000,000)`。仅对同一计数器生命周期、正时间间隔和有效样本计算。换算得到核时间，不证明不同 CPU 的执行能力相同。

Linux `cpu.stat` 和 PSI 的语义依据官方文档；采集环境版本不匹配时必须重新核验。没有某个指标时填缺失/不支持，不能填 0。

## 3. 生命周期与准入日志

| 字段 | 类型 | 用途 |
|---|---|---|
| event_time / event_type | 时间/枚举 | 创建、启动、停止、删除、变配、限额改变、宿主维护 |
| arrival_id / batch_id | ID | 各策略共用到达计划；关联批量接入和占用预留 |
| available_history_s | 秒 | 此次决策实际可看到的历史长度 |
| newcomer_prior_source | 枚举/ID | 当时可见的配置类别先验或保守上界，不能用新 VM 未来轨迹 |
| predicted_load / calibrated_margin / capacity_budget | 同一容量口径 | 保留预测、安全余量和容量定义，便于复核 |
| decision / reason | 枚举/结构化原因 | allow、defer、资源门槛、缺失、压力、漂移、不确定性 |
| reservation_id / reserved_cpu / reservation_state | ID/同口径/状态 | 防止批量决策重复消耗空余容量；记录失败与释放 |
| decision_latency_ms / model_version | 毫秒/版本 | 量化开销和复现模型状态 |

## 4. 独立实验的负载与业务结果

| 字段 | 类型/单位 | 用途 |
|---|---|---|
| run_id / policy_id / seed / host_config_id | ID | 识别独立重复和可复现配置 |
| workload_id / workload_version / scenario_id | ID | 正常、同步突发、漂移等预先定义场景 |
| planned_arrival_rate / actual_sent_rate / completed_rate | 请求/秒 | 区分计划负载、实际提交与完成，发现发生器瓶颈 |
| planned_send_time / actual_send_time / complete_time | 时间 | 单请求记录或无损聚合；衡量排队与响应 |
| request_status | 枚举 | success、timeout、error、unsent_due_to_generator_limit |
| latency_histogram / sample_count | 明确单位/个 | 保留可计算高分位的分布与样本数；不平均各窗口 P99 |
| slo_latency_threshold_ms / slo_window_s | 毫秒/秒 | 预先固定；同场景各策略一致 |
| slo_violation / violation_duration_s | 布尔/秒 | 时间窗口违约，与单请求超时/失败率分别报告 |
| admitted_vm_count / admitted_vm_hours / admitted_vcpu_hours | 个/小时/核配置小时 | 接入收益，报告配置组成，防止只选择小 VM |
| uncontrolled_baseline_id | ID | 关联独占或未限流对照，辅助判断需求截断 |

以相同到达和外部负载计划评估策略。不能只保存被允许 VM 的后续轨迹，再用其结果评价其他准入策略。超时、失败和发生器未能提交的请求必须保留状态。

## 5. 最小试采和保存规则

先采通用字段、VM 配置与生命周期、CPU 服务量、可获得的限流/等待证据、宿主 CPU PSI 和非 CPU 压力。业务结果仅在自有测试负载中建立真值；运营侧不假设能够取得客户应用延迟。

原始数据不可覆盖；修正、缺失处理和派生字段另存并记录版本。保留有效匿名关系，使用最少必要信息；论文公开的数据集先检查服务条款、数据许可和匿名化范围。

## 6. 指标定义的一手来源

- [Linux cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html)
- [Linux PSI](https://docs.kernel.org/accounting/psi.html)
- [Linux Delay Accounting](https://docs.kernel.org/accounting/delay-accounting.html)
- [Proxmox 外部指标服务器官方文档源](https://github.com/proxmox/pve-docs/blob/master/pve-external-metric-server.adoc)
