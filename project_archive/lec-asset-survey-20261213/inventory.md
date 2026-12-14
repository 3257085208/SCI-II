# LEC 服务器资产调查报告

- 生成时间：2026-12-13（Asia/Shanghai）
- 数据来源：`~/termius-backup/`（hosts.csv / export.json / sshconfig / keys / known_hosts）
- 采集方式：只读采集脚本经 SSH stdin 执行；**未安装软件、未改配置、未重启服务、未做压力测试**
- 凭据：使用本机既有密钥、Termius 记录，以及本机加密凭据库中按条目取用的节点口令；报告与日志不含任何口令或私钥

## 1. 总览

| 指标 | 数值 |
|---|---|
| Termius 原始记录 | 79 |
| 去重后连接端点（address+port） | 78 |
| 去重后 IP/主机名 | 73 |
| TCP 可达端点 | 76 |
| SSH 采集成功（端点） | 41 |
| 成功采集的唯一服务器 | 40 |
| 失败 / 不可达（端点） | 37 |
| 闲置候选 | 11 |
| IDC 生产节点 | 7 |
| 重要业务 | 4 |
| 轻量业务 | 10 |
| 网络基础设施 | 8 |
| 用途不明 | 0 |

> 失败端点最多尝试 2 次即停止，未做口令猜测、端口扫描或反复重试。

## 2. 采集方法与限制

1. 端点去重：按 `address:port` 归一；再按 hostname（非 localhost）与解析 IP 合并同一台机器，例如
   `51.77.128.159` 的 22/2828 两个端口实为同一台 OVH KS-6（LEC-060 与 LEC-061）。
2. 连通性：先 TCP 探测（6s 超时、32 并发），仅对可达端点发起 SSH。
3. 认证：Termius 记录中的密钥优先；其余用统一口令；NKX 六面板节点使用凭据库 `~/.nkx-infrastructure` 的单条凭据
   （`bin/get` 经管道喂给 ssh，明文不落盘、不进上下文）；标记 `leaked`/`stale` 的凭据一律未使用。
4. 采集：`collector.sh` 以 `ssh 'sh -s' < collector.sh` 执行，纯只读（读 /proc、/sys、ss、systemctl、lsblk 等），
   12 路并发、单节点 100s 上限；唯一的 1 秒采样只用于计算 CPU 时间占比，不产生负载。
5. 补采：对首轮失败端点各做一次补充尝试（中继 `nkx-relay` 或节点凭据），仍失败即记录原因并停止。
6. NAT 规则未采集（不读取防火墙/iptables 配置），网络角色仅依据接口类型、GRE/WireGuard 隧道、BGP 守护进程与代理服务判定。
7. 未做的事：未安装软件、未改 SSH/防火墙/网络/内核参数、未启停服务、未读取数据库内容、未做任何压测、未创建虚机。

## 3. 不可达节点与原因

| 原因 | 数量 |
|---|---|
| 连接超时（TCP 无响应或长期不可达） | 18 |
| 认证失败（统一口令/密钥被拒绝） | 9 |
| 无路由（IPv6 不可达或地址已回收） | 5 |
| 端口拒绝连接（服务未监听/转发失效） | 4 |
| 其他 SSH 错误 | 1 |

逐节点明细见 `unreachable.csv`。`auth_failed` 的节点 SSH 服务正常，只是既有口令/密钥不匹配；
其中 CA 面板节点（192.99.100.74）的口令在凭据库中被标记为 `leaked`，本轮按规则未使用，因此记为认证失败。

## 4. 硬件与平台统计（去重后的唯一服务器）

- 合计 vCPU **244**，内存 **1042 GiB**，磁盘 **11092 GiB**
- PVE 上运行中的 KVM 虚机合计 **648** 台
- 具备嵌套虚拟化能力 **19** 台；ARM64 **4** 台

**架构分布**

| 类别 | 数量 |
|---|---|
| Intel x86-64 | 25 |
| AMD x86-64 | 11 |
| ARM64 | 4 |

**虚拟化形态**

| 类别 | 数量 |
|---|---|
| 普通KVM VPS | 19 |
| 支持嵌套虚拟化的候选VPS | 18 |
| 其他虚拟化环境(google) | 1 |
| 其他虚拟化环境(未识别) | 1 |
| 独立物理服务器 | 1 |

**服务商分布（按 ASN/标签）**

| 类别 | 数量 |
|---|---|
| Oracle Cloud | 6 |
| DediRock | 4 |
| OVHcloud | 4 |
| Alibaba Cloud | 3 |
| Tencent Cloud | 2 |
| Hytron | 2 |
| BeroHost | 2 |
| BandwagonHost | 1 |
| Cloudnium | 1 |
| ColoCrossing | 1 |
| DartNode | 1 |
| Huawei Cloud | 1 |
| CloudCone | 1 |
| LowEndCloud | 1 |
| Qiniu Cloud | 1 |
| ParadoxNetworks | 1 |
| AvaHost | 1 |
| GetVPS | 1 |
| Liberally (TW) | 1 |
| Google Cloud | 1 |
| VMISS | 1 |
| JuHost | 1 |
| BeroHost (DE) | 1 |
| HostIsHere | 1 |

**操作系统**

| 类别 | 数量 |
|---|---|
| Debian GNU/Linux 12 | 27 |
| Debian GNU/Linux 13 | 12 |
| Alpine Linux v3.23 | 1 |

**内核标识**

| 类别 | 数量 |
|---|---|
| 6.1.0-42-cloud-amd64 | 9 |
| 6.1.0-50-cloud-amd64 | 5 |
| 6.1.0-47-arm64 | 4 |
| 6.19.11-x64v3-xanmod1 | 3 |
| 7.0.14-24-pve | 3 |
| 7.0.14-26-pve | 2 |
| 6.18.37-x64v3-xanmod1 | 1 |
| 6.17.9-x64v3-xanmod1 | 1 |
| 6.1.0-31-amd64 | 1 |
| 7.0.14-25-pve | 1 |
| 6.12.111+deb13-cloud-amd64 | 1 |
| 6.12.107+deb13-cloud-amd64 | 1 |
| 6.18.59-x64v3-xanmod1 | 1 |
| 6.12.117+deb13-cloud-amd64 | 1 |
| 6.1.0-39-cloud-amd64 | 1 |
| 6.12.105+deb13-amd64 | 1 |
| 7.0.14-30-pve | 1 |
| 6.18.52-0-virt | 1 |
| 6.12.107+deb13-amd64 | 1 |
| 6.1.0-47-cloud-amd64 | 1 |

**国家/地区**

| 类别 | 数量 |
|---|---|
| US | 17 |
| DE | 5 |
| HK | 5 |
| CN | 4 |
| FR | 3 |
| IT | 2 |
| SG | 1 |
| MD | 1 |
| TW | 1 |
| CA | 1 |

**CPU 型号分布（前 12）**

| CPU 型号 | 台数 |
|---|---|
| Neoverse-N1 | 4 |
| QEMU Virtual CPU version 2.5+ | 3 |
| Intel(R) Xeon(R) Platinum | 3 |
| AMD EPYC 7551 32-Core Processor | 2 |
| Intel(R) Xeon(R) CPU E3-1245 V2 @ 3.40GHz | 2 |
| Intel(R) Xeon(R) Gold 6248 CPU @ 2.50GHz | 2 |
| AMD EPYC 9575F 64-Core Processor | 2 |
| Intel(R) Xeon(R) Platinum 8255C CPU @ 2.50GHz | 1 |
| Intel(R) Xeon(R) Gold 6226R CPU @ 2.90GHz | 1 |
| AMD EPYC-Genoa Processor | 1 |
| Intel(R) Xeon(R) Platinum 8168 CPU @ 2.70GHz | 1 |
| Intel(R) Xeon(R) CPU E5-2670 v2 @ 2.50GHz | 1 |

## 5. 用途分类明细

### IDC生产节点（7 台）

| ID | 名称 | 位置 | 规格 | 依据 |
|---|---|---|---|---|
| LEC-042 | LEC-HK-2 | HK/Mong Kok | 60c/251.7G/1228.8G | 158 台虚机运行中；PVE/panel 宿主（tap 虚拟网卡 162 个，面板进程 ['nkx-panel', 'pve-cluster', 'pve-firewall']） |
| LEC-043 | LEC-HK-01 | HK/Mong Kok | 50c/251.7G/1126.4G | 191 台虚机运行中；PVE/panel 宿主（tap 虚拟网卡 199 个，面板进程 ['nkx-panel', 'pve-cluster', 'pve-firewall']） |
| LEC-017 | LowEndCloud US FTM | US/Los Angeles | 32c/251.9G/1126.4G | 149 台虚机运行中；PVE/panel 宿主（tap 虚拟网卡 151 个，面板进程 ['nkx-panel', 'pve-cluster', 'pve-firewall']） |
| LEC-060 | OV | FR/Roubaix | 32c/125.8G/3481.6G | 134 台虚机运行中；PVE/panel 宿主（tap 虚拟网卡 134 个，面板进程 ['nkx-panel', 'pve-cluster', 'pve-firewall']） |
| LEC-075 | OVHcloud KS-LE-1 | FR/Roubaix | 8c/31.2G/894.2G | 4 台虚机运行中；PVE/panel 宿主（tap 虚拟网卡 7 个，面板进程 ['pve-cluster', 'pve-firewall', 'pve-ha-crm']） |
| LEC-056 | BeroHost 69o | DE/Frankfurt am Main | 4c/19.5G/200G | PVE/panel 宿主（tap 虚拟网卡 0 个，面板进程 ['pve-cluster', 'pve-firewall', 'pve-ha-crm']） |
| LEC-071 | LEC-DE-BERO-1 | DE/Frankfurt am Main | 4c/19.5G/200G | 12 台虚机运行中；PVE/panel 宿主（tap 虚拟网卡 12 个，面板进程 ['nkx-panel', 'pve-cluster', 'pve-firewall']） |

### 重要业务（4 台）

| ID | 名称 | 位置 | 规格 | 依据 |
|---|---|---|---|---|
| LEC-001 | TencentCloud 4C4G | CN/Beijing | 4c/3.8G/60G | 数据库 mariadbd；Web nginx（391 条连接） |
| LEC-033 | NKXvps | FR/Roubaix | 4c/15.6G/200G | 面板 1panel |
| LEC-008 | HUAWEI-SG | SG/Singapore | 2c/3.8G/60G | Web openresty（15 条连接）；面板 1panel |
| LEC-006 | ColoCroSsing NY 330T | US/Buffalo | 1c/0.9G/20G | Web nginx（5001 条连接） |

### 网络基础设施（8 台）

| ID | 名称 | 位置 | 规格 | 依据 |
|---|---|---|---|---|
| LEC-041 | GetVPS | US/Fremont | 4c/7.7G/60G | 运行 BGP 守护进程或监听 179 |
| LEC-003 | BandwagonHost | US/Los Angeles | 2c/2G/41G | 代理/隧道服务：gost,hysteria,x-ui,snell |
| LEC-023 | 185.121.24.153 | DE/Frankfurt am Main | 2c/3.8G/40G | 运行 BGP 守护进程或监听 179 |
| LEC-059 | 阿里云河源200M | CN/Shenzhen | 2c/1.9G/40G | 代理/隧道服务：gost |
| LEC-011 | CloudCone | US/Los Angeles | 1c/0.9G/14G | 代理/隧道服务：xray |
| LEC-044 | WAWO TW | TW/Neihu District | 1c/0.3G/5G | 代理/隧道服务：xray |
| LEC-050 | VMISS | HK/Hong Kong | 1c/0.9G/10G | 代理/隧道服务：gost,x-ui,v2ray,xray |
| LEC-051 | JuHost HK CMI | HK/Tung Chung | 1c/0.9G/20G | 代理/隧道服务：gost,xray |

### 轻量业务（10 台）

| ID | 名称 | 位置 | 规格 | 依据 |
|---|---|---|---|---|
| LEC-014 | Oracle-AMD-Two | US/Phoenix | 2c/0.9G/46.6G | iperf3 监听 5201（遗留测速服务端） |
| LEC-015 | Oracle-AMD-One | US/Phoenix | 2c/0.9G/46.6G | iperf3 监听 5201（遗留测速服务端） |
| LEC-049 | GoogleCloud Free | US/The Dalles | 2c/0.9G/30G | 业务服务 caddy.service,nk-api.service,nkxlicense.service；Web caddy |
| LEC-072 | HostIsHere | DE/Frankfurt am Main | 2c/1.9G/30G | 业务服务 avahi-daemon.service,caddy.service,shock-restock-bot.service,xuexitong-web.service；Web caddy |
| LEC-002 | Dedirock  ONE | US/Los Angeles | 1c/1.9G/30G | 业务服务 nkx-mirror.service,nkx-old-origin-forwarder.service |
| LEC-007 | DartNode | US/Boston | 1c/0.9G/10G | 数据库 kvrocks（仅本机） |
| LEC-020 | QiNiu TKO | US/Cambridge | 1c/1.9G/18.9G | 数据库 kvrocks（仅本机） |
| LEC-022 | DediRock Storage | US/Buffalo | 1c/2.4G/1536G | 业务服务 caddy.service,garage.service；Web caddy |
| LEC-048 | BeroHost IPv6 Only 0.84o | DE/Frankfurt am Main | 1c/1.9G/20G | 业务服务 rbot.service；面板 1panel；docker 容器 1 个 |
| LEC-063 | Dedirock  TWO | US/Los Angeles | 1c/1.9G/30G | 业务服务 nkx-old-origin-forwarder.service；数据库 kvrocks（仅本机） |

闲置候选（11 台）单列于第 7 节，避免与推荐表重复。

## 6. 科研节点推荐

> 全部推荐都需人工确认可实际占用；标为生产/网络的机器只能在其富余资源内、经同意后使用。

| 角色 | 节点 | 规格 | 推荐理由 |
|---|---|---|---|
| 核心算法开发节点 | LEC-056 BeroHost 69o | 4c/19.5G/200G AMD x86-64 BeroHost | 4c/19.5G/200G，PVE 待命宿主且当前 0 台虚机运行，cgroup v2 控制器完整，磁盘余 98G；适合作为算法开发/编译/基准测试主环境 |
| 核心算法开发节点 | LEC-033 NKXvps | 4c/15.6G/200G Intel x86-64 OVHcloud | 4c/15.6G/200G（余 177G），1panel + 12 容器，负载 0.22；资源充足但属在跑业务，只宜低干扰开发 |
| 可控实验节点 | LEC-069 无忧125 | 2c/1.9G/50G AMD x86-64 Tencent Cloud | 2c/1.9G/50G（余 46G），Tencent Cloud，除 SSH 与厂商监控 agent 外无业务，负载 0.00，适合 cgroup/cpu.max 可控实验 |
| 可控实验节点 | LEC-058 AlibabaCloud ShenZheng | 2c/1.7G/40G Intel x86-64 Alibaba Cloud | 2c/1.7G/40G（余 36G），Alibaba Cloud，仅 SSH 与 fleet agent，负载 0.17，第二可控节点 |
| 可控实验节点 | LEC-021 Oracle PHX ARM 1+6 2号 | 1c/5.8G/46.6G ARM64 Oracle Cloud | ARM64 1c/5.8G/46G（余 39G），Oracle，内存充足、连接数 5，适合内存压力与 PSI 观测 |
| 嵌套虚拟化实验节点 | LEC-075 OVHcloud KS-LE-1 | 8c/31.2G/894.2G Intel x86-64 OVHcloud | OVH KS-LE-1 裸金属 8c/31G/894G（Xeon E3-1245 v2），/dev/kvm 可写、cgroup v2 全控制器；嵌套 KVM 首选（当前 4 台虚机、负载 0.10，需先确认资源） |
| 嵌套虚拟化实验节点 | LEC-005 Cloudnium | 2c/1.9G/20G Intel x86-64 Cloudnium | 2c/1.9G/20G，Cloudnium KVM，/dev/kvm 可写且 VM 内暴露 vmx，少见的“VPS 内再开虚机”样本 |
| 嵌套虚拟化实验节点 | LEC-022 DediRock Storage | 1c/2.4G/1536G Intel x86-64 DediRock | 1c/2.4G/1.5T 大盘机，DediRock，/dev/kvm 可写；嵌套虚拟化 + 大容量磁盘组合 |
| 真实云环境观测节点 | LEC-001 TencentCloud 4C4G | 4c/3.8G/60G Intel x86-64 Tencent Cloud | Tencent Cloud 4c/3.8G，MariaDB + nginx 生产负载、391 条连接；适合观测真实云 CPU steal/PSI 与邻居干扰 |
| 真实云环境观测节点 | LEC-014 Oracle-AMD-Two | 2c/0.9G/46.6G AMD x86-64 Oracle Cloud | Oracle Cloud AMD 2c/0.9G，遗留 iperf3 服务端（5201）监听；适合云上网络路径与调度对照 |
| 真实云环境观测节点 | LEC-049 GoogleCloud Free | 2c/0.9G/30G AMD x86-64 Google Cloud | Google Cloud 2c/0.9G，运行 nkxlicense/caddy 轻业务；第三方云厂商对照样本 |
| 异构架构对照节点 | LEC-018 Oracle PHX ARM 1+6 | 1c/5.8G/46.6G ARM64 Oracle Cloud | ARM64 Neoverse-N1 1c/5.8G；与 021/070/073 同规格，可作 ARM 基线 |
| 异构架构对照节点 | LEC-070 Oracle TRN 1+6 1号 | 1c/5.8G/46.6G ARM64 Oracle Cloud | ARM64（Oracle Tokyo）1c/5.8G，连接数 4、负载 0.00；与 x86 同负载不同架构对照 |
| 独立泛化验证节点 | LEC-038 Dedirock THREE | 1c/1.9G/30G Intel x86-64 DediRock | 1c/1.9G/30G，DediRock，空闲且 /dev/kvm 可写；验证方法在低配独立 VPS 上是否成立 |
| 独立泛化验证节点 | LEC-039 AvaHost | 1c/0.5G/20G Intel x86-64 AvaHost | 1c/0.46G/20G，AvaHost，极小内存样本；检验资源受限下的退化行为 |
| 备用科研节点 | LEC-045 2607:5300:60:614a::1000 | 1c/0.9G/120G Intel x86-64 OVHcloud | 1c/0.9G/120G（余 96G），OVH，闲置；磁盘余量大，存储类实验备份 |
| 备用科研节点 | LEC-065 Aliyun HK CDT 200G | 2c/0.4G/0.4G Intel x86-64 Alibaba Cloud | 2c/0.4G Alpine，阿里云香港 CDT；系统极简，最小化对照组 |

排序逻辑：先看是否真的空闲、有无业务冲突，再看资源余量、架构差异与环境代表性；未按服务商知名度挑选。

## 6.5 科研维度覆盖

| 维度 | 可用节点数 | 代表节点 |
|---|---|---|
| CPU调度研究 | 21 | LEC-001、LEC-003、LEC-005、LEC-008、LEC-014 |
| 虚拟化研究 | 19 | LEC-002、LEC-005、LEC-006、LEC-007、LEC-011 |
| 内存管理研究 | 28 | LEC-001、LEC-002、LEC-003、LEC-005、LEC-008 |
| 存储与IO研究 | 6 | LEC-017、LEC-022、LEC-042、LEC-043、LEC-060 |
| 网络研究 | 33 | LEC-001、LEC-002、LEC-005、LEC-007、LEC-008 |
| 异构计算研究 | 4 | LEC-018、LEC-021、LEC-070、LEC-073 |
| 真实云环境观测 | 18 | LEC-001、LEC-008、LEC-014、LEC-015、LEC-018 |
| 独立算法验证 | 4 | LEC-005、LEC-058、LEC-069、LEC-072 |

同一台机器可同时命中多个维度；逐节点标签见 `inventory.json` 的 `research_tags` 字段。

## 7. 闲置候选（需人工确认）

| ID | 名称 | 服务商 | 规格 | 判断依据 |
|---|---|---|---|---|
| LEC-005 | Cloudnium | Cloudnium | 2c/1.9G/20G | 除 SSH/fleet agent 外无业务服务，负载 0.79/2vCPU，连接 10 条，无容器/虚机 |
| LEC-058 | AlibabaCloud ShenZheng | Alibaba Cloud | 2c/1.7G/40G | 除 SSH/fleet agent 外无业务服务，负载 0.17/2vCPU，连接 2 条，无容器/虚机 |
| LEC-065 | Aliyun HK CDT 200G | Alibaba Cloud | 2c/0.4G/0.4G | 除 SSH/fleet agent 外无业务服务，负载 0.00/2vCPU，连接 4 条，无容器/虚机 |
| LEC-069 | 无忧125 | Tencent Cloud | 2c/1.9G/50G | 除 SSH/fleet agent 外无业务服务，负载 0.00/2vCPU，连接 4 条，无容器/虚机 |
| LEC-018 | Oracle PHX ARM 1+6 | Oracle Cloud | 1c/5.8G/46.6G | 除 SSH/fleet agent 外无业务服务，负载 0.00/1vCPU，连接 4 条，无容器/虚机 |
| LEC-021 | Oracle PHX ARM 1+6 2号 | Oracle Cloud | 1c/5.8G/46.6G | 除 SSH/fleet agent 外无业务服务，负载 0.00/1vCPU，连接 5 条，无容器/虚机 |
| LEC-038 | Dedirock THREE | DediRock | 1c/1.9G/30G | 除 SSH/fleet agent 外无业务服务，负载 0.10/1vCPU，连接 5 条，无容器/虚机 |
| LEC-039 | AvaHost | AvaHost | 1c/0.5G/20G | 除 SSH/fleet agent 外无业务服务，负载 0.08/1vCPU，连接 2 条，无容器/虚机 |
| LEC-045 | 2607:5300:60:614a::1000 | OVHcloud | 1c/0.9G/120G | 除 SSH/fleet agent 外无业务服务，负载 0.14/1vCPU，连接 2 条，无容器/虚机 |
| LEC-070 | Oracle TRN 1+6 1号 | Oracle Cloud | 1c/5.8G/46.6G | 除 SSH/fleet agent 外无业务服务，负载 0.00/1vCPU，连接 4 条，无容器/虚机 |
| LEC-073 | Oracle TRN ARM 1+6 2号 | Oracle Cloud | 1c/5.8G/46.6G | 除 SSH/fleet agent 外无业务服务，负载 0.00/1vCPU，连接 4 条，无容器/虚机 |

判定不只依赖 CPU 使用率：同时要求无业务服务（排除 SSH 与 fleet 监控 agent）、无容器/虚机、无数据库/Web/代理监听、
单核负载低于 0.5；即便如此仍标为“候选”，需人工确认。

## 8. 风险与后续建议

1. **认证分层**：37 个端点失败，其中 9 个是口令/密钥不匹配。
   建议逐台确认是否仍在使用；仍在用的应把口令登记进凭据库，而不是依赖记忆或单一统一口令。
2. **面板节点满载**：LEC-042/043/060/061/017 分别承载 134–191 台虚机，负载 20–63，不宜直接做实验宿主；
   建议在 PVE 内新建隔离实验虚机，通过 cgroup 限额保障不影响生产。
3. **复用脚本**：`collector.sh` 可在任意 Linux 上以 `ssh 'sh -s' < collector.sh` 只读执行，输出为 KEY|VALUE 文本，
   便于后续增量复查与版本对比。
4. **凭据卫生**：CA 面板节点口令仍标记为 `leaked` 且未轮换（按冻结令本轮未做任何变更），建议排期处理。
5. **嵌套能力边界**：本轮仅依据 `/dev/kvm` 与 CPU 标志判断，未创建任何虚机验证；正式使用前需实测。

## 9. 附录：交付物

| 文件 | 内容 |
|---|---|
| `inventory.json` | 每台主机的完整结构化数据（系统/CPU/虚拟化/内存/存储/网络/业务/分类/科研标签） |
| `inventory.csv` | 汇总表，便于筛选排序 |
| `inventory.md` | 本报告 |
| `research_candidates.csv` | 科研节点推荐及理由 |
| `unreachable.csv` | 不可达节点与原因 |
| `collector.sh` | 可复用只读采集脚本 |
| `collection.log` | 脱敏采集日志 |
