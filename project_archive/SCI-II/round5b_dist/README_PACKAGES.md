# Round 5B 交付包索引

## review.zip

包含：预注册与冻结（`preregistration.md`、`frozen_config.json` v1/v2、`SHA256SUMS_PRE.txt`）、
`plans/`、`scripts/`（runner/freeze/package/make_b5_plan）、`models/`（M0/M1/M2）、
`analysis/`（metrics、B1/B2/B4/B5 分析、候选选择、绘图）、`reports/00–13`、
`figures/Page001–008.svg` 与 `.pdf`、`data/processed/`、`selected_config.json`、pilot 数据。

## raw 数据包（每个 ≤25 MB，独立可解压）

| 包 | 内容 |
|----|------|
| `raw_boundary_part*.zip` | B1 全部候选（c*/r*）的 statmon 与 load.bin（被拒绝候选无 load.bin） |
| `raw_intervention_part*.zip` | B4 的 160 个 run |
| `raw_validation_part*.zip` | B5 的 120 个 run |

每个 run 目录含 `load.bin`、`warm.bin`、`statmon.tsv`、`run.json`；
B1 另有 `candidates.csv`（全部候选的相位与采纳状态）。

## 校验

```bash
shasum -a 256 -c SHA256SUMS.txt
unzip -t review.zip
```

## 说明

- 原始实验数据与模拟数据分离：模拟不落盘，由 `models/*.py` 确定性重放；
- 服务器时钟比分析主机慢约 543 s，`run.json` 时间戳需换算；
- pilot 数据（`data/raw/pilot*`）仅用于程序验证，不参与统计。