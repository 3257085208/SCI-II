# v0.2 审计说明
paper.pdf 共 10 页。第 7 节与 Page004 是新增的事后敏感性分析。v0.1 的原始文件保持不变。未补跑 VPS 实验。正式写作仍需全量请求、版本追溯和逐篇文献复核。USENIX 全文访问返回 403，Ugedal 与 Kumar 仅据已有查新摘要作背景定位，不声称首创。

在 v02 目录用 Python 3、pandas、NumPy、Matplotlib、Liberation Sans 和 TeX Live 重建：
    
    python bounds.py
    python figures.py
    pdflatex paper.tex
    pdflatex paper.tex

冻结计划在 data/f1_async_burst.json 和 data/f4_poisson.json。data/counts.csv 列出每次试验计划数、预热数和超过 35 ms 的记录数。data/bounds.csv 为 40 对的差值范围，单位百分点。先以全部记录数乘以报告比例并核验整数，再将所有可能的预热慢请求分配到使 T6 与 T0 差异最小或最大的方向。区间刻画预热归属不明的影响，不代表统计置信区间。bound_stats.txt 的重采样分位数只供诊断。样本中任一请求缺失、重复或被误计时，必须用实际请求重新核对前提。两个审计区组已通过上下界一致性断言。

阈值结果无法恢复 p99。请保留未修正的表 2 标志。全量到齐后，先按节点和协议分别运行 window.py，再比较实测比例是否落入对应范围。重算 p99 后替换探索性表图。第 7 节可保留为审计附录。参考文献尚未完成投稿级查新。
先读 paper.pdf。paper.tex 为排版源文件，图 1–4 对应 figures/Page001–004 的 SVG 和 PDF。正文按证据成熟度写成短稿，尚未按具体期刊模板排版。参考文献为起始清单，尚未完成系统查新和出版元数据复核。

## 证据范围
- data/cpu.csv 来自前次 audit6。图 1 仅用 c1、c4b 两批。
- data/redis.csv 来自 Round 8 的 data/all_runs.csv。299 行里有一个无配对的并发 1 记录。F1-rep 与 F6 不在其中。summary.csv 为原表复算，reported_rps_ratio 和 p05 使用原分母，不得写成正式吞吐量结论。
- data/formal.csv 为 10 份审计样本。F1 从种子和 rid 重建时刻，按计划到达时间截取 [5,35) 秒。F2、F3 由原程序筛选，无法补回预热结束时跨界的请求，completion_rps 仅是可见的窗口内完成数/30。审计区组事后选取。
- verify.py 从原附件重新计算原表及审计样本。window.py 是单独的窗口修正工具，只处理本轮 Lua 原始包，拒绝缺失、重复的异步 ID、异常状态和时钟逆序；不接受 GET。原始压缩包不在本交付包内。
- 图 3 和表 2 的异步结果保留了预热，只供探索。不能将两个样本的修正外推到整个队列。突发和泊松的对比是事后分析。两节点实验不可视为同机因果对照。

## 重建
在解压目录运行，需 Python、NumPy、pandas、Matplotlib、Liberation Sans 与 TeX Live。
    
    python figures.py
    pdflatex paper.tex
    pdflatex paper.tex

如原始附件已复制到当前目录，另可运行以下命令。不要把含重复区组的审计包与全量包同时输入。
    
    python verify.py
    python window.py audit_sample.zip > audit_windows.csv
    python window.py raw_async*.zip > full_windows.csv

## 交给持有原始数据的 Agent
先离线复核，无需重跑全部实验。按匿名节点和实际版本汇总 trial.json、client_meta.json、requests.csv、分包哈希和作废记录。按计划对账 299 行、缺失 f3c1_00T6、第二节点复现及 F6。解释 360 和 400 两个总数的统计口径。检查实际运行脚本、Lua 参数和种子，并记录闭环脚本与 Redis 启动器的冻结后变更。

优先恢复 F1、F4、F1-rep 全量请求。核对计划与完成记录，超时、错误、未发送和排空单独列出。按正式窗口重新计算请求延迟和完成吞吐量。按节点、实验及完整区组比较 T6/T0，均值和中位数分别做 50000 次配对区组 bootstrap，计算同机突发与泊松的对数比交互。未完成请求需给敏感性分析。输出 corrected_runs.csv、paired.csv、interactions.csv、缺失表、脚本和 SHA256。补齐前不要改写论文主结果。

F6 暂不引用。若要复测，先用完整 RESP 解析器验证拆包、粘包、空值、错误和多请求映射。先证明每条回复能正确关联请求，再安排小规模 GET 对照。现阶段不启动新服务器。
