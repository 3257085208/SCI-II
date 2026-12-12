# SCI II 修稿说明（v2，2026-12-12）

对象：*Observation-Calibrated Safe Capacity for Oversubscribed Cloud Hosts*（Kaixiang Nie）
上一版：JoGC 投稿 ID 4aaa863e-2f66-4629-bc54-a000e0ecf58b，2026-12-12 编辑决定：不送外审（desk reject）。
本版针对编辑决定逐条修改，同时加入一个新的贡献点。

## 1. 编辑意见 → 处理方式

| 编辑意见 | 本版处理 |
|---|---|
| 「excessively long」篇幅过长 | **49 页 → 24 页**（正文+附录+参考文献，A4 单栏）。字数由约 2.25 万降到约 1.5 万；图 31→9、表 25→9；删去与主线无关的重复实验描述，把形式化证明集中到附录 A。 |
| 「too many sub-sections」小节过多、结构不合常规 | 章节由 11 章 + 附录重构为 **11 节 + 附录 A**，小节从 60+ 降到 30；删掉 4.1b/4.3b 一类非数字编号；每节最多两级标题；把「资源效率」压缩为第 9 节的账本式短节。 |
| 「use of italics ... in Section 7」斜体滥用 | 全文**移除斜体强调**（原 “*Setup.* / *Results.* / *Boundaries.*” 等），统一改为普通句式；仅保留数学符号与必要的 LaTeX 排版斜体。 |
| 「citations are very casual and inaccurate, e.g. Hestia [3], Metior [9] (ASE 2021)」引用随意、不准确 | ① 正文不再用「系统名 + 会议年份」的口语式引用（不再出现 “Hestia [3] (SIGCOMM 2026)” 这类写法）；所有引用统一为数字引用并按内容准确归因；② 22 条文献逐条核对：DOI/arXiv/Crossref 可查（含 [3] SIGCOMM 2026、[2] ASPLOS 2025、[1] ASPLOS 2024、[22] FGCS 2026 等），删除参考文献条目中的口语化括注（如 “the Hestia framework; MCV volatility metric”、“the Metior methodology”、“Preprint: …”），改为规范 Springer Basic 条目。 |

## 2. 新增贡献点（第 6 节，原文没有的干预级证据）

**Phase Arrangement as a Control Knob（相位编排是容量杠杆）**：受控干预实验 C5，同一批租户、同一 20%/60 s 占空比、同一个 8 核池，**只改相位分组**：

| 配置 | 组数 k | 租户数 | P5 | 交付容量（满速当量） |
|---|---|---|---|---|
| 1×16 同相 | 1 | 16 | 50.3% | 8.05（=池核数 C） |
| 2×8 反相 30 s | 2 | 16 | 101.5% | 16.24（**×2.02**） |
| 4×8 反相 15 s | 4 | 32 | 100.9% | 32.28（**×4.01**） |
| 2×16 对照 | 2 | 32 | 49.8% | 15.94 |
| 4×16 对照 | 4 | 64 | 50.0% | 32.00 |

结论：**容量随组数 k 线性增长（N\* = kC），而不是随租户数**；组大小 g≤C 时单租户满速，g>C 时单租户约 C/g；饱和边界为 k·w≤P（20% 占空比时 k≤5，上限 C/ρ=40 满速当量）。含义：错峰开机/cron/备份是零硬件成本、不牺牲客户体验的容量杠杆（同一 8 核池：同步 8 席、随机 28 席、四组错峰 32 席）。

数据核对：5 个配置 P5/P50 从 `research_data/phys8269_pilot/c5_c5_*.jsonl` 的 per-VM 速率复算；相位窗口校验为「160/160 条逐 VM 序列全部活跃样本落在本组名义 12 s 窗内，组中心偏差最大 2.39 s（< 一个 3.6 s 采样步长）」。新图 `figures/Fig3.png`（双面板：P5/P50 + 容量 vs 组数）。

## 3. 其他实质性修订

- 结构重组：Introduction 精简为问题—观测三失效—贡献；Related Work 合并为 4 段；System Model 把命题 A/B1/B2/C 的完整证明移入附录 A；Evaluation 与 Physical-Host 合并同类结果；新增第 6 节。
- 摘要重写为 248 词（期刊要求 150–250），加入相位编排贡献；关键词加入 “Phase arrangement”。
- 图表精简：图 9 张（knee、censoring、C5、online admission、physical knee、sync-vs-random 64、sell capacity、density law、PPC），表 9 张，全部在正文引用且编号连续（`check_jogc.py` 零问题）。
- 统计口径保持原文：Clopper–Pearson 界、round-level 范围、细扫边界 [8,10)/[28,32) 等数字均未改动，仅压缩叙述。

## 4. 交付文件

| 文件 | 说明 |
|---|---|
| `manuscript/jogc/main.pdf` | 24 页定稿 PDF（A4 单栏，Springer 风格） |
| `manuscript/jogc/JGOC_manuscript.docx` | 可编辑 Word（9 表 / 9 图 / 22 文献 / 248 词摘要） |
| `manuscript/jogc/JGOC_manuscript.md`、`main.tex` | 生成源（build_jogc.py 单一来源，PDF/DOCX 不会漂移） |
| `manuscript/jogc/source/body.md` | 正文源文件（本版重写） |
| `manuscript/jogc/figures/Fig1..Fig9.png` | 论文图件（按首现顺序重编号） |
| `manuscript/jogc/Cover_Letter_Resubmission_JGOC.md` | 重投用 cover letter（逐条回应编辑意见） |
| `manuscript/jogc/REVISION_NOTES.md` | 本文件 |
| 旧版备份 | `manuscript/jogc_v1_backup_20261212/`（49 页版完整保留） |

## 5. 提交前需要人工确认的 3 件事

1. **ORCID**：front matter 目前无 ORCID（构建会省略该行）。若要填，写入 `00_frontmatter.md` 的 ORCID 行后重跑 `build_jogc.py` 与 `make_docx_jogc.py`。
2. **目标期刊**：本版按 JoGC 体例修改并回应其编辑意见；若改投他刊，需按目标刊体例微调（正文内容与数据不变）。
3. **作者信息**：标题页邮箱 `me@niekaixiang.com` 与单位信息请最后确认一次。

## 6. 复现命令

```bash
cd manuscript/jogc
python3 build_jogc.py        # -> JGOC_manuscript.md + main.tex + build_report.txt
python3 make_docx_jogc.py    # -> JGOC_manuscript.docx
tectonic -X compile main.tex # -> main.pdf
python3 check_jogc.py        # 一致性门禁（当前：PROBLEMS: none）
```
