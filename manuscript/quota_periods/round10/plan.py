import random,csv
periods=(5,10,25,50,100)
def config(name):
    if name=='parent': return '50000 100000','max 100000'
    if name=='free':return 'max 100000','max 100000'
    kind=name[0]; p=int(name[1:])*1000
    return ('max 100000' if kind=='S' else '50000 100000'),f'{p*(51 if kind=="H" else 50)//100} {p}'
def design():
    rng=random.Random(100710)
    arms={'burst':[f'H{p}' for p in periods]+['parent','free','S5','S50','E5','E50'],
          'closed':[f'H{p}' for p in periods],'get':['H5','H50'],'nginx':['H5','H50']}
    plan=[]
    for pair in range(10):
        order=[(w,c) for w in arms for c in arms[w]]
        rng.shuffle(order)
        for b in [pair*2,pair*2+1]:
            offset=rng.randrange(100000)
            for i,(work,case) in enumerate(order if b%2==0 else order[::-1]):
                pa,ch=config(case)
                plan.append(dict(block=b,order=i,split='train' if b<10 else 'test',work=work,case=case,offset_us=offset,parent_cpu_max=pa,child_cpu_max=ch))
    return plan
if __name__=='__main__':
    rows=design()
    with open('plan.csv','w') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
