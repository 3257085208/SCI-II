# 06 — 原始数据独立核验、内核可观测性与机制证据（Task A1/B/C）

## 1. 原始数据独立核验（analysis/r19_verify.py + Linux x86_64 r19decode.so）

- 拉取所有B/D原始归档560文件：LEC-069 280文件650,334,141 bytes、LEC-058 280文件559,504,967 bytes（合计1,209,839,108 bytes≈1.13GiB），与两节点raw_index.csv逐文件SHA256/bytes比对bad=0。
- 对每节点B1/B2/B3/D四track重新解压、校验R19RAW1 SHA、按独立解码器重新计数/重建stage延迟分位并与windows.csv对比；8个audit JSON位于 audit/{node}_{track}_verify.json，摘要：

| 节点/track | runs | raw_rows | windows | mismatch_count | 最大stage p99误差ms |
|---|---:|---:|---:|---:|---:|
| LEC-069 b1_aa | 40 | 37,271,367 | 22,400 | 0 | 0.00097 |
| LEC-069 b2_monitor | 60 | 56,056,065 | 33,600 | 0 | 0.00088 |
| LEC-069 b3_switch | 140 | 47,032,089 | 23,800 | 0 | 0.00101 |
| LEC-069 d_screen | 40 | 37,401,213 | 22,400 | 0 | 0.00095 |
| LEC-058 b1_aa | 40 | 35,485,232 | 22,400 | 0 | 0.00089 |
| LEC-058 b2_monitor | 60 | 44,373,162 | 33,600 | 0 | 0.00085 |
| LEC-058 b3_switch | 140 | 25,008,945 | 23,800 | 0 | 0.00100 |
| LEC-058 d_screen | 40 | 35,564,266 | 22,400 | 0 | 0.00089 |

- 合计620个正式/探索B/D臂-run，raw请求记录318,192,339条；204,400窗；所有audit mismatch=0，stage p99重建误差≤0.00101ms（float32存储精度）。原始文件与日志全部保留；B2/B3在LEC-058的host异常是原始观测到的运行状态，不是raw损坏：同一归档解码计数/时间一致，异常在连续blocks内跨arms一致且与Closed16维持低延迟分离，非bit/计数器错误。verifier日志有pandas dtype warning（混合空值列）无统计影响。
- 早期B3切片全部由raw逐请求独立重算，不依赖原始分位缓存；结果见报告05 §4。raw_index按track拆分至 raw/<node>/<track>_raw_index.csv。

## 2. 内核可观测能力与安全限制（只读检查，未启用全局 tracing）

- 两节点只读预检：perf=0、bpftrace=0、trace-cmd=0、perf_event_open=0；/proc/sys/kernel/perf_event_paranoid=3。tracefs挂载且events/sched、events/timer存在，但启用tracepoint/ftrace事件是host全局操作（非per-cgroup隔离），可能影响同host其他租户/测量；按“禁止开启影响其他租户全局追踪”不启用。perf_event_open本次也无工具。因此**内核 throttle/解除throttle精确时间戳与sched event直接追踪为BLOCKED（能力/安全限制）**，不能声称观测到内核内部恢复时刻。
- 可安全获得：只读cgroup v2 cpu.stat（usage_usec,user_usec,system_usec,nr_periods,nr_throttled,throttled_usec,nr_bursts,burst_usec）与cpu.pressure（some/full avg10/avg60/avg300,total）；root与委派cgroup都可读。B1–B3/D runner在每run首尾记录cpu.stat字段；Task C额外以独立只读probe进程每5ms采样child cgroup cpu.stat+cpu.pressure并用CLOCK_MONOTONIC时间戳与事件绝对参考对齐（见§4）。这些都是内核暴露的cgroup记账/压力代理，不是内部tracepoint，解释需限定。

## 3. B阶段已有cgroup边界计数（运行均值；每run224s或68s）

| 阶段/主机/臂 | nr_throttled | throttled_s | nr_bursts / burst_s | usage_s |
|---|---:|---:|---:|---:|
| B1 LEC-069 H5-A / H5-B | 28,519 / 29,251 | 79.47 / 79.47 | 0/0 | 88.79/88.84 |
| B1 LEC-058 H5-A / H5-B | 29,268 / 29,401 | 80.60 / 80.91 | 0/0 | 89.26/89.25 |
| B2 LEC-069 M0/M1/M2/M3 | 28,754/29,433/28,180/28,094 | 79.58/79.13/79.20/78.43 | 0 | 88.42–88.67 |
| B3 LEC-069 S0/S1/S2/S3/S4/S5/S6 | 10,507/10,367/9,214/8,966/8,890/8,960/96 | 28.51/28.54/26.01/25.78/26.06/26.25/1.98 | 0/0/.55/.90/1.0/.90/0；burst_s .01–.04 | 32.03–32.50 |
| B3 LEC-058 S0/S1/S2/S3/S4/S5/S6 | 10,756/11,046/9,064/8,940/9,093/9,097/141 | 30.79/30.50/26.12/25.70/26.14/26.05/3.26 | 0/0/.8/.85/.85/.95/0 | 34.09–34.49 |
| D LEC-069 P0/P2/P4/P6/P7 | 21,294/18,762/22,253/28,575/24,646 | 64.31/55.91/65.46/79.27/73.85 | 20.3/1.5/74.8/0/.5；burst_s .71/.05/2.58/0/.02 | 88.4–91.3 |

- 同配置A/A的cgroup计数非常接近（H5-A/B差异<3%）；B3在LEC-069 S6固定H100仅96次throttled/1.98s，S0 H5约10507次/28.51s；S2–S5因prelude12s在H100，总throttle较S0少~0.7–2.5s（~2.5–9%），切回后仍受H5 throttle，代理计数一致。D P6保守/几乎不切换反而throttle最高79s；P2 busy_only在burst/H100期少throttle55.9s；与设计/性能取舍相容，但不能仅凭计数断言时延因果。

**对内核问题能回答与不能回答**：能回答已有cgroup统计显示H5运行几乎每224s有~2.8–2.9万次throttled、累计~79–81s（约36%墙钟）；H100几乎不throttle（1.98s/68s）；因此固定H100恢复慢不是“H100也throttle”。**不能**直接指出内核在切换到H5后第几毫秒解除throttle/哪种内核路径；我们只有用户态5ms采样+写回确认+延迟，且tracepoints不可用。§4给出5ms采样下计数/压力随切换的经验恢复轨迹，不冒充内核tracepoint。

## 4. Task C隔离cgroup计数/压力机制观察（补充实验，非性能确认）

### 4.1 执行、覆盖与质量
- 独立只读probe脚本 controllers/probe_cgroup.py 每~5ms读child cgroup cpu.stat（usage/user/system/nr_periods/nr_throttled/throttled_usec/nr_bursts/burst_usec）与cpu.pressure some avg10（尝试some/full total），CLOCK_MONOTONIC绝对ns；runs.csv存absolute_ref_ns，探针采样覆盖相对参考约-2s至68.6s；每run ~13,060–13,424 samples。
- 有效执行：LEC-069 track mechanism_probe_v2、LEC-058 track mechanism_probe_v2b各10/10臂-run rc0、0 failure/0重试；方案冻结 freeze/mechanism_plan*.json seed19021，S0–S4×2 blocks/host（S5/S6不在本补充方案）。原始raw20文件已全哈希校验bad=0并通过独立verifier：069 raw3,278,227请求/mismatch0；058 raw2,960,062/mismatch0（audit补充JSON）。
- 覆盖缺口（如实保留）：每个节点第一个run的probe文件缺失（探针进程启动早于tdir目录创建），因此18/20 probe文件（每节点9）；第一run的原始请求/runs/stages仍有效且没有用其补造探针。cpu.pressure解析bug仅some_avg10字段有效，some_total/full_avg10/full_total为空（解析下标错/异常）；不据此做full压力结论。v1/v2失败尝试见报告14，全部failures保留。

### 4.2 5ms采样下切换前后cgroup throttle/pressure轨迹（每节点2 blocks均值；单位：throttled_us/s与events/s，bin按Closed16开始=12s计）

| 臂/节点 | prelude 0–12s throttle µs/s | Closed 0–50ms | 100–200ms | 200–400ms | 400–500ms | 1–2s | 15–35s | prelude/steady events/s |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| S0 H5 LEC-069 | 249,016 | 411,788 | 472,393 | 456,389 | 376,823 | 431,189 | 436,470 | 99→167 |
| S1 H5写回 LEC-069 | 275,181 | 390,701 | 459,667 | 466,168 | 444,814 | 452,652 | 445,158 | 102→165 |
| S2 0ms切H5 LEC-069 | 0 | **764,493** | 509,272 | 485,299 | 500,317 | 453,511 | 452,556 | 0→144 |
| S3 +400ms LEC-069 | 0 | 0 | 171,250 | 166,829 | **595,740** | 456,899 | 457,517 | 0→153 |
| S4 +100ms LEC-069 | 116,409 | 0 | **676,754** | 486,105 | 453,936 | 448,824 | 450,432 | 5→164 |
| S0 H5 LEC-058 | 263,602 | 409,011 | 467,756 | 459,441 | 454,160 | 449,593 | 446,099 | 103→172 |
| S1 H5写回 LEC-058 | 258,943 | 393,993 | 489,128 | 487,074 | 448,578 | 452,805 | 453,278 | 97→162 |
| S2 0ms切H5 LEC-058 | 30,900 | **297,714** | 504,171 | 463,468 | 407,447 | 426,692 | 428,828 | 3→158 |
| S3 +400ms LEC-058 | 20,993 | 6,643 | 64,601 | 64,115 | **431,589** | 445,394 | 458,727 | 3→164 |
| S4 +100ms LEC-058 | 23,754 | 0 | **487,857** | 493,467 | 426,657 | 437,507 | 449,810 | 3→156 |

- 稳态H5（S0/S1）child throttle用量~0.43–0.47 s/s（每个1000ms墙钟约0.44–0.47s处于throttled；throttle事件~150–180/s，平均每事件~2.7–2.8ms，和child period5ms的周期tick一致；不是内核trace但为cgroup记账直接证据）。H100 prelude（S2–S4）多数为0或低throttle（0–0.12s/s；B200开放负载未持续吃满），Closed16在延迟切换臂的H100早期段出现~0.06–0.17s/s（parent/H100 period下的throttle，尤其S3 AMD 100–400ms），说明H100早期段也不是绝对零throttle。
- 切换后：S2立即写H5在0–50ms已出现高throttle率（AMD764,493µs/s、Intel297,714µs/s）；S4+100ms在100–200ms升到676,754/487,857µs/s；S3+400ms在400–500ms出现595,740/431,589µs/s；随后~1s内均到H5稳态~0.43–0.47s/s。S1每400ms同值写回下throttle轨迹与S0同量级（prelude/closed/steady差<~10%），与B3性能无持续恶化相容。
- **首个切换后cgroup throttle计数正增量（post-write）**：11个有probe的切换run（S2 3/S3 4/S4 4）：延迟中位39.23ms（均值42.9ms，min4.69ms，max92.76ms；各臂合并中位：S2=42.28ms [n=3,30.83–65.85]，S3=40.73ms [n=4,4.69–60.30]，S4=37.95ms [n=4,17.75–92.76]）。但8/11事件在写前300ms内本就有H100/parent/period边界正增量（写前d_nr 0–3次），所以此“首个正增量”只是5ms采样下观测到的下一次记账变化，不能当作切换后内核解除/开始throttle的精确时刻。采样间隔中位5.21ms(AMD)/5.43ms(Intel)，cumulative计数周期更新+采样抖动均可贡献数十ms；**我们只报告“数十ms量级内可见throttle记账变化；范围约5–93ms；不能分辨内核精确tick/解除时刻”**。
- some_avg10：H5 S0 prelude~11.6/12.1%，closed早期~18.3/19.2%，后段升至~48.5%；S2初始H100 prelude~2.0/2.2%后逐步追上；反映长平均压力，不是即时解除证据（且some_total/full字段因解析bug缺）。

### 4.3 对内核问题的最终答复边界
- 能直接观察到的事实是**cgroup记账层面的节流行为时间序列**：H5稳态throttle~150–180次/s、间隔一致(period5ms)、约2.7–2.8ms/次；写回H5后几十ms内cgroup throttle率升到稳态；固定H100不会出现H5那样高频节流。
- **不能**给出“内核在第X毫秒由哪条函数解除throttle”或“dispatch/reply路径内部时间”的精确结论：当前无perf/bpftrace/trace-cmd且为租户安全未启用全局tracepoint；只有5ms读计数的代理轨迹+用户态切换/唤醒/延迟。任务要求安全检查正确，因此该内核细粒度问题标记为BLOCKED/PROXY-ONLY而非伪造答案。