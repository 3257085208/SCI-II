# Round 7 / 7 Plus 交付包索引

## 顶层包

| 包 | 大小 | 内容 |
|----|------|------|
| `round7_preflight.zip` | 10 KB | 预注册、冻结配置、双侧哈希、plans、客户端、pilot（冻结 16:54:44Z） |
| `round7plus_extension_preflight.zip` | — | 扩展预注册与独立冻结（17:13:43Z） |
| `review_round7.zip` | 2.5 MB | 报告 00–17、脚本、分析、plans、数据 CSV、图 SVG+PDF、冻结文件、环境 |
| `review_round7plus.zip` | 40 KB | 扩展报告、plans、数据 |

## 原始数据（`raw/<节点>/`，共 72 个分包，≤18 MB/包）

| 目录 | 实验 | run 数 |
|------|------|--------|
| `raw/069` | D1 突发开环 + D2 闭环 | 80 + 20 |
| `raw/058` | D3 拓扑 + D4 配额 | 90 + 60 |
| `raw/005` | E1 统一区组 + E2 相位扫描 | 100 + 200 |
| `raw/039` | E4 间歇 + E5 长时间 | 60 + 5 |
| `raw/018` | E3b 配额×周期矩阵 | 106 完成（含 14 个部分） |

**合计 737 个 run/trial 目录**（含 14 个 E3b 未完成 run 的元数据）。

## 数据完整性

- `data/all_runs.csv`（720 行逐 run 指标）、`data/all_blocks.csv`、`data/raw_manifest.csv`（524 行）、
  `data/exclusions.csv`、`data/protocol_deviations.csv`、`data/platform_summary.csv`、
  `data/quota_period_matrix.csv`、`data/cross_platform_summary.csv`、`data/long_term_stability.csv`、
  `data/intermittent_workloads.csv`、`data/all_nodes_summary.csv`；
- 历史审计 518 run：431 RAW_VERIFIED / 73 INCOMPLETE_METADATA / 0 MISSING。

## 安全

- 全部交付文件不含地址、端口、凭据（已扫描确认）；节点仅以 LEC-* 引用；
- Redis 仅绑定回环地址。

## 校验

```bash
shasum -a 256 -c SHA256SUMS.txt
unzip -t review_round7.zip
```

## 已知问题

- E3（首版矩阵）作废，原因见 `reports/11_negative_results.md` 11.4；E3 原始数据未包含（保留在 LEC-018）；
- D1 缺 1 个 T6 trial（19/20）；
- E5 仅 5 次 300 s 运行。