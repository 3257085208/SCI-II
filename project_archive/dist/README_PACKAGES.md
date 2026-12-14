# 交付包索引（2026-12-13）

本目录包含两套相互独立、可直接交付的压缩包，**未重新运行实验，未修改或删除任何原始数据**。

## 1. review.zip（优先交付，0.57 MB）

面向评审/阅读的完整材料，已排除体积较大的原始采样数据：

- `README.md`：项目说明与复现步骤
- `reports/research_report_zh.md`：中文研究报告（570 行，含 8 个问题的逐条回答）
- `reports/statistical_results.md`：分组统计、置换检验、轨道统计、模型对照
- `environment/`：第一阶段环境检查（原始输出 + 中文报告）
- `src/`：C 工作负载源码 `cpu_load.c` 与实测使用的静态二进制 `cpu_load.elf`
- `scripts/`：控制器、批次脚本、环境检查、ftrace 交叉验证、打包脚本
- `configs/`：五个阶段的实验计划（JSON，含随机种子）
- `analysis/`：数据加载、指标、统计、理论模型、SVG 图表生成（纯标准库）
- `figures/Page001.svg` … `Page011.svg`：11 张矢量图
- `logs/`：各批次控制器日志
- `data/processed/`：每轮指标 CSV、每秒序列 CSV、`model_results.json`、`stats_summary.json`
- `data/MANIFEST.csv`：990 个原始文件的路径、大小与 SHA-256

## 2. raw_data 分包（11 个 ZIP，每个 ≤ 9.4 MB）

原始采样数据本身，按阶段拆分，解压到项目根目录即可还原 `data/raw/` 结构：

| 压缩包 | 大小 | 条目 | 内容 |
|---|---|---|---|
| `raw_base_b1_part1.zip` | 7.29 MB | 78 | 基础对照 r0000–r0014 + 计划/汇总/控制器日志 |
| `raw_base_b1_part2.zip` | 9.40 MB | 75 | 基础对照 r0015–r0029 |
| `raw_base_b1_part3.zip` | 7.73 MB | 75 | 基础对照 r0030–r0044 |
| `raw_phase4_h1.zip` | 3.02 MB | 119 | 历史状态 23 轮（18 档前置空闲 + 5 种历史行为） |
| `raw_phase5_c1_part1.zip` | 4.29 MB | 163 | 周期组合 r0000–r0031 + 计划/汇总/控制器日志 |
| `raw_phase5_c1_part2.zip` | 4.17 MB | 155 | 周期组合 r0032–r0062 |
| `raw_phase6_probe.zip` | 1.24 MB | 104 | 相位探针 20 轮 |
| `raw_phase6_verify_part1.zip` | 5.30 MB | 203 | 复核 r0000–r0039 + 计划/汇总/控制器日志 |
| `raw_phase6_verify_part2.zip` | 5.30 MB | 200 | 复核 r0040–r0079 |
| `raw_pilot.zip` | 1.39 MB | 58 | 早期 pilot 批次（p2/p3，未进入正式分析） |
| `raw_ftrace.zip` | 0.04 MB | 5 | sched_switch 交叉验证 trace 与对应负载记录 |

还原方式：

```bash
mkdir -p cpu-quota-study && cd cpu-quota-study
unzip /path/to/raw_base_b1_part1.zip
unzip /path/to/raw_base_b1_part2.zip
# … 其余同理
```

校验方式（与 `data/MANIFEST.csv` 对照）：

```bash
shasum -a 256 -c SHA256SUMS.txt      # 校验压缩包本身
```

## 3. 完整性

- 所有 ZIP 均通过 `unzip -t` 完整性检查；
- 每个分包均 < 28 MB，review.zip < 30 MB；
- 压缩包 SHA-256 见 `SHA256SUMS.txt`。