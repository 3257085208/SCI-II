import pandas as pd
x=pd.read_csv('data/round15_blocks.csv')
with open('r15_table.tex','w') as f:
 for b in range(12):
  a=x[x.block==b]
  row=[str(b)]
  for h in ['LEC-069','LEC-058']:
   for m,k in [('B350','APC_orig'),('B200','APC_orig'),('B350','H100'),('both','APC_orig')]:
    row.append('%.3f'%a[(a.host==h)&(a['mode']==m)&(a.reference==k)].ratio.item())
  print(' & '.join(row)+r' \\',file=f)
