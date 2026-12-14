# 00 历史数据审计（D0）

审计范围：LEC-005（本机）上的 5A/5B/6 原始目录；6B 的四节点数据（LEC-069/058 已拉取，039/018 在节点）。
判定标准：

| 状态 | 含义 |
|------|------|
| RAW_VERIFIED | load.bin + run.json 齐备，可直接复算 |
| PROCESSED_ONLY | 只有汇总/JSON，原始逐请求或 load.bin 不在交付包内 |
| INCOMPLETE_METADATA | 有测量文件但缺 run.json（不得补造） |
| MISSING | 找不到 |
| REPORT_ONLY | 仅报告提及 |

## 1. 汇总（`data/historical_manifest.csv`，518 条）

| 轮次 | RAW_VERIFIED | INCOMPLETE_METADATA | 说明 |
|------|--------------|---------------------|------|
| 5A | 48 | 0 | 全部齐备 |
| 5B | 306 | 72 | B1 的 72 个 run 缺 run.json（有 load.bin/load.meta） |
| 6 | 91 | 1 | **c1b_00P40base 缺 run.json**（与交接记录一致） |

## 2. 用户指出的两个具体问题

1. **5B c0089 缺 run.json**：确认属于 B1 批次；该批次 72 个 run 均无 run.json，
   元数据只能从 `load.meta` 与 `run.json` 之外的记录恢复 → 标记 INCOMPLETE_METADATA；
2. **6 c1b_00P40base 缺 run.json**：确认存在（C1-b 唯一一个 run，因预算停止），
   测量文件在，元数据缺失 → INCOMPLETE_METADATA；不补造。

## 3. 6B 四节点材料清单

| 材料 | 状态 | 位置 |
|------|------|------|
| LEC-069 原始 120 run | RAW_VERIFIED（已打包 9 卷） | round6b_dist/raw_c4_lec069_part01–09 |
| LEC-058 原始 120 run | RAW_VERIFIED（在节点，7B 本轮打包） | /root/r6b/data/raw |
| LEC-039 原始 80 run | RAW_VERIFIED（在节点，本轮打包） | 同上 |
| LEC-018 原始 80 run | RAW_VERIFIED（在节点，本轮打包） | 同上 |
| Redis pilot/verify 逐请求 | RAW_VERIFIED | round6_unblocked/data/redis + 本轮 D1 |
| Redis 客户端/服务器配置 | 源码齐备 | round6/redis_kit、round7/scripts |
| 跨平台 runner | 齐备 | round6/scripts/runner6.py、round7/scripts/runner7.py |
| 计划与种子 | 齐备 | round6/plans、round7/plans |
| affinity | RAW_VERIFIED（load.meta `cpu=0`；run.json 的 1 s 快照） | 各 run 目录 |
| 内核/CPU/cgroup | environment/env_check.txt + 各节点 uname | — |
| 冻结文件与哈希 | 齐备 | round5b/SHA256SUMS_PRE.txt、round6/frozen_config.json、round7/frozen_config.json |

## 4. 结论

- 没有任何 MISSING 的正式实验；
- 73 个 INCOMPLETE_METADATA 均已标注，未补造；
- 5B 的 B1 批次元数据缺失会影响“B1 分箱准确率”的可复核性，但不影响 5B 的 B4/B5 主结论。
