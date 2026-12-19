# 07 — 候选控制器设计、合成反例与历史特征回放（Task D 设计与预筛）

本报告对应 protocols/PROTOCOL_D_SCREEN.md 与 controllers/fast_harness/。设计原则：默认H5，只用部署时实际可得的发送/回复/在途时间；不使用阶段标签、计划、未来到达/完成时间、隐藏分类信息或已知实验序列硬编码。P3–P7在独立copy of harness（fast_harness）中实现，不修改已冻结的B阶段harness（B1–B3运行使用的是commit eddea0e的代码，未受此文件影响）。

## 1. 候选定义（冻结参数见 PROTOCOL_D_SCREEN.md）

| ID | 控制器 | 决策间隔 / 观测窗 | 规则 |
|---|---|---|---|
| P0 | Original | 400/400ms | 原Round17规则：active/rate/cv门限，默认H5；H5->H100后cooldown1，H100->H530. |
| P1 | Sparse | 400/400ms | Original + active<=0.72强制want H100. |
| P2 | busy_only_400 | 400/400ms | want=H100 iff busy<0.95；cooldown保留（回退3，进入1）. |
| P3 | busy_only_200 | 200/200ms | 同一阈值与cooldown，决策每200ms，busy为精确trailing 200ms在途时间占比. |
| P4 | busy_only_100 | 100/100ms | 同上，100ms. |
| P5 | busy_only_50 | 50/50ms | 同上，50ms. |
| P6 | Asymmetric fast fallback | 100/100ms | 默认H5；b>=0.95且当前H100则立即回退（不等待400ms）；仅连续3个tick b<=0.80且rate>=1500rps才H5->H100；进入cooldown1，回退cooldown3；不因unknown状态贸然进入H100. |
| P7 | Conservative | 400/400ms | 默认H5；b>=0.95且当前H100回退H5，cooldown4；仅连续5个tick(2s) b<=0.65且rate>=1500rps才进入H100，进入cooldown2；否则保持H5. |

busy定义严格为“至少一个请求在途的时间占观测窗比例”，来自实际发送/回复事件时间（RollingBusy按区间重叠精确计算，非仅窗口末采样）；rate为同一观测窗内实际发送请求数/窗长。P6/P7中的boundary条件只阻止在仍有积压时升级，不阻止饱和时快速回退。所有候选以H5开始；Guard仅在实验记录中做独立影子，不驱动live。

## 2. 合成反例（10场景，50ms细粒度，60s；仅为逻辑/稳定性筛选，不是真实延迟收益）

输出 processed/replay_synthetic_summary.csv（10场景×8候选=80行）与 replay_synthetic_design.json；seed19019；场景定义见代码 scenarios()。开关次数（switches）主表：

| 场景 | P0 | P1 | P2 | P3 | P4 | P5 | P6 | P7 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| sparse_open | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| persistent_closed | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| closed_think | 0 | 0 | 1 | 1 | 1 | 1 | 1 | 0 |
| overlapping_bursts | 1 | 1 | 1 | 1 | 137 | 207 | 137 | 1 |
| random_bursts | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| poisson | 1 | 1 | 1 | 1 | 1 | 5 | 1 | 1 |
| long_idle | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| sudden_end | 3 | 3 | 3 | 3 | 3 | 3 | 0 | 0 |
| rapid_alternate | 1 | 1 | 1 | 99 | 152 | 299 | 8 | 1 |
| light_load | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |

- 纯逻辑反例显示：在重叠突发/快速交替下，只用单窗口硬阈值且每50/100/200ms决策的 P3–P5 容易在阈值附近振荡；P4/P5在overlapping_bursts/rapid_alternate开关达百余至299次。P6的快速回退若无更长升级确认/退避，在overlapping_bursts也出现137次振荡；P7的5窗2s确认+cooldown最稳定（所有场景0–1次）。这只说明状态机稳定性，不说明真实系统延迟/吞吐更优；真实筛选必须实测。
- P6/P7在persistent_closed/closed_think保持H5（h100_frac=0），符合保守预期；P3–P5在closed_think等场景由于短窗接近/超过阈值会短暂进入H100再回退（详见CSV），需实机验证其代价。
- 10个合成场景包括用户列出的全部10类（稀疏开放、持续高并发闭环、思考时间闭环、重叠突发、随机突发、Poisson、长空闲、突发突停、快速交替、轻量负载）。合成到达/服务抽象并未校准到实际系统时延，因此不能用来估算ms级p99收益。

## 3. 历史特征回放（仅逻辑一致性，不是反事实延迟）

processed/replay_historical_features.csv：将P0/P1/P2规则回放到Round18每窗记录的400ms在线特征（active_slot_frac/sched_rps/slot_cv/busy/boundary），与记录的目标设置比较。验证：P0回放到Original记录目标一致率99.93%/99.91%（两机，11200窗）；P1回放到Sparse为100%/100%；P2回放到busy_only为100%/100%。其他组合一致率较低（0.78–0.94），符合规则不同预期。此回放仅验证已冻结P0–P2状态机和记录字段一致性；**不用于声称任何反事实CPU切换或延迟收益**，因为历史请求时间线是在实际控制动作下产生的，轨迹本身会随动作改变。P3–P7的短窗特征无法从已记录的400ms windows恢复，不能进行反事实回放；只能通过真实在线筛选测试。

## 4. 预注册筛选门槛与后续

REAL screening计划 freeze/d_screen_plan.json：每机4完整配对区组×10臂（8候选P0–P7 + 同时段固定H5/H100对照），共80臂-run/host；冻结前未看任何D数据。门槛已写入PROTOCOL_D_SCREEN.md：两机数据完整、Closed16 p99 vs同时段固定H5点估计<=1.05且vs Original<1.00、完成率>=0.98、突发p99不差于H5>5%、Closed16稳态H100窗口<=5%、无未恢复闭环、切换<=10/run、控制器决策均值<=5us且线程CPU不高于H5 5%等；不合格则不做正式验证并输出负面结果；最多一个candidate进E，且E需独立冻结/效度门槛。真实筛选结果与门槛逐项判定将写入报告08。
