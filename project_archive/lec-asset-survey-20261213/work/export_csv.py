"""Regenerate inventory.csv from the final inventory.json."""
import csv, json, os

BASE = "/Users/marknkx/Desktop/论文/lec-asset-survey-20261213"

def g(r, *path, default=""):
    cur = r
    for p in path:
        if isinstance(cur, dict) and p in cur:
            cur = cur[p]
        else:
            return default
    return cur if cur is not None else default

def main():
    rows = json.load(open(os.path.join(BASE, "inventory.json")))
    cols = ["ID", "Termius名称", "分组", "地址", "端口", "用户", "SSH", "经中继", "重复于", "服务商", "服务商来源",
            "国家", "城市", "ASN", "主机名", "操作系统", "内核", "架构", "架构分类", "CPU型号", "CPU厂商",
            "vCPU", "Socket", "物理核", "线程/核", "缓存", "CPU配额(核)", "steal%", "idle%",
            "内存GB", "可用内存GB", "SwapGB", "磁盘GB", "磁盘介质", "根分区可用", "根分区使用率",
            "虚拟化", "虚拟化分类", "嵌套能力", "/dev/kvm", "cgroup", "NUMA节点", "运行虚机数",
            "IPv4", "IPv6", "监听端口", "ESTAB连接", "负载1m", "非监控类服务", "容器(运行/全部)", "数据库",
            "Web", "BGP", "用途分类", "用途依据", "科研标签", "收录时间"]
    with open(os.path.join(BASE, "inventory.csv"), "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for r in rows:
            ok = r["ssh"] == "ok"
            w.writerow([
                r["id"], g(r, "label_display") or r["label"] or r["alias"], r["group"], r["address"], r["port"], r["user"],
                r["ssh"], "是" if r["relay"] else "否", g(r, "dup_of"),
                r["provider"], r.get("provider_confidence", ""),
                g(r, "geo", "country"), g(r, "geo", "city"), g(r, "geo", "asn"),
                g(r, "system", "hostname"), g(r, "system", "os"), g(r, "system", "kernel"),
                g(r, "system", "arch"), g(r, "arch_class"),
                g(r, "cpu", "model"), g(r, "cpu", "vendor"),
                g(r, "cpu", "vcpu"), g(r, "cpu", "sockets"), g(r, "cpu", "cores"), g(r, "cpu", "threads_per_core"),
                g(r, "cpu", "cache"), g(r, "cpu", "quota_cores"), g(r, "cpu", "steal_pct"), g(r, "cpu", "idle_pct"),
                g(r, "memory", "total_gb"), g(r, "memory", "available_gb"), g(r, "memory", "swap_gb"),
                g(r, "storage", "total_gb"), g(r, "storage", "media"), g(r, "storage", "root_free"),
                g(r, "storage", "root_fs", "use_pct"),
                g(r, "virt", "detect"), g(r, "virt_class"), g(r, "nested"), g(r, "virt", "dev_kvm"),
                g(r, "virt", "cgroup"), g(r, "virt", "numa_nodes"), g(r, "vm_running"),
                ";".join(x.replace("|", ":") for x in g(r, "network", "v4_addrs", default=[])),
                ";".join(x.replace("|", ":") for x in g(r, "network", "v6_addrs", default=[])),
                g(r, "network", "listen_ports"), g(r, "network", "established"), g(r, "workload", "load1"),
                len(g(r, "workload", "app_services", default=[])),
                (str(g(r, "workload", "docker_running")) + "/" + str(g(r, "workload", "docker_all"))) if ok else "",
                ",".join(k for k, v in (g(r, "signals", "db", default={}) or {}).items()) if False else
                ",".join(g(r, "signals", "db", default=[])),
                ",".join(g(r, "signals", "web", default=[])),
                "是" if g(r, "signals", "bgp", default=False) else "否",
                "|".join(r["usage"]), "；".join(r.get("usage_why", [])), "|".join(r.get("research_tags", [])),
                g(r, "collected_at"),
            ])
    print("csv rows:", len(rows))

if __name__ == "__main__":
    main()
