import json, os, subprocess, sys, time, pathlib, mmap
D=pathlib.Path(sys.argv[1]); CG=pathlib.Path(sys.argv[2]); A=CG/'A'; B=CG/'B'; OUT=D/'addendum_s01_s03_20261213'
trace=open(OUT/'s03-stat-trace.jsonl','w',buffering=1)
events=open(OUT/'s03-executions.jsonl','w',buffering=1)
def readstat(path):
    try:return path.read_text().strip().splitlines()
    except Exception as e:return ['ERROR '+str(e)]
def snap(label):
    item={'time_epoch':time.time(),'label':label,'parent':readstat(CG/'io.stat'),'A':readstat(A/'io.stat'),'B':readstat(B/'io.stat'),'root_8_0':[x for x in readstat(pathlib.Path('/sys/fs/cgroup/io.stat')) if x.startswith('8:0 ')]}
    trace.write(json.dumps(item,separators=(',',':'))+'\n')
    print('SNAP',label,'parent=',item['parent'],'A=',item['A'],'B=',item['B'])
    return item
def launch(cg,args,log):
    f=open(log,'wb')
    p=subprocess.Popen(['bash','-c','cg=$1; shift; echo $BASHPID > "$cg/cgroup.procs"; exec "$@"','s03-launch',str(cg),*map(str,args)],stdout=f,stderr=subprocess.STDOUT)
    return p,f
def finish(p,f,label,cmd,timeout=45):
    try:rc=p.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        p.kill(); rc=p.wait(); rc=124
    f.close()
    row={'label':label,'pid':p.pid,'rc':rc,'command':list(map(str,cmd))}
    events.write(json.dumps(row,separators=(',',':'))+'\n'); events.flush()
    print('RUN',json.dumps(row))
    return rc
def ddargs(path,mode,count=16,seek=0):
    conv='notrunc,fdatasync'
    args=['dd','if=/dev/zero',f'of={path}','bs=1M',f'count={count}',f'seek={seek}',f'conv={conv}','status=none']
    if mode=='direct': args.insert(1,'oflag=direct')
    return args
def run_one(cg,args,label,log=None):
    log=log or OUT/(label+'.log')
    snap(label+'_before'); t=time.monotonic(); p,f=launch(cg,args,log); rc=finish(p,f,label,args); elapsed=time.monotonic()-t; post=snap(label+'_after')
    events.write(json.dumps({'label':label+'_elapsed','elapsed_s':elapsed,'rc':rc},separators=(',',':'))+'\n'); events.flush()
    return rc,elapsed

def waitall(items,label):
    snap(label+'_before'); started=time.monotonic(); ps=[]
    for cg,args,tag in items: ps.append((launch(cg,args,OUT/(tag+'.log')),tag,args))
    for ((p,f),tag,args) in ps: finish(p,f,tag,args)
    elapsed=time.monotonic()-started; snap(label+'_after')
    events.write(json.dumps({'label':label+'_elapsed','elapsed_s':elapsed},separators=(',',':'))+'\n'); events.flush()

def creator(cg,path,label):
    cmd=['truncate','-s','33554432',str(path)]
    return run_one(cg,cmd,label)[0]

# Independent files: distinct inode/file per limiter, simultaneous buffered then direct.
for mode in ('buffered','direct'):
    fa=OUT/f'independent_{mode}_A.bin'; fb=OUT/f'independent_{mode}_B.bin'
    fa.unlink(missing_ok=True); fb.unlink(missing_ok=True)
    waitall([(A,ddargs(fa,mode),f'independent_{mode}_A'),(B,ddargs(fb,mode),f'independent_{mode}_B')],f'independent_{mode}')
    fa.unlink(missing_ok=True); fb.unlink(missing_ok=True)

# Crossed file creator vs writer, with the two IO limits and both IO modes.
for mode in ('buffered','direct'):
    for creator_cg,writer_cg,tag in ((A,B,'creator_A_writer_B'),(B,A,'creator_B_writer_A')):
        path=OUT/f'{tag}_{mode}.bin'; path.unlink(missing_ok=True)
        creator(creator_cg,path,tag+'_'+mode+'_create')
        run_one(writer_cg,ddargs(path,mode),tag+'_'+mode+'_write')
        path.unlink(missing_ok=True)

# One shared inode written concurrently at non-overlapping offsets by A and B.
for mode in ('buffered','direct'):
    path=OUT/f'shared_concurrent_{mode}.bin'; path.unlink(missing_ok=True)
    creator(A,path,'shared_concurrent_'+mode+'_create')
    waitall([(A,ddargs(path,mode,16,0),f'shared_concurrent_{mode}_A'),(B,ddargs(path,mode,16,16),f'shared_concurrent_{mode}_B')],f'shared_concurrent_{mode}')
    path.unlink(missing_ok=True)

# One process writes continuously to one A-created inode, then is migrated A -> B.
# Sample hierarchical parent and both child io.stat files throughout both phases.
worker=OUT/'s03_migration_writer.py'
worker.write_text('''import json,os,sys,time,mmap\npath,mode,prefix=sys.argv[1:]\nflags=os.O_CREAT|os.O_RDWR|os.O_TRUNC\nif mode=="direct": flags|=getattr(os,"O_DIRECT",0)\nfd=os.open(path,flags,0o600)\nblock=mmap.mmap(-1,1024*1024) if mode=="direct" else bytes(1024*1024)\nfor phase,offset in (("A",0),("B",16*1024*1024)):\n    t=time.monotonic(); done=0\n    while done<16*1024*1024:\n        n=os.pwrite(fd,block,offset+done)\n        if n<=0: raise OSError("short pwrite")\n        done+=n\n        if done%(4*1024*1024)==0: os.fdatasync(fd)\n    os.fdatasync(fd)\n    print(json.dumps({"phase":phase,"mode":mode,"pid":os.getpid(),"bytes":done,"elapsed_s":time.monotonic()-t}),flush=True)\n    if phase=="A":\n        open(prefix+".phaseA","w").write(str(os.getpid()))\n        deadline=time.monotonic()+35\n        while not os.path.exists(prefix+".go") and time.monotonic()<deadline: time.sleep(.02)\n        if not os.path.exists(prefix+".go"): raise TimeoutError("migration gate")\nos.close(fd)\n''')
for mode in ('buffered','direct'):
    path=OUT/f'migration_{mode}.bin'; prefix=str(OUT/f'migration_{mode}')
    path.unlink(missing_ok=True)
    for suffix in ('.phaseA','.go'): pathlib.Path(prefix+suffix).unlink(missing_ok=True)
    cmd=['python3',str(worker),str(path),mode,prefix]
    snap('migration_'+mode+'_before')
    f=open(OUT/f'migration_{mode}.log','wb')
    p=subprocess.Popen(['bash','-c','cg=$1; shift; echo $BASHPID > "$cg/cgroup.procs"; exec "$@"','s03-migration',str(A),*cmd],stdout=f,stderr=subprocess.STDOUT)
    phase=pathlib.Path(prefix+'.phaseA'); deadline=time.monotonic()+40; tick=0
    while not phase.exists() and p.poll() is None and time.monotonic()<deadline:
        snap(f'migration_{mode}_A_{tick}'); time.sleep(.5); tick+=1
    if not phase.exists():
        p.kill(); p.wait(); f.close(); print('MIGRATION_ABORT',mode,'phase A marker missing'); continue
    snap('migration_'+mode+'_phaseA_done')
    (B/'cgroup.procs').write_text(str(p.pid))
    pathlib.Path(prefix+'.go').touch()
    tick=0
    while p.poll() is None:
        snap(f'migration_{mode}_B_{tick}'); time.sleep(.5); tick+=1
        if tick>90: p.kill(); break
    rc=p.wait(); f.close(); snap('migration_'+mode+'_after')
    row={'label':'migration_'+mode,'pid':p.pid,'rc':rc,'phaseA_elapsed_line':(OUT/f'migration_{mode}.log').read_text(errors='replace').splitlines()[:1]}
    events.write(json.dumps(row,separators=(',',':'))+'\n'); events.flush(); print('MIGRATION',json.dumps(row))
    path.unlink(missing_ok=True)
    for suffix in ('.phaseA','.go'): pathlib.Path(prefix+suffix).unlink(missing_ok=True)
trace.close(); events.close()
