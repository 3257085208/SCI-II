import json,os,subprocess
BASE="/Users/marknkx/Desktop/论文/lec-cloudtrace"
ASK=os.path.expanduser("~/.cache/lec-survey-askpass.sh")
NODES={"LEC-070":("84.8.250.80",2828,False),"LEC-073":("92.4.222.247",2828,False),"LEC-065":("8.218.123.217",22,False),"LEC-058":("47.119.150.73",22,False)}
def run(nid):
    host,port,relay=NODES[nid]
    env=dict(os.environ,SSH_ASKPASS=ASK,SSH_ASKPASS_REQUIRE="force",DISPLAY=":0")
    o=["-o","ConnectTimeout=12","-o","StrictHostKeyChecking=no","-o","UserKnownHostsFile=/dev/null","-o","LogLevel=ERROR",
       "-o","PreferredAuthentications=password","-o","PubkeyAuthentication=no","-o","NumberOfPasswordPrompts=1"]
    with open(os.path.join(BASE,"work","probe2.sh"),"rb") as f:
        p=subprocess.run(["/usr/bin/ssh"]+o+["-p",str(port),f"root@{host}","sh -s"],stdin=f,capture_output=True,timeout=60,env=env)
    return nid,p.stdout.decode()
for nid,so in map(run,NODES):
    print("="*18,nid); print(so)