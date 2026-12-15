只执行 SCI-II Round 11。不要重跑 Round 10。只在运营者已确认独占、闲置、无生产业务的 LEC-069 上运行，预留至少 4 小时纯测量及额外的试跑、压缩和分析时间。核对节点身份、空闲状态、授权的空白 cgroup v2 子树和空间，任一不满足就停止。参数 LEC-069 仅是人工确认，程序无法验证物理节点身份。禁止变更全局配置、使用生产节点或输出连接信息。不要把任何凭据写入文件。

从私库在干净目录解开 Round11-kit.zip，阅读 PROTOCOL.md。使用已安装的 Python 3、NumPy、pandas 和 Redis 8.0.2。将环境变量 DELEGATED_SUBTREE 指向已授权的专用空子树。在解包目录执行

    sha256sum -c KIT.sha256 && python3 launch.py LEC-069 exclusive-idle

程序自动测试、冻结、试跑、检查、正式回放和复算。失败保留现场，禁止替换坏结果、覆盖旧数据、跳过门槛或人为选择试次。完成后核对 RESULTS.sha256，确认 60 个正式运行、240 个阶段和 2880 个窗口，汇报 APC 对 H5 的总体和分模式 p99、吞吐、回滚与切换时间，并报告所有异常。禁止把自动识别能力或线上收益写成已证明。

将 freeze.json、KIT.sha256、RESULTS.sha256、pilot 和 formal 全量归档，按不超过 12 MiB 分卷，生成 SHA256 清单并实际解卷校验。脱敏复核后把所有结果与报告普通推送至私库 manuscript/quota_periods/round11/results/LEC-069/，核对远端提交。禁止强推或覆盖其他改动。
