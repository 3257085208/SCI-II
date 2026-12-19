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
## 最终补记（2026-12-20）
- **B1–B3无正式偏离/失败**：B1 40/40每节点、B2 60/60、B3 140/140均rc0完成；0 failures.csv；没有删块/换臂/重跑。自动链启动B2/B3严格只检查前track完成状态，不依据结果改动计划。实际UTC：B1 03:28:09/12–06:03:22/06:04:06；B2 06:03:28–09:56:11（069）/06:04:15–10:01:43（058）；B3 09:56:13–12:42:38（069）/10:01:46–12:50:21（058）。
- **LEC-058 host级退化异常（B2 blocks9–14、B3 blocks0–15）**：所有模式同受影响，保留全量为预注册估计，另报明确标注的事后干净子期敏感性（B2 blocks0–7；B3 blocks16–19 n=4）；未作为剔除/重跑依据，不影响B/D完整率，但使Intel B2/B3确认性解释受限（报告04/05/06）。异常原因未定位；steal恒0；可能外部/虚拟化性能漂移。
- **D阶段代码/协议冻结**：KIT_D/FREEZE_D于2026-12-19T10:13:50Z生成、commit e021f1c于10:14:01Z推送；此时B3仍在运行但D候选参数/门槛基于A/Round18诊断与事先设计，未查看B3结果；D运行13:27:34/37Z–16:02:44/16:03:34Z，40/40节点rc0、0 failures、无删改。后续未根据B/D结果修改D门槛/候选定义。
- **原始数据拉取时机**：B/D全部测量完成（D最后16:03:34Z）之后才拉取raw（开始约16:07Z，完成16:29:53Z）；期间仅有约每10分钟一次极短只读SSH进度查询（<1s），没有大文件传输；B3/D早期测量期间未拉raw；D时远程仅执行已冻结D计划，未调整。拉取后560文件SHA/bytes全对，audit mismatch0（报告06）。
- **Task C机制探针工程失败与修订（仅探索性，不影响B/D）**：
  1) v1 mechanism_probe：mechanism_runner缺 import subprocess，两节点第一run在run_sequence前即NameError失败，写failures.csv，无有效机制数据；故障记录保留为 results/<node>/tracks/mechanism_probe/failures.csv 与 logs/mechanism_probe_<node>.log。
  2) v2计划 mechanism_plan_v2.json：修正import后，部署循环失误仅将修好的runner送达069；069启动v2（10 items）并正常执行；Intel v2因仍是旧runner同名失败，另留 results/LEC-058/tracks/mechanism_probe_v2/failures.csv。
  3) v2b计划 mechanism_plan_v2b.json：为Intel重新部署修正runner与同20项（只改track字段匹配），track=mechanism_probe_v2b重新启动并正常执行；与AMD v2为同一预冻结items/seed19021/protocol，均保留日志。曾出现一次pkill模式误杀含自身SSH命令导致未启动，已无副作用重发；探测运行前无有效数据丢失。KIT_C_v1_failed.sha256/FREEZE_C_v1_failed.json保留，FREEZE_C.json修订至revision3并记录。
- **其他脚本修正**：reproduce/smoke.sh与verify_raw.sh相对路径由./build.sh改为./reproduce/build.sh（首次运行报No such file后修复并重跑smoke通过）；random/分析脚本修复不涉及正式原始数据或预注册B/D计划。D筛选退出后selected=null、eligible=[]；Task E未启动；Task F未执行；Task C tracepoints按安全限制禁用；Task G内部web_search402后改用OpenAlex公开API，已保存原始JSON/CSV。
- **其他**：raw_index按track拆分保存在raw/<node>/<track>_raw_index.csv；未改数据。所有raw文件大小/哈希见audit及报告06。
- **Task C探针补充披露**：有效v2/v2b各10/10 rc0/0failure，raw20文件哈希bad0、两track独立verifier mismatch0（069 3,278,227请求；058 2,960,062请求）。但每节点第一个run的probe文件缺失（探针进程启动早于tdir目录创建，静默失败；共18/20有效probe文件），第一run原始数据未用于探针时间线，未补造/重跑；cpu.pressure解析下标错误导致some_total/full字段空，仅some_avg10有效（未用于精确结论）。这些为探索性补充观测的覆盖限制，不影响B1–B3/D或正式raw归档。
