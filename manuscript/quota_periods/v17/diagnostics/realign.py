"""Pass path to data in the public v1.5.0 artifact."""
from pathlib import Path
import pandas as pd,sys,hashlib
root=Path(sys.argv[1])
hashes={line.split()[1].removeprefix('./'):line.split()[0] for line in (root.parent/'SHA256SUMS.txt').read_text().splitlines() if line.strip()}
out=[]
for pattern in ['round13_results/*/tracks/C_live_rate','round14_results/*/tracks/C*']:
    for p in sorted(root.glob(pattern)):
        def read(name):
            f=p/name
            assert hashlib.sha256(f.read_bytes()).hexdigest()==hashes[str(f.relative_to(root.parent))]
            return pd.read_csv(f)
        d=read('windows.csv');s=read('stages.csv')
        d['start_ms']=d.win_global*400
        d['actual']=d.start_ms//45000
        d=d.merge(s[['block','arm','stage','mode']].rename(columns={'stage':'actual'}),on=['block','arm','actual'],how='left',validate='many_to_one')
        assert d['mode'].notna().all()
        d['interval']='pure'
        d.loc[d.actual!=(d.start_ms+399)//45000,'interval']='mixed'
        d['wrong']=(d.interval=='pure')&(d.label!=d['mode'])
        d['track_name']=p.name
        d['guest']=p.parts[-3]
        out.append(d[['guest','track_name','arm','block','win_global','start_ms','label','mode','interval','wrong','previous','target']])
z=pd.concat(out)
z.to_csv('aligned.csv',index=False)
print(z.groupby(['guest','track_name']).agg(total=('arm','size'),wrong=('wrong','sum'),mixed=('interval',lambda v:sum(v=='mixed'))))
