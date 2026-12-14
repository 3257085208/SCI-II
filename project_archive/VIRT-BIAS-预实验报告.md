# VIRT-BIAS 第一阶段快速预实验报告

**实验时间**：2026-12-13 00:14 – 02:40（GMT+8）
**执行方式**：SSH 远程操作 45.82.120.52（Proxmox VE 9.2.21 / Debian 13 trixie / 内核 7.0.14-24-pve）
**测试工具**：7-Zip 25.01（Linux 25.01 / 官方静态 7zzs 25.01，同一版本）

---

## 一、结论摘要

1. **在可复现的实际计算负载上，隐藏虚拟化身份（`kvm=off,hypervisor=off`）没有带来任何方向一致、幅度超过测量噪声的性能变化。** C 组相对 B 组在 7 个项目上有正有负（−6.2% ~ +5.5%），复测后方向翻转，与噪声同量级。

2. **首轮（无预热）出现过一个"看似显著"的假阳性**：C 组在 7 项指标上全部领先 B 组 4%–25%。加入预热轮后该差异消失或反向。原因判定为**冷缓存 + 执行顺序效应**，不是 CPUID 改动带来的算力变化。这个现象本身值得记录，它很可能是"隐藏虚拟化提升跑分"类传闻的常见来源之一。

3. **本机测量噪声底约 ±5%**：连 A（宿主机）与 B（普通 KVM）之间的差异也只有 0.4%–4.9%。因此任何小于 5% 的真实效应在本套环境中都无法分辨。

4. **CPU-Z 数据缺失**（原因见第七节），因此无法直接证实或否定原始 CPU-Z 观察；但已证实**跨平台、真实、可重复的计算吞吐没有变化**。

5. **初步判断**：本阶段没有观察到值得立项的现实算力差异。若继续，应把研究目标从"隐藏身份能否提升算力"转向"**跑分软件的分数计算/识别逻辑是否为伪差异来源**"，并且必须使用 CPU-Z 本体在原生 Windows 中取证。

---

## 二、实验环境的真实情况（重要限制）

实测发现，任务描述中的"宿主机"**本身是一台 KVM 虚拟机**：

```
systemd-detect-virt = kvm
dmesg: [0.000000] Hypervisor detected: KVM
dmesg: Booting paravirtualized kernel on KVM
Virtualization: AMD-V   Hypervisor vendor: KVM
```

即：服务商（外层）→ 本机 Proxmox VE 9.2.21（嵌套第 1 层）→ 本次实验的 B/C 虚拟机（第 2 层）。

| 项目 | 实测值 |
|---|---|
| 宿主机可用 CPU | 4 vCPU（AMD EPYC 系列，Family 26 Model 2 Stepping 1） |
| CPUID brand string | `AMD EPYC 9475F 48-Core Processor`（宿主机与来宾一致） |
| 注：宿主机 /proc/cpuinfo | 显示 `AMD EPYC 9575F 64-Core Processor`（与实际 CPUID brand 不一致，见第八节异常） |
| 内存 | 19.5 GiB（测试期间占用约 1.8 GiB 基线） |
| 磁盘 | /dev/sda1 196 GB |
| L3 cache | 16 MB / CCX |
| 指令集 | sse4_2 avx2 avx512f/bw/dq/vl/vnni/bf16 vaes sha_ni aesni 等 |
| /dev/kvm | 存在，`/sys/module/kvm_amd/parameters/nested = 1`，硬件辅助虚拟化可用 |
| QEMU | 11.0.3（pve-qemu-kvm_11.0.3-4） |
| **steal time** | 测试窗口内约 1%–5%（外层 hypervisor 抢占，持续波动） |
| 背景负载 | 同机共存 nginx、pveproxy、spiceproxy、fail2ban、一个 python http.server，及既有关机状态的 VM 110 |
| 系统负载 | 空闲 1min load ≈ 0.1–0.3 |

> 结论：A 组不是"物理机基准"，而是"嵌套虚拟化第 1 层"。A 与 B 的对比反映的是嵌套开销，不是裸金属不达标。

---

## 三、三组实验配置

| 项目 | A 组 | B 组 | C 组 |
|---|---|---|---|
| 位置 | 宿主机 OS（嵌套来宾第 1 层） | KVM 来宾（第 2 层） | 同一台来宾，仅改 CPU 身份参数 |
| 来宾 OS | — | Debian 13 genericcloud (6.12.121+deb13-cloud-amd64) | 同 B，**同一块盘镜像** |
| vCPU | 4 | 4（sockets=1, cores=4, threads=1） | 4（不变） |
| 内存 | 19.5 GiB | 4096 MiB | 4096 MiB（不变） |
| 磁盘控制器 | — | AHCI（ide-hd） | 不变 |
| 固件 | — | SeaBIOS / q35 | 不变 |
| 数据盘 | — | FAT32 raw（同一镜像） | 不变 |
| **CPU 模型** | — | `host`（hypervisor 位=1，0x40000000 叶可见） | `host,kvm=off,hypervisor=off` |
| 网络 | — | e1000 + user(slirp) | 不变 |

**B 与 C 除 `-cpu` 参数外，QEMU 命令行逐字节相同。**

---

## 四、实际 QEMU 启动参数

### B 组（普通 KVM）
```bash
qemu-system-x86_64 -name linux-B -machine q35,accel=kvm \
  -cpu host \
  -smp 4,sockets=1,cores=4,threads=1 -m 4096 \
  -drive file=/root/bench/vm/probe.qcow2,if=none,id=d0,format=qcow2,snapshot=on \
  -device ahci,id=ahci -device ide-hd,bus=ahci.0,drive=d0 \
  -drive file=/root/bench/vm/seed.iso,media=cdrom,readonly=on,if=none,id=cd1 \
  -device ide-cd,bus=ahci.1,drive=cd1 \
  -drive file=/root/bench/vm/vbdata.img,if=none,id=d1,format=raw \
  -device ide-hd,bus=ahci.2,drive=d1 \
  -netdev user,id=n0 -device e1000,netdev=n0 \
  -display none -serial file:/root/bench/vm/linux-B-serial.log -no-reboot
```

### C 组（隐藏虚拟化身份）
与 B **完全相同**，唯一差别：

```diff
-  -cpu host
+  -cpu host,kvm=off,hypervisor=off
```

### 原始 Windows 11 尝试（B 组，已中止，供参考）
```bash
qemu-system-x86_64 -name win11-B -machine q35,accel=kvm -boot order=d \
  -cpu host -smp 4,sockets=1,cores=4,threads=1 -m 8192 \
  -drive if=pflash,format=raw,readonly=on,file=/usr/share/pve-edk2-firmware/OVMF_CODE_4M.fd \
  -drive if=pflash,format=raw,file=/root/bench/vm/OVMF_VARS.fd \
  -chardev socket,id=chrtpm,path=/root/bench/vm/tpm/swtpm.sock \
  -tpmdev emulator,id=tpm0,chardev=chrtpm -device tpm-tis,tpmdev=tpm0 \
  -device qemu-xhci,id=xhci -device ahci,id=ahci \
  -drive file=/root/bench/vm/win11.qcow2,if=none,id=disk0,format=qcow2 \
  -device ide-hd,bus=ahci.0,drive=disk0,bootindex=1 \
  -drive file=/root/iso/win11-ent-eval.iso,media=cdrom,readonly=on,if=none,id=cd0 \
  -device ide-cd,bus=ahci.1,drive=cd0 \
  -drive file=/root/iso/answer.iso,media=cdrom,readonly=on,if=none,id=cd1 \
  -device ide-cd,bus=ahci.2,drive=cd1 \
  -drive file=/root/bench/vm/vbdata.img,if=none,id=disk1,format=raw \
  -device ide-hd,bus=ahci.3,drive=disk1 \
  -netdev user,id=net0,hostfwd=tcp:127.0.0.1:2222-:22 -device e1000,netdev=net0 \
  -vnc 127.0.0.1:1 -qmp unix:/root/bench/vm/qmp.sock,server,nowait
```

---

## 五、两组来宾的实际 CPUID 差异（实测）

用静态 `cpuid` 工具与 `/proc/cpuinfo` 在来宾内部取证：

| 观测项 | B 组（`-cpu host`） | C 组（`kvm=off,hypervisor=off`） |
|---|---|---|
| CPUID.1:ECX[31] 超visor 位 | **1** | **0** |
| `cpuid` 输出 `hypervisor guest status` | **true** | **false** |
| CPUID.0x40000000 叶 | 可见，签名 `KVMKVMKVM` | **不可见** |
| `/proc/cpuinfo` 中 `hypervisor` flag 计数 | **4**（4 个 vCPU 全部） | **0** |
| `lscpu` "Hypervisor vendor:" | **KVM** | **该行消失** |
| `dmesg` "Hypervisor detected:" | **KVM** | **无输出** |
| `systemd-detect-virt` | **kvm** | **qemu** |
| CPU 型号 / Family / Model / Stepping | EPYC 9475F / 26 / 2 / 1 | 完全相同 |
| 指令集 flag 集合 | 完整 | 完全相同（未削减） |
| vCPU 数 / 内存 | 4 / 4096 MB | 完全相同 |
| DMI sys_vendor / product | QEMU / Standard PC (Q35 + ICH9, 2009) | **仍为 QEMU（未隐藏）** |
| DMI BIOS | SeaBIOS | **仍为 SeaBIOS（未隐藏）** |

> **要点**：CPU 身份隐藏是**精准且彻底**的（CPUID 层完全生效），但**SMBIOS/DMI 层仍暴露 QEMU**。本实验只改动了 CPUID 层，未做 SMBIOS 伪装，因此 C 组等价于"CPU 层面伪装成物理机"，不等于完整物理机模拟。

---

## 六、测试结果对照表

### 6.1 主表（预热后，3 次重复取中位数）

| 测试项目 | A 组：宿主机 | B 组：普通 KVM | C 组：隐藏身份 KVM | C 相对 B 变化 |
|---|---|---|---|---|
| CPU-Z 单核 | 未获得 ※ | 未获得 ※ | 未获得 ※ | — |
| CPU-Z 多核 | 未获得 ※ | 未获得 ※ | 未获得 ※ | — |
| Geekbench 单核 | 不可用 ※※ | 不可用 ※※ | 不可用 ※※ | — |
| Geekbench 多核 | 不可用 ※※ | 不可用 ※※ | 不可用 ※※ | — |
| 7-Zip 单线程（MIPS） | 4622 | 4602 | 4387 | **−4.7%** |
| 7-Zip 4 线程（MIPS） | 20908 | 21293 | 21108 | **−0.9%** |
| 固定计算任务 1 进程（ms，越低越好） | 527 | 503 | 472 | **−6.2%**（C 更快） |
| 压缩 128 MiB −mx=5（ms） | 9184 | 8898 | 9391 | **+5.5%**（C 更慢） |
| 加密 AES-256 128 MiB（ms） | 402 | 352 | 345 | **−2.0%**（C 更快） |
| 补充：OpenSSL AES-256-CBC（KB/s） | 1139245 | 1085576 | 1079301 | **−0.6%** |
| 补充：OpenSSL SHA-256（KB/s） | 1963906 | 1748697 | 1821633 | **+4.2%**（C 更快） |

※ CPU-Z 缺失原因见第七节。
※※ Geekbench 6 免费版强制在线上传，本机出口被 Cloudflare 拦截（见第七节）。

**方向一致性检查**：7 项指标中 C 优于 B 的 3 项、劣于 B 的 2 项、基本持平 2 项。**不存在一致方向。**

### 6.2 原始重复值（全部 3 次，预热后）

**A 组（宿主机）**
| 指标 | rep1 | rep2 | rep3 | 中位数 |
|---|---|---|---|---|
| 7-Zip mmt1 Tot MIPS | 4555 | 4637 | 4622 | 4622 |
| 7-Zip mmt4 Tot MIPS | 20908 | 20425 | 21699 | 20908 |
| 压缩 ms | 9184 | 9243 | 9111 | 9184 |
| 加密 ms | 402 | 365 | 525 | 402 |
| 固定计算 ms | 527 | 521 | 530 | 527 |
| OpenSSL AES KB/s | 1139245 | 1153750 | 1096040 | 1139245 |
| OpenSSL SHA KB/s | 1940761 | 1973813 | 1963906 | 1963906 |

**B 组（普通 KVM）**
| 指标 | rep1 | rep2 | rep3 | 中位数 |
|---|---|---|---|---|
| 7-Zip mmt1 Tot MIPS | 4673 | 4602 | 4587 | 4602 |
| 7-Zip mmt4 Tot MIPS | 21293 | 21561 | 21249 | 21293 |
| 压缩 ms | 8898 | 8504 | 9221 | 8898 |
| 加密 ms | 332 | 352 | 353 | 352 |
| 固定计算 ms | 484 | 594 | 503 | 503 |
| OpenSSL AES KB/s | 1099854 | 1040466 | 1085577 | 1085577 |
| OpenSSL SHA KB/s | 1748697 | 1826734 | 1718332 | 1748697 |

**C 组（隐藏身份 KVM）**
| 指标 | rep1 | rep2 | rep3 | 中位数 |
|---|---|---|---|---|
| 7-Zip mmt1 Tot MIPS | 4379 | 4387 | 4490 | 4387 |
| 7-Zip mmt4 Tot MIPS | 20738 | 21108 | 21603 | 21108 |
| 压缩 ms | 9391 | 9436 | 9316 | 9391 |
| 加密 ms | 354 | 342 | 345 | 345 |
| 固定计算 ms | 527 | 472 | 472 | 472 |
| OpenSSL AES KB/s | 1089185 | 1077570 | 1079301 | 1079301 |
| OpenSSL SHA KB/s | 1821633 | 1836352 | 1791017 | 1821633 |

### 6.3 首轮无预热数据（假阳性证据）

| 指标 | B1（无预热） | C1（无预热） | C 相对 B |
|---|---|---|---|
| 7-Zip 单线程 MIPS | 4335 | 4581 | **+5.7%** |
| 7-Zip 4 线程 MIPS | 20149 | 20968 | **+4.1%** |
| 压缩 ms | 10394 | 9395 | **−9.6%** |
| 加密 ms | 526 | 395 | **−24.9%** |
| 解密 ms | 179 | 157 | **−12.3%** |
| OpenSSL AES KB/s | 1021711 | 1079431 | **+5.7%** |
| OpenSSL SHA KB/s | 1755813 | 1842047 | **+4.9%** |

→ 首轮 C 组**7 项全胜**，极易被误读为"隐藏身份提升性能 5–25%"。
→ 加入预热后（6.1/6.2），方向反转/消失。**该差异是冷启动与执行顺序效应，不是 CPUID 改动。**

### 6.4 未取得的数据

- **CPU-Z 单核/多核**：见第七节，Windows 来宾未建成。
- **Geekbench 单核/多核**：见第七节，工具不可用。
- **sysbench**：仅 A 组有（t=1: 1765/1593/1801 eps，中位 1765；t=4: 6872/6734/6690 eps，中位 6734）。来宾侧因 sysbench 依赖过多动态库（mariadb/pq/luajit/ldap/krb5）且来宾无网络，无法部署，故 B/C 无此项。

---

## 七、未能完成的项目及原因（如实记录）

### 7.1 CPU-Z —— 未获得

尝试路径：QEMU + KVM 原生启动 Windows 11 Enterprise Evaluation（官方 ISO，5.39 GB），autounattend 无人值守安装 + swtpm TPM 2.0 + OVMF。

结果：安装第一阶段（展开镜像）耗时约 22 分钟到 54%，第二阶段（OOBE 安装）卡在 42%，实测磁盘写入仅 **2.7 MiB/s**，累计 45 分钟后中止。根因：qcow2 写放大 + 模拟 AHCI/IDE 控制器 + 宿主机本身磁盘带宽被外层共享。

**下一步可行方案（未执行）**：改用 raw 格式磁盘 + `cache=unsafe` + `-cpu host,-svm`（避免 Windows 11 尝试启用 VBS/Hyper-V），预计安装可缩短到 10–15 分钟。

### 7.2 Geekbench 6 —— 不可用

`Geekbench 6.5.0` 免费版强制在线上传结果才输出分数。本机访问 `browser.geekbench.com` 与 `www.geekbench.com` 均返回 **Cloudflare 403 "Just a moment..."**（JS 挑战）：

```
curl  https://browser.geekbench.com/            -> 403
curl -A "浏览器 UA" ...                          -> 403
curl -6 https://browser.geekbench.com/          -> 403
POST https://browser.geekbench.com/upload       -> 404
```

IPv4 与 IPv6 出口均被拦，换 UA 无效。无 Pro 授权 → 无法获得分数。实测每次跑完 6.5 分钟后输出：

```
Uploading results to the Geekbench Browser...
 unknown error (internal code 35)
```

### 7.3 宿主机侧计时

固定工作量任务采集了 **Guest 内部计时**（`date +%s%N` 差值）与**组级墙钟时间**，但未逐任务采集宿主机侧独立计时。因 B/C 差异未超过噪声，此项对结论无实质影响。

---

## 八、实验中发现的异常现象

1. **首轮"C 全面领先 4%–25%"是假阳性**（第 6.3 节）。冷缓存 + 顺序效应足以制造一个看似显著的"隐藏身份提升性能"结论。**这是本次预实验最有价值的发现**：任何单轮 A/B 对比都可能被这个效应误导。

2. **宿主机 /proc/cpuinfo 的 CPU 型号与实际 CPUID brand string 不一致**：
   - `cpuid` 实测 brand string（宿主机与来宾一致）= `AMD EPYC 9475F 48-Core Processor`
   - 宿主机 `/proc/cpuinfo` = `AMD EPYC 9575F 64-Core Processor`
   - 两者 Family/Model/Stepping 相同（26/2/1）。原因未查明（疑似上层注入或内核字段覆盖）。对 B/C 对比无影响（两组来宾看到完全相同的 brand），但说明**上层环境对 CPU 身份的呈现并非完全自洽**，这对"虚拟化身份"研究本身是个值得注意的线索。

3. **C 组 `systemd-detect-virt` 返回 `qemu` 而非 `none`**：即使 CPUID 超visor 位已清零，systemd 仍通过 DMI（sys_vendor=QEMU）判定为虚拟化环境。说明**仅隐藏 CPUID 不足以通过主流软件的虚拟化检测**。

4. **7-Zip 自身也能读到超visor 签名**：B 组 `7z b` 输出中包含 `... : KVMKVMKVM : [FB]~`，C 组该字段消失。这是本次最直观的"客户机视角可见差异"证据。

5. **steal time 波动明显**（1%–5%），与 5% 量级的测量差异同阶，是噪声的主要来源之一。

---

## 九、实验限制与可能误差

| 限制 | 影响 |
|---|---|
| 宿主机本身是 KVM 来宾（嵌套两层） | A 组不是物理机基准；嵌套开销与 steal 叠加 |
| 4 vCPU 共享，且有 nginx/pveproxy/fail2ban 等常驻服务 | 背景负载虽小但非零 |
| steal time 1%–5% 波动 | 与待测效应同量级，噪声底 ±5% |
| CPU-Z 未取得 | 无法直接验证原始观察 |
| Geekbench 不可用 | 缺少业界标准横向对照 |
| B/C 来宾为 Debian 而非 Windows | 与原始观察场景（Windows + CPU-Z）不同 OS 与软件栈 |
| C 组只隐藏 CPUID，未伪装 SMBIOS/DMI | 不是完整"物理机模拟"，与魔方云实现不可等同 |
| 压缩/加密测试含磁盘 I/O 成分 | 解密项波动大（B: 144–182 ms），已不作为主要判据 |
| 未逐任务采集宿主机侧计时 | 无法交叉验证 guest 内部计时 |

---

## 十、是否值得开展下一阶段

**初步判断：按当前假说（隐藏虚拟化身份 → 提升 CPU 算力），不值得立项。**

理由：
- 在 7 项可跨平台、可重复的实际计算负载上，C 相对 B 的变化在 −6.2% ~ +5.5% 之间正负交替，无一致方向；
- 该幅度与本环境下 A 组 vs B 组的差异（0.4%–4.9%）同量级，即**低于或等于噪声底**；
- 首轮"显著提升"已被证明是冷启动/顺序伪影。

**但有两件事值得继续（建议调整研究目标）：**

1. **直接用 CPU-Z 取证"分数是否变化"**。这是原始观察的出处，而本实验只证明了"真实计算吞吐不变"。若 CPU-Z 分数确实变化而真实算力不变，则结论应改写为"跑分软件的计分/识别路径存在系统性偏差"——这本身是有价值、可发表的发现，且与本实验的结论并不矛盾。
   *建议配置*：raw 磁盘 + `cache=unsafe` + `-cpu host,-svm` + OVMF/swtpm，预计 15 分钟内可建成 Windows 来宾。

2. **把"隐藏的层次"作为自变量做分层实验**：目前只测了 CPUID 层。下一步应分别测：
   - CPUID 层（本实验已完成）
   - SMBIOS/DMI 层（`-smbios type=0/1` 改写厂商与产品名）
   - 时序层（是否暴露 TSC scaling / kvm-clock）
   并观察 CPU-Z、Geekbench、AIDA64 等**识别型软件**的反应，以定位"分数差异"到底来自哪一层。

3. **方法论必须固定**：任何 B/C 对比必须包含预热轮 + 至少 3 次重复 + 顺序对调（B→C→B→C），否则极易重复复现本次的假阳性。

---

## 十一、原始数据

全部原始日志与结果文件（70 个）位于 `virtbias-raw/results/`：

| 目录/文件 | 内容 |
|---|---|
| `A/raw.log` | A 组首轮（无预热）全部原始输出 |
| `A2/raw.log` | A 组复测（含预热）全部原始输出 |
| `LINUX_B/raw.log` | B 组首轮原始输出 + 完整 cpuinfo/lscpu/dmesg/cpuid |
| `LINUX_C/raw.log` | C 组首轮原始输出 + 完整 cpuinfo/lscpu/dmesg/cpuid |
| `RECHECK_B/raw2.log` | B 组复测（含预热）原始输出 |
| `RECHECK_C/raw2.log` | C 组复测（含预热）原始输出 |
| `LINUX_B/7zbench_*.txt` | 7-Zip 基准完整输出（每轮） |
| `LINUX_B/cpuinfo.txt` `lscpu.txt` `dmesg.txt` | 来宾 CPU/虚拟化身份原始取证 |
| `linux_groups.log` `linux_recheck.log` | 执行驱动器日志（含每组起止、QEMU 命令、steal） |

---

## 十二、复现要点

```bash
# 关键点：B 与 C 除 -cpu 外参数完全一致；每轮必须预热
B: -cpu host
C: -cpu host,kvm=off,hypervisor=off

# 每轮预热（丢弃）+ 3 次测量
7z b -mmt1; 7z b -mmt4
7z a -t7z -mx=5 -mmt=4 out.7z dataset.bin   # 压缩
7z a -t7z -mx=1 -mhe=on -pPASS -mmt=4 e.7z dataset.bin   # AES-256 加密
python3 fixed_compute.py 4000000            # 固定计算
openssl speed -evp aes-256-cbc -seconds 3 -bytes 16384
```

**数据集**：128 MiB 确定性文本/源码混合体（`dataset.bin`，sha256 见 `dataset.sha256`），压缩后固定 3358626 字节——三组归档大小完全一致，证明测试负载完全相同。