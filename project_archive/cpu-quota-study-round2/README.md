# cpu-quota-study-round2

第二轮：Linux 分层 CPU 配额下周期性停顿模式的复现与机制验证（Phase 7–11）。

## 1. 与第一轮的关系

- 第一轮项目：`../cpu-quota-study/`（231 轮实测，全部保留，未修改）。
- 本轮只新增目录与数据；第一轮原始数据仅被只读访问（Phase 7 审计）。
- 本轮实验服务器：107.150.7.198:2828，Debian 12 / Linux 6.18.37-x64v3-xanmod1 / 2 vCPU KVM / cgroup v2。

## 2. 目录

```
cpu-quota-study-round2/
├── README.md
├── environment/            环境复核（本轮）
├── src/                    cpu_load2.c（多窗口负载）、app_server.c（Phase 11 服务）
├── configs/                各阶段计划 JSON（含随机种子）
├── scripts/                controller2.py、trace_run.py、app_experiment.py、loadgen.py、build_configs2.py
├── data/
│   ├── raw/<batch>/       每轮 load.bin / load.meta / load.marks / run.json / statmon.tsv
│   ├── processed/         指标 CSV、审计 JSON
│   └── metadata/          批次清单
├── traces/                sched_switch 原始跟踪
├── analysis/              审计、模式分类、统计、图表
├── figures/               Page001.svg …
├── reports/               Phase 7 审计、最终中文报告
├── logs/                  批次日志
└── packages/              review.zip 与分包
```

## 3. 关键方法

- 负载 `cpu_load2.c`：单线程、绑定 CPU 0、固定 65536 次迭代采样一次 CLOCK_MONOTONIC_RAW 与
  CLOCK_THREAD_CPUTIME_ID；支持 `--cycles K` 在**同一进程**内做多个测量窗口（Phase 8 D 组、Phase 10 长期）。
- 控制器 `controller2.py`：每轮独立 run_id，构建 `/sys/fs/cgroup/cqstudy2/<run>/parent/child`，
  支持六种初始化策略：
  - A 每轮新建父子 cgroup
  - B 保留父级、每轮新建子级
  - C 保留父子、只重启负载
  - D 保留父子与负载，进程内部切换窗口
  - E 父级先运行（受 cgroup v2 no-internal-process 限制，实测返回 EOPNOTSUPP，记录为不可用）
  - F cgroup 创建后等待 W ms 再启动负载
  - G **延迟写入父级 cpu.max**（相位控制：写入时若 timer 未激活，则以其时刻重新锚定周期）
- 模式判定 `analysis/patterns.py`：按 5 s 窗口内的停顿长度分布分类 normal / asym / long，
  并保留全部连续指标（不使用单一最大值定性）。

## 4. 复现

```bash
# 服务器端（Python 使用第一轮的 standalone 解释器）
PY=/root/cpu-quota-study/tools/python/bin/python3
cd /root/cpu-quota-study-round2
$PY scripts/controller2.py --plan configs/phase8_screen.json --out data/raw/p8_screen --monitor
$PY scripts/controller2.py --plan configs/phase9_sweep.json  --out data/raw/p9_sweep --monitor
$PY scripts/controller2.py --plan configs/phase10_periods.json --out data/raw/p10_periods --monitor
$PY scripts/controller2.py --plan configs/phase10_quotas.json  --out data/raw/p10_quotas --monitor
$PY scripts/controller2.py --plan configs/phase10_layers.json  --out data/raw/p10_layers --monitor
$PY scripts/trace_run.py --out traces/normal01 --id tr_normal01
$PY scripts/app_experiment.py --rate 100 --duration 20 --out data/raw/p11_app/r1
```

分析：

```bash
python3 analysis/audit.py            # Phase 7（读取 ../cpu-quota-study/data/raw）
python3 analysis/analyze_runs.py data/raw/p8_screen data/processed/p8_screen.csv
python3 analysis/figures.py          # 生成 figures/PageXXX.svg
```

## 5. 数据与统计单位

- 每轮实验（run_id）是主要统计单位；同一轮内的数万个时间戳不作为独立样本。
- 所有批次保存随机种子与执行顺序（`plan_executed.json`）。
- 失败轮次保留在 `run.json` 并记录原因。

## 6. 结果与交付

- 实验报告：`reports/final_report.md`（中文，含 RQ1–RQ6 结论与证据分级）
- Phase 7 审计：`reports/phase7_audit.md`
- 图表：`figures/Page001.svg` … `Page015.svg`
- 每轮指标：`data/processed/*.csv`
- 原始数据分包与 review 包：见 `../dist-round2/README_PACKAGES.md`

