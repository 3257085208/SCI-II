# v0.5 正式窗口分析
论文、三组 SVG/PDF 和分析表。完整仓库下，在本目录用 Bash 运行

    python window.py ../evidence/round8/raw/{069/raw_{serial,native},058/raw_closed}_*.zip > extra.csv
    python paired.py
    pdflatex paper.tex
    pdflatex paper.tex

依赖 Python、pandas、numpy、matplotlib 和 TeX Live。配对分析还读取 ../formal/requests_summary.csv，重建步骤见 ../formal/README.md。图一和图三沿用 v04 的 Page001 和 Page005，图二使用新数据。工程 ZIP 含排版所需文件，重新分析需仓库原始记录。

extra.csv 中 invalid 为异常时间记录数，空窗口也标记为 1。所有异常运行及其配对均排除。GET 仅统计回复标记。闭环和串行的 completion_rps 受记录边界限制，不能用于吞吐非劣效结论。置信区间按区组重采样，随机数流与早期脚本略有不同。第二节点复现仅覆盖 6 对。文献查新、版本溯源与投稿模板仍需核验。
