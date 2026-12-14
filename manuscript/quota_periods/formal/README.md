# Round 7 和 8 到件核验与 Redis 正式窗口复算
本页为早期六对复算。完整 20 对结果见 [v0.6](../v06/)。

原始提交 51e2a4d。历史 missing.csv 的 177 项均已找到，SHA256 与 ZIP 内部 CRC 通过。清单中的分包齐全，仍需区分包内运行记录覆盖率。Round 8 原始分包共含 372 个 requests.csv，其中 F1 80、F4 40、F1r 12、F2 40、F3 140、F6 20。此处仅复算 F1、F1r、F4。

第二节点的 f1r_rep_paired.json 报告 20 对，raw_replication_part01–06 只提供区组 00–05。按连续编号还需核对 06–19 各自 T0/T6 的 requests.csv、client_meta.json、trial.json 和 statmon.tsv。优先查原始运行目录，保留现有归档。无法找回时应仅报告可核实的 6 对，注明选择偏差风险。

在 quota_periods 目录用 Bash 执行

    python verify_archives.py
    python v04/window.py evidence/round8/raw/069/raw_{async,poisson}_*.zip evidence/round8/raw/058/raw_replication_part*.zip > formal/requests_summary.csv
    python formal/paired.py

按种子重建计划，按计划到达时间取 [5,35) 秒，纳入窗口后完成的请求。检查请求编号、时序及回复状态。每次运行按排序后从零计数的 floor(0.99n) 位置计算 p99。paired.csv 的 ratio 为区组内 T6/T0 的几何均值，low 和 high 为 50000 次区组重采样的探索性 95% 百分位区间。arithmetic_ratio 用于对照旧报告的算术均值。delta35_pp 是超过 35 ms 的比例差，单位为百分点。

主节点突发 40 对中 36 对 p99 上升，算术均值比 1.373。泊松组几何均值区间覆盖 1。第二节点可核实的 6 对均上升，不能据此还原 20 对结果。本次未更新历史论文 PDF。
