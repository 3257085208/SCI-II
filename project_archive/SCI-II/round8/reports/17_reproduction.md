# 17 复现说明

```
round8/
  preregistration.md, frozen_config.json, SHA256SUMS_PRE.txt
  scripts/bench_async.py        # 异步开环客户端（F1/F4/F5/F6）
  scripts/bench_burst_serial.py # 串行对照（F2）
  scripts/bench_closed.py       # 闭环（F3）
  scripts/r8_redis.py           # 单 trial 编排（cgroup+redis+client+statmon）
  scripts/r8_driver.py          # 计划执行器
  plans/f1..f6*.json            # 计划与种子
  analysis/analyze8.py          # 逐 trial 指标 + 配对统计
  analysis/anomaly_timeline.py  # d1_01 重建
  analysis/recompute_d1.py      # Round 7 D1 重算
  reports/00-19
```

## 重放

```bash
python3 scripts/r8_driver.py plans/f1_async_burst.json data/raw/f1
python3 analysis/analyze8.py data/raw/f1 data/f1.csv --paired data/f1.json
```

## 校验

```bash
sha256sum -c SHA256SUMS_PRE.txt
shasum -a 256 -c SHA256SUMS.txt
```
