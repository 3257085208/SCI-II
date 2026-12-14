#!/usr/bin/env python3
import hashlib, json, multiprocessing as mp, os, socket, socketserver, sys, time

def calc(n):
    mod=1000003
    s=0
    for i in range(n): s=(s+(i*i)%mod)%mod
    return s

def handle_read(path):
    h=hashlib.sha256(); total=0; t=time.perf_counter()
    with open(path,'rb',buffering=0) as f:
        while True:
            b=f.read(1024*1024)
            if not b: break
            total+=len(b); h.update(b)
    print(json.dumps({'mode':'read','path':path,'bytes':total,'sha256':h.hexdigest(),'elapsed_s':time.perf_counter()-t}),flush=True)

def handle_pressure(n,hold):
    t=time.perf_counter(); buf=bytearray(n)
    for i in range(0,n,4096): buf[i]=1
    print(json.dumps({'mode':'pressure','bytes':n,'touched_s':time.perf_counter()-t,'hold_s':hold}),flush=True)
    time.sleep(hold)
    print('PRESSURE_RELEASED',flush=True)

def parworker(n): return calc(n)
def handle_parallel(n,workers):
    t=time.perf_counter()
    with mp.Pool(workers) as p: sums=p.map(parworker,[n]*workers)
    print(json.dumps({'mode':'parallel_fixed','workers':workers,'iterations_each':n,'checksum_sum':sum(sums),'elapsed_s':time.perf_counter()-t}),flush=True)

def handle_make(path,n):
    t=time.perf_counter(); fd=os.open(path,os.O_CREAT|os.O_TRUNC|os.O_WRONLY,0o600)
    try:
        for _ in range(n//(1024*1024)): os.write(fd,os.urandom(1024*1024))
        os.fsync(fd)
        if hasattr(os,'posix_fadvise'): os.posix_fadvise(fd,0,0,os.POSIX_FADV_DONTNEED)
    finally: os.close(fd)
    print(json.dumps({'mode':'make','path':path,'bytes':os.path.getsize(path),'elapsed_s':time.perf_counter()-t}),flush=True)

def handle_io(path,n,offset,gate,truncate):
    flags=os.O_CREAT|os.O_WRONLY
    if truncate: flags|=os.O_TRUNC
    fd=os.open(path,flags,0o600); block=bytes(1024*1024)
    start_wait=time.monotonic()
    while not os.path.exists(gate):
        if time.monotonic()-start_wait>15: raise TimeoutError('I/O gate timeout')
        time.sleep(.005)
    t=time.perf_counter(); done=0
    while done<n:
        chunk=block[:min(len(block),n-done)]
        written=os.pwrite(fd,chunk,offset+done)
        if written<=0: raise OSError('short write')
        done+=written
    os.fdatasync(fd); elapsed=time.perf_counter()-t; os.close(fd)
    print(json.dumps({'mode':'io_write','path':path,'bytes':done,'offset':offset,'elapsed_s':elapsed}),flush=True)

class Handler(socketserver.BaseRequestHandler):
    def handle(self):
        with self.server.counter_lock:
            self.server.counter += 1
            cid=self.server.counter
        self.request.settimeout(1)
        began=time.monotonic(); next_report=began+1; window=0; total=0; seq=0
        while True:
            try: data=self.request.recv(65536)
            except socket.timeout: data=None
            except OSError: break
            if data==b'': break
            if data:
                window+=len(data); total+=len(data)
            now=time.monotonic()
            if now>=next_report:
                print(json.dumps({'conn':cid,'elapsed_s':round(now-began,3),'bytes_1s':window}),flush=True)
                window=0; seq+=1; next_report=began+seq+1
        if window: print(json.dumps({'conn':cid,'elapsed_s':round(time.monotonic()-began,3),'bytes_last':window}),flush=True)
        print(json.dumps({'conn':cid,'closed':True,'bytes_total':total}),flush=True)

class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address=True; daemon_threads=True
    def __init__(self,*a,**kw):
        self.counter=0; self.counter_lock=__import__('threading').Lock()
        super().__init__(*a,**kw)

def handle_server(host,port):
    with Server((host,port),Handler) as s:
        print('READY',flush=True); s.serve_forever(poll_interval=.1)

def handle_tcp_client(host,port,duration,tag):
    s=socket.socket(socket.AF_INET,socket.SOCK_STREAM); s.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1); s.settimeout(.2)
    s.connect((host,port)); payload=b'x'*65536; start=time.monotonic(); next_report=start+1; window=0; seq=0
    while True:
        now=time.monotonic()
        if now-start>=duration: break
        try:
            n=s.send(payload)
            if n: window+=n
        except socket.timeout: pass
        except BlockingIOError: pass
        if now>=next_report:
            print(json.dumps({'tag':tag,'elapsed_s':round(now-start,3),'bytes_sent_1s':window}),flush=True)
            window=0; seq+=1; next_report=start+seq+1
    if window: print(json.dumps({'tag':tag,'elapsed_s':round(time.monotonic()-start,3),'bytes_sent_last':window}),flush=True)
    s.shutdown(socket.SHUT_WR); s.close()

if __name__=='__main__':
    m=sys.argv[1]
    if m=='read': handle_read(sys.argv[2])
    elif m=='pressure': handle_pressure(int(sys.argv[2]),float(sys.argv[3]))
    elif m=='parallel': handle_parallel(int(sys.argv[2]),int(sys.argv[3]))
    elif m=='make': handle_make(sys.argv[2],int(sys.argv[3]))
    elif m=='io': handle_io(sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),sys.argv[5],sys.argv[6]=='truncate')
    elif m=='server': handle_server(sys.argv[2],int(sys.argv[3]))
    elif m=='client': handle_tcp_client(sys.argv[2],int(sys.argv[3]),float(sys.argv[4]),sys.argv[5])
    else: raise SystemExit('unknown mode')
