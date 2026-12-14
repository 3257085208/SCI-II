# 06 跨内核 / 跨架构复现（C4）

## 状态：**BLOCKED_NEEDS_CREDENTIALS**（不是“没有节点”，而是“没有可用凭据”）

### 授权与可达性核查（2026-12-13，编号化记录）

| 节点 | 平台（据资产调查） | TCP/SSH 可达 | 认证结果 |
|------|--------------------|--------------|----------|
| LEC-069 | 2 vCPU AMD，Debian 13，6.12.107 | 是（SSH banner） | **publickey 拒绝**（本会话 6 个已授权密钥全部失败） |
| LEC-058 | 2 vCPU Intel，Debian 13，6.12.105 | 是 | 未继续尝试（避免触发防护） |
| LEC-018 | 1 vCPU ARM64，6.1.0-47 | 是 | **publickey 拒绝** |
| LEC-039 | 1 vCPU x86，6.1.0 | 是 | **publickey 拒绝** |
| LEC-038 | 1 vCPU x86，6.1.0 | 端口 22 拒绝；2828 未验证 | 未继续 |

资产调查包 `lec-asset-survey-20261213` 明确“不含任何口令、私钥”，
采集使用的是 Termius 侧的凭据，本会话无法访问；因此无法在不绕过安全边界的前提下登录这些节点。

**按约束：不猜测口令、不复制/窃取凭据、不使用容器冒充内核 → C4 标记 BLOCKED，并交付可一键运行的复现包。**

## 已交付：`cross_kernel_kit/`

| 文件 | 作用 |
|------|------|
| `cpu_load.c` | 与 LEC-005 相同的负载源码（可移植 C + pthread） |
| `Makefile` | `make` 即编译（gcc，x86_64 与 aarch64 均可） |
| `README.md` | 协议、最小样本量、需记录的平台字段 |

### 在获得凭据后的最小执行序列（LEC-069）

```
make
python3 runner.py --plan plan_t0_natural.json --out raw/    # 40 次自然相位
python3 runner.py --plan plan_blocks.json --out raw/        # 20 区组 × T0/T3/T6/T1 = 80 次
python3 analyze_cross_kernel.py raw/ > result_lec069.json
```

### 1 vCPU 节点（LEC-018/LEC-039）的特别处理

- 1 ms statmon 会与负载抢唯一的核，**必须拆分为**：
  a) 无 statmon 的纯负载 T0/T3/T6/T1 对照（15–20 区组）；
  b) 独立的 20 次低频探针（10 ms 采样）仅用于估计 6.1 的相位分布；
- 两批数据不得混合估计总体发生率。

## 解除阻塞所需

1. 将本会话的公钥加入上述节点的 `authorized_keys`（或提供只读/受限账号）；
2. 确认节点空闲且允许 CPU 绑定与 cgroup v2 操作；
3. 确认 6.1 内核的 `sched_cfs_bandwidth_slice_us` 与 tracefs 情况（6.1 可能有 hrtimer tracepoint）。

## 对论文的影响

- 单内核结论无法外推到主线 6.12 / 6.1 / ARM64；
- 跨内核是审稿人最可能要求的补充实验；在拿到凭据前，论文只能声称“本内核可复现”。
