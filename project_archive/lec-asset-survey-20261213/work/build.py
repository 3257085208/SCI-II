"""Assemble the asset inventory: join Termius records, probes, raw collection and geo data."""
import json, os, re, socket, sys, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yaml
from lib_parse import (parse_raw, first_model, vendor_of, cache_summary, has_flag,
                       cpu_topology, cpu_quota, throttled, mem, storage, network, workload, num)

BASE = "/Users/marknkx/Desktop/论文/lec-asset-survey-20261213"
EXP = os.path.expanduser("~/termius-backup/export.json")
INV = os.path.expanduser("~/.nkx-infrastructure/INVENTORY.yaml")

CLOUD_HINTS = {
    "tencent": "Tencent Cloud", "alibaba": "Alibaba Cloud", "aliyun": "Alibaba Cloud",
    "oracle": "Oracle Cloud", "google": "Google Cloud", "gcp": "Google Cloud",
    "huawei": "Huawei Cloud", "ovh": "OVHcloud", "scaleway": "Scaleway",
    "digitalocean": "DigitalOcean", "cloudcone": "CloudCone", "hytron": "Hytron",
    "berohost": "BeroHost", "virtuacloud": "VirtuaCloud", "bandwagon": "BandwagonHost",
    "qiniu": "Qiniu Cloud", "rak smart": "RackSmart", "raksmart": "RackSmart",
    "avahost": "AvaHost", "hostishere": "HostIsHere", "colocrossing": "ColoCrossing",
    "dedirock": "DediRock", "deluxhost": "DeluxHost", "eugamehost": "EuGameHost",
    "vmiss": "VMISS", "getvps": "GetVPS", "cloudnium": "Cloudnium", "dartnode": "DartNode",
    "euserv": "EUserv", "juhost": "JuHost", "lowendcloud": "LowEndCloud",
    "legendvps": "LegendVPS", "zouter": "Zouter", "bitsflow": "BitsFlow",
}
LABEL_PROVIDER = re.compile("|".join(sorted(CLOUD_HINTS, key=len, reverse=True)))

def load_json(p, default=None):
    try:
        return json.load(open(p))
    except Exception:
        return default if default is not None else {}

def geo_lookup(endpoints):
    geo = load_json(os.path.join(BASE, "work", "geo.json"), [])
    table = {g.get("query"): g for g in geo if isinstance(g, dict) and g.get("status") == "success"}
    missing = []
    for e in endpoints:
        ip = e["resolved_ip"] or e["address"]
        if ip not in table and ":".join([""] * 0) == "" :
            if ":" in ip:
                missing.append(ip)
    missing = sorted(set(missing))
    if missing:
        try:
            req = urllib.request.Request(
                "http://ip-api.com/batch?fields=query,status,country,countryCode,regionName,city,isp,org,as",
                data=json.dumps(missing).encode(), headers={"Content-Type": "application/json"})
            for g in json.load(urllib.request.urlopen(req, timeout=25)):
                if g.get("status") == "success":
                    table[g["query"]] = g
        except Exception as ex:
            print("geo v6 lookup failed:", ex)
    return table

def resolve(addr):
    try:
        socket.setdefaulttimeout(4)
        return socket.getaddrinfo(addr, None)[0][4][0]
    except Exception:
        return ""

def nkx_assets():
    try:
        d = yaml.safe_load(open(INV))
    except Exception:
        return {}
    out = {}
    for a in d.get("assets", []) or []:
        for key in ("ipv4", "ipv6"):
            ip = (a.get(key) or "").strip()
            if ip and ip not in ("unknown",):
                out[ip] = a
    return out

def prov_from_label(rec):
    text = " ".join([rec.get("label") or "", rec.get("alias") or "", rec.get("group") or ""]).lower()
    for k in sorted(CLOUD_HINTS, key=len, reverse=True):
        if k in text:
            return CLOUD_HINTS[k]
    return ""

CANON = [
    ("tencent", "Tencent Cloud"), ("alibaba", "Alibaba Cloud"), ("aliyun", "Alibaba Cloud"),
    ("oracle", "Oracle Cloud"), ("google", "Google Cloud"), ("huawei", "Huawei Cloud"),
    ("ovh", "OVHcloud"), ("hytron", "Hytron"), ("bero", "BeroHost"), ("roeth", "BeroHost (DE)"),
    ("dedirock", "DediRock"), ("cloudnium", "Cloudnium"), ("colocrossing", "ColoCrossing"),
    ("dartnode", "DartNode"), ("bandwagon", "BandwagonHost"), ("cloudcone", "CloudCone"),
    ("lowendcloud", "LowEndCloud"), ("qiniu", "Qiniu Cloud"), ("paradox", "ParadoxNetworks"),
    ("avahost", "AvaHost"), ("getvps", "GetVPS"), ("liberally", "Liberally (TW)"),
    ("vmiss", "VMISS"), ("juhost", "JuHost"), ("hostishere", "HostIsHere"),
    ("deluxhost", "DeluxHost"), ("euserv", "EUserv"), ("scaleway", "Scaleway"),
    ("digitalocean", "DigitalOcean"), ("racknerd", "RackNerd"), ("raksmart", "RackSmart"), ("hostpapa", "HostPapa"),
]

def canon_provider(name):
    low = (name or "").lower()
    for k, v in CANON:
        if k in low:
            return v
    return name or "未知"

def short_asn(org):
    if not org:
        return ""
    org = re.sub(r"^AS\d+\s+", "", str(org)).strip()
    return org[:60]

def build():
    exp = json.load(open(EXP))
    probe = load_json(os.path.join(BASE, "work", "probe.json"), [])
    pstat = {e["key"]: e for e in probe}
    st1 = load_json(os.path.join(BASE, "work", "ssh_status.json"))
    st2 = load_json(os.path.join(BASE, "work", "ssh_recover.json"))
    st3 = load_json(os.path.join(BASE, "work", "final_pass.json"))
    nkx = nkx_assets()

    eps, seen = [], {}
    for h in exp["hosts"]:
        key = f'{h["address"]}|{int(h["port"])}'
        rec = {"key": key, "address": h["address"], "port": int(h["port"]),
               "user": h.get("username") or "root", "label": h.get("label") or "",
               "alias": h.get("alias") or "", "group": h.get("group") or "",
               "auth": h.get("auth") or "", "identity_file": h.get("identity_file") or ""}
        if key in seen:
            seen[key]["dup_labels"].append(rec["label"] or rec["alias"])
            continue
        rec["dup_labels"] = []
        seen[key] = rec
        eps.append(rec)

    for e in eps:
        e["resolved_ip"] = resolve(e["address"]) if not re.match(r"^[\d.]+$|^[0-9a-f:]+$", e["address"]) else e["address"]
        p = pstat.get(e["key"], {})
        e["tcp"], e["tcp_ms"] = p.get("tcp", "unknown"), p.get("ms")
        s3 = st3.get(e["key"]); s2 = st2.get(e["key"]); s1 = st1.get(e["key"])
        status, relay, method = "", 0, "password(shared)"
        if s3 and s3.get("status") == "ok":
            status, relay = "ok", s3.get("relay", 0)
        elif s3:
            status = s3.get("status")
        if not status and s2:
            status = s2.get("ssh"); relay = 1
        if not status and s1:
            status = s1.get("ssh")
        rawp0 = os.path.join(BASE, "raw", re.sub(r"[^A-Za-z0-9_.-]", "_", e["key"]) + ".txt")
        if status != "ok" and os.path.exists(rawp0) and "done_collect|1" in open(rawp0, errors="replace").read():
            status = "ok"
            e["collected_note"] = "保留首轮采集结果（末轮重复登录被拒）"
        e["ssh"] = status or "not_attempted"
        e["relay"] = bool(relay)

    geotab = geo_lookup(eps)
    for e in eps:
        ip = e["resolved_ip"] or e["address"]
        g = geotab.get(ip, {})
        e["geo"] = {"country": g.get("country", ""), "cc": g.get("countryCode", ""),
                    "region": g.get("regionName", ""), "city": g.get("city", ""),
                    "isp": g.get("isp", ""), "org": short_asn(g.get("org", "")),
                    "asn": g.get("as", "")} if g else {}
        label_prov = prov_from_label(e)
        raw_prov = label_prov or short_asn(g.get("org") or g.get("isp")) or "未知"
        e["provider"] = canon_provider(raw_prov) if raw_prov != "未知" else "未知"
        e["provider_raw"] = raw_prov
        e["provider_confidence"] = "label" if label_prov else ("asn" if g else "unknown")
        na = nkx.get(ip)
        e["nkx"] = ({"id": na.get("id"), "role": na.get("role"), "status": na.get("status"),
                     "names": na.get("names"), "provider": na.get("provider"),
                     "note": (na.get("notes") or "")[:180]} if na else None)

    rows = []
    for i, e in enumerate(sorted(eps, key=lambda x: (x["address"], x["port"])), 1):
        row = dict(e)
        row["id"] = f"LEC-{i:03d}"
        disp = row["label"]
        if not disp and row.get("nkx"):
            cand = [str(n) for n in (row["nkx"].get("names") or [])]
            prio = ([n for n in cand if n.startswith("LEC-")] or
                    [n for n in cand if re.match(r"^(HK-|US-|DE-|CA-|ns\d)", n)])
            if prio:
                disp = prio[0]
        row["label_display"] = disp or row["address"]
        rawp = os.path.join(BASE, "raw", re.sub(r"[^A-Za-z0-9_.-]", "_", e["key"]) + ".txt")
        if e["ssh"] == "ok" and os.path.exists(rawp):
            r = parse_raw(open(rawp, errors="replace").read())
            supp_p = os.path.join(BASE, "work", "suppl_" + e["address"] + ".txt")
            if os.path.exists(supp_p):
                for k, v in parse_raw(open(supp_p, errors="replace").read()).items():
                    if not r.get(k):
                        r[k] = v
            row["raw"] = r
            row["system"] = {"hostname": r.get("hostname", ""), "os": r.get("os_pretty") or r.get("os_name", ""),
                             "os_id": r.get("os_id", ""), "kernel": r.get("kernel", ""),
                             "arch": r.get("arch", ""), "uptime_sec": int(num(r.get("uptime_sec"), 0)),
                             "uptime_days": round(num(r.get("uptime_sec"), 0) / 86400, 1),
                             "date_utc": r.get("date_utc", "")}
            row["cpu"] = {"model": first_model(r), "vendor": vendor_of(r),
                          "arch": r.get("arch", ""), "flags": r.get("cpu_flags", ""),
                          "flags_arm": r.get("cpu_features_arm", ""),
                          "cache": cache_summary(r), **cpu_topology(r),
                          "quota_cores": cpu_quota(r), "throttled": throttled(r),
                          "mhz": r.get("cpu_mhz_sample", ""), "steal_pct": r.get("cpu_steal_pct", ""),
                          "idle_pct": r.get("cpu_idle_pct", ""), "psi": r.get("psi_cpu_some", ""),
                          "affinity": r.get("affinity_allowed", ""), "nproc": r.get("nproc", ""),
                          "hetero": int(num(r.get("cpu_models_distinct"), 1)) > 1,
                          "vmx": has_flag(r, "vmx"), "svm": has_flag(r, "svm"),
                          "aes": has_flag(r, "aes"), "avx2": has_flag(r, "avx2"),
                          "avx512": has_flag(r, "avx512f")}
            row["virt"] = {"detect": r.get("virt_detect", ""), "container": r.get("virt_container", ""),
                           "hypervisor": (re.search(r"Hypervisor vendor:\s*([^;]+)", r.get("lscpu_model", "")) or [None, ""])[1] if r.get("lscpu_model") else "",
                           "dmi_vendor": r.get("dmi_sys_vendor", ""), "dmi_product": r.get("dmi_product", ""),
                           "dev_kvm": r.get("dev_kvm", ""), "dev_kvm_writable": r.get("dev_kvm_writable", ""),
                           "kvm_host_mods": int(num(r.get("kvm_host_mods"), 0)),
                           "cgroup": r.get("cgroup_version", ""), "controllers": r.get("cgroup_controllers", ""),
                           "numa_nodes": int(num(r.get("numa_nodes"), 1)), "numa_online": r.get("numa_online", "")}
            row["memory"] = mem(r)
            row["storage"] = storage(r, is_vm=(r.get("virt_detect", "") not in ("", "none")))
            row["network"] = network(r)
            row["workload"] = workload(r)
            supp = os.path.join(BASE, "work", "suppl_" + e["address"] + ".txt")
            if os.path.exists(supp):
                extra = parse_raw(open(supp, errors="replace").read())
                if r.get("listen_ports") in ("", None) and extra.get("listen_ports_alt"):
                    row["network"]["listen_ports"] = extra["listen_ports_alt"]
                if row["workload"]["services"] == [] and extra.get("services_alt"):
                    parts = extra["services_alt"].split(";", 1)
                    procs = [x for x in parts[1].split(",") if x and not x.startswith("kworker")] if len(parts) > 1 else []
                    row["workload"]["alt_services_count"] = int(num(parts[0], 0))
                    row["workload"]["alt_procs"] = procs[:40]
                if not row["network"]["established"] and extra.get("conn_established_alt"):
                    row["network"]["established"] = int(num(extra["conn_established_alt"], 0))
            row["collected_at"] = r.get("date_utc", "")
        rows.append(row)

    json.dump(rows, open(os.path.join(BASE, "work", "records.json"), "w"), ensure_ascii=False, indent=1)
    ok = [x for x in rows if x["ssh"] == "ok"]
    print(f"records={len(rows)} collected={len(ok)} failed={len(rows)-len(ok)}")
    return rows

if __name__ == "__main__":
    build()
