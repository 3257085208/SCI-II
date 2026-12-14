# cpu-quota-study

分层 cgroup v2 CPU 配额下的执行历史与性能差异实验。

研究问题：当父级与子级 CPU 配额同时生效（父 50 ms/100 ms，子 25 ms/50 ms，均为单核 50%），
是否会出现与“进程启动前是持续运行还是空闲”相关的持续性性能差异？理论离散模型的预测是
（运行 25 ms → 稳态最长停顿 25 ms；空闲 25 ms → 稳态最长停顿 50 ms），本项目用 Linux 内核实测检验它，
并寻找其他未预期的异常。

最终研究报告：[reports/research_report_zh.md](reports/research_report_zh.md)（中文，569 行，含全部结论与 8 个问题的回答）。
图表：[figures/Page001.svg](figures/Page001.svg) … `Page011.svg`。

## 1. 目录结构

```
cpu-quota-study/
├── README.md                 本文件：环境、方法、复现步骤
├── environment/              第一阶段环境检查（原始输出 + 中文报告）
├── src/                      C 工作负载源码与静态二进制
├── scripts/                  控制器、批次脚本、环境检查、ftrace 交叉验证
├── configs/                  各阶段实验计划（JSON，含随机种子）
├── data/raw/                 每轮实验的原始数据（只增不改）
│   ├── <phase>/rNNNN/load.meta   本轮参数、校准、时间戳、校验和
│   ├── <phase>/rNNNN/load.bin    采样序列（16 字节/样本：t_raw, t_cpu）
│   ├── <phase>/rNNNN/run.json    控制器记录的 cpu.stat、/proc/stat 等
│   └── <phase>/rNNNN/statmon.tsv 1 ms 独立 cpu.stat 采样（可选）
├── data/processed/           指标 CSV、模型结果 JSON
├── analysis/                 分析库、模型、图表生成
├── figures/                  SVG 图表（Page001.svg …）
├── logs/                     控制器日志
└── reports/                  中文研究报告
```

## 2. 测量环境

- 主机：107.150.7.198:2828（root），Debian 12，内核 6.18.37-x64v3-xanmod1，2 vCPU（Xeon 8168），KVM。
- cgroup v2（unified），cpu controller 可用；系统无既有 cpu.max 配额；steal ≈ 0.02%。
- **无 PSI**（/proc/pressure 不存在），**无 gcc/python3**（基础镜像未安装，本实验未改动系统）。

详见 [environment/environment_report.md](environment/environment_report.md)。

## 3. 工具链（不修改被测系统）

- C 工作负载 [src/cpu_load.c](src/cpu_load.c)：单线程、绑定单个逻辑 CPU、固定计算块（65536 次 xorshift64
  迭代）后采样一次 `CLOCK_MONOTONIC_RAW` 与 `CLOCK_THREAD_CPUTIME_ID`，样本先存内存、测量结束后一次性落盘。
  自带校验和，防止编译器消除计算。
- 交叉编译（分析工作站）：
  ```
  zig cc -target x86_64-linux-musl -O2 -static -o cpu_load.elf src/cpu_load.c
  ```
- Python 控制器 [scripts/controller.py](scripts/controller.py)：创建 `/sys/fs/cgroup/cqstudy/<run>/parent/child`，
  逐级开启 cpu controller，写入两级 cpu.max，启动负载（负载自行 attach 到 child），记录前后 cpu.stat /
  /proc/stat / loadavg，超时与 finally 清理。控制器使用 python-build-standalone 3.12 运行，
  解压于 `tools/python`，不进入系统路径。

## 4. 复现步骤

```bash
# 0) 环境检查（只读）
ssh -p 2828 root@107.150.7.198 'bash /root/cpu-quota-study/scripts/env_check.sh' > env.txt

# 1) 上传源码与脚本（见 scripts/README 说明）
scp -P 2828 src/cpu_load.elf root@host:/root/cpu-quota-study/src/
scp -P 2828 scripts/*.py scripts/*.sh root@host:/root/cpu-quota-study/scripts/
scp -P 2828 analysis/*.py root@host:/root/cpu-quota-study/analysis/
scp -P 2828 configs/*.json root@host:/root/cpu-quota-study/configs/

# 2) 单批次运行（--out 目录必须不存在，防止覆盖原始数据）
./tools/python/bin/python3 scripts/controller.py \
    --plan configs/base.json --out data/raw/base_b1 --monitor --clean

# 3) 指标提取
./tools/python/bin/python3 analysis/analyze.py data/raw/base_b1 data/processed/base_b1

# 4) 图表（依赖仅 python3 标准库）
./tools/python/bin/python3 analysis/figures.py data/processed data/raw/base_b1 figures
```

批次脚本：`scripts/batch.sh`（基础+历史+周期）、`scripts/batch2.sh`（复核批次）、
`scripts/ftrace_check.sh`（sched_switch 交叉验证）。

## 5. 实验阶段

| 阶段 | 计划文件 | 内容 |
|------|----------|------|
| 基础对照 | `configs/base.json` | A–I 九种配额组合 × 5 轮 × 20 s，随机顺序（种子 20261213） |
| 历史状态 | `configs/phase4_history.json` | 配置 D 下前置空闲 0–200 ms 共 18 档 + 5 种历史行为，先筛后复 |
| 周期组合 | `configs/phase5_cycles.json` | 父 50 ms/100 ms 固定，子周期 10–200 ms 共 21 档 × 3 轮 |
| 相位探针 | `configs/phase6_probe.json` | warmup 3000/3025/3050/3075/3100 ms，检验测量起点相位是否可控 |
| 异常复核 | `configs/phase6_verify.json` | D(空闲 0/25/50 ms) 与 B 各 20 轮独立重复 |
| 交叉验证 | `scripts/ftrace_check.sh` | sched_switch tracepoint 记录线程上下 CPU，与自记时间戳比对 |

每轮均记录：实际参数（回读 cpu.max）、随机顺序、时间、内核版本、代码版本（C 源码 version 字段 + 校验和）、
种子、父/子 cpu.stat（nr_periods / nr_throttled / throttled_usec / usage_usec）、steal、上下文切换数。

## 6. 数据格式

`load.meta`：key=value 文本，含 `raw_start/raw_warm_end/raw_meas_start/raw_meas_end`（MONOTONIC_RAW 纳秒）、
`iters_per_sample`、`ns_per_iter`、`timer_overhead_*`、`checksum`。

`load.bin`：小端 `uint64 t_raw`、`uint64 t_cpu` 连续排列，每个记录是一次采样。

`run.json`：本轮 spec、实际回读的 cpu.max、父/子 cpu.stat 前后值、/proc/stat 前后值、状态与错误。

## 7. 指标定义

- CPU 使用率：`Σ(t_cpu 增量) / Σ(t_raw 增量)`。
- 停顿（stall）：相邻采样间“线程不在 CPU 上”的时间 > 1 ms 的一段，长度 = 墙钟增量 − 线程 CPU 增量。
- 最大停顿：所有停顿段长度的最大值；P99/P99.9 为采样间隔（含停顿）的分位数。
- 吞吐量：完成计算单位数 / 测量窗口墙钟时间；同时报告实测 `ns/iter` 以标识客户机有效主频差异。

## 8. 已知限制

1. 无 PSI，停顿证据来自负载自记时钟、cpu.stat 与 sched_switch 交叉验证。
2. cgroup v2 的 period timer 在 cgroup 空闲时会停表并在下次入队时重新锚定，因此“进程启动时间”不等于
   “预算补充相位”；本报告把相位当作被测量而不是被假设，并单独给出相位探针结果。
3. 客户机实测每次迭代耗时在 2.2–6.2 ns 之间变化（宿主机调度/频率），因此吞吐量对比需结合该指标解读。
4. 内核为 XanMod 变体，机制解释以实测与官方文档为准，除非另行核对对应源码。
