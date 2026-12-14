#!/usr/bin/env python3
"""Third pass: capture listening-port owners (ss -ltnp) for every reachable host."""
import json, os, re, subprocess
from concurrent.futures import ThreadPoolExecutor

BASE = "/Users/marknkx/Desktop/论文/lec-asset-survey-20261213"
OUT = os.path.join(BASE, "work", "ports")
PASS_SHIM = os.path.expanduser("~/.cache/lec-survey-askpass.sh")
CRED_SHIM = os.path.expanduser("~/.cache/lec-askpass-cred.sh")
CREDS = {"51.77.128.159|2828": "lec-de1-root", "51.77.128.159|22": "lec-de1-root",
         "89.106.64.47|22": "lec-dex-root", "146.71.98.14|2828": "lec-us1-root",
         "2401:b60:1c:62::2|22": "lec-hk2-root", "2401:b60:e017:1a::2|2828": "lec-hk1-root"}
KEYS = {"1.15.33.191|2828": os.path.expanduser("~/.ssh/nie_zjmf_key"),
        "94.23.40.187|2828": os.path.expanduser("~/.ssh/sci2_key"),
        "117.55.225.227|22": os.path.expanduser("~/.ssh/sci2_key")}
CMD = ("ss -Hltnp 2>/dev/null | sed 's/  */ /g' | awk '{print $4\" | \"substr($0, index($0,$6))}' ; "
       "echo @SVC; systemctl list-units --type=service --state=running --no-legend --no-pager 2>/dev/null | awk '{print $1}' | tr '\\n' ',' ; "
       "echo; echo @CONN; ss -Htn state established 2>/dev/null | awk '{print $5}' | sed 's/:[0-9]*$//' | sort | uniq -c | sort -rn | head -8")

def run(ep):
    env = dict(os.environ, DISPLAY=":0", SSH_ASKPASS_REQUIRE="force")
    opts = ["-o", "ConnectTimeout=12", "-o", "StrictHostKeyChecking=no",
            "-o", "UserKnownHostsFile=/dev/null", "-o", "LogLevel=ERROR"]
    if ep.get("relay"):
        opts += ["-o", "ProxyJump=nkx-relay"]
    if ep["key"] in CREDS:
        opts += ["-o", "PreferredAuthentications=password", "-o", "PubkeyAuthentication=no", "-o", "NumberOfPasswordPrompts=1"]
        env.update(SSH_ASKPASS=CRED_SHIM, LEC_CRED=CREDS[ep["key"]])
    elif ep["key"] in KEYS:
        opts += ["-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes", "-i", KEYS[ep["key"]]]
        env["SSH_ASKPASS"] = "/usr/bin/false"
    else:
        opts += ["-o", "PreferredAuthentications=password", "-o", "PubkeyAuthentication=no", "-o", "NumberOfPasswordPrompts=1"]
        env["SSH_ASKPASS"] = PASS_SHIM
    return subprocess.run(["/usr/bin/ssh"] + opts + ["-p", str(ep["port"]), f'{ep["user"]}@{ep["address"]}', CMD],
                          capture_output=True, timeout=60, env=env)

def main():
    os.makedirs(OUT, exist_ok=True)
    rows = json.load(open(os.path.join(BASE, "inventory.json")))
    eps = [r for r in rows if r["ssh"] == "ok"]
    def work(r):
        try:
            pr = run(r)
            txt = pr.stdout.decode("utf-8", "replace")
            if pr.returncode == 0 and "@CONN" in txt:
                open(os.path.join(OUT, r["id"] + ".txt"), "w").write(txt)
                return r["id"], "ok"
            return r["id"], f"rc={pr.returncode}"
        except Exception as ex:
            return r["id"], f"err:{type(ex).__name__}"
    with ThreadPoolExecutor(max_workers=10) as ex:
        for rid, st in ex.map(work, eps):
            print(f"  {rid} {st}", flush=True)
    print("ports captured:", len(os.listdir(OUT)), "/", len(eps))

if __name__ == "__main__":
    main()