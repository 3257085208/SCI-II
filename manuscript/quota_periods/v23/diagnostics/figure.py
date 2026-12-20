from pathlib import Path
import pandas as pd, matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
d=pd.read_csv(Path(__file__).with_name('synthetic.csv'))
fig,axes=plt.subplots(1,2,figsize=(9,3.25),layout='constrained')
for ax in axes:
    ax.set_ylim(-.04,1.08)
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.set_axisbelow(True)
    ax.grid(axis='y',color='#dddddd')
    ax.spines[['top','right']].set_visible(False)
ax=axes[0]
for w,c,m in [(40,'#174a75','o'),(80,'#bc4812','s')]:
    x=d[(d.period=='350')&(d.width==w)]
    ax.plot(x.offset_or_seed,x.original/150,color=c,marker=m,ms=2,lw=1.3,label=f'{w} ms pulse')
ax.axhline(1,color='#148775',ls='--',label='Variant, both widths')
ax.set(xlabel='Initial phase (ms)',ylabel='H100 decision fraction',title='(a) 350 ms periodic arrivals')
ax.legend(loc='lower center',fontsize=8,frameon=False,ncol=2)
ax=axes[1]
v=d[d.period.str.startswith('uniform')].groupby('period',sort=False).original.mean()/150
ax.bar(range(5),v,color='#174a75',width=.62)
ax.set_xticks(range(5),['25','50','100','500','3000'])
ax.set(xlabel='Mean Poisson rate (requests/s)',title='(b) Both rules on Poisson arrivals')
for i,y in enumerate(v):ax.text(i,y+.02,f'{y:.1%}',ha='center',fontsize=9)
for ext in ('pdf','svg'):fig.savefig(Path(__file__).resolve().parents[1]/'figures'/('Page007.'+ext))
