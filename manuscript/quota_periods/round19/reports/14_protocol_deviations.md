# 14 — 协议偏离、操作错误、重跑与缺失披露（Round19）

本文件随进展更新；最终版本将包含所有实际偏离。当前已发生并记录如下：

1. **Round18归档读取口径（非数据偏离）**：A1初次复算Round18审计时从git归档解压主track windows.csv.gz到临时目录后，因raw目录在归档中按track单独命名索引（main_raw_index.csv而非raw_index.csv）导致raw_index字段缺失；改为在/tmp构造兼容索引目录后重跑，两机mismatch=0。原始归档与历史结果未改动；不是Round18数据错误或新实验测量失败。
2. **B阶段工程smoke（非正式测量）**：冻结前在两节点运行tiny smoke测试4个配置（full/M0/scheduled S4/M3，每次约1.9s），用于验证r19run/cgroup/调度写回；期间发现base_spec缺少parent_burst字段并修复（冻结前），随后两节点smoke通过。smoke数据与日志在正式冻结前删除，不进入任何统计；正式B数据由冻结commit e...之后的runner生成。离线本地r19test.py合成测试在冻结前通过；测试本身不是实验测量。
3. **B阶段冻结时间**：B协议、harness、随机表与B1/B2/B3计划于2026-12-19T03:27:51Z写入FREEZE_B/KIT_B并提交 eddea0e43b7a9c79764b42486b9231ae002dd2ad，验证远端origin/master一致后才启动B1（首个正式runner start 2026-12-19T03:28:09Z LEC-069，03:28:12Z LEC-058）。B1/B2/B3使用同一冻结代码与计划；B2/B3在B1完成后由每节点只读验证脚本自动触发，均经过B1 rc0/完成/无failures检查后才启动，未改变实验内容。
4. **链式自动启动属预先冻结的调度，不是自适应修改**：B1/B2/B3计划与顺序在冻结协议和KIT中已声明；自动链路只检查当前track无failures且runner done，然后启动下一个冻结plan；没有根据B1结果更改B2/B3参数/样本量/指标。D/E不与B链自动串接；须在B诊断完成后另行冻结并启动。
5. **D阶段代码独立副本**：B冻结后为候选P3–P7新建controllers/fast_harness/（r19dcore/r19drun/policy），Round17原始规则P0/P1/P2在400ms路径保持不变；增加RollingBusy短窗和fast tick。此为D阶段新代码，不进入B1–B3（其部署目录保留冻结版本），将在D启动前单独SHA256冻结；B阶段冻结哈希不受影响。
6. **工具/检索限制**：本轮内部web_search返回HTTP402不可用；Task G改用公开OpenAlex REST API直接检索并保存原始JSON/CSV；无法读取的全文/不可访问数据库已如实记录，未编造文献。Task C perf/bpftrace/trace-cmd在预检时不可用，后续检查另记。
7. **尚无B/C/D正式失败或缺失**：截至14:45 local B1已完整40/40臂每节点完成且0 FAILED；B2运行中已10/60臂每节点、0 FAILED；尚无剔除、重跑、补块或计划变动。若后续出现错误，将在此记录实际行并保留failures.csv。
8. 其他Round18分析代码修复（Closed16标签、次级标签、探索分析器等）只在Round18报告中发生，本轮不改写Round18历史；Round19使用其修正归档结果/独立重算并对比，不将历史探索结果当预注册确认结论。
