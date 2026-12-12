# JoGC 体例改造说明

对象：*Observation-Calibrated Safe Capacity for Oversubscribed Cloud Hosts*（原 JNSM 版，`../submission/JNSM_manuscript.md`）
目标期刊：**Journal of Grid Computing**（Springer，混合出版，副题 From Grids to Cloud Federations）
依据：期刊官方 *Submission guidelines*（2026-12-03 抓取全文，逐条对照见
`SUBMISSION_CHECKLIST_JGOC.md`）。

正文数据、结论、实验与论证**一字未改**；改的是体例、结构、前置部分、文献格式与声明块。

## 1. 改了什么，为什么

| # | 改动 | 依据 |
|---|---|---|
| 1 | 标题加上 "for Oversubscribed Cloud Hosts"，把研究对象写进标题 | JoGC 读者是云/网格基础设施管理层；原题看不出与云资源管理的关系 |
| 2 | 摘要重写为 232 词（原 ~330 词且夹带 "Status and remaining gaps" 段落） | 期刊要求 150–250 词，且不得有未定义缩写；原摘要的"待办"段落属于工作笔记，不进期刊稿 |
| 3 | 摘要中首次出现即展开 VPS、SLO，正文补 P5、PSI、PVE、SMT、NUMA、KSM、FPR 的首现释义 | 期刊明确要求 "Abbreviations should be defined at first mention" |
| 4 | 关键词 6 个（云资源管理→超售→准入控制→删失需求→尾延迟→虚拟化） | 期刊要求 4–6 个，按检索习惯重排 |
| 5 | 新增 MSC 分类码 68M14 / 68M20 / 90B18 / 62G15 | JoGC 指南要求提供 MSC codes（JNSM 版没有这项） |
| 6 | 章节号 4.1b、4.3b 改为 4.1.1、4.3.1；7.4.1/7.4.2/7.5.1 由二级降为三级 | 期刊要求"十进制编号、不超过三级"；4.1b 不是数字编号，7.4.1 放在二级会让编号断档 |
| 7 | 全文 "Chapter N / Ch. N / §N" → "Sect. N"，"Figure N" → "Fig. N"，"Figures A and B" → "Figs. A and B" | Springer 排印体例；期刊稿不存在"章"这一层 |
| 8 | 图按**首次引用顺序**重编号（1–31），正文引用、图题、文件名同步改写 | 期刊要求 "Figures should always be cited in text in consecutive numerical order"；原稿先引 Fig. 17 再引 Fig. 3 |
| 9 | 表题改为 "Table N Title"（去句点、置于表上方），图题去 "Figure N" 前缀与句末句点 | Springer 图表规范 |
| 10 | 文献 22 条改为 Springer Basic 体例（作者全列、期刊缩写、卷(期)、页、年份、DOI 全链接），正文 [n] 与列表一一对应 | 期刊指南给出 Basic 体例样例；原稿是会议名+DOI 的混合写法 |
| 11 | 新增完整 "Statements and Declarations"：Funding / Competing interests / Ethics approval / Consent / Data availability / Code availability / Author contributions / AI 工具使用 | 期刊要求该节必备，缺项会被退回；单盲评审也需要 ethics 与 consent 的明确表述 |
| 12 | 新增数据可得性声明（含仓库路径与匿名化说明） | 期刊研究数据政策：原创论文必须提供 |
| 13 | 生成可编译的 LaTeX（A4 单栏 174 mm、Times 类字体、Fig./Table 粗体标签、文献数字制） | 期刊"鼓励用 LaTeX + Springer Nature 模板"；原 JNSM 包只有 Word/RTF，没有 LaTeX |
| 14 | 生成 31 张独立图件 Fig1..Fig31 | 期刊要求图件按 "Fig<编号>" 命名、图题不入图内 |

## 2. 规模与体检结果

- 正文 **49 页**（LaTeX 版），DOCX 516 段、**25 张真 Word 表格**、**31 张内嵌图**、22 条文献。
- 摘要 232 词（150–250 ✓）；关键词 6 个（4–6 ✓）；标题最深三级 ✓。
- 22 条文献全部被正文引用，无"列而不引"；正文 [n] 无越界引用 ✓。
- 31 张图、25 张表全部在正文中被引用，编号连续 ✓。
- 编译日志零 error，无 overfull box（`tectonic` 全量编译）。

（`check_jogc.py` 是自检脚本，改完稿子跑一遍即可复现上述结论。）

## 3. 需要你动手的三件事

1. **ORCID**：作者暂无，标题页不输出 ORCID 行（构建器对占位号一律静默丢弃，不会印假号）。
   以后拿到真号只需改 `00_frontmatter.md` 一处，DOCX 与 TeX 同步。
2. **通讯邮箱**：现用 `me@niekaixiang.com`，请确认这是投稿时要公开的地址。
3. **推荐审稿人**：封面信里三位（Ledoux / Jacquet / Rouvoy）是从 JNSM 版搬过来的，他们本身是本稿引用
   文献的作者；Springer 要求推荐"完全独立"的审稿人，建议再补 1–2 位圈外专家，或整段删掉。

## 4. 两个需要你拍板的判断

- **篇幅**：31 图 25 表对 JoGC 偏长。`FIGURES_JGOC.md` 末尾给了"移 16 张到 Online Resource"的现成方案
  （保留管线图、膝点、删失、售卖容量、14 局对决、密度律、容量—风险七组核心证据）。当前版本**没有**
  执行这个拆分，因为拆分会再次改变图号，且需要正文改写引用；要拆随时可以，脚本会自动重编号。
- **MSC 分类码**是判断题：没有"云容量管理"这个类目，现取的是方法侧（分布式系统、性能评价、通信网络、
  非参数容差区域）。如你觉得不贴，可换成 68M10（网络设计）或 90B15（网络模型）。

## 5. 已知偏差（写在清单里，不藏着）

- **没有官方 sn-jnl.cls**：该类文件不在 TeX Live/CTAN，Springer 模板下载要 Overleaf 账号。因此
  `main.tex` 用标准宏包复刻 Springer 单栏版面（174 mm 版心、Times 类字体、Fig./Table 粗体标签、
  数字制文献），本地可编译、可校对。若编辑坚持用官方模板，把 `main.tex` 从 `\section{Introduction}`
  起的正文粘进 Overleaf 的 Springer Nature 模板即可，正文不依赖前言区的任何自定义命令。
- **线图 600 dpi 偏好**：23 张图在 174 mm 下是 307–600 dpi（Springer 对线图偏好 ≥600 dpi）。这些图都是
  矢量脚本导出，若生产环节要求可重导出，不影响内容。
- **原稿的"自查更正"叙述**（微周期 +35% 撤回）保留不动——那是论文的诚实性证据，不是体例问题。

## 6. 文件清单

| 文件 | 用途 |
|---|---|
| `JGOC_manuscript.docx` | **主投稿件**（Word 可编辑源） |
| `main.tex` / `main.pdf` / `figures/` | LaTeX 路线与排版副本（49 页） |
| `Cover_Letter_JGOC.md` | 投稿信（含给作者的自删提示） |
| `Declarations_JGOC.md` | 投稿界面逐项粘贴用 |
| `SUBMISSION_CHECKLIST_JGOC.md` | 逐条合规对照 + 提交前六步 |
| `FIGURES_JGOC.md` | 图件清单、分辨率体检、Online Resource 备选方案 |
| `references.bib` / `references_springer.md` | 文献两用（BibTeX / 纯文本列表） |
| `JGOC_manuscript.md` | 单一 Markdown 源（DOCX 由它生成） |
| `00_frontmatter.md` | 标题页与摘要（改 ORCID 在这里） |
| `build_jogc.py` / `md2tex.py` / `make_docx_jogc.py` / `make_figmanifest.py` / `check_jogc.py` | 构建与自检脚本 |
| `build_report.txt` | 构建统计 + 图号新旧对照表 |

## 修订记录（第二轮）：去 AI 腔

第一轮是体例对齐；第二轮针对"读起来像模型写的"：

| 改动 | 前后 |
|---|---|
| 标题 | 17 词的 "Identify, Predict, Actuate: Observation-Calibrated Safe Capacity for Oversubscribed Cloud Hosts under Censored Demand and Phase Structure" → **9 词** "Observation-Calibrated Safe Capacity for Oversubscribed Cloud Hosts" |
| 摘要 | 去掉 "First, Second, Third" 三段式与 "We recast ... as three ordered problems"，改为按"三个数字分别怎么失效"叙述，232 词 |
| §1 引言 | 整节重写：1.1 Setting / 1.2 Why the usual capacity numbers fail / 1.3 Approach / 1.4 Results / 1.5 Contributions / 1.6 Organization；删掉 "can we see it (identify), can we predict it (predict), can we push it (actuate)" 的排比、删掉 "> Observation design" 旁注、把三条并列的加粗提纲改成普通段落 |
| §10 / §11 | 重写：去掉 "**Identify.**/**Predict.**/**Actuate.**" 加粗小标题与一长串破折号，改成连贯行文；技术内容与数字全部保留 |
| §3.6 | 标题 "Observation Necessity: Three Constructive Counterexamples and the Minimal Observation Set" → "What must be observed"；开头三句重写 |
| 全文加粗 | 417 处 → 只剩 25 个表题；段首运行标题（Results./Reading./Boundaries. 等 146 处）改为斜体，句子内强调全部取消 |
| 破折号 | 8.5 → 6.8 每千词；把成对的插入破折号改成括号，个别单破折号改逗号 |
| 冒号清单 | 保留技术清单，但把"两原则/三支柱"式的口号句改成陈述句 |

数字核对：重写涉及的三节（§1、§10、§11）与原文逐节比对**数字集合完全一致**，没有增删任何一个数值；
§2–§9 未改动正文，只去掉了加粗。表 25 张、图 31 张、文献 22 条均未变。

正文现在以 `source/body.md` 为唯一来源；要改文字直接改这个文件，再跑
`build_jogc.py && make_docx_jogc.py` 即可，JNSM 冻结稿只作溯源。

## 修订记录（第三轮）：§2–§9 逐节改写

用户要求把正文其余各节也按同一口径改写。做法是把 8 个技术节拆开，交给 5 个子代理并行改写，
每个子代理必须先通过机器校验才算完成。

**校验口径**（`/tmp/rewrite/check.py`，逐节运行）：
- 数字多重集完全一致（含小数、区间两端、百分比、单位）
- `[n]` 引用集合完全一致
- 表格行、表题行、图行、标题行**逐字节**比对一致

**结果**：

| 节 | 词数 | 破折号 | 校验 |
|---|---|---|---|
| 2 相关工作 | 945 → 985 | 2 → 0 | OK |
| 3 系统模型 | 2045 → 2187 | 16 → 0 | OK |
| 4 测量研究 | 2049 → 2217 | 18 → 0 | OK |
| 5 设计 | 1444 → 1558 | 9 → 1 | OK |
| 6 实现 | 588 → 605 | 1 → 0 | OK |
| 7 评估 | 4116 → 4369 | 29 → 0（正文） | OK |
| 8 物理机验证 | 2739 → 2938 | 23 → 1 | OK |
| 9 资源效率 | 734 → 796 | 12 → 0 | OK |

合并后全篇复核：数字 **2963 项完全一致**，引用 27 处一致，31 图 / 160 表格行 / 86 标题逐行一致；
词数 17 930 → 18 925；破折号 115 → 22（6.4 → 1.1 每千词）；分号 27.8 → 9.6 每千词；
加粗只剩表题与声明小标题。

改写的具体做法：拆长句（多为一句一义）、把插入破折号改成逗号或括号、删掉"值得注意的是/正是"
这类起兴语、把"三件套"排比改成陈述。§5 的伪代码块、§6 的工具表、§7 的对照表全部逐字未动。
