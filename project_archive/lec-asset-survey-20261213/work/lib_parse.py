"""Parse collector.sh KEY|VALUE output into normalized host facts."""
import re

def parse_raw(text):
    sec, d = "", {}
    for line in text.splitlines():
        if line.startswith("@SEC|"):
            sec = line[5:].strip(); continue
        if "|" not in line:
            continue
        k, v = line.split("|", 1)
        d[k.strip()] = v.strip()
    return d

def num(s, default=0.0):
    try:
        return float(str(s).strip())
    except Exception:
        return default

def kb2gb(kb, nd=1):
    try:
        return round(float(kb) / 1048576.0, nd)
    except Exception:
        return None

def first_model(r):
    m = (r.get("cpu_model") or "").strip()
    if m:
        return m
    ls = r.get("lscpu_model") or ""
    mm = re.search(r"Model name:\s*([^;]+)", ls)
    if mm:
        return mm.group(1).strip()
    return ""

def vendor_of(r):
    v = (r.get("cpu_vendor") or "").strip()
    if v:
        return v
    ls = r.get("lscpu_model") or ""
    mm = re.search(r"Vendor ID:\s*([^;]+)", ls)
    return mm.group(1).strip() if mm else ""

def cache_summary(r):
    parts = []
    for k, label in (("cache_l1d", "L1d"), ("cache_l2", "L2"), ("cache_l3", "L3")):
        v = (r.get(k) or "").strip()
        if v:
            parts.append(f"{label}={v}")
    if not parts:
        lc = r.get("lscpu_caches") or ""
        for seg in lc.split(";"):
            if seg.strip():
                parts.append(seg.strip())
    return ", ".join(parts)

def flags(r):
    return (r.get("cpu_flags") or r.get("cpu_features_arm") or "").strip()

def has_flag(r, name):
    return name in flags(r).split()

def cpu_topology(r):
    vcpu = int(num(r.get("cpu_count_total"), 0))
    sockets = int(num(r.get("topology_sockets"), 1) or 1)
    core_ids = int(num(r.get("topology_core_ids"), 0))
    threads = 1
    if vcpu and core_ids and vcpu % core_ids == 0:
        threads = max(1, vcpu // core_ids)
    cores_per_socket = core_ids // sockets if sockets and core_ids else core_ids
    return {"vcpu": vcpu, "sockets": sockets, "cores": core_ids,
            "threads_per_core": threads, "cores_per_socket": cores_per_socket}

def cpu_quota(r):
    raw = (r.get("cgroup_cpu_max") or "").strip()
    m = re.match(r"^(\d+)\s+(\d+)$", raw)
    if m:
        return round(int(m.group(1)) / int(m.group(2)), 2)
    if raw.startswith("max"):
        return None
    return None

def throttled(r):
    raw = r.get("cpu_stat_cg") or ""
    m = re.search(r"nr_throttled\s+(\d+)", raw)
    return int(m.group(1)) if m else None

def mem(r):
    total = kb2gb(r.get("mem_total_kb"), 2)
    avail = kb2gb(r.get("mem_available_kb"), 2)
    used_pct = None
    if total and avail is not None and total > 0:
        used_pct = round((1 - avail / total) * 100, 1)
    return {"total_gb": total, "available_gb": avail, "used_pct": used_pct,
            "swap_gb": kb2gb(r.get("swap_total_kb"), 2),
            "swap_used_gb": round((num(r.get("swap_total_kb")) - num(r.get("swap_free_kb"))) / 1048576.0, 2),
            "hugepages_total": r.get("hugepages_total", ""),
            "hugepages_size_kb": r.get("hugepages_size_kb", ""),
            "thp": r.get("thp_enabled", ""),
            "psi": (r.get("psi_mem_some") or "").strip(),
            "swap_devices": r.get("swap_devices", "")}

def size_to_gb(s):
    s = (s or "").strip()
    m = re.match(r"^([\d.]+)\s*([KMGTP]?)", s, re.I)
    if not m:
        return None
    v = float(m.group(1)); u = (m.group(2) or "").upper()
    mult = {"": 1/1024**3, "K": 1/1024**2, "M": 1/1024, "G": 1, "T": 1024, "P": 1024**2}.get(u, 1)
    return round(v * mult, 1)

def storage(r, is_vm=False):
    devs = []
    blk = r.get("lsblk") or ""
    for seg in [s.strip() for s in blk.split(";") if s.strip()]:
        parts = seg.split()
        if len(parts) < 4:
            continue
        name, size, rota, typ = parts[0], parts[1], parts[2], parts[3]
        model = " ".join(parts[4:]) if len(parts) > 4 else ""
        devs.append({"name": name, "size": size, "size_gb": size_to_gb(size),
                     "rota": rota, "type": typ, "model": model})
    # data disks = type disk (exclude loop/rom)
    disks = [d for d in devs if d["type"] == "disk"]
    total = round(sum(d["size_gb"] or 0 for d in disks), 1)
    # media type
    kinds = set()
    for d in disks:
        model = (d["model"] or "").lower(); name = d["name"].lower()
        if "nvme" in name or "nvme" in model:
            kinds.add("NVMe")
        elif any(x in model for x in ("qemu", "virtual", "vbox", "vmware", "msft", "microsoft", "blockvolume")):
            kinds.add("虚拟磁盘(介质未知)")
        elif d["rota"] == "0":
            kinds.add("SSD")
        elif d["rota"] == "1":
            kinds.add("HDD")
        else:
            kinds.add("未知")
    nvme = any("NVMe" in k for k in kinds)
    if not disks:
        media = "未知"
    elif is_vm and not nvme:
        # inside a VM the guest cannot prove the backing medium: never guess
        media = "虚拟磁盘（介质未知）"
    elif is_vm and nvme:
        media = "NVMe(直通/可见)"
    elif len(kinds) == 1:
        media = kinds.pop()
    else:
        media = "混合(" + "/".join(sorted(kinds)) + ")"
    # df
    mounts = []
    for seg in [s for s in (r.get("df") or r.get("df_alt") or "").split(";") if s.strip()]:
        p = seg.split("|")
        if len(p) >= 7:
            mounts.append({"dev": p[0], "fstype": p[1], "size": p[2], "used": p[3],
                           "avail": p[4], "use_pct": p[5], "mount": p[6]})
    root = next((m for m in mounts if m["mount"] == "/"), None)
    free_root = root["avail"] if root else ""
    free_gb = size_to_gb(free_root) if free_root else None
    if not total and root is not None:
        total = size_to_gb(root["size"]) or 0
    return {"devices": devs, "disks": disks, "total_gb": total, "media": media,
            "filesystems": mounts, "root_fs": root, "root_free": free_root,
            "root_free_gb": free_gb, "raid": r.get("mdstat", ""),
            "lvm": "; ".join(x for x in [r.get("lvm_pv", ""), r.get("lvm_vg", ""), r.get("lvm_lv", "")] if x),
            "zfs": r.get("zfs", ""), "psi_io": (r.get("psi_io_some") or "").strip()}

def network(r):
    ifaces = []
    for seg in [s for s in (r.get("ifaces") or "").split(";") if s.strip()]:
        p = seg.split(":")
        if len(p) >= 5 and p[0] != "lo":
            ifaces.append({"name": p[0], "kind": "物理/直通" if p[1] == "phys" else "虚拟",
                           "mtu": p[2], "state": p[3]})
    v4 = [s for s in (r.get("v4_addrs") or "").split(";") if s.strip()]
    v6 = [s for s in (r.get("v6_addrs") or "").split(";") if s.strip()]
    links = [s for s in (r.get("link_kinds") or "").split(";") if s.strip()]
    return {"ifaces": ifaces, "v4_addrs": v4, "v6_addrs": v6,
            "v4_default": r.get("v4_default", ""), "v6_default": r.get("v6_default", ""),
            "v6_support": r.get("v6_support", ""), "listen_ports": r.get("listen_ports", ""),
            "listen_count": int(num(r.get("listen_count"), 0)),
            "established": int(num(r.get("conn_established"), 0)),
            "bgp_listen": int(num(r.get("bgp_179"), 0)),
            "tunnels": r.get("tunnel_count", ""), "link_kinds": links,
            "routes": int(num(r.get("routes_count"), 0)),
            "iface_speed": r.get("iface_speed", "")}

def workload(r):
    svcs = [s for s in (r.get("services_running") or "").split(",") if s.strip()]
    infra = ("systemd-", "dbus", "cron", "getty", "ssh", "user@", "journald", "logind",
             "udevd", "polkit", "rsyslog", "networkd", "resolved", "timesync", "snapd", "unattended",
             "apparmor", "chrony", "ntp", "multipathd", "irqbalance", "packagekit", "man-db")
    app_svcs = [s for s in svcs if not s.startswith(infra)]
    return {"loadavg": r.get("loadavg", ""), "load1": num((r.get("loadavg") or "0 0 0").split()[0]),
            "procs": int(num(r.get("proc_count"), 0)),
            "top_procs": [s for s in (r.get("top_procs") or "").split(";") if s.strip()][1:],
            "services": svcs, "app_services": app_svcs,
            "timers": int(num(r.get("timers_count"), 0)),
            "cron_root": int(num(r.get("cron_root"), 0)), "cron_system": int(num(r.get("cron_system"), 0)),
            "docker": r.get("docker_present", ""), "docker_running": int(num(r.get("docker_running"), 0)),
            "docker_all": int(num(r.get("docker_all"), 0)),
            "vms": int(num(r.get("libvirt_vms"), 0)),
            "qemu": int(num(r.get("qemu_procs"), 0)),
            "lxc": r.get("lxc_containers", ""),
            "web": {"nginx": int(num(r.get("web_nginx"), 0)), "apache": int(num(r.get("web_apache"), 0)),
                    "caddy": int(num(r.get("web_caddy"), 0))},
            "db": {"mysql": int(num(r.get("db_mysql"), 0)), "pg": int(num(r.get("db_pg"), 0)),
                   "redis": int(num(r.get("db_redis"), 0)), "mongo": int(num(r.get("db_mongo"), 0))},
            "bgp": {"bird": int(num(r.get("bgp_bird"), 0)), "frr": int(num(r.get("bgp_frr"), 0))},
            "vpn": {"wireguard": r.get("vpn_wireguard", ""), "xray": r.get("vpn_xray", ""),
                    "squid": r.get("proxy_squid", "")},
            "panel_proc": int(num(r.get("panel_proc"), 0)),
            "failed_units": int(num(r.get("failed_units"), 0))}
