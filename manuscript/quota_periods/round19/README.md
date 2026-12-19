# Round 19 — 失败诊断、预注册A/A/监控/切换实验、候选筛选与负结果归档

本目录为Round19完整交付：正式B1/B2/B3与探索D筛选均按冻结计划执行；全部原始请求归档、结果CSV、独立审计、统计表、图、报告、复现脚本在内。基线origin/master c92a6e44（B阶段前）；B冻结提交eddea0e43b7a9c79764b42486b9231ae002dd2ad；D设计与合成冻结提交e021f1c3d52952022bd051fc6b634335157d194e。

## 核心状态（截至2026-12-20 00:52 Asia/Shanghai）
- **B1/B2/B3全部rc0完成**：每节点40/60/140臂-run；0 failures、无剔除/重跑。B1 A/A在LEC-069通过5% NI单侧上界但LEC-058 1.0517边缘失败；两机TOST均未证等效。
- **性能机制**：固定H100 Closed16 p99≈H5的4.53倍（AMD clean；Intel clean子期4.36），切回H5完整56s p99回到H5附近；raw早期切片显示0–400ms有切换瞬态（+400ms S3/S0≈5.4×；+100ms≈2.0×；0/+50ms约1.0×但0ms在首50ms有小窗过渡尖峰）。
- **Intel host异常**：LEC-058 B2 blocks9–14、B3 blocks0–15全模式退化（burst p99数秒–28s；原因未定位，steal=0），完整保留、预注册全量照报并标注事后干净子期敏感性；不可用于确证Intel监控/切换。
- **D候选筛选**：40/40臂-run每节点rc0；8候选无任何通过预注册gate（eligible=[]，selected=null）；P3–P5实机振荡（候选切换/run中位最高1201），P6保守无收益，P7稳定但closed/G4/成本不达标，P2存在closed代价。**不进入Task E正式验证**；Task F未执行。
- **Task C机制**：tracefs/perf/bpftrace/trace-cmd受能力与安全限制，全局tracepoint未启用（内核内部恢复精确时刻BLOCKED）；只读5ms probe捕捉到H5 cgroup throttle~150–180次/s、~0.44–0.47s/s和切换后数十ms内出现throttle记账变化（中位39ms，不能当内核精确时间）。
- **数据质量**：B/D 560 raw文件1,209,839,108 bytes+Task C 20 raw文件22,966,175 bytes=580文件1,232,805,283 bytes，全SHA/bytes核对；B/D 318,192,339条请求/204,400窗，8 audit mismatch=0、p99重建误差≤0.00101ms；C两成功track共6,238,289请求、mismatch=0。
- **清理**：两节点已确认r19进程0、/root/r19与/tmp/r19_work不存在、委派cgroup移除；pre-existing redis=1、/root/r14保留（logs/cleanup_*.log）。

## 交付内容
- `reports/00_executive_summary_zh.md`：20问逐项回答、结论、限制与建议（先读）；`reports/01..17`：详细审计/诊断/各实验/claim matrix/局限。
- `raw/`：580个R19RAW1 `*.r19.gz`（B/D/C）及 per-track/combined索引；`results/`：620+B/D臂-run+C20的成功/失败日志、stages/windows/switches/controls/probe；`audit/`：独立raw核验JSON；`processed/`：全部派生表；`figures/`：10页SVG+PDF。
- `protocols/`, `freeze/`, `harness/`, `controllers/fast_harness/`, `controllers/probe_cgroup.py`, `analysis/`：冻结协议、随机计划、B/D/C代码、验证/统计/图脚本。
- `literature/`：OpenAlex公开API原始检索结果；`reproduce/`：无需实验节点的复现入口与README；`logs/`：完整去标识运行/审计/清理日志。
- `dist/review_round19.zip`：轻量审阅包（不含raw/results大文件；完整raw/results在本目录）。`MANIFEST.csv`与`SHA256SUMS.txt`。

## 如何复现（独立于节点）
见 `reproduce/README_REPRODUCE.md`；短版：`export R19_PYTHON=/path/to/python-with-numpy-pandas; bash reproduce/build.sh; bash reproduce/smoke.sh; bash reproduce/verify_raw.sh LEC-069 b1_aa; bash reproduce/compute_stats.sh; bash reproduce/make_figures.sh`。R19_PYTHON本环境为/tmp/r18_venv/bin/python；系统python3无numpy时需指定。

## 严禁越界声称
不修改V20或宣称新控制器成功；不把20块/4块探索结果宣称为正式确认；不忽略Intel host异常；不宣称首次文献创新；不宣称内核tracepoint已观测；不把未执行的Task E/F写成有结果。详细边界见reports/09、10、13、15、16、17。
