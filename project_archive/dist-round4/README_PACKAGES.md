# Round-4 交付包索引

## review.zip（0.25 MB）

- `preregistration.md`、`frozen_config.json`、`SHA256SUMS_PRE.txt`：预注册与冻结
- `predictions/`：`predictions.jsonl`（主实验 260 轮，实验期间写入未修改）、`stability.jsonl`、`pilot_predictions.jsonl`、`invalid_p1_predictions.jsonl`（排除批次）
- `reports/final_report.md`：中文总报告
- `figures/Page001.svg` … `Page010.svg`：英文矢量图
- `data/processed/`：`runs4.csv`（260 轮逐轮指标）、`metrics4.json`（冻结主分析）、`metrics_extra.json`（窗口表/风险比/Fisher/McNemar）、`stability.csv`
- `src/`、`scripts/`、`analysis/`、`configs/`、`environment/`、`logs/`

## raw 分包（均 ≤25 MB，可独立解压）

- `raw_invalid_p1_part01.zip` — 0.69 MB (OK)
- `raw_p1_part01.zip` — 21.03 MB (OK)
- `raw_p1_part02.zip` — 16.96 MB (OK)
- `raw_p2_part01.zip` — 20.70 MB (OK)
- `raw_p2_part02.zip` — 17.37 MB (OK)
- `raw_p3_part01.zip` — 20.81 MB (OK)
- `raw_p3_part02.zip` — 13.31 MB (OK)
- `raw_pilot_pre_freeze_part01.zip` — 1.29 MB (OK)
- `raw_predictions.zip` — 0.02 MB (OK)
- `raw_stab_fresh_part01.zip` — 4.28 MB (OK)
- `raw_stab_keep_all_part01.zip` — 4.25 MB (OK)
- `raw_stab_keep_parent_part01.zip` — 4.26 MB (OK)

## 还原

```bash
mkdir -p cpu-quota-study-round4 && cd cpu-quota-study-round4
unzip /path/to/raw_p1_part01.zip && unzip /path/to/raw_p1_part02.zip
# 其余同理；解压后得到 data/raw/p1|p2|p3|stab_*、predictions/、data/pilot_pre_freeze/、data/invalid_p1/
shasum -a 256 -c SHA256SUMS.txt
```

## 说明

- `raw_pilot_pre_freeze_part01.zip`：冻结前的 3 轮预实验（不计入验证）；
- `raw_invalid_p1_part01.zip`：首次启动时控制器文件放错目录导致的 2 轮作废批次（保留，不计入）；
- `raw_predictions.zip`：predictions 目录的独立副本；
- 主验证集仅包含 `raw_p1/p2/p3` 三个包中的 260 轮。
