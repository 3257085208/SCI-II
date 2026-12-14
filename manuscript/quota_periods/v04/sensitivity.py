import pandas as pd,numpy as np
d=pd.read_csv('data/redis.csv')
out=[]
for g in ['F1','F4','F2','F3-c16']:
 a=d[d.experiment==g].copy()
 a['block']=a.run.str[:-2]
 def paired(k):return a.pivot(index='block',columns='case',values=k).to_numpy().T
 t,u=paired('total_p99'); x,y=paired('resp_p99')
 v=np.log(u/t);loo=np.exp((v.sum()-v)/(len(v)-1))
 out.append([g,len(v),np.exp(v.mean()),loo.min(),loo.max(),np.exp(np.log(y/x).mean())])
o=pd.DataFrame(out,columns='protocol blocks geo_minute loo_min loo_max response_ratio'.replace('geo_minute','total_ratio').split())
print(o);o.to_csv('data/influence.csv',index=False)
