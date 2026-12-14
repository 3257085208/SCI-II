# Round 8 交付包索引

## 顶层包

| 包 | 内容 |
|----|------|
| `round8_preflight.zip` | 预注册、冻结配置、双侧哈希、plans、客户端、pilot（冻结 01:06:58Z） |
| `round7_d1_01_anomaly.zip` | d1_01T0/T6 全部原始数据（含 requests/statmon/trial.json） |
| `audit_sample.zip` | 审计样本：F1 区组 00/20、F2 区组 00、F3c16 区组 00/20、d1_01 异常 |
| `review_round8.zip` | 报告 00–19、源码、分析、plans、数据 CSV、图 SVG+PDF、冻结文件 |

## 原始数据（`raw/<节点>/`）

| 目录 | 实验 | run 数 |
|------|------|--------|
| `raw/069` | F1 异步突发、F2 串行、F4 泊松、F6 原生 GET | 80 + 40 + 40 + 20 |
| `raw/058` | F3 闭环（1/4/16/32）、F1-rep 外部复现 | 140 + 40 |

每个分包 ≤20 MB，独立可解压。

## 数据表

- `data/all_runs.csv`、`all_blocks.csv`、`paired_results.csv`、`interaction_effects.csv`、
  `latency_decomposition.csv`、`throughput_results.csv`、`protocol_deviations.csv`、
  `exclusions.csv`、`raw_manifest.csv`（在 review 包内或由 build_tables.py 生成）。

## 安全

- 不含地址、端口、凭据；节点以 LEC-* 引用；Redis 仅回环。

## 审计样本的说明

审计样本区组（F1 00/20、F2 00、F3c16 00/20）由确定性规则选取，**未在测量前冻结**——
这是本轮的一个方案偏离，已记录在 `reports/14_negative_results.md` 与 `protocol_deviations.csv`。

## 校验

```bash
shasum -a 256 -c SHA256SUMS.txt
```