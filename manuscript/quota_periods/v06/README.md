# SCI-II v0.6

英文工作稿共 15 页。论文和图表使用正式窗口。第二节点已从 6 对更新为 20 对。早期压缩包和报告保持原样。补包来自远程提交 a725d8d 所在版本，包含修复后的第 13 包。

## 复现
工程 ZIP 内可运行两遍 pdflatex paper.tex，也可使用随附的表运行 paired.py、profile.py。完整重算需要仓库及 Python、NumPy、pandas、Matplotlib、Liberation Sans、TeX Live。在 v06 目录运行以下命令。

    python refresh.py
    python batch.py
    python batch.py --rep
    python deadlines.py
    python progress.py
    python verify.py
    python profile.py
    python archival.py
    python paired.py
    pdflatex paper.tex
    pdflatex paper.tex

refresh.py 保留 formal/requests_summary.csv 中的 132 份历史结果，增加 28 份经核验的运行。batch.py 对两节点全部 120 次异步突发运行重新核对正式窗口 p99。历史 132 份按 formal/README.md 重建。extra.csv 的 200 份串行、闭环与 GET 记录沿用 v05，重建方法见 v05/README.md。图一与限流计数沿用 v04。图二至五由本版脚本生成。progress.py 需要 v04 中的原始实验计划。

data/bursts.csv 与 rep_bursts.csv 每行是一组完整的 600 个请求。data/deadlines.csv 每行是一次运行在一个观察时刻的批次中位数。data/profile.csv 为观察时点汇总。results.csv 是逐区组 p99 比的几何均值及探索性区间。data/rep_all.csv 仅用于核对包含预热的旧汇总。附带的 SHA256SUMS.txt 覆盖论文、分析代码、图表与数据，重绘后 PDF 和 SVG 的元数据可能变化。
