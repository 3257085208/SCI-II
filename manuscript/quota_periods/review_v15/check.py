"""python check.py PATH_TO_PUBLIC_V1_5_0 > results.txt"""
import hashlib, sys
from pathlib import Path
from itertools import product
import numpy as np
import pandas as pd

root = Path(sys.argv[1])
hashes = {name.removeprefix('./'): digest for digest, name in
          (s.split(maxsplit=1) for s in (root/'SHA256SUMS.txt').read_text().splitlines() if s.strip())}

def read(path):
    assert hashlib.sha256(path.read_bytes()).hexdigest() == hashes[path.relative_to(root).as_posix()]
    return pd.read_csv(path)

total = 0
for file in sorted(root.glob('data/round14_results/LEC-*/tracks/*/windows.csv')):
    w = read(file)
    s = read(file.with_name('stages.csv'))
    total += s.n.sum()
    print(file.parts[-4],file.parts[-2], len(s), 'stages',s.n.sum(),'requests')
    w['start'] = w.win_global*400
    w['real'] = w.start//45000
    w['pure'] = w.real == (w.start+399)//45000
    keys = ['arm','block']
    w = w.merge(s[keys+['stage','mode']].rename(columns={'stage':'real'}),
                on=keys+['real'], validate='many_to_one',how='left')
    assert w['mode'].notna().all()
    print('mixed',sum(~w.pure),'pure wrong label',sum(w.pure & (w.label!=w['mode'])))
    for arm,g in w[w.arm.str.startswith('APC')].groupby('arm'):
        for source,sub,col in [('logged',g,'label'),('pure',g[g.pure],'mode')]:
            for label,x in sub.groupby(col):
                print(arm,source,label,len(x),'target H100',sum(x.target=='H100'),'previous H100',sum(x.previous=='H100'))
    if file.parts[-2]!='C_live_10':
        continue
    promos = w[(w.arm=='APC_rate_1w') & w.switched & (w.target=='H100')]
    print('H100 switch nominal end ms modulo 45000',((promos.start+400)%45000).value_counts().to_dict())
    for metric in ['lat_p99','steady_p99']:
        for mode in ['burst','closed','joint']:
            z = s if mode=='joint' else s[s['mode']==mode]
            a = np.log(z.pivot(index=['block','stage'],columns='arm',values=metric)).groupby(level=0).mean()
            x = (a.APC_rate_1w-a.H5).values
            assert len(x)==10
            signs = np.array(list(product([-1,1],repeat=len(x))))
            p = np.mean(abs(signs@x)>=abs(x.sum())-1e-10)
            print(metric, mode, 'ratio',round(np.exp(x.mean()),6),'wins',sum(x<0),'sign flip',p)
assert total==75221373
