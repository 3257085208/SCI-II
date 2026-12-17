# v15 独立复核与投稿建议

审查对象为 SCI-II 的 7520eeb 和公开复现库 cgroup-period-tail-latency 的 v1.5.0（解引用后 88dbb8a）。本次只新增审查文件，未改写作者稿件、协议或正式结果。用 Python、pandas 和 NumPy 执行 `python check.py <公开仓库根目录>` 可复算 results.txt。六个阶段和窗口 CSV 均按公开清单核验，覆盖 410 个阶段、75,221,373 条请求的汇总。未逐请求重建全部历史实验，未逐篇外查引用。全局 JSON 逐行求和为 295,026,417，不能据此推断有这么多独立统计样本。

## 投稿判断

建议先做一次针对性大修。最有价值的是同一配额比例下的负载反转，以及用到达形态辅助实时选型的有限收益。主文应聚焦这两点。把轮次、主机代号、协议变体及历史失败细节移入补充。保留失败控制器作为设计动机。标题可简化为 “When Shorter CPU Quota Periods Raise Tail Latency: Workload Effects and Live Period Selection”。S5/S50 仍有惩罚，避免暗示必须存在父级限制。

## 必须修正

1. 重新对齐窗口。round14/clients.py 第 437–444、602–606 行把 112.5 四舍六入成 112，标签用全局序号整除 112，阶段数据仍按 45 秒。四阶段的标注边界为 44.8、89.6、134.4 秒，监控止于 179.2 秒。每台 C_live_10 有 80 个跨界窗口和 80 个完整错标窗口，不能把二者相加视为错误决策。标签未输入 controller.step，阶段延迟复算仍成立。Round 13 第 813 和 960 行也要核查。保留原始记录，按实际时间拆分纯窗口、跨界窗口和尾部未覆盖时间。用 previous 和切换时间报告驻留，用 target 报告决策。纯窗口敏感性结果见 results.txt。更新图、摘要、控制表和补充 S11–S13 中受影响项。
2. 删除第 7 节的最坏情况安全保证。两个节点各有 10 次单窗口升到 H100 的名义窗口结束时刻在距阶段开始 600 ms 处，尚未加唤醒与写入耗时。400 ms 是采样周期。即使严格延迟只有 400 ms，对于阈值 T，若延迟期请求占比为 w，条件超限概率分别为 pL 和 pS，则总体超限比例是 w pL + (1-w) pS。仅 w pL 小于 1-q 不能保证总量达标。例如 w=0.008、pL=1、pS=0.01 时总超限率达 1.792%。突发和闭环还需用实际请求计数估计 w。原公式可以描述延迟段单独占用的预算。按时间重算历史轨迹只能描述已有控制器，不能代替修正后程序的在线实验。
3. 限定消融结论。组合策略按旧标签有 4/672 个泊松窗口目标为 H100，按完全落在泊松阶段的窗口为 0/670，previous 为 H100 的有 4/670。仅速率策略目标为 670/670。能区分两类输入，不能推出总体延迟更优。三模式稳态相对 H5 的比值以仅速率 0.807 最低，时隙 0.842，组合 0.887。序列只有三种循环顺序，进入闭环的 4 次对比来自泊松到闭环，不能写成突发直接转闭环的消融证据。
4. 改写摘要、Highlights 和结论。第 4 节 Intel 仍有非零 G35，改为大幅降低。泊松 0.926 [0.806,1.016] 未证明等效。1 ms 统计、模型误差和干预提供机制支持，避免声称已追踪内部补充事件。Round 10 是训练后留出验证，与 Round 11 的事后最优参照分开命名。不要把触发回滚写成服务故障。
5. 区分所有阶段与剔除首秒。等权阶段 p99 的几何均值比不等于合并请求的 p99。原文区组 bootstrap 可保留，补充对数配对差的双侧符号翻转敏感性，假设零假设下独立区组差值符号可交换，未做多重比较校正。稳态两机约 0.041、0.049，全阶段约 0.053、0.090。每台只有十区组。全阶段闭环点估计为 1.088、1.028，需直述存在代价的可能性。不要以两机综合指标推断每个工作负载受益。

## 可直接替换的英文结果段

Across ten paired blocks per guest, the one-window controller reduced the equal-weight geometric mean of stage p99 ratios relative to a fixed 5 ms period. Including transitions, the ratios were 0.897 on EPYC and 0.914 on Xeon. The Xeon bootstrap interval included unity. Burst ratios were 0.739 and 0.812, while closed-loop ratios were 1.088 and 1.028. Excluding the first second of each stage yielded joint ratios of 0.870 and 0.8855. The controller evaluated offers every 400 ms. Its decisions could take longer when a workload transition fell inside an observation window.

## 投稿材料

主文 PDF 20 页，补充 5 页。公开标签存在。公开清单有 462 行，核实是否有额外条目再决定保留 461 的说法。避免承诺没有实际落地的机构存储、永久归档或 DOI。区分请求时间戳日志与抓包。核实作者、基金和利益声明，根据投稿时的期刊要求披露生成式 AI 辅助。README 中 camera-ready 和真实审稿状态须与实际情况相符。若坚持原先 Page001 命名规范，v15 的 fig_ 文件仍需统一。
