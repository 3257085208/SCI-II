#!/usr/bin/env python3
"""r7_redis.py -- one Redis trial: cgroup + redis(CPU0) + client(CPU1) + statmon."""
import argparse, json, os, signal, subprocess, threading, time

CGROOT='/sys/fs/cgroup/cqstudy8r'
def w(p,v): open(p,'w').write(str(v))
def rd(p):
    d={}
    try:
        for l in open(os.path.join(p,'cpu.stat')):
            k,v=l.split(); d[k]=int(v)
    except OSError: return None
    return d

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--case',required=True); ap.add_argument('--parent',required=True); ap.add_argument('--child',required=True)
    ap.add_argument('--client',required=True); ap.add_argument('--client-args',required=True)
    ap.add_argument('--warm',type=float,default=5); ap.add_argument('--duration',type=float,default=30)
    ap.add_argument('--port',type=int,default=6399); ap.add_argument('--out',required=True)
    ap.add_argument('--drain',type=float,default=2.0)
    args=ap.parse_args()
    os.makedirs(args.out,exist_ok=True)
    os.makedirs(CGROOT,exist_ok=True)
    try:
        if 'cpu' not in open(os.path.join(CGROOT,'cgroup.subtree_control')).read():
            w(os.path.join(CGROOT,'cgroup.subtree_control'),'+cpu')
    except OSError: pass
    base=os.path.join(CGROOT,'r%d'%int(time.time()*1000)); parent=os.path.join(base,'parent'); child=os.path.join(parent,'child')
    os.makedirs(child,exist_ok=True)
    w(os.path.join(base,'cgroup.subtree_control'),'+cpu'); w(os.path.join(parent,'cgroup.subtree_control'),'+cpu')
    w(os.path.join(parent,'cpu.max'),args.parent); w(os.path.join(child,'cpu.max'),args.child)
    import socket as _sock
    port = args.port
    for attempt in range(4):
        redis=subprocess.Popen(['taskset','-c','0','redis-server','--port',str(port),'--save','','--appendonly','no'],
                               stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        ready=False
        for _ in range(40):
            time.sleep(0.1)
            try:
                c=_sock.create_connection(('127.0.0.1',port),timeout=0.2); c.sendall(b'PING\r\n'); r=c.recv(16); c.close()
                if b'PONG' in r: ready=True; break
            except OSError:
                continue
        if ready: break
        try: redis.kill()
        except Exception: pass
        port += 1
    args.port = port
    w(os.path.join(child,'cgroup.procs'),redis.pid)
    p0=rd(parent); c0=rd(child)
    rows=[]; stop=threading.Event()
    def sampler():
        t0=time.monotonic()
        while not stop.is_set():
            ps=rd(parent); cs=rd(child); t=int((time.monotonic()-t0)*1e9)
            if ps and cs: rows.append('%d,%d,%d,%d,%d,%d,%d'%(t,ps['nr_periods'],ps['nr_throttled'],ps['throttled_usec'],cs['nr_periods'],cs['nr_throttled'],cs['throttled_usec']))
            time.sleep(0.001)
    th=threading.Thread(target=sampler,daemon=True); th.start()
    t0=time.monotonic()
    client=subprocess.run(['taskset','-c','1','python3',args.client]+args.client_args.split()+['--port',str(args.port),'--warm',str(args.warm),'--duration',str(args.duration),'--out',os.path.join(args.out,'requests.csv'),'--meta',os.path.join(args.out,'client_meta.json')],
                          capture_output=True,text=True)
    wall=time.monotonic()-t0
    stop.set(); th.join(timeout=2)
    p1=rd(parent); c1=rd(child)
    redis.send_signal(signal.SIGTERM); redis.wait(timeout=5)
    time.sleep(args.drain)
    open(os.path.join(args.out,'statmon.tsv'),'w').write('t_ns,p_periods,p_throttled,p_usec,c_periods,c_throttled,c_usec\n'+'\n'.join(rows)+'\n')
    meta={'case':args.case,'parent':args.parent,'child':args.child,'client':args.client,'client_args':args.client_args,
          'warm':args.warm,'duration':args.duration,'wall_s':wall,'parent_before':p0,'parent_after':p1,
          'child_before':c0,'child_after':c1,'client_stdout':client.stdout[-200:],'client_stderr':client.stderr[-300:]}
    json.dump(meta,open(os.path.join(args.out,'trial.json'),'w'),indent=1)
    for d in (child,parent,base):
        try: os.rmdir(d)
        except OSError: pass
    print(json.dumps({'case':args.case,'wall':round(wall,1)}))

if __name__=='__main__': main()