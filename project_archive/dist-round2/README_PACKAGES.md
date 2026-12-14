# Round-2 交付包索引

两部分：`review.zip`（评审材料）与 `raw_*.zip`（原始数据分包）。所有 ZIP 均可独立解压，均为标准
deflate 格式，不含分卷；校验见 `SHA256SUMS.txt`，逐文件校验见 `data/MANIFEST.csv`（在 review.zip 内）。

## review.zip（0.00 MB）

- README.md、environment/（本轮环境复核）
- src/：cpu_load2.c、app_server.c 与实测二进制
- scripts/：controller2.py、trace_run.py、app_experiment.py、loadgen.py、打包脚本
- configs/：Phase 8–10 计划（含随机种子）
- analysis/：审计、模式分类、模型、统计、图表生成
- figures/：Page001–Page015（英文标注）
- reports/：final_report.md（中文总报告）、phase7_audit.md（第一轮审计）
- logs/：各批次日志
- data/processed/：每轮指标 CSV、模型相位表、应用汇总
- data/MANIFEST.csv：1533 个原始文件的路径/大小/SHA-256

## raw 分包

| 压缩包 | 大小 (MB) | 内容 |
|---|---|---|


## 还原

```bash
mkdir -p cpu-quota-study-round2 && cd cpu-quota-study-round2
unzip /path/to/raw_phase8_part01.zip
unzip /path/to/raw_phase8_part02.zip
# … 其余同理；全部解压后得到 data/raw/ 与 traces/ 原始结构
```

校验：

```bash
shasum -a 256 -c SHA256SUMS.txt
```
