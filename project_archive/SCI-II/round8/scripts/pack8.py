#!/usr/bin/env python3
"""pack8.py -- build raw part zips (<=25MB) from a raw dir."""
import glob, os, sys, zipfile
ROOT, DIST, NAME = sys.argv[1], sys.argv[2], sys.argv[3]
dirs = sys.argv[4:]
LIMIT = float(os.environ.get('PACK_LIMIT_MB','20'))
os.makedirs(DIST, exist_ok=True)
for f in glob.glob(os.path.join(DIST, NAME+'*.zip')): os.remove(f)
def is_trial(d): return os.path.exists(os.path.join(d,'trial.json'))
def expand(d):
    if is_trial(d): return [d]
    out=[]
    for e in sorted(glob.glob(os.path.join(d,'*'))):
        if os.path.isdir(e): out.extend(expand(e))
    return out or [d]
units=[]
for a in dirs: units.extend(expand(a))
def size(d): return sum(os.path.getsize(os.path.join(dp,f)) for dp,_,fs in os.walk(d) for f in fs)/1e6
def flush(cur, part):
    out=os.path.join(DIST,'%s_part%02d.zip'%(NAME,part))
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for d in cur:
            for dp,_,fs in os.walk(d):
                for f in fs:
                    p=os.path.join(dp,f); z.write(p, os.path.relpath(p,ROOT))
    print(out, round(os.path.getsize(out)/1e6,1),'MB', flush=True)
part=1; cur=[]; sz=0
for d in units:
    s=size(d)
    if cur and sz+s>LIMIT: flush(cur,part); part+=1; cur=[]; sz=0
    cur.append(d); sz+=s
flush(cur,part)
