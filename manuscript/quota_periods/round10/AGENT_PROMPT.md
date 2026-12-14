请在 3257085208/SCI-II 最新 master 上执行 Round 10。先读 manuscript/quota_periods/round10/README.md。仅用已有授权且当前确认隔离闲置的 LEC-069。不能确认资产、无生产业务、两颗可用 CPU、无额外祖先配额、专用可写 cgroup v2 子树或磁盘余量时停止。不要从归档中取连接信息。不要更改全局配置、线上服务或其他用户的资源。

在空目录解压 Round10-kit.zip。要求 Linux、Python 3.10+、NumPy、Redis 8.0.2 和可执行的 Nginx。确认 DELEGATED_SUBTREE 变量指向已启用 CPU 子控制器的专用空子树，不能用根控制组。先记录版本、UTC 时间和校验清单，运行以下命令，每步失败立即停止。

    sha256sum -c KIT.sha256
    python3 test.py
    python3 run.py preflight
    python3 analyze.py preflight

核查三种无配额开环负载各自 dispatch p99 不超过 40 ms、无跨批未完成和窗口末尾积压。通过后执行

    python3 run.py pilot LEC-069 "$DELEGATED_SUBTREE"
    python3 analyze.py pilot

检查试跑的实际 CPU 限制、运行日志、服务版本、响应完整性和采样开销。仅用试跑判断技术可行性，不改选型规则。若存在干扰或持续积压无法完成则中止并记录。将代码哈希、计划、环境版本、预检和试跑结果及冻结 UTC 时间单独归档。确认可安全执行后运行

    python3 run.py formal LEC-069 "$DELEGATED_SUBTREE"
    python3 analyze.py formal

正式期至少约四小时，提前确保连续可用时间。不要因观察到慢请求而剔除样本，不插补，不静默重跑。若出现生产干扰或技术故障则立即停止，保留不完整记录并说明原因。不要同时运行多个写入进程。

将预检、试跑、正式原始文件与汇总、冻结信息和异常记录分开归档。仅使用节点代号，检查压缩包内部，去掉连接信息、个人路径、凭据。按每包不超过 12 MB 归档并生成 SHA256 清单，普通分批推送至 manuscript/quota_periods/round10/results/LEC-069/，不覆盖已有数据，不强推。回复提交哈希、有效数、A/B 对照、训练选型、留出结果和 advance 判断。不要启动 Round 11。
