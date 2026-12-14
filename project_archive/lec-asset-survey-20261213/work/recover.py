#!/usr/bin/env python3
"""Recovery wave: second (and final) attempt for endpoints that failed wave 1."""
import json, os, re, subprocess, time
from concurrent.futures import ThreadPoolExecutor

BASE = "/Users/marknkx/Desktop/论文/lec-asset-survey-20261213"
COLLECTOR = os.path.join(BASE, "collector.sh")
RAW = os.path.join(BASE, "raw")
PASS_SHIM = os.path.expanduser("~/.cache/lec-survey-askpass.sh")
CRED_SHIM = os.path.expanduser("~/.cache/lec-askpass-cred.sh")

CREDS = {
 "51.77.128.159|2828": "lec-de1-root",
 "51.77.128.159|22": "lec-de1-root",
 "89.106.64.47|22": "lec-dex-root",
 "146.71.98.14|2828": "lec-us1-root",
 "2401:b60:1c:62::2|22": "lec-hk2-root",
 "2401:b60:e017:1a::2|2828": "lec-hk1-root",
}
KEYS = {
 "1.15.33.191|2828": os.path.expanduser("~/.ssh/nie_zjmf_key"),
 "94.23.40.187|2828": os.path.expanduser("~/.ssh/sci2_key"),
 "117.55.225.227|22": os.path.expanduser("~/.ssh/sci2_key"),
}
BASE_OPTS = ["-o", "ConnectTimeout=12", "-o", "StrictHostKeyChecking=no",
             "-o", "UserKnownHostsFile=/dev/null", "-o", "LogLevel=ERROR",
             "-o", "ServerAliveInterval=8", "-o", "ServerAliveCountMax=2"]

def run(ep, mode):
    host = ep["address"]
    env = dict(os.environ, DISPLAY=":0", SSH_ASKPASS_REQUIRE="force")
    opts = list(BASE_OPTS)
    if ep.get("use_relay"):
        opts += ["-o", "ProxyJump=nkx-relay"]
    if mode == "key":
        opts += ["-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes",
                 "-o", "PreferredAuthentications=publickey", "-i", KEYS[ep["key"]]]
        env["SSH_ASKPASS"] = "/usr/bin/false"
    elif mode == "cred":
        opts += ["-o", "PreferredAuthentications=password", "-o", "PubkeyAuthentication=no",
                 "-o", "NumberOfPasswordPrompts=1"]
        env["SSH_ASKPASS"] = CRED_SHIM
        env["LEC_CRED"] = CREDS[ep["key"]]
    else:
        opts += ["-o", "PreferredAuthentications=password", "-o", "PubkeyAuthentication=no",
                 "-o", "NumberOfPasswordPrompts=1"]
        env["SSH_ASKPASS"] = PASS_SHIM
    cmd = ["/usr/bin/ssh"] + opts + ["-p", str(ep["port"]), f'{ep["user"]}@{host}', "sh -s"]
    try:
        with open(COLLECTOR, "rb") as f:
            pr = subprocess.run(cmd, stdin=f, capture_output=True, timeout=100, env=env)
    except subprocess.TimeoutExpired:
        return {"ssh": "timeout"}
    out = pr.stdout.decode("utf-8", "replace")
    err = pr.stderr.decode("utf-8", "replace").strip()
    if pr.returncode == 0 and "done_collect|1" in out:
        return {"ssh": "ok", "out": out}
    low = err.lower()
    for pat, name in [("permission denied", "auth_failed"), ("too many authentication", "auth_rate_limited"),
                      ("kex_exchange_identification", "banner_closed"), ("connection closed", "banner_closed"),
                      ("connection refused", "conn_refused"), ("timed out", "timeout"),
                      ("no route to host", "no_route"), ("network is unreachable", "no_route"),
                      ("administratively prohibited", "jump_blocked")]:
        if pat in low:
            return {"ssh": name, "stderr": err[-200:]}
    return {"ssh": "error", "stderr": (err[-200:] or f"rc={pr.returncode}")}

def plan(ep):
    """One recovery attempt; relay only when a direct attempt already failed at transport level."""
    if ep["key"] in CREDS:
        mode = "cred"
    elif ep["key"] in KEYS:
        mode = "key"
    else:
        mode = "pass"
    want_relay = ep.get("tcp") == "open" or ep.get("prior", "").startswith(("banner", "timeout", "conn"))
    ep["use_relay"] = bool(want_relay and ep["key"] not in KEYS)
    return mode

def main():
    eps = json.load(open(os.path.join(BASE, "work", "probe.json")))
    st = json.load(open(os.path.join(BASE, "work", "ssh_status.json")))
    todo = []
    for ep in eps:
        s = st.get(ep["key"], {})
        if s.get("ssh") == "ok":
            continue
        ep["prior"] = s.get("ssh", "")
        todo.append(ep)
    print(f"retry={len(todo)}", flush=True)
    results = {}
    def work(ep):
        mode = plan(ep)
        r = run(ep, mode)
        if r["ssh"] != "ok" and mode != "pass" and ep["use_relay"] is False:
            ep["use_relay"] = True
            r2 = run(ep, mode)
            if r2["ssh"] == "ok":
                r = r2
            else:
                r = r2 if r2["ssh"] != "banner_closed" else r
        results[ep["key"]] = r
        if r["ssh"] == "ok":
            fn = re.sub(r"[^A-Za-z0-9_.-]", "_", ep["key"])
            open(os.path.join(RAW, fn + ".txt"), "w").write(r["out"])
        return ep["key"], r["ssh"], mode, ep["use_relay"]
    with ThreadPoolExecutor(max_workers=6) as ex:
        for k, s, m, rl in ex.map(work, todo):
            print(f"  {k:38s} {s:14s} mode={m} relay={int(rl)}", flush=True)
    out = {k: {"ssh": v["ssh"], "stderr": v.get("stderr", "")} for k, v in results.items()}
    json.dump(out, open(os.path.join(BASE, "work", "ssh_recover.json"), "w"), ensure_ascii=False, indent=1)
    print("RECOVERED", sum(1 for v in results.values() if v["ssh"] == "ok"), "/", len(todo))

if __name__ == "__main__":
    main()