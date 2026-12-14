# cpu-quota-study-round4

第四轮：分层 CPU 配额长停顿的前瞻性盲预测验证。

- 预注册：`preregistration.md`、`frozen_config.json`、`SHA256SUMS_PRE.txt`
- 预测器：`predictor.py`（冻结）
- 控制器：`scripts/controller4.py`
- 评估：`analysis/eval4.py`（冻结的主分析）、`analysis/extra4.py`（补充统计）
- 图表：`analysis/figures4.py` → `figures/Page001.svg` … `Page010.svg`
- 报告：`reports/final_report.md`
- 打包：`scripts/make_raw_packages4.py`、`scripts/build_review4.sh`

## 复现

```bash
python3 scripts/controller4.py --plan configs/plan_p1.json --out data/raw/p1 \
    --frozen frozen_config.json --predictions predictions/predictions.jsonl
python3 analysis/eval4.py data/raw predictions/predictions.jsonl
python3 analysis/extra4.py
python3 analysis/figures4.py
```

附加实验（不计入主验证集）：

```bash
python3 scripts/stab4.py --condition keep_all    --out data/raw/stab_keep_all    --predictions predictions/stability.jsonl --frozen frozen_config.json
python3 scripts/stab4.py --condition keep_parent --out data/raw/stab_keep_parent --predictions predictions/stability.jsonl --frozen frozen_config.json
python3 scripts/stab4.py --condition fresh       --out data/raw/stab_fresh       --predictions predictions/stability.jsonl --frozen frozen_config.json
python3 analysis/stab_eval.py
```
