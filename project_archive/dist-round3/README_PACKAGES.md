# Round-3 交付包索引

## review.zip（0.9 MB）

- `README.md`、`environment/`、`src/`、`scripts/`、`configs/`、`analysis/`、`logs/`
- `reports/final_report.md`（中文总报告，342 行）
- `figures/Page001.svg` … `Page012.svg`（英文标注）
- `data/processed/`：逐轮汇总、每秒限流、状态分类、配对统计、修正后的模型表
- `data/raw/motivating/`：第二轮三个复核运行的原始文件副本
- `data/MANIFEST.csv`：1169 个原始文件的路径/大小/SHA-256

## raw 分包（均 ≤25 MB，可独立解压）

- `raw_p2_p1_part01.zip` — 20.6 MB
- `raw_p2_p1_part02.zip` — 1.1 MB
- `raw_p2_p2_part01.zip` — 20.8 MB
- `raw_p2_p2_part02.zip` — 1.1 MB
- `raw_p4_periods_part01.zip` — 11.8 MB
- `raw_p4_quotas_part01.zip` — 20.1 MB
- `raw_p4_quotas_part02.zip` — 16.3 MB
- `raw_traces3.zip` — 0.8 MB

## 还原

```bash
mkdir -p cpu-quota-study-round3 && cd cpu-quota-study-round3
unzip /path/to/raw_p2_p1_part01.zip && unzip /path/to/raw_p2_p1_part02.zip
# 其余同理
shasum -a 256 -c SHA256SUMS.txt
```
