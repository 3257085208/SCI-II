import json,os,sys,time,mmap
path,mode,prefix=sys.argv[1:]
flags=os.O_CREAT|os.O_RDWR|os.O_TRUNC
if mode=="direct": flags|=getattr(os,"O_DIRECT",0)
fd=os.open(path,flags,0o600)
block=mmap.mmap(-1,1024*1024) if mode=="direct" else bytes(1024*1024)
for phase,offset in (("A",0),("B",16*1024*1024)):
    t=time.monotonic(); done=0
    while done<16*1024*1024:
        n=os.pwrite(fd,block,offset+done)
        if n<=0: raise OSError("short pwrite")
        done+=n
        if done%(4*1024*1024)==0: os.fdatasync(fd)
    os.fdatasync(fd)
    print(json.dumps({"phase":phase,"mode":mode,"pid":os.getpid(),"bytes":done,"elapsed_s":time.monotonic()-t}),flush=True)
    if phase=="A":
        open(prefix+".phaseA","w").write(str(os.getpid()))
        deadline=time.monotonic()+35
        while not os.path.exists(prefix+".go") and time.monotonic()<deadline: time.sleep(.02)
        if not os.path.exists(prefix+".go"): raise TimeoutError("migration gate")
os.close(fd)
