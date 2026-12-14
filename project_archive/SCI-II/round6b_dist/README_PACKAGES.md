# Round 6B 交付包索引

## review_round6b.zip（78 KB）

- reports/01_summary.md、02_cross_kernel.md、03_redis.md、04_negative_and_threats.md、claim_evidence_matrix.csv
- scripts/：runner6、analyze_cross_kernel、fig_cross_kernel、package_raw6b、redis kit（trial/driver/client/statmon/analyze）
- figures/Fig1_cross_kernel.svg + .pdf
- data/result_LEC-{069,058,039,018}.json：四节点全部分析结果（含全部 run 的指标）
- data/redis/：Pilot 标定与决定性验证的逐请求时间戳、statmon、trial.json

## raw 数据包

| 包 | 内容 |
|----|------|
| raw_c4_lec069_part01–09.zip（各 5–7 MB） | LEC-069 的 C4 原始数据（40 自然 + 80 区组 = 120 run） |

LEC-058 / LEC-039 / LEC-018 的原始数据保留在各自节点 /root/r6b/data/raw/，
由 scripts/package_raw6b.py 可重复打包；其全部分析结果已包含在 review 包的 result JSON 中。

## 安全

- 全部文件不含地址、端口、凭据；节点以 LEC-* 编号引用；
- Redis 仅绑定回环地址。

## 校验

```bash
shasum -a 256 -c SHA256SUMS.txt
unzip -t review_round6b.zip
```