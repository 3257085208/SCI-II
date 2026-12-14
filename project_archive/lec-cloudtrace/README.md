# LEC-CloudTrace-001 数据包

统一科研采集程序（Python + Perl 双实现，同一整数内核）+ 8 项验收 + 12 台节点 10 分钟并行试运行。

## 结构

| 路径 | 内容 |
|---|---|
| `REPORT.md` | 验收报告：结论、程序、节点、8 项验收、试运行统计、开销、异常、长期采集判断 |
| `nodes.csv` | 12 节点清单、分组（x86 主组 / ARM 验证组）、角色、时钟精度 |
| `overhead.csv` | 每节点采样数、丢失率、占空比、采样器 CPU、RSS、落盘量 |
| `src/lec_trace.py` | Python 采集器（ns 时钟：CLOCK_MONOTONIC + CLOCK_THREAD_CPUTIME_ID） |
| `src/lec_trace.pl` | Perl 采集器（无 Python 节点的降级实现，10 ms 时钟，已在 meta 声明） |
| `src/ack_probe.py` / `.pl` | 验收探针：固定工作量内核、忙循环 CPU 计时 |
| `data/<节点>/trace.jsonl` | 各节点 10 分钟原始数据，append-only，一条一行 JSON |
| `data/trial_stats.json` / `.csv` | 试运行统计 |
| `acceptance/acceptance_report.json` | 8 项验收原始结果（逐节点） |
| `work/` | 验收、试运行、分析、报表脚本（可复现） |

## 数据格式

单文件流，`type` 字段区分：

- `meta`：节点、架构、内核、vCPU、实现版本、时钟精度、cgroup 信息、探测参数、该机参考基准
- `passive`：每 100 ms 一条，含单调/实时时间戳、`dt_ns`、`/proc/stat` 原始与增量、PSI、cgroup、自身 CPU/RSS/IO
- `probe`：主动探测，含 `iters`、`digest`、`wall_ns`、`thread_ns`、`ns_per_iter`、`units_per_cpu_s`
- `note`：异常（如节拍重同步），不吞异常
- `stop`：收尾统计（样本数、探测数、占空比、写错误）

## 复现

```bash
python3 work/acceptance.py    # 8 项验收（会向 12 台发放探针并跑 20s 采集）
python3 work/run_trial.py     # 10 分钟并行试采 + 取回原始数据 + 清理远端
python3 work/analyze.py       # 统计 → data/trial_stats.json/csv
python3 work/report.py        # → REPORT.md / nodes.csv / overhead.csv
```

## 注意

- 仅使用经确认的 11 台闲置候选 + LEC-056；生产、业务、网络基础设施节点未被访问。
- 全程只读：未安装软件、未改配置、未启停业务服务；试采结束后远端临时目录已删除，无残留进程。
- 数据含主机名与 IP，属内部资料；不含口令与私钥。
- perl-lite 节点（LEC-005/021/038/070/073）为 10 ms 时钟，单次探测精度受限，跨节点比较请用聚合统计。
