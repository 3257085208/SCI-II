"""Evidence-driven classification of the surveyed hosts."""
import json, os, re
from collections import Counter

BASE = "/Users/marknkx/Desktop/论文/lec-asset-survey-20261213"
PORTS = os.path.join(BASE, "work", "ports")

FLEET = re.compile(r"(sla-agent|nodeget|komari|nodeping|nstatus|nie-agent|edge-agent|quicksilver|cyber-|"
                   r"vector|node-exporter|process-exporter|blackbox-exporter|tat_agent|barad_agent|YDService|"
                   r"baidu|aliyun|qemu-guest-agent|serial-getty)", re.I)
INFRA_SVC = re.compile(r"(ssh|systemd|dbus|cron|getty|journald|logind|udevd|resolved|networkd|timesync|chrony|"
                       r"rsyslog|polkit|apparmor|irqbalance|multipathd|mdmonitor|rc-local|networking|"
                       r"haveged|acpid|snapd|unattended|packagekit|lvm2|open-vm-tools|qemu-guest|"
                       r"user@|session-|dbus-broker|rpcbind|nfs-|lxcfs|lxc-monitord|pve-|proxmox|corosync)", re.I)
PROXY_SW = ("gost", "hysteria", "x-ui", "snell", "v2ray", "xray", "sing-box", "trojan", "shadowsocks",
            "ss-server", "squid", "warp", "shadowsocks-rust")
WEB_SW = ("nginx", "httpd", "apache2", "caddy", "openresty")
DB_SW = ("mariadbd", "mysqld", "postgres", "redis-server", "mongod", "clickhouse", "kvrocks", "tikv", "etcd")
CLOUD_PROVIDERS = ("Tencent Cloud", "Alibaba Cloud", "Oracle Cloud", "Google Cloud", "Huawei Cloud",
                   "OVHcloud", "Scaleway", "DigitalOcean", "Qiniu Cloud")

def parse_ports(rid):
    p = os.path.join(PORTS, rid + ".txt")
    out = {"owners": [], "listen": [], "svc": [], "conn_peers": [], "bind": []}
    if not os.path.exists(p):
        return out
    sec = "listen"
    for line in open(p, errors="replace"):
        line = line.strip()
        if line == "@SVC":
            sec = "svc"; continue
        if line == "@CONN":
            sec = "conn"; continue
        if not line:
            continue
        if sec == "listen":
            m = re.match(r"^(\S+)\s+\|", line)
            names = [x.strip().replace(" worker", "") for x in re.findall(r'\("([^"]+)"', line)]
            if m:
                out["listen"].append(m.group(1))
                out["bind"].append((m.group(1), names))
            out["owners"] += names
        elif sec == "svc":
            out["svc"] += [s for s in line.split(",") if s.strip()]
        else:
            mm = re.match(r"^\s*(\d+)\s+(\S+)$", line)
            if mm:
                out["conn_peers"].append((int(mm.group(1)), mm.group(2)))
    out["owners"] = sorted(set(o.replace(" worker", "") for o in out["owners"]))
    return out

def signals(r):
    po = parse_ports(r["id"])
    owners = set(po["owners"]) | set(x.replace(".service", "") for x in (po["svc"] or r["workload"]["services"]))
    svcs = po["svc"] or r["workload"]["services"]
    links = r["network"]["link_kinds"]
    taps = r["pve_taps"] if r.get("pve_taps") is not None else sum(1 for l in links if l.startswith("tap"))
    gre = [l for l in links if l.startswith("gre") and not re.match(r"^gre0|^gretap0|^ip6gre0|^erspan0", l)]
    wg = [l for l in links if "wireguard" in l]
    stun = [l for l in links if l.startswith("tun") and not l.startswith(("tap", "tunl"))]
    low = " ".join(sorted(owners)).lower()
    s = {
        "pve": any(k in low for k in ("pveproxy", "pvedaemon", "pve-cluster", "nkx-panel", "pve-firewall")) or taps >= 6,
        "tap_ifaces": taps,
        "gre": gre, "wg": wg, "tun": stun,
        "bgp": r["workload"]["bgp"]["bird"] > 0 or r["workload"]["bgp"]["frr"] > 0 or r["network"]["bgp_listen"] > 0,
        "proxy": [p for p in PROXY_SW if p in low],
        "web": [p for p in WEB_SW if p in low],
        "db": [p for p in DB_SW if p in low],
        "db_exposed": any(n in DB_SW and not a.startswith(("127.", "[::1]", "::1"))
                          for a, names in po["bind"] for n in names),
        "mail": "master" in owners or "postfix" in low or "dovecot" in low,
        "docker_proxy": sum(1 for o in owners if o == "docker-proxy"),
        "panel_sw": [p for p in ("1panel", "bt-panel", "baota", "aapanel") if p in low],
        "edge": [e for e in ("edge-admin", "nie-agent") if e in low],
        "iperf3": "iperf3" in low,
        "ssh_only": len([l for l in po["listen"] if not l.startswith(("127.", "[::1]", "::1"))]) <= 1,
        "biz_services": [x for x in svcs if not FLEET.search(x) and not INFRA_SVC.search(x)],
        "owners": sorted(owners),
    }
    s["biz_services"] = [x for x in s["biz_services"] if not re.search(r"(docker|containerd|1panel|fail2ban|postfix|nginx|mariadb|redis|php|pve-)", x, re.I)] or \
                        [x for x in svcs if not FLEET.search(x) and not INFRA_SVC.search(x)]
    return s

def usage(r, s):
    w, n = r["workload"], r["network"]
    labels, why = [], []
    if s["pve"]:
        labels.append("IDC生产节点")
        why.append(f"PVE/panel 宿主（tap 虚拟网卡 {s['tap_ifaces']} 个，面板进程 {[o for o in s['owners'] if 'pve' in o or 'nkx-panel' in o][:3]}）")
    if s["bgp"]:
        labels.append("网络基础设施")
        why.append("运行 BGP 守护进程或监听 179")
    if (len(s["gre"]) >= 1 or s["proxy"]) and "网络基础设施" not in labels:
        labels.append("网络基础设施")
        why.append("代理/隧道服务：" + ",".join((s["gre"] + s["proxy"])[:4]))
    if not labels:
        if (s["db"] and s["db_exposed"]) or s["mail"] or w["docker_running"] >= 2 or (s["web"] and n["established"] >= 20) or (s["panel_sw"] and w["docker_running"] >= 2):
            labels.append("重要业务")
            detail = []
            if s["db"]: detail.append("数据库 " + ",".join(s["db"]))
            if s["web"]: detail.append("Web " + ",".join(s["web"]) + f"（{n['established']} 条连接）")
            if s["docker_proxy"] >= 2: detail.append(f"docker-proxy 监听 {s['docker_proxy']} 个")
            if s["panel_sw"]: detail.append("面板 " + ",".join(s["panel_sw"]))
            if s["mail"]: detail.append("邮件服务")
            why.append("；".join(detail))
        elif s["biz_services"] or w["docker_running"] > 0 or s["panel_sw"] or s["proxy"] or s["iperf3"] or s["web"] or s["db"]:
            labels.append("轻量业务")
            parts = []
            if s["biz_services"]:
                parts.append("业务服务 " + ",".join(s["biz_services"][:4]))
            if s["panel_sw"]:
                parts.append("面板 " + ",".join(s["panel_sw"]))
            if s["proxy"]:
                parts.append("代理 " + ",".join(s["proxy"]))
            if s["db"]:
                parts.append(("数据库 " + ",".join(s["db"]) +
                              ("（对外监听）" if s["db_exposed"] else "（仅本机）")))
            if w["docker_running"]:
                parts.append(f"docker 容器 {w['docker_running']} 个")
            if s["iperf3"]:
                parts.append("iperf3 监听 5201（遗留测速服务端）")
            if s["web"]:
                parts.append("Web " + ",".join(s["web"]))
            why.append("；".join(parts) if parts else "存在少量监听/业务痕迹")
        else:
            load_pc = (w["load1"] / max(1, r["cpu"]["vcpu"]))
            idle_ok = (w["docker_running"] == 0 and w["vms"] == 0 and s["tap_ifaces"] == 0
                       and load_pc < 0.5 and not s["db"] and not s["web"] and not s["proxy"])
            if idle_ok:
                labels.append("闲置候选")
                why.append(f"除 SSH/fleet agent 外无业务服务，负载 {w['load1']:.2f}/{r['cpu']['vcpu']}vCPU，"
                           f"连接 {n['established']} 条，无容器/虚机")
            else:
                labels.append("用途不明")
                why.append("信号互相矛盾（有负载但无明确服务）")
    return labels, why

def research(r, s):
    c, m, st, n, v = r["cpu"], r["memory"], r["storage"], r["network"], r["virt"]
    t = []
    if c["vcpu"] >= 2 and "cgroup2" in (v["cgroup"] or "") and "cpu" in (v["controllers"] or ""):
        t.append("CPU调度研究")
    if r["nested"].startswith("具备"):
        t.append("虚拟化研究")
    if (m["total_gb"] or 0) >= 1.5:
        t.append("内存管理研究")
    if ((re.search(r"NVMe|SSD", st["media"] or "") and (st["root_free_gb"] or 0) >= 20)
            or ((st["total_gb"] or 0) >= 500 and (st["root_free_gb"] or 0) >= 100)):
        t.append("存储与IO研究")
    if n["v6_addrs"] or s["bgp"] or s["gre"] or s["wg"]:
        t.append("网络研究")
    if r["arch_class"] == "ARM64":
        t.append("异构计算研究")
    if r["provider"] in CLOUD_PROVIDERS:
        t.append("真实云环境观测")
    if c["vcpu"] >= 2 and (m["total_gb"] or 0) >= 1.5 and r["usage"][0] in ("闲置候选", "轻量业务"):
        t.append("独立算法验证")
    return t

def recalc_nested(r):
    v, c = r["virt"], r["cpu"]
    det = (v["detect"] or "").lower()
    if v["dev_kvm"] == "present" and v["dev_kvm_writable"] == "yes":
        return "具备（/dev/kvm 可写）"
    if v["dev_kvm"] == "present":
        return "受限（/dev/kvm 存在但未验证可写）"
    if det not in ("", "none"):
        return "不具备（VM 内无 /dev/kvm）"
    if v["kvm_host_mods"] > 0:
        return "具备（KVM 宿主模块已加载）"
    if c["vmx"] or c["svm"]:
        return "具备（物理机暴露 VT-x/SVM）"
    return "不具备"

def main():
    rows = json.load(open(os.path.join(BASE, "inventory.json")))
    for r in rows:
        if r["ssh"] != "ok":
            continue
        pve = {}
        try:
            pve = json.load(open(os.path.join(BASE, "work", "pve_inventory.json")))
        except Exception:
            pve = {}
        if r["id"] in pve:
            kv = dict(x.split("=") for x in pve[r["id"]].split() if "=" in x)
            r["vm_running"] = int(kv.get("VMS", 0) or 0)
            r["vm_configs"] = int(kv.get("QEMUCFG", 0) or 0)
            r["pve_taps"] = int(kv.get("TAPS", 0) or 0)
        s = signals(r)
        labels, why = usage(r, s)
        r["signals"] = s
        # /dev/kvm writability may be missing from the first collector revision
        if r["virt"]["dev_kvm_writable"] in ("", "未探测", None) and r["virt"]["dev_kvm"] == "present":
            r["virt"]["dev_kvm_writable"] = "yes" if r.get("vm_running") else "未探测"
            r["virt"]["dev_kvm_note"] = ("首轮脚本未采集该字段；该机为 PVE 宿主且 %s 台虚机在运行，推定为可写"
                                         % r.get("vm_running", "?"))
        r["nested"] = recalc_nested(r)
        if r.get("vm_running") is not None:
            r["workload"]["vms"] = max(int(r["workload"].get("vms") or 0), r["vm_running"])
        r["usage"] = labels
        r["usage_why"] = why
        r["research_tags"] = research(r, s)
    json.dump(rows, open(os.path.join(BASE, "inventory.json"), "w"), ensure_ascii=False, indent=1)
    ok = [r for r in rows if r["ssh"] == "ok"]
    print(Counter(r["usage"][0] for r in ok))
    for r in ok:
        print(f"{r['id']} {r['label'][:18]:18s} {r['usage']!s:40s} {r['usage_why'][0][:70] if r['usage_why'] else ''}")

if __name__ == "__main__":
    main()
