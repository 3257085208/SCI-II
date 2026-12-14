#!/bin/bash
set -Eeuo pipefail
D=/root/exp/ri_20261213
OUT=$D/addendum_s01_s03_20261213
mkdir -p "$OUT"
exec > >(tee "$OUT/run.log") 2>&1
printf 'START %s\n' "$(date -Is)"
echo 'S01: isolated netns TCP, capped reclaim cgroup; S03: isolated IO cgroups only.'

CG=/sys/fs/cgroup/ri_lab_s01_$$
NSC=rilc$$
NSS=rils$$
IFC=rlc$$
IFS=rls$$
SERVER_PID= PRESSURE_PID= CLIENT_PID= SAMPLER_PID=
cleanup_s01(){
  for p in "$PRESSURE_PID" "$CLIENT_PID" "$SERVER_PID" "$SAMPLER_PID"; do [ -n "$p" ] && kill "$p" 2>/dev/null || true; done
  for p in "$PRESSURE_PID" "$CLIENT_PID" "$SERVER_PID" "$SAMPLER_PID"; do [ -n "$p" ] && wait "$p" 2>/dev/null || true; done
  ip netns del "$NSC" 2>/dev/null || true
  ip netns del "$NSS" 2>/dev/null || true
  [ -d "$CG/pressure" ] && rmdir "$CG/pressure" 2>/dev/null || true
  [ -d "$CG/client" ] && rmdir "$CG/client" 2>/dev/null || true
  [ -d "$CG/server" ] && rmdir "$CG/server" 2>/dev/null || true
  [ -d "$CG" ] && rmdir "$CG" 2>/dev/null || true
  rm -f "$D/s01-reclaim-pressure.bin"
}
trap cleanup_s01 EXIT
mkdir "$CG"
echo +cpu +io +memory +pids > "$CG/cgroup.subtree_control"
echo 1073741824 > "$CG/memory.max"
echo 0 > "$CG/memory.swap.max"
mkcg(){
  local c=$CG/$1 mem=$2 high=$3 quota=$4
  mkdir "$c"
  echo "$mem" > "$c/memory.max"
  echo "$high" > "$c/memory.high"
  echo 0 > "$c/memory.swap.max"
  echo "$quota 100000" > "$c/cpu.max"
  echo 48 > "$c/pids.max"
  echo '8:0 rbps=max wbps=33554432 riops=max wiops=max' > "$c/io.max"
  printf '%s' "$c"
}
srv=$(mkcg server 268435456 201326592 100000)
cli=$(mkcg client 268435456 201326592 100000)
prs=$(mkcg pressure 805306368 134217728 100000)
echo "S01 limits: parent memory.max=$(cat "$CG/memory.max"); pressure memory.max=$(cat "$prs/memory.max") memory.high=$(cat "$prs/memory.high") swap.max=$(cat "$prs/memory.swap.max") io.max=$(cat "$prs/io.max")"
echo "S01 BEFORE events=$(tr '\n' ';' < "$prs/memory.events") pgscan=$(awk '$1=="pgscan"{print $2}' "$prs/memory.stat") pgsteal=$(awk '$1=="pgsteal"{print $2}' "$prs/memory.stat") psi=$(tr '\n' ';' < "$prs/memory.pressure")"
ip netns add "$NSC"
ip netns add "$NSS"
ip link add "$IFC" type veth peer name "$IFS"
ip link set "$IFC" netns "$NSC"
ip link set "$IFS" netns "$NSS"
ip -n "$NSC" addr add 10.231.13.1/30 dev "$IFC"
ip -n "$NSS" addr add 10.231.13.2/30 dev "$IFS"
ip -n "$NSC" link set lo up
ip -n "$NSS" link set lo up
ip -n "$NSC" link set "$IFC" up
ip -n "$NSS" link set "$IFS" up
run_bg(){
  local c=$1 log=$2; shift 2
  timeout --signal=TERM --kill-after=3s 55 bash -c 'cg=$1; shift; echo $BASHPID > "$cg/cgroup.procs"; exec "$@"' _ "$c" "$@" > "$log" 2>&1 &
  LAST_PID=$!
}
port=29683
run_bg "$srv" "$OUT/s01-server.log" ip netns exec "$NSS" python3 "$D/worker.py" server 10.231.13.2 "$port"
SERVER_PID=$LAST_PID
for i in $(seq 1 50); do grep -q READY "$OUT/s01-server.log" 2>/dev/null && break; sleep .1; done
grep -q READY "$OUT/s01-server.log"
client_start=$(date +%s.%N)
run_bg "$cli" "$OUT/s01-client-send.jsonl" ip netns exec "$NSC" python3 "$D/worker.py" client 10.231.13.2 "$port" 32 S01-reclaim
CLIENT_PID=$LAST_PID
sleep 4
pressure_start=$(date +%s.%N)
run_bg "$prs" "$OUT/s01-pressure.log" dd if=/dev/zero of="$D/s01-reclaim-pressure.bin" bs=1M count=384 conv=fdatasync status=none
PRESSURE_PID=$LAST_PID
(
  while kill -0 "$PRESSURE_PID" 2>/dev/null; do
    printf '%s current=%s high=%s pgscan=%s pgsteal=%s psi_some_total=%s\n' \
      "$(date +%s.%N)" "$(cat "$prs/memory.current")" \
      "$(awk '$1=="high"{print $2}' "$prs/memory.events")" \
      "$(awk '$1=="pgscan"{print $2}' "$prs/memory.stat")" \
      "$(awk '$1=="pgsteal"{print $2}' "$prs/memory.stat")" \
      "$(sed -n 's/^some .*total=//p' "$prs/memory.pressure")"
    sleep .5
  done
) > "$OUT/s01-memory-sampler.log" 2>&1 &
SAMPLER_PID=$!
set +e
wait "$PRESSURE_PID"
pressure_rc=$?
set -e
PRESSURE_PID=
wait "$SAMPLER_PID" || true
SAMPLER_PID=
pressure_end=$(date +%s.%N)
echo "S01 PRESSURE_RC=$pressure_rc start_epoch=$pressure_start end_epoch=$pressure_end elapsed_s=$(python3 -c 'import sys;print(float(sys.argv[2])-float(sys.argv[1]))' "$pressure_start" "$pressure_end")"
echo "S01 AFTER events=$(tr '\n' ';' < "$prs/memory.events") pgscan=$(awk '$1=="pgscan"{print $2}' "$prs/memory.stat") pgsteal=$(awk '$1=="pgsteal"{print $2}' "$prs/memory.stat") psi=$(tr '\n' ';' < "$prs/memory.pressure")"
set +e
wait "$CLIENT_PID"
client_rc=$?
set -e
CLIENT_PID=
echo "S01 CLIENT_RC=$client_rc"
python3 - "$OUT/s01-server.log" "$client_start" "$pressure_start" "$pressure_end" <<'PY'
import json,statistics,sys
path,ct,pt,et=sys.argv[1:]
ct,pt,et=map(float,(ct,pt,et)); p0=pt-ct; p1=et-ct
rows=[]
for line in open(path):
    try:r=json.loads(line)
    except Exception:continue
    if 'bytes_1s' in r: rows.append((r['elapsed_s'],r['bytes_1s']))
print(f'S01 receiver samples (server elapsed seconds): {rows}')
for label,a,b in [('baseline',0,max(0,p0-0.2)),('pressure',p0,p1),('released',p1+1,p1+10)]:
    v=[n for t,n in rows if a<=t<b]
    print(f'S01 receiver {label}: window_s={a:.2f}..{b:.2f} n={len(v)} mean_MiB_s={(statistics.mean(v)/1048576 if v else 0):.3f} samples_B={v}')
PY
kill "$SERVER_PID" 2>/dev/null || true
wait "$SERVER_PID" 2>/dev/null || true
SERVER_PID=
echo S01_DONE
trap - EXIT
cleanup_s01

# S03: two independently limited leaf cgroups; only scratch files in OUT.
CG3=/sys/fs/cgroup/ri_lab_s03_$$
mkdir "$CG3"
echo +io +memory +pids > "$CG3/cgroup.subtree_control"
echo 1073741824 > "$CG3/memory.max"
echo 0 > "$CG3/memory.swap.max"
mkcg3(){
  local c=$CG3/$1 limit=$2
  mkdir "$c"
  echo 536870912 > "$c/memory.max"
  echo 402653184 > "$c/memory.high"
  echo 0 > "$c/memory.swap.max"
  echo 100000 > "$c/pids.max"
  echo "8:0 rbps=max wbps=$limit riops=max wiops=max" > "$c/io.max"
  printf '%s' "$c"
}
A=$(mkcg3 A 4194304)
B=$(mkcg3 B 8388608)
echo "S03 cgroups: A io.max=$(cat "$A/io.max"); B io.max=$(cat "$B/io.max"); device=$(findmnt -no MAJ:MIN / | head -1)"
echo "S03 hierarchy: experiment_parent=$(tr '\n' ';' < "$CG3/io.stat") child_A=$(tr '\n' ';' < "$A/io.stat") child_B=$(tr '\n' ';' < "$B/io.stat") root_device=$(awk '\$1=="8:0"{print}' /sys/fs/cgroup/io.stat)"
cat > "$OUT/s03_runner.py" <<'PY'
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
PY
python3 "$OUT/s03_runner.py" "$D" "$CG3"
echo "S03 FINAL experiment_parent=$(tr '\n' ';' < "$CG3/io.stat") child_A=$(tr '\n' ';' < "$A/io.stat") child_B=$(tr '\n' ';' < "$B/io.stat") root_device=$(awk '\$1=="8:0"{print}' /sys/fs/cgroup/io.stat)"
rm -f "$OUT"/*.bin
rmdir "$A" "$B" "$CG3"
echo S03_DONE
printf 'END %s\n' "$(date -Is)"
