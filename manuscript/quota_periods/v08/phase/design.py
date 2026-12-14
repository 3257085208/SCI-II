"""Offline design only. No machine access, no measurements."""
from pathlib import Path
import csv,random,collections
root=Path(__file__).parent
conditions=['fixed','alternating','sweep']
configs=['T0','T6']
rng=random.Random(88102)
with (root/'blocks.csv').open('w') as h,(root/'starts.csv').open('w') as s:
    w=csv.writer(h);v=csv.writer(s)
    w.writerow(['block','order','schedule','case','direction','offset_us','parent_cpu_max','child_cpu_max'])
    v.writerow(['schedule','direction','burst','start_ms','gap_to_next_ms','requests','active_ms'])
    for direction in [-1,1]:
        for mode in conditions:
            t=0; starts=[]; gaps=[]
            for j in range(200):
                sign={'fixed':0,'alternating':1-2*(j%2),'sweep':1 if j<100 else -1}[mode]
                gap=200+direction*sign
                starts.append(t);gaps.append(gap)
                v.writerow([mode,direction,j,t,gap,600,40])
                t+=gap
            assert t==40000 and 200*600/40==3000
            assert mode=='fixed' or collections.Counter(gaps)=={199:100,201:100}
            counts=[len(set(x%p for x in starts)) for p in (100,50,5)]
            assert counts=={'fixed':[1]*3,'alternating':[2]*3,'sweep':[100,50,5]}[mode]
            print(mode,direction,counts)
    order=[(m,c) for m in conditions for c in configs]
    for i in range(10):
        rng.shuffle(order)
        for j in (0,1):
            offset=rng.randrange(100000)
            for pos,(m,c) in enumerate(order if not j else order[::-1]):
                w.writerow([2*i+j,pos,m,c,1-2*((i+j)%2),offset,'50000 100000','25500 50000' if c=='T0' else '2550 5000'])
