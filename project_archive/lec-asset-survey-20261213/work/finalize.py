"""Classify hosts and emit the six deliverables."""
import csv, json, os, re, sys
from collections import Counter, OrderedDict

BASE = "/Users/marknkx/Desktop/论文/lec-asset-survey-20261213"
CLOUD_PROVIDERS = ("Tencent Cloud", "Alibaba Cloud", "Oracle Cloud", "Google Cloud", "Huawei Cloud",
                   "OVHcloud", "Scaleway", "DigitalOcean", "Qiniu Cloud")
VM_VENDORS = ("QEMU", "VMware", "Microsoft", "Xen", "innotek", "VirtualBox", "Bochs", "Amazon", "Google",
              "OpenStack", "Alibaba", "Tencent", "KubeVirt", "Red Hat", "Parallels")

def f(x, d=0.0):
    try:
        return float(x)
    except Exception:
        return d

def arch_class(r):
    a = (r["system"]["arch"] or "").lower()
    v = (r["cpu"]["vendor"] or "").lower()
    m = (r["cpu"]["model"] or "").lower()
    if a in ("aarch64", "arm64"):
        return "ARM64"
    if "intel" in v or "genuineintel" in v or "intel" in m:
        return "Intel x86-64"
    if "amd" in v or "authenticamd" in v or "amd" in m or "epyc" in m:
        return "AMD x86-64"
    if a in ("x86_64", "amd64"):
        return "Intel x86-64" if "xeon" in m else "x86-64(厂商未识别)"
    return f"其他架构({a or '未知'})"

def virt_class(r):
    v = r["virt"]
    det = (v["detect"] or "").lower()
    dmi = v["dmi_vendor"] or ""
    if det in ("lxc", "openvz", "docker", "podman") or (v["container"] and v["container"] != "none"):
        return "容器型VPS"
    if v["dev_kvm"] == "present" and v["dev_kvm_writable"] == "yes":
        return "支持嵌套虚拟化的候选VPS"
    if det in ("", "none") and not any(x in dmi for x in VM_VENDORS):
        return "独立物理服务器"
    if v["dev_kvm"] == "present":
        return "KVM VPS（/dev/kvm 存在但不可写）"
    if det in ("kvm", "qemu"):
        return "普通KVM VPS"
    if det in ("vmware", "microsoft", "xen", "hyperv", "google", "amazon", "openstack"):
        return f"其他虚拟化环境({det})"
    return "其他虚拟化环境(未识别)"

def nested_cap(r):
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
    if (c["vmx"] or c["svm"]) and det in ("", "none"):
        return "具备（物理机暴露 VT-x/SVM）"
    if c["vmx"] or c["svm"]:
        return "仅暴露 CPU 虚拟化标志，无 /dev/kvm"
    return "不具备"

def idle_score(r):
    w, n, c = r["workload"], r["network"], r["cpu"]
    s = OrderedDict()
    s["load1<0.2"] = w["load1"] < 0.2
    s["estab<=5"] = n["established"] <= 5
    s["无容器/虚机"] = (w["docker_running"] == 0 and w["vms"] == 0 and w["qemu"] == 0)
    s["应用服务<=3"] = len(w["app_services"]) <= 3
    s["监听端口<=2"] = n["listen_count"] <= 2
    s["cpu空闲>=95%"] = f(c["idle_pct"]) >= 95 and f(c["steal_pct"]) < 3
    return sum(1 for v in s.values() if v), [k for k, v in s.items() if v]

def markers(r):
    w, n = r["workload"], r["network"]
    mk = {}
    mk["bgp"] = w["bgp"]["bird"] > 0 or w["bgp"]["frr"] > 0 or n["bgp_listen"] > 0
    mk["tunnel"] = bool(re.search(r"\b[1-9]", n["tunnels"] or "")) and any(x in (n["tunnels"] or "") for x in "123456789")
    mk["gre"] = any("gre" in l for l in n["link_kinds"])
    mk["wg"] = any("wireguard" in l for l in (n["link_kinds"] or []))
    mk["db"] = max(w["db"].values()) > 0
    mk["web"] = max(w["web"].values()) > 0
    mk["docker"] = w["docker_running"] > 0
    mk["vm"] = w["vms"] > 0 or w["qemu"] > 0
    mk["proxy"] = bool(w["vpn"]["xray"] and f(w["vpn"]["xray"]) > 0)
    names = " ".join(w["app_services"]).lower()
    mk["panel_like"] = bool(re.search(r"(sla|panel|idc|managed|node-?agent|edge-admin|nie-)", names))
    mk["mail"] = "mail" in names or "postfix" in names or "dovecot" in names
    return mk

def usage_class(r):
    if r["ssh"] != "ok":
        return ["离线或不可达"], {}
    mk = markers(r)
    score, hits = idle_score(r)
    cls = []
    if mk["bgp"] or mk["gre"] or (mk["wg"] and mk["tunnel"]):
        cls.append("网络基础设施")
    if (mk["vm"] and mk["docker"]) or (mk["vm"] and mk["panel_like"]) or (mk["docker"] and mk["panel_like"]) or mk["vm"]:
        cls.append("IDC生产节点")
    if mk["db"] or (mk["web"] and r["network"]["established"] >= 10) or (mk["docker"] and not mk["vm"]):
        cls.append("重要业务")
    if not cls:
        if score >= 5:
            cls.append("闲置候选")
        elif mk["web"] or mk["proxy"] or mk["docker"] or r["network"]["established"] > 0 or len(r["workload"]["app_services"]) >= 1:
            cls.append("轻量业务")
        else:
            cls.append("用途不明")
    return cls, {"idle_score": score, "idle_hits": hits, "markers": {k: v for k, v in mk.items() if v}}

def research_tags(r):
    c, m, s, n, v = r["cpu"], r["memory"], r["storage"], r["network"], r["virt"]
    tags = []
    cg = (v["cgroup"] or "")
    if c["vcpu"] >= 2 and "cgroup2" in cg and "cpu" in (v["controllers"] or ""):
        tags.append("CPU调度研究")
    if "具备" in r["nested"]:
        tags.append("虚拟化研究")
    if (m["total_gb"] or 0) >= 2 and ((m["swap_gb"] or 0) > 0 or int(m["hugepages_total"] or 0) > 0 or m["psi"]):
        tags.append("内存管理研究")
    if re.search(r"NVMe|SSD", s["media"] or "") and (s["root_free_gb"] or 0) >= 20:
        tags.append("存储与IO研究")
    if n["v6_support"] == "kernel_ipv6" or n["bgp_listen"] or n["tunnels"] and re.search(r"[1-9]", n["tunnels"]):
        tags.append("网络研究")
    if r["arch_class"] == "ARM64":
        tags.append("异构计算研究")
    if r["provider"] in CLOUD_PROVIDERS:
        tags.append("真实云环境观测")
    if c["vcpu"] >= 2 and (m["total_gb"] or 0) >= 2 and r["usage"][0] in ("闲置候选", "轻量业务"):
        tags.append("独立算法验证")
    return tags

def enrich(r):
    if r["ssh"] != "ok" or "system" not in r:
        r["arch_class"] = "未知"
        r["virt_class"] = "未知"
        r["nested"] = "未知"
        r["usage"] = ["离线或不可达"]
        r["usage_evidence"] = {}
        r["research_tags"] = []
        return r
    r["arch_class"] = arch_class(r)
    r["virt_class"] = virt_class(r)
    r["nested"] = nested_cap(r)
    cls, ev = usage_class(r)
    r["usage"] = cls
    r["usage_evidence"] = ev
    r["research_tags"] = research_tags(r)
    if r.get("nkx"):
        role = (r["nkx"].get("role") or "")
        extra = {"panel": "IDC生产节点", "bgp": "网络基础设施", "console": "重要业务",
                 "web": "重要业务", "backup": "轻量业务"}.get(role)
        if extra and extra not in r["usage"] and r["ssh"] == "ok":
            r["usage"].append(extra)
    if not r["usage"]:
        r["usage"] = ["用途不明"]
    return r

def main():
    rows = json.load(open(os.path.join(BASE, "work", "records.json")))
    for r in rows:
        enrich(r)
    json.dump(rows, open(os.path.join(BASE, "inventory.json"), "w"), ensure_ascii=False, indent=1)
    # csv
    cols = ["id", "label", "group", "address", "port", "user", "ssh", "relay", "provider", "provider_confidence",
            "country", "city", "asn", "hostname", "os", "kernel", "arch", "arch_class", "cpu_model", "cpu_vendor",
            "vcpu", "sockets", "cores", "threads_per_core", "cache", "cpu_quota_cores", "steal_pct", "idle_pct",
            "mem_total_gb", "mem_available_gb", "swap_gb", "disk_total_gb", "disk_media", "root_free",
            "virt_detect", "virt_class", "nested", "dev_kvm", "cgroup", "numa", "v4", "v6",
            "listen_ports", "established", "load1", "app_services", "docker", "vms", "db", "web", "bgp",
            "usage", "research_tags", "raw_file"]
    with open(os.path.join(BASE, "inventory.csv"), "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for r in rows:
            if r["ssh"] == "ok":
                c, s, v, n, wk = r["cpu"], r["storage"], r["virt"], r["network"], r["workload"]
                w.writerow([r["id"], r["label"], r["group"], r["address"], r["port"], r["user"], r["ssh"],
                            int(r["relay"]), r["provider"], r["provider_confidence"],
                            r["geo"].get("country", ""), r["geo"].get("city", ""), r["geo"].get("asn", ""),
                            r["system"]["hostname"], r["system"]["os"], r["system"]["kernel"], r["system"]["arch"],
                            r["arch_class"], c["model"], c["vendor"], c["vcpu"], c["sockets"], c["cores"],
                            c["threads_per_core"], c["cache"], c["quota_cores"] or "", c["steal_pct"], c["idle_pct"],
                            r["memory"]["total_gb"], r["memory"]["available_gb"], r["memory"]["swap_gb"],
                            s["total_gb"], s["media"], s["root_free"], v["detect"], r["virt_class"], r["nested"],
                            v["dev_kvm"], v["cgroup"], v["numa_nodes"],
                            ";".join(x.replace("|", ":") for x in n["v4_addrs"]),
                            ";".join(x.replace("|", ":") for x in n["v6_addrs"]),
                            n["listen_ports"], n["established"], wk["load1"], len(wk["app_services"]),
                            f'{wk["docker_running"]}/{wk["docker_all"]}', wk["vms"],
                            sum(wk["db"].values()), sum(wk["web"].values()),
                            wk["bgp"]["bird"] + wk["bgp"]["frr"],
                            "|".join(r["usage"]), "|".join(r["research_tags"]),
                            os.path.basename(r.get("raw_file") or "")])
            else:
                w.writerow([r["id"], r["label"], r["group"], r["address"], r["port"], r["user"], r["ssh"],
                            int(r["relay"]), r["provider"], r["provider_confidence"],
                            r["geo"].get("country", ""), r["geo"].get("city", ""), r["geo"].get("asn", "")])
    print("inventory.json / inventory.csv written:", len(rows))

if __name__ == "__main__":
    main()
