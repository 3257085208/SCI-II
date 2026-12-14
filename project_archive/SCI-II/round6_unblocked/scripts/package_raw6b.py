import glob, os, zipfile
ROOT='/root/r6b'; DIST=os.path.join(ROOT,'dist_raw')
os.makedirs(DIST, exist_ok=True)
for f in glob.glob(os.path.join(DIST,'*.zip')): os.remove(f)
def pack(name, dirs, limit=20):
    part=1; cur=[]; sz=0
    def flush(cur, part):
        if not cur: return
        out=os.path.join(DIST,'%s_part%02d.zip'%(name,part))
        with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            for d in cur:
                for dp,_,fs in os.walk(d):
                    for f in fs:
                        p=os.path.join(dp,f); z.write(p, os.path.relpath(p,ROOT))
        print(out, round(os.path.getsize(out)/1e6,1),'MB')
    for d in dirs:
        s=sum(os.path.getsize(os.path.join(dp,f)) for dp,_,fs in os.walk(d) for f in fs)/1e6
        if cur and sz+s>limit:
            flush(cur,part); part+=1; cur=[]; sz=0
        cur.append(d); sz+=s
    flush(cur,part)
pack('raw_c4_lec069', sorted(glob.glob(os.path.join(ROOT,'data/raw/c4/*')))+sorted(glob.glob(os.path.join(ROOT,'data/raw/c4b/*'))))
