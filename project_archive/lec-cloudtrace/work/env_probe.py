import json, os, subprocess, sys
BASE="/Users/marknkx/Desktop/论文/lec-cloudtrace"
NODES = {
 "LEC-005": ("107.150.7.198", 2828, False), "LEC-018": ("147.224.255.117", 2828, False),
 "LEC-021": ("161.153.61.101", 2828, False), "LEC-038": ("216.45.50.89", 2828, False),
 "LEC-039": ("217.156.67.170", 2828, False), "LEC-045": ("2607:5300:60:614a::1000", 22, True),
 "LEC-056": ("45.82.120.52", 2828, False), "LEC-058": ("47.119.150.73", 22, False),
 "LEC-065": ("8.218.123.217", 22, False), "LEC-069": ("82.157.113.92", 22, False),
 "LEC-070": ("84.8.250.80", 2828, False), "LEC-073": ("92.4.222.247", 2828, False),
}
ASK=os.path.expanduser("~/.cache/lec-survey-askpass.sh")
def run(nid):
    host,port,relay=NODES[nid]
    env=dict(os.environ, SSH_ASKPASS=ASK, SSH_ASKPASS_REQUIRE="force", DISPLAY=":0")
    o=["-o","ConnectTimeout=12","-o","StrictHostKeyChecking=no","-o","UserKnownHostsFile=/dev/null","-o","LogLevel=ERROR"]
    if relay: o+=["-o","ProxyJump=nkx-relay"]
    o+=["-o","PreferredAuthentications=password","-o","PubkeyAuthentication=no","-o","NumberOfPasswordPrompts=1"]
    cmd=["/usr/bin/ssh"]+o+["-p",str(port),f"root@{host}","sh -s"]
    with open(os.path.join(BASE,"work","probe_env.sh"),"rb") as f:
        p=subprocess.run(cmd,stdin=f,capture_output=True,timeout=60,env=env)
    return nid, p.returncode, p.stdout.decode("utf-8","replace"), p.stderr.decode("utf-8","replace")[-200:]
import concurrent.futures as cf
out={}
with cf.ThreadPoolExecutor(max_workers=8) as ex:
    for nid,rc,so,se in ex.map(run,NODES):
        out[nid]={"rc":rc,"env":so,"err":se}
        print("="*20,nid,"rc",rc)
        print(so.strip()[:900])
        if se.strip(): print("ERR:",se.strip())
json.dump(out,open(os.path.join(BASE,"work","env_probe.json"),"w"),indent=1)