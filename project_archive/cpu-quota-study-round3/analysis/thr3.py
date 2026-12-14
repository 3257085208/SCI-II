import csv, statistics, math
rows=[r for r in csv.DictReader(open('data/processed/runs3_all.csv')) if r['status']=='ok']
for c in ('A_50','B_51','C_parent_only','D_child_only'):
    v=[float(r['iters_per_s'])/1e6 for r in rows if r['case']==c]
    m=statistics.mean(v); se=statistics.stdev(v)/math.sqrt(len(v))
    print(c, 'mean', round(m,2), 'CI', round(m-1.96*se,2), round(m+1.96*se,2), 'min', round(min(v),1), 'max', round(max(v),1))