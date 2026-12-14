#!/usr/bin/env python3
"""Parallel read-only inventory collection driver (no writes on targets)."""
import json, os, re, socket, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

BASE = "/Users/marknkx/Desktop/论文/lec-asset-survey-20261213"
EXP = os.path.expanduser("~/termius-backup/export.json")
ASKPASS = os.path.expanduser("~/.cache/lec-survey-askpass.sh")
COLLECTOR = os.path.join(BASE, "collector.sh")
RAW = os.path.join(BASE, "raw")
SSH = "/usr/bin/ssh"

def load_endpoints():
    d = json.load(open(EXP))
    eps, seen = [], {}
    for h in d["hosts"]:
        addr, port = h["address"], int(h["port"])
        key = f"{addr}|{port}"
        rec = {
            "key": key, "address": addr, "port": port, "user": h.get("username") or "root",
            "label": h.get("label") or "", "alias": h.get("alias") or "",
            "group": h.get("group") or "", "auth": h.get("auth") or "",
            "identity_file": h.get("identity_file") or "", "tags": h.get("tags") or [],
        }
        if key in seen:
            seen[key]["dup_labels"].append(rec["label"] or rec["alias"])
            continue
        rec["dup_labels"] = []
        seen[key] = rec
        eps.append(rec)
    return eps, d

def tcp_probe(ep, timeout=6.0):
    t0 = time.time()
    try:
        fam = socket.AF_INET6 if ":" in ep["address"] else socket.AF_INET
        s = socket.socket(fam, socket.SOCK_STREAM)
        s.settimeout(timeout)
        s.connect((ep["address"], ep["port"]))
        banner = ""
        try:
            s.settimeout(2.0)
            banner = s.recv(160).decode("utf-8", "replace").strip()
        except Exception:
            pass
        s.close()
        return {"tcp": "open", "ms": int((time.time()-t0)*1000), "banner": banner}
    except socket.timeout:
        return {"tcp": "timeout", "ms": int(timeout*1000)}
    except OSError as e:
        return {"tcp": "closed", "err": str(e), "ms": int((time.time()-t0)*1000)}

SSH_OPTS = ["-o", "ConnectTimeout=10", "-o", "StrictHostKeyChecking=no",
            "-o", "UserKnownHostsFile=/dev/null", "-o", "LogLevel=ERROR",
            "-o", "ServerAliveInterval=8", "-o", "ServerAliveCountMax=2",
            "-o", "PreferredAuthentications=password",
            "-o", "PubkeyAuthentication=no", "-o", "NumberOfPasswordPrompts=1"]

def ssh_collect(ep):
    env = dict(os.environ, SSH_ASKPASS=ASKPASS, SSH_ASKPASS_REQUIRE="force", DISPLAY=":0")
    host = ep["address"]
    tgt = f'{ep["user"]}@{host}'
    cmd = [SSH] + SSH_OPTS + ["-p", str(ep["port"]), tgt, "sh -s"]
    t0 = time.time()
    try:
        with open(COLLECTOR, "rb") as f:
            pr = subprocess.run(cmd, stdin=f, capture_output=True, timeout=90, env=env)
    except subprocess.TimeoutExpired:
        return {"ssh": "timeout", "sec": 90, "stderr": "collect_timeout"}
    dt = round(time.time()-t0, 1)
    out = pr.stdout.decode("utf-8", "replace")
    err = pr.stderr.decode("utf-8", "replace").strip()
    if pr.returncode == 0 and "done_collect|1" in out:
        return {"ssh": "ok", "sec": dt, "out": out}
    low = err.lower()
    if "permission denied" in low or "password" in low and pr.returncode == 255:
        reason = "auth_failed"
    elif "connection refused" in low:
        reason = "conn_refused"
    elif "connection closed" in low or "reset by peer" in low:
        reason = "conn_closed"
    elif "timed out" in low:
        reason = "timeout"
    elif "no route to host" in low:
        reason = "no_route"
    elif "host key verification failed" in low:
        reason = "hostkey"
    else:
        reason = (err.splitlines()[-1][:160] if err else f"rc={pr.returncode} no_output")
    return {"ssh": reason, "sec": dt, "stderr": err[-400:], "partial": out[:4000]}

def main():
    eps, raw = load_endpoints()
    print(f"endpoints={len(eps)} raw_hosts={len(raw[chr(104)+chr(111)+chr(115)+chr(116)+chr(115)])}", flush=True)
    os.makedirs(RAW, exist_ok=True)
    with ThreadPoolExecutor(max_workers=32) as ex:
        probes = list(ex.map(lambda e: tcp_probe(e), eps))
    for ep, p in zip(eps, probes):
        ep.update(p)
    reach = [e for e in eps if e["tcp"] == "open"]
    print(f"tcp_open={len(reach)}", flush=True)
    json.dump(eps, open(os.path.join(BASE, "work", "probe.json"), "w"), ensure_ascii=False, indent=1)
    results = {}
    def work(ep):
        r = ssh_collect(ep)
        results[ep["key"]] = r
        fn = re.sub(r"[^A-Za-z0-9_.-]", "_", ep["key"])
        if r["ssh"] == "ok":
            open(os.path.join(RAW, fn + ".txt"), "w").write(r["out"])
        return ep["key"], r["ssh"]
    with ThreadPoolExecutor(max_workers=12) as ex:
        for k, s in ex.map(work, reach):
            print(f"  {k:38s} {s}", flush=True)
    json.dump({k: {kk: vv for kk, vv in v.items() if kk != "out"} for k, v in results.items()},
              open(os.path.join(BASE, "work", "ssh_status.json"), "w"), ensure_ascii=False, indent=1)
    ok = sum(1 for v in results.values() if v["ssh"] == "ok")
    print(f"DONE ok={ok} fail={len(results)-ok}")

if __name__ == "__main__":
    main()