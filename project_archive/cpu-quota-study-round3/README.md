# cpu-quota-study-round3

第三轮：分层 CPU 配额下的限流主导层切换（独立确认实验）。

- 报告：`reports/final_report.md`
- 图表：`figures/Page001.svg` … （英文标注）
- 逐轮汇总：`data/processed/runs3_all.csv`、`runs4_quotas.csv`、`runs4_periods.csv`
- 每秒父子限流：`data/processed/persecond3_all.csv`、`persecond4_*.csv`
- 原始数据：`data/raw/<batch>/rNNNN/`（load.bin/load.meta/load.marks/run.json/statmon.tsv）
- 打包：`../dist-round3/`

## 复现

```bash
# 在实验机上（root）
python3 scripts/controller3.py --plan configs/phase2_p1.json --out data/raw/p2_p1 --monitor
python3 scripts/controller3.py --plan configs/phase2_p2.json --out data/raw/p2_p2 --monitor
python3 analysis/analyze3.py data/raw/p2_p1 --runs-out data/processed/runs3_p1.csv --sec-out data/processed/persecond3_p1.csv
python3 analysis/analyze3.py data/raw/p2_p2 --runs-out data/processed/runs3_p2.csv --sec-out data/processed/persecond3_p2.csv
python3 scripts/merge3.py
python3 analysis/regimes3.py data/processed/runs3_all.csv data/processed/persecond3_all.csv
python3 analysis/agg3.py data/processed/runs3_p1.csv data/processed/runs3_p2.csv
```

条件性扩展（满足区组配对条件后执行）：

```bash
python3 scripts/controller3.py --plan configs/phase4_quotas.json --out data/raw/p4_quotas --monitor
python3 scripts/controller3.py --plan configs/phase4_periods.json --out data/raw/p4_periods --monitor
```

跟踪：

```bash
bash scripts/trace3_batch.sh
```

## 约束

- 只使用一个逻辑 CPU（负载绑定 CPU 0），控制器与采样在 CPU 1；
- 不修改内核、不重启服务器、不改动既有业务配置；
- 每轮独立 cgroup 与独立进程，结束后自动清理；
- 原始数据全部保留，失败轮次不删除。
