# SCI-II v0.4 研究工作稿
13 页，6 组 SVG 和 PDF 图。checks.tex 新增按计划运行顺序分层的分析和父子限流统计。order.py 从本目录 data 中的运行计划与 Redis 汇总生成 order.csv 和 counters.csv。顺序来自计划，实际启动时间尚未全面核实。相关原始样本另存于 [实验资料](../evidence/)。

## 结果边界
两个事后选取的区组各自构成一次配对对照。只取正式窗口内含完整 600 条计划请求的批次，分别有 150 和 149 对。发出指客户端 drain 操作返回，完成指客户端读到整数回复。测到的变化不等于纯服务端时间。审计包没有全部原始记录，无法完整重算所有正式窗口的 p99。表 2、图 3 和逐区组留一分析仍含异步预热。第 7 节阈值范围假定计划请求与记录一一对应，不能当作置信区间。缺少完整复现数据的第二节点与 GET 不纳入主要结论。

## 重建
使用 Python 3、pandas、NumPy、Matplotlib、Liberation Sans、TeX Live。预先算好的 CSV 已包含在内，在工程目录运行：
    
    python bounds.py
    python sensitivity.py
    python order.py
    python figures.py
    pdflatex paper.tex
    pdflatex paper.tex

如有原始 audit_sample.zip，可在绘图前运行 python trace.py ../evidence/raw/audit_sample.zip。脚本只读内层 audit069.zip 的 F1 测量，校验 rid、回复类型、正式样本数和 p99。data/bursts.csv 中每个配置每批一行，data/position.csv 为每 30 个位置合并的统计。data/influence.csv 是全时段汇总的留一分析。verify.py 另需 Round 8 的四个原名 ZIP。附件未打入此工程。

## 未完成的核验
核对现有文献清单 R01、R08、R11、R18 的题名和 DOI。R11 和 R18 仅作相关研究定位，未核验全文。Crossref 请求返回 403，投稿前需经出版社复查全部元数据、相关工作覆盖和原创性。禁止宣称首创。
获得 F1/F4 完整分包后按节点运行 python window.py raw_async*.zip > corrected.csv，核对计划、脚本版本、逐请求有效性、在途上限、跨界和排空。替换含预热的汇总后再估计交互效应。原始脚本中的请求数除以含预热墙钟不作为吞吐量证据。不得混入 GET。
