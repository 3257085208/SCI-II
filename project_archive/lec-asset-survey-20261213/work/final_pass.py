#!/usr/bin/env python3
"""Consistency pass: re-run the final collector on every endpoint that was reachable in wave 1/2."""
import json, os, re, subprocess
from concurrent.futures import ThreadPoolExecutor

BASE = "/Users/marknkx/Desktop/论文/lec-asset-survey-20261213"
COLLECTOR = os.path.join(BASE, "collector.sh")
RAW = os.path.join(BASE, "raw")
PASS_SHIM = os.path.expanduser("~/.cache/lec-survey-askpass.sh")
CRED_SHIM = os.path.expanduser("~/.cache/lec-askpass-cred.sh")

CREDS = {"51.77.128.159|2828": "lec-de1-root", "51.77.128.159|22": "lec-de1-root",
         "89.106.64.47|22": "lec-dex-root", "146.71.98.14|2828": "lec-us1-root",
         "2401:b60:1c:62::2|22": "lec-hk2-root", "2401:b60:e017:1a::2|2828": "lec-hk1-root"}
KEYS = {"1.15.33.191|2828": os.path.expanduser("~/.ssh/nie_zjmf_key"),
        "94.23.40.187|2828": os.path.expanduser("~/.ssh/sci2_key"),
        "117.55.225.227|22": os.path.expanduser("~/.ssh/sci2_key")}
BASE_OPTS = ["-o", "ConnectTimeout=12", "-o", "StrictHostKeyChecking=no",
             "-o", "UserKnownHostsFile=/dev/null", "-o", "LogLevel=ERROR"]

def run(ep, relay):
    env = dict(os.environ, DISPLAY=":0", SSH_ASKPASS_REQUIRE="force")
    opts = list(BASE_OPTS)
    if relay:
        opts += ["-o", "ProxyJump=nkx-relay"]
    if ep["key"] in CREDS:
        opts += ["-o", "PreferredAuthentications=password", "-o", "PubkeyAuthentication=no",
                 "-o", "NumberOfPasswordPrompts=1"]
        env.update(SSH_ASKPASS=CRED_SHIM, LEC_CRED=CREDS[ep["key"]])
    elif ep["key"] in KEYS:
        opts += ["-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes", "-i", KEYS[ep["key"]]]
        env["SSH_ASKPASS"] = "/usr/bin/false"
    else:
        opts += ["-o", "PreferredAuthentications=password", "-o", "PubkeyAuthentication=no",
                 "-o", "NumberOfPasswordPrompts=1"]
        env["SSH_ASKPASS"] = PASS_SHIM
    cmd = ["/usr/bin/ssh"] + opts + ["-p", str(ep["port"]), f'{ep["user"]}@{ep["address"]}', "sh -s"]
    try:
        with open(COLLECTOR, "rb") as f:
            pr = subprocess.run(cmd, stdin=f, capture_output=True, timeout=100, env=env)
    except subprocess.TimeoutExpired:
        return "timeout", ""
    out = pr.stdout.decode("utf-8", "replace")
    if pr.returncode == 0 and "done_collect|1" in out:
        return "ok", out
    err = pr.stderr.decode("utf-8", "replace").lower()
    for pat in ("permission denied", "kex_exchange_identification", "connection closed",
                "connection refused", "timed out", "no route to host"):
        if pat in err:
            return pat, ""
    return f"rc={pr.returncode}", ""

def main():
    eps = {e["key"]: e for e in json.load(open(os.path.join(BASE, "work", "probe.json")))}
    have = [f[:-4] for f in os.listdir(RAW) if f.endswith(".txt")]
    keys = []
    for k in have:
        for ek in eps:
            if re.sub(r"[^A-Za-z0-9_.-]", "_", ek) == k:
                keys.append(ek)
    print(f"targets={len(keys)}", flush=True)
    res = {}
    def work(ek):
        ep = eps[ek]
        st, out = run(ep, False)
        relay = 0
        if st != "ok":
            st2, out2 = run(ep, True)
            relay = 1
            if st2 == "ok":
                st, out = st2, out2
        if st == "ok":
            fn = re.sub(r"[^A-Za-z0-9_.-]", "_", ek)
            open(os.path.join(RAW, fn + ".txt"), "w").write(out)
        res[ek] = {"status": st, "relay": relay}
        return ek, st, relay
    with ThreadPoolExecutor(max_workers=10) as ex:
        for ek, st, rl in ex.map(work, keys):
            print(f"  {ek:38s} {st:16s} relay={rl}", flush=True)
    json.dump(res, open(os.path.join(BASE, "work", "final_pass.json"), "w"), ensure_ascii=False, indent=1)
    print("OK", sum(1 for v in res.values() if v["status"] == "ok"), "/", len(keys))

if __name__ == "__main__":
    main()