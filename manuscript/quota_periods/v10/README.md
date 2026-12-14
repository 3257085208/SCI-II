# SCI-II v1.0

英文工作稿共 14 页，补充材料 6 页。论文和图表使用正式窗口。第二节点已从 6 对更新为 20 对。早期压缩包和报告保持原样。补包来自远程提交 a725d8d 所在版本，包含修复后的第 13 包。

## 复现
工程 ZIP 内可运行两遍 pdflatex paper.tex，也可使用随附的表运行 paired.py、profile.py。完整重算需要仓库及 Python、NumPy、SciPy、pandas、Matplotlib、Liberation Sans、TeX Live。在 v10 目录运行以下命令。

    python refresh.py
    python batch.py
    python batch.py --rep
    python deadlines.py
    python progress.py
    python verify.py
    python profile.py
    python archival.py
    python paired.py
    python matching.py
    python sensitivity.py
    python phase/design.py
    python references.py
    python raw9.py
    python timing.py
    python robustness.py
    python check.py
    pdflatex paper.tex
    pdflatex paper.tex

refresh.py 保留 formal/requests_summary.csv 中的 132 份历史结果，增加 28 份经核验的运行。batch.py 对两节点全部 120 次异步突发运行重新核对正式窗口 p99。历史 132 份按 formal/README.md 重建。extra.csv 的 200 份串行、闭环与 GET 记录沿用 v05，重建方法见 v05/README.md。图一与限流计数沿用 v04。图二至五由本版脚本生成。progress.py 需要 v04 中的原始实验计划。

data/bursts.csv 与 rep_bursts.csv 每行是一组完整的 600 个请求。data/deadlines.csv 每行是一次运行在一个观察时刻的批次中位数。data/profile.csv 为观察时点汇总。results.csv 是逐区组 p99 比的几何均值及探索性区间。data/rep_all.csv 仅用于核对包含预热的旧汇总。附带的 SHA256SUMS.txt 覆盖论文、分析代码、图表与数据，重绘后 PDF 和 SVG 的元数据可能变化。

图六由 matching.py 生成，可直接在工程包目录执行。data/matching.csv 每行对应一个区组。minimum 和 maximum 为任意配对下严格下降批次数的上下界，aligned 为按计划编号直接配对的观测值。rotation_min 和 rotation_max 仅允许循环平移。expected 为均匀随机重排时严格下降的期望批次数。脚本穷举两边各三项且取值为 0、1、2 的全部向量组合，核对贪心上下界和枚举结果，包含平局。references.py 使用 GitHub 仓库 project_archive 中的文献表和摘要文件。

新增 data/guest.csv 给出两台来宾机的描述性对比，log_p99 行已经取指数。phase/ 仅为离线方案。文献核查以 novelty_audit 原始文件和本版 REVIEW.md 为准。正文的 CEDULE、Autothrottle 和 Kubernetes issue 对应 L03、L04 和 L28，脚本同时匹配两套本地题录。

## Round 9
实验包和正式数据在 ../round9/，原始结果提交 75ccf61。phase/ 是原离线设计留档。先在 ../round9/results/LEC-069 下运行 sha256sum -c SHA256SUMS.txt。返回本目录运行 raw9.py，然后运行 timing.py。前者直接读取 ZIP 中的 gzip 文件，使用公式重建目标时间，不调用原分析器。后者逐项核对原汇总，并生成 Page007。工程包未重复包含原始 ZIP，单独排版无需下载原始数据。

- data/r9_runs.csv 记录 120 次正式测量、计划顺序及控制组统计增量。增量包括预热，不能解释单个请求的等待时间。
- data/r9_ratios.csv 列出逐区组比值及双区组估计。double_ratio 在相邻两行重复一次。
- data/r9_summary.csv 的延迟四分位数描述试验间分布。sent40 和 done40 是各次运行内取批次中位数，再取组中位数。
- data/r9_estimates.csv 中 fixed、alternating、sweep 均为 T6/T0，T0 和 T6 两行分别是该配置下 sweep/alternating，interaction 则为两种时序周期效应之比。区间采用 50000 次双区组重采样。

## 投稿前审阅
paper.pdf 是主文，supplement.pdf 是配套材料。独立排版时分别运行两遍 pdflatex paper.tex 和 pdflatex supplement.tex。原图编号保持稳定，主文图 1 至 5 对应 Page001、002、003、004、007，补充图 S1、S2 对应 Page005、006。工作包中包含用于本地复核的中间表。check.py 检验论文主张与表格的一致性，robustness.py 计算双区组敏感性。references.py 默认读取完整仓库的两份本地文献库和摘要，不能由此证明已经完成出版方核验。详见 REVIEW.md。
