# Round 6 交付包索引

| 包 | 内容 |
|----|------|
| `round6_preflight.zip`（12 KB） | 预注册、冻结配置、双侧哈希、plans、runner6、pilot |
| `review_round6.zip`（157 KB，47 文件） | 报告 01–08、claim matrix、reproduction、plans、scripts、analysis、figures（SVG+PDF）、redis_kit、cross_kernel_kit、处理后 CSV、pilot |
| `round5b_errata_patch.zip`（91 KB，24 文件） | 5B 勘误报告、修正脚本、修正 CSV、重绘的 Page001/008、缺失文件（cpu_load4.c、env_check、b5_plan、index、SHA256SUMS_SELECTION） |
| `raw_c1_part01–06.zip`（各 5–7 MB） | C1-a 90 个 run + 1 个 C1-b run 的原始 load.bin/warm.bin/statmon.tsv/run.json |
| `SHA256SUMS.txt` | 上述 9 个 zip 的 SHA-256 |

## 校验

```bash
shasum -a 256 -c SHA256SUMS.txt
unzip -t review_round6.zip
```

## 说明

- 所有输出不含公网地址、端口或凭据；跨内核节点统一以 LEC-* 编号引用；
- C2/C3/C4 为 BLOCKED，原因与已尝试的只读检查见 `reports/04/05/06`；
- raw 数据只含 C1（C3/C4 未产生数据）。