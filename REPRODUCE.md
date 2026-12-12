# 复现材料说明（REPRODUCE）

> 本文全部实验可在两套自建测试床上复现。本文件说明工件结构、最小复现路径与版本锚点。
> 最后更新：2026-10-13（v0.4）。

## 1. 目录结构

```
SCI II/
├── research_plan.md              # 主计划 + 全部执行记录（含事故与口径修正）
├── research_data/
│   ├── berohost_pilot/           # 嵌套床 pilot 数据（原始探针 raw + 轮级 JSONL）
│   ├── v2_analysis/              # v2 海量复测（knee 50 / censor 90 cycle / syn 24+）
│   ├── phys8269_pilot/           # 物理机批次（多规模/细膝点/同步/售卖/混合相位/admit）
│   └── vps2_readonly/            # 生产宿主匿名只读遥测（60s 样本 + 5min 轻量样本）
├── manuscript/                   # 中英稿件（ch1–11）、图表脚本、reader 生成器
│   └── figs/                     # 全部图（fig2–fig21）+ 一键复现脚本
└── tools/                        # 全部实验脚本（宿主机侧 + 客户机侧）
```

## 2. 最小复现路径

全部图件可离线复现（数据已归档）：

```bash
cd manuscript
python3 figs/make_figs.py        # 图 2–13（嵌套 bed pilot）
python3 figs/make_v2_figs.py     # 图 17–19（v2 复测）
python3 figs/make_phys_figs.py   # 图 14–16（物理机）
python3 figs/make_law_figs.py    # 图 21（密度律）
python3 make_reader.py           # 全文 HTML（含单文件版）
```

重跑实验需要三台机器（见 `research_plan.md` §执行记录）：嵌套床（BeroHost）、物理机（8259CL）、跳板/relay。
宿主机侧脚本运行环境：Python 3.11+（标准库，无第三方依赖），Debian 12 / PVE 9.2。

## 3. 关键脚本清单

| 脚本 | 作用 | 运行位置 |
|---|---|---|
| `tools/burner.py` | 客户负载（占空比/相位/相位偏移） | 客户 VM |
| `tools/probe.py` | 开放环探针（计划/实际/完成时间） | 探针 VM |
| `tools/balloc.py`, `tools/iostorm.py`, `tools/stall.py` | 内存/IO/唤醒停顿负载 | 客户 VM |
| `tools/campaign_host.py` | v2 战役引擎（heal_and_flush 自愈） | BeroHost |
| `tools/sweep_host.py` 等 | 各实验系列宿主机驱动 | BeroHost |
| `tools/tb_sweep.py` | 多规模膝点 | 物理机 |
| `tools/tb_sync.py` | 相位时间线 | 物理机 |
| `tools/tb_sell.py` / `tb_capmix.py` / `tb_c5.py` | 售卖阶梯 / 混合相位 / 反相编排 | 物理机 |
| `tools/tb_admit.py` | 准入对决（7 策略，富指标） | 物理机 |
| `tools/tb_qp2.py` | 微周期配额扫描 | 物理机 |
| `tools/tb_ksm.py` / `tb_fpr.py` / `tb_zram.py` | 内存无回归三件套 | 物理机 |
| `tools/tb_ioctl.py` | 自适应 IO 对决 | 物理机 |
| `tools/tb_canary.py` | QoE 金丝雀（唤醒停顿） | 物理机 |
| `tools/tb_mixedq.py` | 混合占用估计器消融 | 物理机 |
| `tools/analyze_admission.py` | 对决分析（oracle 对照） | 任意（读 JSONL） |

## 4. 版本与环境锚点

- 嵌套床：PVE 8.4.21，4 vCPU（AMD EPYC 9575F），19.5 GiB，cgroup v2，记账设备 8:0。
- 物理机：PVE 9.2.20，内核 7.0.14-19-pve，2×Xeon 8259CL（48C/96T），991 GiB（8×DCPMM），
  服务核 2/3/4（SMT 兄弟 50-52）与租户池 8-23（兄弟 56-71）物理核级不相交，NUMA node 0。
- QEMU：pve-qemu-kvm 11.0.3（virtio-balloon free-page-reporting=on）。
- 客户镜像：Debian 12 cloud，1 vCPU/1 GiB（物理机）；3 GiB（嵌套床）。
- 负载参数：占空比 0.10/0.20/0.33/1.0，周期 60 s；探针 100 req/s 开放环，SLO P99 ≤ 10 ms。

## 5. 数据完整性与异常

- v2 批次早期两台邻居 VM 被宿主 OOM 杀死：受影响档位按"实际在跑数"重新归并（脚本内自动化），返工批次（v3*）进行中。
- 所有"离线窗口/异常轮次"在分析中单独标注，不静默剔除（见各章"边界"小节）。
- 生产遥测：不用于训练、不回写调度、不做主动实验；采集器只读 /proc 与 PVE 只读接口。
