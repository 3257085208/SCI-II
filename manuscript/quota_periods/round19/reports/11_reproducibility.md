# 11 — 可复现性工程（Task H）

本目录提供独立于实验服务器的分析与验证入口。install-free 核心：Python3 + numpy + pandas + matplotlib（仅画图）、g++（仅编译独立raw decoder）。所有依赖版本、种子、主机环境与原始数据字段见 reproduce/README_REPRODUCE.md；脚本位于 reproduce/，均默认安全模式，不硬编码节点、密码、地址、端口或私钥。

## 已实现的一键入口
- 环境检查: reproduce/check_env.sh（可带 --ssh alias 做只读远端检查）
- 编译/语法检查: reproduce/build.sh（生成 analysis/r19decode 的共享库并py_compile）
- 本地合成 smoke: reproduce/smoke.sh（r19test.py: schedule、WindowCache、Policy、M0-M3、scheduled switch、closed_think；另加 fast controller 合成测试）
- 实机 runner 安全包装: reproduce/run_track.sh（默认仅打印命令；需 R19_REAL_CONFIRM=YES，检查subtree空/负载，不含地址）
- 原始包独立校验: reproduce/verify_raw.sh（analysis/r19_verify.py，检查R19RAW1 SHA/bytes/raw_index/record count/顺序/planned burst count/阶段p99）
- 临时资源清理: reproduce/cleanup.sh（仅清理 /tmp/r19_work、/root/r19 与空 r19_delegated；有runner或非空subtree拒绝）
- 统计/图复算: reproduce/compute_stats.sh 与 reproduce/make_figures.sh（见文件；所有冻结B与后续D/E/F的数据表由这些入口或分析脚本逐项重算）
- 关键统计脚本: analysis/r19_power.py（功效/方差/LOO/趋势）、analysis/r19_round18_slices.py（A2 raw逐请求切片）、analysis/r19_strata.py、analysis/r19_bstats.py（B1/B2/B3块bootstrap）、explore/verifier等（Round18既有）。
- 所有随机种子：随机表/因果计划 seed19019；bootstrap seed19100；功效模拟seed19102/19103；D计划seed19020；均固定并记录在freeze/与报告中。

## 第三方面向的最低验证流程（无需实验服务器）
1. 解压/克隆归档，进入 round19/，按 archive README 解压必要的 windows.csv.gz（若已压缩储存）。
2. bash reproduce/build.sh && bash reproduce/smoke.sh。
3. bash reproduce/verify_raw.sh LEC-069 b1_aa；对B2/B3/D同理（需要 raw/<node>/raw_index.csv 或按track索引，见 README）。
4. python3 analysis/r19_bstats.py --root . --track b1_aa --out processed 等，生成全部表；运行 make_figures.sh 生成Page*.svg/pdf。
5. sha256sum -c SHA256SUMS.txt 与 MANIFEST.csv 对账；预期 hash/行数见报告11/final sync。
（待最终归档后，本报告追加实际 smoke/脚本运行结果与限制。）

## 最终验证（2026-12-20）
- 路径修正：smoke.sh/verify_raw.sh相对路径改为 ./reproduce/build.sh（首轮直接运行暴露No such file；修复后验证通过）；R19_PYTHON示例 /tmp/r18_venv/bin/python（系统python3无numpy/pandas）。
- 实际运行：R19_PYTHON=... R19_DECODE_LIB=/tmp/r19decode_test.so bash reproduce/build.sh → "build OK"；bash reproduce/smoke.sh → ALL R19 SMOKE TESTS PASSED（M3 event_calls102232/writes4/advance_cost8790；scheduled switch wake late0.016ms；closed_think n10244）；bash reproduce/make_figures.sh → FIGURES_DONE 10；/tmp/r19decode.so与独立verifier编译/使用正常。
- 原始验证：所有8个audit JSON mismatch_count=0，max stage p99 err≤0.00101ms；560原始归档SHA/bytes bad=0（合计1,209,839,108 bytes）；合计318,192,339原始请求、204,400 windows。
- 最终归档：MANIFEST.csv 881条（path/category/bytes/sha256），SHA256SUMS.txt 883行（含MANIFEST与dist/review_round19.zip）；dist/review_round19.zip（225 entries，约1.39MB）轻量审阅包（报告/协议/代码/processed/图/audit/literature/manifest；不含raw/results大文件；完整raw/results在本目录）。raw共580文件1,232,805,283 bytes（B/D 560=1,209,839,108 + C 20=22,966,175）；单文件max~3.5MB；results windows.csv最大~11MB<12MiB。隐私正则扫描非gz文本：IP/私钥/root@/password/SSH凭据命中0；数据标签LEC-069/LEC-058为去标识节点别名。所有文件≤12MiB阈值或已由raw原格式单文件<4MB满足；不生成额外未验证分卷。Git普通fast-forward推送、不强推；B/D/C冻结与最终提交见README/报告14。