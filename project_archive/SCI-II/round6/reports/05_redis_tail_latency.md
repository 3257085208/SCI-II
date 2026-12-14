# 05 Redis 真实应用尾延迟（C3）

## 状态：**BLOCKED_NO_REDIS**

### 已尝试

1. `which redis-server redis-cli` → 均为空；
2. `apt-get -s install redis-server` → 解析成功（7.0.15，Debian 12 oldstable-security），说明仓库索引可用；
3. `timeout 5 bash -c 'echo > /dev/tcp/deb.debian.org/80'` → **NET_FAIL**（无外网出口）；
4. 未尝试从其他节点拷贝二进制（避免引入未审计的可执行文件）。

**结论**：在“不购买新资源、不绕过网络限制”的约束下，本机无法部署 Redis，C3 无法执行。
不得用内存数据库模拟器或容器代替真实 Redis。

## 已交付的可运行套件（`redis_kit/`）

| 文件 | 作用 |
|------|------|
| `bench_client.py` | 开环固定到达率客户端（GET/SET/MGET/Lua），逐请求 send/done 时间戳，无 coordinated omission |
| `statmon.py` | 1 ms 采样父子 `cpu.stat`（nr_periods/nr_throttled/throttled_usec） |
| `run_trial.sh` | 单次试验：新建 cgroup → Redis 绑 CPU 0 入子 cgroup → 预热 5 s → 压测 → 收集 |
| `analyze_redis.py` | ECDF、p50–p99.9、>35 ms / >50 ms 请求占比 |
| `README.md` | 两步法协议（容量标定 → 正式 A/B）与判定指标 |

## 若解除阻塞后的执行计划

1. Pilot：无子级限制下测最大稳定吞吐；选 65–75% 与 85% 两个到达率；确认 `nr_throttled` 增长且客户端 CPU <50%；
2. 正式：T0/T1/T3/T6 × 20 区组 × 2 到达率（160 次），每次预热 ≥5 s、测量 ≥30 s；
3. 分析：组间（T3/T6/T1 vs T0）与 T0 内部（窗口内 vs 窗口外）分层；
   报告 p99/p99.9、>35 ms 占比、服务端 CPU、限流计数与相位有效性。

## 对论文的影响

- 没有应用层证据，论文只能主张“微基准层面的长停顿”，不能主张“真实服务尾延迟恶化”；
- 这是投稿 Q2 系统/云期刊的最大缺口之一。
