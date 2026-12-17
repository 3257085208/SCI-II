"""Prospective plan. No service or cgroup operations."""
import random,csv
for node,seed in [('LEC-069',16069),('LEC-058',16058)]:
    rng=random.Random(seed)
    with open(node+'.csv','w',newline='') as stream:
        out=csv.writer(stream)
        out.writerow(['experiment','block','order','arm','stages','seconds_per_stage','offset_ms','shared_seed'])
        for experiment,blocks,arms,duration in [
            ('transition',14,['H5','H100','Original','Sparse'],56),
            ('control200',8,['H100','Original','Sparse'],56),
            ('overhead',8,['off','count','shadow_original','shadow_sparse','live_original','live_sparse'],28)]:
            offsets=list(range(0,350,25))[:blocks]
            rng.shuffle(offsets)
            for b,offset in enumerate(offsets):
                modes=['B350','Closed16','B200','Closed16']
                if experiment=='control200':modes=['B200']
                if experiment=='overhead':modes=['B350','Closed16','B200']
                if b%2:modes.reverse()
                rng.shuffle(arms)
                seed0=rng.randrange(2**31)
                assert all(duration*1000%i==0 for i in (350,400,200))
                for i,arm in enumerate(arms):
                    out.writerow([experiment,b,i,arm,'|'.join(modes),duration,offset,seed0])
