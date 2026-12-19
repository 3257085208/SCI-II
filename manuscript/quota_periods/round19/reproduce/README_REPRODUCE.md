# Round19 Reproducibility Guide (Task H)

所有正式/探索实验已于2026-12-19在既有LEC-069/LEC-058授权节点完成；本目录自包含冻结协议、代码、去标识化日志、结果CSV、全部原始R19RAW1请求归档（raw/，580个*.r19.gz（正式/探索B/D 560 + Task C 20），1.2328GB=~1.148GiB）、审计JSON、处理后CSV与10组SVG/PDF图。

## 前置环境
- Python3 + numpy + pandas（本机验证环境 /tmp/r18_venv/bin/python；环境缺库时设 R19_PYTHON 指向可用解释器）。matplotlib仅重画图时需要。
- g++（编译 Linux x86_64 独立raw解码共享库 analysis/r19decode.cpp 为 /tmp/r19decode.so；或设 R19_DECODE_LIB 指向已编译文件）。
- 不硬编码任何节点名/IP/端口/密码；实验节点名LEC-069/LEC-058仅作为数据目录标签/去标识化运行标识，无登录信息。

## 最小独立验证（无需实验节点）
```bash
cd round19
export R19_PYTHON=/tmp/r18_venv/bin/python   # 任何有numpy/pandas的Python
bash reproduce/build.sh        # 编译raw解码器+py_compile全部核心脚本
bash reproduce/smoke.sh        # 合成单元测试（schedule/WindowCache/Policy/M0-M3/closed_think；内置合成事件）
bash reproduce/verify_raw.sh LEC-069 b1_aa   # 对8个track分别运行；核验SHA/记录计数/窗口数/stage分位
bash reproduce/compute_stats.sh # 重算B1/B2/B3/D统计、B3 raw切片、D gate（若../round18存在同时重算R18；否则仅R19）
bash reproduce/make_figures.sh # 从processed/重生成figures/Page001..Page010 .svg/.pdf
```
- 自检基线：8个raw audit JSON均 mismatch_count=0、max stage p99 err≤0.00101ms；B1/B2/B3/D统计与processed/一致；D gate输出 selected=null、eligible=[]；10组图生成。
- `reproduce/run_track.sh`仅作安全包装：默认只打印命令；真实执行需 R19_REAL_CONFIRM=YES、已注册节点、空delegated cgroup；本归档不包含真实主机信息或自动连接配置。
- `reproduce/cleanup.sh`仅删除 /tmp/r19_work、/root/r19 与空 r19_delegated，拒绝当runner存在或subtree非空；不触碰pre-existing redis、/root/r14或任何全局配置。

## 目录
- protocols/：冻结B协议与A/B/D/C补充协议、ROUND19_MASTER。
- freeze/：随机计划b1_aa_plan.json/b2_monitor_plan.json/b3_switch_plan.json/d_screen_plan.json/mechanism_plan*.json、ANALYSIS_SPEC_B.json、make_r19d_plan.py/make_kit_c.py。
- harness/：B冻结runner/core/policy/r19test（commit eddea0e）；controllers/fast_harness/：D候选policy/runner/core（commit e021f1c）；controllers/probe_cgroup.py与fast_harness/mechanism_runner.py：C补充探针（KIT_C）。
- results/<node>/tracks/<track>/：runs.csv, stages.csv, windows.csv, switches.csv, controls.csv, probe_*.csv（如适用）。
- raw/<node>/<track>/：全部*.r19.gz；raw_index按track存为 raw/<node>/<track>_raw_index.csv（含file,bytes,records,sha256等）。
- audit/：8个r19_verify JSON；processed/：全部派生表；logs/：运行/审计日志（去标识化；不含凭据）；reports/：01–17与00执行摘要；figures/：Page001–010 SVG+PDF；literature/：公开OpenAlex检索原始结果；novelty_audit/、round17/round18等为历史对照（如打包内存在）。
- MANIFEST.csv列出关键归档文件/大小/SHA256；SHA256SUMS.txt为整个归档校验（若内容后续补丁以最终重生成版本为准）；顶层README_ARCHIVE说明分卷。

## 注意与限制
- raw归档为正式冻结数据，本次未修改任何原始请求记录；B2/B3在LEC-058的host异常完整保留（见报告04/05/06），不是数据损坏。
- 分析脚本内置seed与Bootstrap：随机计划19019/19020，bootstrap19100（20,000重采样）；机制探针19021。重新运行应产生相同点估计；不同软件版本浮点/分位类型可能有微小的数值差异。
- 大规模raw逐请求重算会消耗数分钟CPU/内存；如机器资源有限，先运行verify_raw或只读processed/。