# Round 6 预注册（冻结版 v1）

> 冻结于第一条正式实验之前；pilot（data/raw/pilot，2 次）仅验证程序，不进入统计。

## 1. 目标

- C1-a：独立验证 T3（12750 25000, 25 ms）相对 T0 的吞吐非劣效（界 0.98）与 rate35 下降；
- C1-b：检验 P40（父 40%）、P60（父 60%）两组比例下，基线是否也有相位双峰、缩短子周期是否同样缓解；
- C2：只读内核观测，区分 H1+H6 与 H3（若权限/工具不足则 BLOCKED）；
- C3：Redis 开环尾延迟（若本机无 Redis 且无网络则 BLOCKED_NO_REDIS，交付可运行套件）；
- C4：跨主线内核（若无第二台已授权主机则 BLOCKED_NEEDS_SECOND_HOST，交付 cross_kernel_kit）。

## 2. C1 设计

### C1-a
- 配置：T0 25500 50000、T3 12750 25000、T6 2550 5000；父级 50000 100000；
- 30 个区组 × 3 配置，组内随机（种子 60601），共 90 次；
- 每次新建父子 cgroup，3 s 预热 + 10 s 测量；负载固定 CPU 0，采样线程 CPU 1。

### C1-b
- P40：父 40000 100000；基线 20500 50000（41%）；缓解 10250 25000（41%）；
- P60：父 60000 100000；基线 31000 50000（62%）；缓解 15500 25000（62%）；
- 15 个区组 × 4 配置，组内随机（同一计划，种子 60601），共 60 次。

## 3. 指标与统计

- 主要：rate35、rate45、max stall、work_per_s、us_per_work、上下文切换、util；
- 次要：每 run 的 affinity/observed CPU/cgroup 链、steal、migrations；
- 区组 bootstrap 10000 次（种子 424242）；差值用双侧 95%（2.5/97.5）；
- 吞吐非劣效用单侧 95% 下界（5% 分位）> 0.98；二项比例用 Clopper-Pearson 95%（alpha/2）；
- 多组比较 Holm（T3、T6 vs T0 两个比较）。

## 4. 判定规则

- T3 通过 = 单侧下界 > 0.98 且 rate35 点估计显著低于 T0（95% CI 不含 0）；
- C1-b 的“泛化成立” = 基线组出现 ≥3 次 HIGH 或 max stall ≥ 45 ms，且缓解组 rate35 = 0 或下降 ≥50%；
- 否则如实报告“未复现/不成立”。

## 5. BLOCKED 规则

- C2：若 tracefs 无 hrtimer 事件且无 bpftrace/perf，则只能用 sched_switch 观测“限流-唤醒”时刻；
  若连 sched_switch 也无法在不干扰主实验的情况下读取，则 BLOCKED；
- C3：若无 redis-server 且无网络安装，BLOCKED_NO_REDIS，交付 `redis_kit/`（脚本 + 协议 + 分析）；
- C4：若无第二台已授权主机/内核，BLOCKED_NEEDS_SECOND_HOST，交付 `cross_kernel_kit/`。

## 6. 时间与排除

- 总实验预算 4 h；优先 C1-a；
- pilot 排除；status != ok 排除并记录；
- 不因结果调整阈值或样本量。
