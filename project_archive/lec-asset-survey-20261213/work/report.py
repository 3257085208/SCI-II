"""Emit inventory.md, research_candidates.csv, unreachable.csv, collection.log."""
import csv, json, os, re
from collections import Counter, defaultdict

BASE = "/Users/marknkx/Desktop/论文/lec-asset-survey-20261213"
BT = chr(96)

REASON_ZH = {
    "timeout": "连接超时（TCP 无响应或长期不可达）",
    "auth_failed": "认证失败（统一口令/密钥被拒绝）",
    "banner_closed": "SSH 握手前被断开（疑似源 IP 白名单或防火墙）",
    "conn_refused": "端口拒绝连接（服务未监听/转发失效）",
    "no_route": "无路由（IPv6 不可达或地址已回收）",
    "error": "其他 SSH 错误",
    "rc=255": "SSH 退出码 255（未取得会话）",
    "not_attempted": "未尝试",
}

def load():
    return json.load(open(os.path.join(BASE, "inventory.json")))

def server_groups(rows):
    g = defaultdict(list)
    for r in rows:
        if r["ssh"] != "ok":
            continue
        host = r["system"]["hostname"]
        uid = r["resolved_ip"] if host in ("", "localhost") else host
        g[uid].append(r)
    return g

def fmt_gb(x):
    x = x or 0
    return f"{x:.0f}" if x == int(x) else f"{x:.1f}"

def c(text):
    return BT + str(text) + BT

def main():
    rows = load()
    ok = [r for r in rows if r["ssh"] == "ok"]
    bad = [r for r in rows if r["ssh"] != "ok"]
    groups = server_groups(rows)
    canon = {}
    for uid, hosts in groups.items():
        hosts.sort(key=lambda x: -x["cpu"]["vcpu"])
        canon[uid] = hosts[0]["id"]
    for r in rows:
        if r["ssh"] == "ok":
            host = r["system"]["hostname"]
            uid = r["resolved_ip"] if host in ("", "localhost") else host
            r["server_uid"] = uid
            r["dup_of"] = "" if canon[uid] == r["id"] else canon[uid]
            r["dup_note"] = ("与 " + canon[uid] + " 为同一台机器（不同端口重复记录）") if r["dup_of"] else ""

    total_records = 79
    endpoints = len(rows)
    ips = len({r["resolved_ip"] or r["address"] for r in rows})
    reach_ips = len(groups)
    uniq = [r for r in ok if not r["dup_of"]]
    usage = Counter(r["usage"][0] for r in uniq)
    arch = Counter(r["arch_class"] for r in uniq)
    virt = Counter(r["virt_class"] for r in uniq)
    prov = Counter(r["provider"] for r in uniq)
    osd = Counter(re.sub(r"\s*\(.*\)", "", r["system"]["os"]) for r in uniq)
    kern = Counter(r["system"]["kernel"] for r in uniq)
    geo = Counter(r["geo"].get("cc") or "未知" for r in uniq)
    reason = Counter(REASON_ZH.get(r["ssh"], r["ssh"]) for r in bad)
    vcpu = sum(r["cpu"]["vcpu"] for r in uniq)
    ram = sum((r["memory"]["total_gb"] or 0) for r in uniq)
    disk = sum((r["storage"]["total_gb"] or 0) for r in uniq)
    nested = sum(1 for r in uniq if r["nested"].startswith("具备"))
    vms = sum(r.get("vm_running", 0) for r in uniq)
    arm = sum(1 for r in uniq if r["arch_class"] == "ARM64")
    idle = [r for r in uniq if r["usage"][0] == "闲置候选"]

    L = []
    A = L.append
    A("# LEC 服务器资产调查报告")
    A("")
    A("- 生成时间：2026-12-13（Asia/Shanghai）")
    A("- 数据来源：" + c("~/termius-backup/") + "（hosts.csv / export.json / sshconfig / keys / known_hosts）")
    A("- 采集方式：只读采集脚本经 SSH stdin 执行；**未安装软件、未改配置、未重启服务、未做压力测试**")
    A("- 凭据：使用本机既有密钥、Termius 记录，以及本机加密凭据库中按条目取用的节点口令；报告与日志不含任何口令或私钥")
    A("")
    A("## 1. 总览")
    A("")
    A("| 指标 | 数值 |")
    A("|---|---|")
    A("| Termius 原始记录 | " + str(total_records) + " |")
    A("| 去重后连接端点（address+port） | " + str(endpoints) + " |")
    A("| 去重后 IP/主机名 | " + str(ips) + " |")
    A("| TCP 可达端点 | " + str(sum(1 for r in rows if r["tcp"] == "open")) + " |")
    A("| SSH 采集成功（端点） | " + str(len(ok)) + " |")
    A("| 成功采集的唯一服务器 | " + str(reach_ips) + " |")
    A("| 失败 / 不可达（端点） | " + str(len(bad)) + " |")
    A("| 闲置候选 | " + str(usage.get("闲置候选", 0)) + " |")
    A("| IDC 生产节点 | " + str(usage.get("IDC生产节点", 0)) + " |")
    A("| 重要业务 | " + str(usage.get("重要业务", 0)) + " |")
    A("| 轻量业务 | " + str(usage.get("轻量业务", 0)) + " |")
    A("| 网络基础设施 | " + str(usage.get("网络基础设施", 0)) + " |")
    A("| 用途不明 | " + str(usage.get("用途不明", 0)) + " |")
    A("")
    A("> 失败端点最多尝试 2 次即停止，未做口令猜测、端口扫描或反复重试。")
    A("")
    A("## 2. 采集方法与限制")
    A("")
    A("1. 端点去重：按 " + c("address:port") + " 归一；再按 hostname（非 localhost）与解析 IP 合并同一台机器，例如")
    A("   " + c("51.77.128.159") + " 的 22/2828 两个端口实为同一台 OVH KS-6（LEC-060 与 LEC-061）。")
    A("2. 连通性：先 TCP 探测（6s 超时、32 并发），仅对可达端点发起 SSH。")
    A("3. 认证：Termius 记录中的密钥优先；其余用统一口令；NKX 六面板节点使用凭据库 " + c("~/.nkx-infrastructure") + " 的单条凭据")
    A("   （" + c("bin/get") + " 经管道喂给 ssh，明文不落盘、不进上下文）；标记 " + c("leaked") + "/" + c("stale") + " 的凭据一律未使用。")
    A("4. 采集：" + c("collector.sh") + " 以 " + c("ssh 'sh -s' < collector.sh") + " 执行，纯只读（读 /proc、/sys、ss、systemctl、lsblk 等），")
    A("   12 路并发、单节点 100s 上限；唯一的 1 秒采样只用于计算 CPU 时间占比，不产生负载。")
    A("5. 补采：对首轮失败端点各做一次补充尝试（中继 " + c("nkx-relay") + " 或节点凭据），仍失败即记录原因并停止。")
    A("6. NAT 规则未采集（不读取防火墙/iptables 配置），网络角色仅依据接口类型、GRE/WireGuard 隧道、BGP 守护进程与代理服务判定。")
    A("7. 未做的事：未安装软件、未改 SSH/防火墙/网络/内核参数、未启停服务、未读取数据库内容、未做任何压测、未创建虚机。")
    A("")
    A("## 3. 不可达节点与原因")
    A("")
    A("| 原因 | 数量 |")
    A("|---|---|")
    for k, v in reason.most_common():
        A("| " + k + " | " + str(v) + " |")
    A("")
    A("逐节点明细见 " + c("unreachable.csv") + "。" + c("auth_failed") + " 的节点 SSH 服务正常，只是既有口令/密钥不匹配；")
    A("其中 CA 面板节点（192.99.100.74）的口令在凭据库中被标记为 " + c("leaked") + "，本轮按规则未使用，因此记为认证失败。")
    A("")
    A("## 4. 硬件与平台统计（去重后的唯一服务器）")
    A("")
    A("- 合计 vCPU **" + str(vcpu) + "**，内存 **" + str(round(ram)) + " GiB**，磁盘 **" + str(round(disk)) + " GiB**")
    A("- PVE 上运行中的 KVM 虚机合计 **" + str(vms) + "** 台")
    A("- 具备嵌套虚拟化能力 **" + str(nested) + "** 台；ARM64 **" + str(arm) + "** 台")
    A("")
    def table(title, counter):
        A("**" + title + "**")
        A("")
        A("| 类别 | 数量 |")
        A("|---|---|")
        for k, v in counter.most_common():
            A("| " + str(k) + " | " + str(v) + " |")
        A("")
    table("架构分布", arch)
    table("虚拟化形态", virt)
    table("服务商分布（按 ASN/标签）", prov)
    table("操作系统", osd)
    table("内核标识", kern)
    table("国家/地区", geo)
    A("**CPU 型号分布（前 12）**")
    A("")
    A("| CPU 型号 | 台数 |")
    A("|---|---|")
    for k, v in Counter(re.sub(r"\s+", " ", r["cpu"]["model"] or "未识别") for r in uniq).most_common(12):
        A("| " + k + " | " + str(v) + " |")
    A("")
    A("## 5. 用途分类明细")
    A("")
    for cat in ("IDC生产节点", "重要业务", "网络基础设施", "轻量业务", "用途不明"):
        sel = [r for r in uniq if r["usage"][0] == cat]
        if not sel:
            continue
        A("### " + cat + "（" + str(len(sel)) + " 台）")
        A("")
        A("| ID | 名称 | 位置 | 规格 | 依据 |")
        A("|---|---|---|---|---|")
        for r in sorted(sel, key=lambda x: -x["cpu"]["vcpu"]):
            loc = "/".join(x for x in [r["geo"].get("cc", ""), r["geo"].get("city", "")] if x)
            spec = (str(r["cpu"]["vcpu"]) + "c/" + fmt_gb(r["memory"]["total_gb"]) + "G/" +
                    fmt_gb(r["storage"]["total_gb"] or 0) + "G")
            why = (r["usage_why"][0] if r["usage_why"] else "")
            if r.get("vm_running"):
                why = str(r["vm_running"]) + " 台虚机运行中；" + why
            A("| " + r["id"] + " | " + (r.get("label_display") or r["label"] or r["address"]) + " | " + loc + " | " + spec + " | " + why[:120] + " |")
        A("")

    byid = {r["id"]: r for r in rows}
    picks = [
        ("核心算法开发节点", "LEC-056", "4c/19.5G/200G，PVE 待命宿主且当前 0 台虚机运行，cgroup v2 控制器完整，磁盘余 98G；适合作为算法开发/编译/基准测试主环境"),
        ("核心算法开发节点", "LEC-033", "4c/15.6G/200G（余 177G），1panel + 12 容器，负载 0.22；资源充足但属在跑业务，只宜低干扰开发"),
        ("可控实验节点", "LEC-069", "2c/1.9G/50G（余 46G），Tencent Cloud，除 SSH 与厂商监控 agent 外无业务，负载 0.00，适合 cgroup/cpu.max 可控实验"),
        ("可控实验节点", "LEC-058", "2c/1.7G/40G（余 36G），Alibaba Cloud，仅 SSH 与 fleet agent，负载 0.17，第二可控节点"),
        ("可控实验节点", "LEC-021", "ARM64 1c/5.8G/46G（余 39G），Oracle，内存充足、连接数 5，适合内存压力与 PSI 观测"),
        ("嵌套虚拟化实验节点", "LEC-075", "OVH KS-LE-1 裸金属 8c/31G/894G（Xeon E3-1245 v2），/dev/kvm 可写、cgroup v2 全控制器；嵌套 KVM 首选（当前 4 台虚机、负载 0.10，需先确认资源）"),
        ("嵌套虚拟化实验节点", "LEC-005", "2c/1.9G/20G，Cloudnium KVM，/dev/kvm 可写且 VM 内暴露 vmx，少见的“VPS 内再开虚机”样本"),
        ("嵌套虚拟化实验节点", "LEC-022", "1c/2.4G/1.5T 大盘机，DediRock，/dev/kvm 可写；嵌套虚拟化 + 大容量磁盘组合"),
        ("真实云环境观测节点", "LEC-001", "Tencent Cloud 4c/3.8G，MariaDB + nginx 生产负载、391 条连接；适合观测真实云 CPU steal/PSI 与邻居干扰"),
        ("真实云环境观测节点", "LEC-014", "Oracle Cloud AMD 2c/0.9G，遗留 iperf3 服务端（5201）监听；适合云上网络路径与调度对照"),
        ("真实云环境观测节点", "LEC-049", "Google Cloud 2c/0.9G，运行 nkxlicense/caddy 轻业务；第三方云厂商对照样本"),
        ("异构架构对照节点", "LEC-018", "ARM64 Neoverse-N1 1c/5.8G；与 021/070/073 同规格，可作 ARM 基线"),
        ("异构架构对照节点", "LEC-070", "ARM64（Oracle Tokyo）1c/5.8G，连接数 4、负载 0.00；与 x86 同负载不同架构对照"),
        ("独立泛化验证节点", "LEC-038", "1c/1.9G/30G，DediRock，空闲且 /dev/kvm 可写；验证方法在低配独立 VPS 上是否成立"),
        ("独立泛化验证节点", "LEC-039", "1c/0.46G/20G，AvaHost，极小内存样本；检验资源受限下的退化行为"),
        ("备用科研节点", "LEC-045", "1c/0.9G/120G（余 96G），OVH，闲置；磁盘余量大，存储类实验备份"),
        ("备用科研节点", "LEC-065", "2c/0.4G Alpine，阿里云香港 CDT；系统极简，最小化对照组"),
    ]
    with open(os.path.join(BASE, "research_candidates.csv"), "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["角色", "节点ID", "Termius名称", "地址", "端口", "服务商", "地区", "架构", "vCPU", "内存GB",
                    "磁盘GB", "可用空间", "虚拟化", "嵌套能力", "当前用途", "推荐理由", "风险与冲突", "需人工确认"])
        for role, rid, why in picks:
            r = byid[rid]
            risk = ("生产/在跑业务，需先确认可分配资源"
                    if r["usage"][0] in ("IDC生产节点", "重要业务", "网络基础设施") else "当前无明显业务冲突")
            w.writerow([role, rid, r.get("label_display") or r["label"] or r["address"], r["address"], r["port"], r["provider"],
                        "/".join(x for x in [r["geo"].get("cc", ""), r["geo"].get("city", "")] if x),
                        r["arch_class"], r["cpu"]["vcpu"], fmt_gb(r["memory"]["total_gb"]),
                        fmt_gb(r["storage"]["total_gb"]), r["storage"]["root_free"],
                        r["virt_class"], r["nested"], "|".join(r["usage"]), why, risk, "是"])
    A("闲置候选（" + str(usage.get("闲置候选", 0)) + " 台）单列于第 7 节，避免与推荐表重复。")
    A("")
    A("## 6. 科研节点推荐")
    A("")
    A("> 全部推荐都需人工确认可实际占用；标为生产/网络的机器只能在其富余资源内、经同意后使用。")
    A("")
    A("| 角色 | 节点 | 规格 | 推荐理由 |")
    A("|---|---|---|---|")
    for role, rid, why in picks:
        r = byid[rid]
        spec = (str(r["cpu"]["vcpu"]) + "c/" + fmt_gb(r["memory"]["total_gb"]) + "G/" +
                fmt_gb(r["storage"]["total_gb"]) + "G " + r["arch_class"] + " " + r["provider"])
        A("| " + role + " | " + rid + " " + (r.get("label_display") or r["label"] or r["address"]) + " | " + spec + " | " + why + " |")
    A("")
    A("排序逻辑：先看是否真的空闲、有无业务冲突，再看资源余量、架构差异与环境代表性；未按服务商知名度挑选。")
    A("")
    dims = ["CPU调度研究", "虚拟化研究", "内存管理研究", "存储与IO研究", "网络研究", "异构计算研究",
            "真实云环境观测", "独立算法验证"]
    A("## 6.5 科研维度覆盖")
    A("")
    A("| 维度 | 可用节点数 | 代表节点 |")
    A("|---|---|---|")
    for d in dims:
        sel = [r for r in uniq if d in r["research_tags"]]
        A("| " + d + " | " + str(len(sel)) + " | " + ("、".join(x["id"] for x in sel[:5]) if sel else "—") + " |")
    A("")
    A("同一台机器可同时命中多个维度；逐节点标签见 " + c("inventory.json") + " 的 " + c("research_tags") + " 字段。")
    A("")
    A("## 7. 闲置候选（需人工确认）")
    A("")
    A("| ID | 名称 | 服务商 | 规格 | 判断依据 |")
    A("|---|---|---|---|---|")
    for r in sorted(idle, key=lambda x: -x["cpu"]["vcpu"]):
        _d = r["storage"]["total_gb"] or 0
        A("| " + r["id"] + " | " + (r.get("label_display") or r["label"] or r["address"]) + " | " + r["provider"] + " | " +
          str(r["cpu"]["vcpu"]) + "c/" + fmt_gb(r["memory"]["total_gb"]) + "G/" +
          fmt_gb(_d) + "G | " + (r["usage_why"][0] if r["usage_why"] else "")[:110] + " |")
    A("")
    A("判定不只依赖 CPU 使用率：同时要求无业务服务（排除 SSH 与 fleet 监控 agent）、无容器/虚机、无数据库/Web/代理监听、")
    A("单核负载低于 0.5；即便如此仍标为“候选”，需人工确认。")
    A("")
    A("## 8. 风险与后续建议")
    A("")
    A("1. **认证分层**：" + str(len(bad)) + " 个端点失败，其中 " + str(reason.get("认证失败（统一口令/密钥被拒绝）", 0)) + " 个是口令/密钥不匹配。")
    A("   建议逐台确认是否仍在使用；仍在用的应把口令登记进凭据库，而不是依赖记忆或单一统一口令。")
    A("2. **面板节点满载**：LEC-042/043/060/061/017 分别承载 134–191 台虚机，负载 20–63，不宜直接做实验宿主；")
    A("   建议在 PVE 内新建隔离实验虚机，通过 cgroup 限额保障不影响生产。")
    A("3. **复用脚本**：" + c("collector.sh") + " 可在任意 Linux 上以 " + c("ssh 'sh -s' < collector.sh") + " 只读执行，输出为 KEY|VALUE 文本，")
    A("   便于后续增量复查与版本对比。")
    A("4. **凭据卫生**：CA 面板节点口令仍标记为 " + c("leaked") + " 且未轮换（按冻结令本轮未做任何变更），建议排期处理。")
    A("5. **嵌套能力边界**：本轮仅依据 " + c("/dev/kvm") + " 与 CPU 标志判断，未创建任何虚机验证；正式使用前需实测。")
    A("")
    A("## 9. 附录：交付物")
    A("")
    A("| 文件 | 内容 |")
    A("|---|---|")
    A("| " + c("inventory.json") + " | 每台主机的完整结构化数据（系统/CPU/虚拟化/内存/存储/网络/业务/分类/科研标签） |")
    A("| " + c("inventory.csv") + " | 汇总表，便于筛选排序 |")
    A("| " + c("inventory.md") + " | 本报告 |")
    A("| " + c("research_candidates.csv") + " | 科研节点推荐及理由 |")
    A("| " + c("unreachable.csv") + " | 不可达节点与原因 |")
    A("| " + c("collector.sh") + " | 可复用只读采集脚本 |")
    A("| " + c("collection.log") + " | 脱敏采集日志 |")
    open(os.path.join(BASE, "inventory.md"), "w").write("\n".join(L) + "\n")

    with open(os.path.join(BASE, "unreachable.csv"), "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["ID", "Termius名称", "地址", "端口", "用户", "TCP探测", "SSH结果", "原因说明",
                    "是否经中继重试", "证据（stderr 摘要）", "服务商推测", "记录备注"])
        for r in sorted(bad, key=lambda x: x["address"]):
            ev = ""
            for p in ("work/ssh_recover.json", "work/ssh_status.json"):
                try:
                    d = json.load(open(os.path.join(BASE, p)))
                    ev = (d.get(r["key"], {}) or {}).get("stderr", "") or ev
                except Exception:
                    pass
            ev = re.sub(r"\s+", " ", ev).strip()[:200]
            w.writerow([r["id"], r["label"] or r["alias"], r["address"], r["port"], r["user"],
                        r["tcp"], r["ssh"], REASON_ZH.get(r["ssh"], r["ssh"]),
                        "是" if r["relay"] else "否", ev, r["provider"], r.get("collected_note", "")])

    lines = ["# LEC 资产采集日志（脱敏：不含口令与私钥）",
             "# 采集窗口：2026-12-13 16:19–16:41 (Asia/Shanghai)；每行时间取节点自身 date_utc",
             "# 格式：时间(UTC)|端点|认证方式|中继|结果|备注"]
    for r in sorted(rows, key=lambda x: (x["ssh"] != "ok", x["address"])):
        ts = r.get("collected_at") or "—"
        method = "key" if r["identity_file"] else "password"
        if r["key"] in ("51.77.128.159|2828", "51.77.128.159|22", "89.106.64.47|22",
                        "146.71.98.14|2828", "2401:b60:1c:62::2|22", "2401:b60:e017:1a::2|2828"):
            method = "managed-credential"
        res = "ok" if r["ssh"] == "ok" else REASON_ZH.get(r["ssh"], r["ssh"])
        note = ""
        if r["ssh"] == "ok":
            note = (r["system"]["hostname"] + " " + r["system"]["os"] + " " +
                    str(r["cpu"]["vcpu"]) + "c/" + fmt_gb(r["memory"]["total_gb"]) + "G")
            if r["dup_of"]:
                note += "（与 " + r["dup_of"] + " 同一台机器）"
            if r.get("collected_note"):
                note += "；" + r["collected_note"]
        lines.append(ts + "|" + r["address"] + ":" + str(r["port"]) + "|" + method + "|" +
                     ("yes" if r["relay"] else "no") + "|" + res + "|" + note)
    lines.append("# 汇总：端点 " + str(len(rows)) + "，成功 " + str(len(ok)) + "，失败 " + str(len(bad)) +
                 "，唯一服务器 " + str(reach_ips))
    open(os.path.join(BASE, "collection.log"), "w").write("\n".join(lines) + "\n")

    json.dump(rows, open(os.path.join(BASE, "inventory.json"), "w"), ensure_ascii=False, indent=1)
    print("report ok:", len(rows), "rows;", len(ok), "ok;", len(bad), "bad;", reach_ips, "servers")

if __name__ == "__main__":
    main()
