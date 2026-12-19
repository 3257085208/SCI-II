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
