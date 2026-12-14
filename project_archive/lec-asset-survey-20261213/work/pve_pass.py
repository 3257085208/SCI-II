import json,os,subprocess
BASE="/Users/marknkx/Desktop/论文/lec-asset-survey-20261213"
rows=json.load(open(os.path.join(BASE,"inventory.json")))
targets=[r for r in rows if r["ssh"]=="ok" and r.get("signals",{}).get("pve")]
import concurrent.futures as cf
CREDS={"51.77.128.159|2828":"lec-de1-root","51.77.128.159|22":"lec-de1-root","89.106.64.47|22":"lec-dex-root","146.71.98.14|2828":"lec-us1-root","2401:b60:1c:62::2|22":"lec-hk2-root","2401:b60:e017:1a::2|2828":"lec-hk1-root"}
def run(r):
    env=dict(os.environ,DISPLAY=":0",SSH_ASKPASS_REQUIRE="force")
    o=["-o","ConnectTimeout=10","-o","StrictHostKeyChecking=no","-o","UserKnownHostsFile=/dev/null","-o","LogLevel=ERROR"]
    if r.get("relay"): o+=["-o","ProxyJump=nkx-relay"]
    if r["key"] in CREDS:
        o+=["-o","PreferredAuthentications=password","-o","PubkeyAuthentication=no","-o","NumberOfPasswordPrompts=1"]
        env.update(SSH_ASKPASS=os.path.expanduser("~/.cache/lec-askpass-cred.sh"),LEC_CRED=CREDS[r["key"]])
    else:
        o+=["-o","PreferredAuthentications=password","-o","PubkeyAuthentication=no","-o","NumberOfPasswordPrompts=1"]
        env["SSH_ASKPASS"]=os.path.expanduser("~/.cache/lec-survey-askpass.sh")
    p=subprocess.run(["/usr/bin/ssh"]+o+["-p",str(r["port"]),f'{r["user"]}@{r["address"]}',CMD],capture_output=True,timeout=45,env=env)
    return r["id"],p.stdout.decode("utf-8","replace")
CMD="echo VMS=$(ps -eo comm 2>/dev/null | grep -c '^kvm$'); echo TAPS=$(ip -o link show 2>/dev/null | grep -cE ': tap[0-9]+i[0-9]+'); echo LXCS=$(ls /etc/pve/lxc 2>/dev/null | wc -l); echo QEMUCFG=$(ls /etc/pve/qemu-server 2>/dev/null | wc -l); echo CPU=$(nproc); echo MEM=$(awk '/MemTotal/{print $2}' /proc/meminfo)"
out={}
with cf.ThreadPoolExecutor(max_workers=6) as ex:
    for rid,txt in ex.map(run,targets):
        out[rid]=txt.strip(); print(rid, txt.replace("\n"," ")[:160])
json.dump(out,open(os.path.join(BASE,"work","pve_inventory.json"),"w"),indent=1)