# Round 5A 交付包索引

## review.zip（196 KB）

包含：`preregistration.md`、`frozen_config.json`、`SHA256SUMS_PRE.txt`、`README.md`、
`models/`（M0/M1/M2 + 测试）、`analysis/`（7 个脚本）、`reports/01–09`、`figures/Page001–005.svg`、
`data/processed/r5a_reanalysis.csv`、`data/plan_r5a.json`、`scripts/controller5a.py`、
`predictions/predictions.jsonl`、`data/historical/round4_reanalysis.csv`、`data/historical/fair_v6.18_full.c`。

## raw 数据包（每包 ≤40 MB）

| 包 | 内容 |
|----|------|
| `raw_round5a_part01.zip` | A5 r000–r023（24 个 run） |
| `raw_round5a_part02.zip` | A5 r024–r047（24 个 run） |

每个 run 目录含 `load.bin`、`warm.bin`、`statmon.tsv`、`run.json`。

**原始实验数据与模拟数据分离**：模拟结果不落盘（由 `models/*.py` 确定性重放），
因此不存在“模拟原始数据”包；所有 raw 包都是真实实验数据。

## 校验

```bash
shasum -a 256 -c SHA256SUMS.txt
unzip -t review.zip && unzip -t raw_round5a_part01.zip && unzip -t raw_round5a_part02.zip
```