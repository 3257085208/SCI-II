"""python reconstruct.py ROOT where ROOT contains raw and results from round16."""
import ctypes as ct,hashlib,gzip,json,sys,os
from pathlib import Path
import numpy as np
import pandas as pd

lib=ct.CDLL(str(Path('decode.so').resolve()))
lib.decode.argtypes=[ct.c_char_p,ct.c_size_t,ct.c_void_p,ct.c_void_p,ct.c_int,ct.c_int64]
lib.decode.restype=ct.c_int
W=400000
def features(s,d,n):
    if not len(s) and not len(d):return np.zeros(n),np.zeros(n),np.zeros(n,dtype=int)
    # Outstanding requests are half-open intervals. Group simultaneous events.
    times=np.r_[s,d]
    order=np.argsort(times,kind='stable')
    t=times[order]
    count=np.cumsum(np.where(order<len(s),1,-1))
    assert count.min()>=0 and count[-1]==0
    ends=W*np.arange(1,n+1)
    i=t.searchsorted(ends,side='left')-1
    # state just before the boundary, excluding events at the boundary
    valid=i>=0
    def integral(y):
        area=np.r_[0,np.cumsum(np.diff(t)*y[:-1])]
        z=np.where(valid,area[i]+(ends-t[i])*y[i],0)
        return np.diff(np.r_[0,z])/W
    return integral(count>0),integral(count),np.where(valid,count[i],0)

def load(root,row,counts):
    raw=root/'raw'/row.node/row.track/'volumes'
    items=sorted(raw.glob(Path(row.raw_file).name+'.part*'))
    blob=b''.join(f.read_bytes() for f in items)
    assert hashlib.sha256(blob).hexdigest()==row.raw_sha256
    magic,hdr,payload=gzip.decompress(blob).split(b'\n',2)
    assert magic==b'R16RAW1' and len(json.loads(hdr)['stages'])==len(counts)
    result=np.empty((int(counts.sum()),3),dtype='int64')
    assert lib.decode(payload,len(payload),result.ctypes.data,counts.ctypes.data,len(counts),len(result))==0
    return result

def main(root):
    manifest=pd.read_csv(root/'raw/RAWVOLUMES.csv')
    parts=0
    for row in manifest.itertuples():
        h=hashlib.sha256()
        for name,digest in zip(row.parts.split(';'),row.part_sha256.split(';'),strict=True):
            v=(root/'raw'/row.node/row.track/'volumes'/Path(name).name).read_bytes()
            assert hashlib.sha256(v).hexdigest()==digest
            h.update(v);parts+=1
        assert h.hexdigest()==row.original_sha256
    print('verified',parts,'parts',len(manifest),'streams',flush=True)
    frames=[];stats=[]
    for host in ['LEC-069','LEC-058']:
        for track in ['transition','control200','overhead']:
            p=root/'results'/host/'tracks'/track
            runs,stages,windows=[pd.read_csv(p/(x+'.csv')) for x in ('runs','stages','windows')]
            for r in runs.itertuples():
                def group(d):return d[(d.arm==r.arm)&(d.block==r.block)]
                z=group(stages).sort_values('stage')
                w=group(windows).sort_values('win_global').copy()
                assert np.array_equal(w.win_start_ns,np.arange(len(w))*W*1000)
                sizes=np.ascontiguousarray(z.n,dtype='int64')
                a,s,d=load(root,r,sizes).T
                assert len(a)==r.raw_records and (a<=s).all() and (s<=d).all()
                idx=0
                for st in z.itertuples():
                    sel=slice(idx,idx+st.n);idx+=st.n
                    assert a[sel].min()>=st.stage_start_rel_ns//1000 and a[sel].max()<st.stage_end_rel_ns//1000
                    q=np.quantile((d[sel]-a[sel]),.99)/1000
                    stats.append([host,track,r.block,r.arm,st.stage,st.n,q,st.lat_p99,abs(q-st.lat_p99)])
                slots=np.bincount(s//20000,minlength=len(w)*20)[:len(w)*20].reshape(-1,20)
                offered=slots.sum(1)
                done=np.bincount(d//W,minlength=len(w))[:len(w)]
                assert np.array_equal(offered,w.n_offered) and np.array_equal(done,w.n_completed)
                busy,mean,end=features(s,d,len(w))
                assert np.array_equal(end,np.cumsum(offered-done))
                w['busy']=busy;w['mean_outstanding']=mean;w['end_count']=end
                w['f']=np.mean(slots>0,axis=1)
                w['cv']=slots.std(axis=1)/np.maximum(slots.mean(axis=1),1e-12)
                frames.append(w[['node','track','block','arm','stage','mode','win_global','n_offered','f','cv','busy','mean_outstanding','end_count','target']])
            print(host,track,len(stats),flush=True)
    audit=pd.DataFrame(stats,columns='host track block arm stage n reconstructed_ms archived_ms abs_diff_ms'.split())
    audit.to_csv('quantiles.csv',index=False)
    print(audit.n.sum(),audit.abs_diff_ms.max())
    assert len(audit)==784 and audit.n.sum()==142314799 and audit.abs_diff_ms.max()<=.0011
    result=pd.concat(frames)
    assert len(result)==89600
    result.to_csv('features.csv.gz',index=False,compression={'method':'gzip','mtime':0})
if __name__=='__main__':main(Path(sys.argv[1]))
